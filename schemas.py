from pydantic import BaseModel, Field, EmailStr
from typing import Optional, Generic, TypeVar, List
from datetime import datetime
import enum

class GenderEnum(str, enum.Enum):
    male = "male"
    female = "female"
    other = "other"

class StatusEnum(str, enum.Enum):
    active = "active"
    inactive = "inactive"

# Validate dữ liệu đầu vào của Student
class StudentBase(BaseModel):
    student_code: str = Field(..., min_length=3, max_length=20)
    full_name: str = Field(..., min_length=2, max_length=100)
    email: EmailStr
    age: int = Field(..., ge=16, le=60)
    gender: GenderEnum
    class_id: int = Field(..., ge=1)

class StudentCreate(StudentBase):
    pass

class StudentUpdate(StudentBase):
    pass

# Schema trả về cho Classroom
class ClassroomResponse(BaseModel):
    id: int
    class_code: str
    class_name: str
    max_students: int
    status: StatusEnum

    class Config:
        from_attributes = True # Dùng cho Pydantic V2 (orm_mode = True cho V1)

# Schema trả về cho Student (Nested Response)
class StudentResponse(StudentBase):
    id: int
    classroom: Optional[ClassroomResponse] = None

    class Config:
        from_attributes = True

# Chuẩn hóa cấu trúc 6 trường Response
T = TypeVar('T')
class StandardResponse(BaseModel, Generic[T]):
    statusCode: int
    message: str
    data: Optional[T] = None
    error: Optional[str] = None
    timestamp: str
    path: str