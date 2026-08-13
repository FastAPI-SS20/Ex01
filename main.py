from fastapi import FastAPI, Depends, HTTPException, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
from datetime import datetime, timezone
from typing import Optional, List

import models
import schemas
from database import engine, get_db

# Khởi tạo các bảng trong CSDL
models.Base.metadata.create_all(bind=engine)

app = FastAPI(title="Student Management API")

# --- HÀM HỖ TRỢ CHUẨN HÓA RESPONSE ---
def get_timestamp():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

def format_response(status_code: int, message: str, path: str, data: any = None, error: any = None):
    return {
        "statusCode": status_code,
        "message": message,
        "data": data,
        "error": error,
        "timestamp": get_timestamp(),
        "path": path
    }

# --- GLOBAL EXCEPTION HANDLER ---
@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content=format_response(422, "Dữ liệu không hợp lệ", request.url.path, error=exc.errors())
    )

@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    return JSONResponse(
        status_code=exc.status_code,
        content=format_response(exc.status_code, exc.detail, request.url.path, error=exc.detail)
    )

# ================= CÁC API ENDPOINTS =================

# 1. Lấy danh sách sinh viên
@app.get("/students", response_model=schemas.StandardResponse[List[schemas.StudentResponse]])
def get_students(
    request: Request,
    name: Optional[str] = None,
    student_code: Optional[str] = None,
    email: Optional[str] = None,
    class_id: Optional[int] = None,
    db: Session = Depends(get_db)
):
    query = db.query(models.Student)
    
    if name:
        query = query.filter(models.Student.full_name.ilike(f"%{name}%"))
    if student_code:
        query = query.filter(models.Student.student_code == student_code)
    if email:
        query = query.filter(models.Student.email == email)
    if class_id:
        query = query.filter(models.Student.class_id == class_id)
        
    students = query.all()
    
    # Ép kiểu dữ liệu qua Schema để lấy thông tin nested (classroom)
    data_response = [schemas.StudentResponse.model_validate(s).model_dump() for s in students]
    return format_response(200, "Lấy danh sách sinh viên thành công", request.url.path, data=data_response)


# 2. Lấy chi tiết sinh viên
@app.get("/students/{student_id}", response_model=schemas.StandardResponse[schemas.StudentResponse])
def get_student_detail(student_id: int, request: Request, db: Session = Depends(get_db)):
    student = db.query(models.Student).filter(models.Student.id == student_id).first()
    if not student:
        raise HTTPException(status_code=404, detail="Không tìm thấy sinh viên")
        
    data_response = schemas.StudentResponse.model_validate(student).model_dump()
    return format_response(200, "Lấy thông tin sinh viên thành công", request.url.path, data=data_response)


# 3. Thêm mới sinh viên
@app.post("/students", status_code=201, response_model=schemas.StandardResponse[schemas.StudentResponse])
def create_student(student: schemas.StudentCreate, request: Request, db: Session = Depends(get_db)):
    # Validate Classroom
    classroom = db.query(models.Classroom).filter(models.Classroom.id == student.class_id).first()
    if not classroom:
        raise HTTPException(status_code=400, detail="Lớp học không tồn tại")
    if classroom.status.value != "active":
        raise HTTPException(status_code=400, detail="Lớp học không hoạt động")
        
    current_students_count = db.query(models.Student).filter(models.Student.class_id == student.class_id).count()
    if current_students_count >= classroom.max_students:
        raise HTTPException(status_code=400, detail="Lớp học đã đủ số lượng sinh viên")

    # Validate duplicate student info
    if db.query(models.Student).filter(models.Student.student_code == student.student_code).first():
        raise HTTPException(status_code=400, detail="Mã sinh viên bị trùng lặp")
    if db.query(models.Student).filter(models.Student.email == student.email).first():
        raise HTTPException(status_code=400, detail="Email bị trùng lặp")

    # Create new student
    new_student = models.Student(**student.model_dump())
    db.add(new_student)
    db.commit()
    db.refresh(new_student)
    
    data_response = schemas.StudentResponse.model_validate(new_student).model_dump()
    return JSONResponse(
        status_code=201, 
        content=format_response(201, "Thêm sinh viên thành công", request.url.path, data=data_response)
    )


# 4. Cập nhật thông tin sinh viên
@app.put("/students/{student_id}", response_model=schemas.StandardResponse[schemas.StudentResponse])
def update_student(student_id: int, student_update: schemas.StudentUpdate, request: Request, db: Session = Depends(get_db)):
    db_student = db.query(models.Student).filter(models.Student.id == student_id).first()
    if not db_student:
        raise HTTPException(status_code=404, detail="Không tìm thấy sinh viên")

    # Validate update duplicates (bỏ qua trùng lặp nếu nó là thông tin hiện tại của chính SV đó)
    if student_update.student_code != db_student.student_code:
        if db.query(models.Student).filter(models.Student.student_code == student_update.student_code).first():
            raise HTTPException(status_code=400, detail="Mã sinh viên bị trùng lặp")
            
    if student_update.email != db_student.email:
        if db.query(models.Student).filter(models.Student.email == student_update.email).first():
            raise HTTPException(status_code=400, detail="Email bị trùng lặp")

    # Validate logic nếu chuyển lớp
    if student_update.class_id != db_student.class_id:
        new_classroom = db.query(models.Classroom).filter(models.Classroom.id == student_update.class_id).first()
        if not new_classroom:
            raise HTTPException(status_code=400, detail="Lớp học mới không tồn tại")
        if new_classroom.status.value != "active":
            raise HTTPException(status_code=400, detail="Lớp học mới không hoạt động")
            
        current_students_count = db.query(models.Student).filter(models.Student.class_id == student_update.class_id).count()
        if current_students_count >= new_classroom.max_students:
            raise HTTPException(status_code=400, detail="Lớp học mới đã đủ số lượng sinh viên")

    # Update data
    update_data = student_update.model_dump()
    for key, value in update_data.items():
        setattr(db_student, key, value)

    db.commit()
    db.refresh(db_student)
    
    data_response = schemas.StudentResponse.model_validate(db_student).model_dump()
    return format_response(200, "Cập nhật sinh viên thành công", request.url.path, data=data_response)