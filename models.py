from sqlalchemy import Column, Integer, String, ForeignKey, Enum
from sqlalchemy.orm import relationship
import enum
from database import Base

class StatusEnum(str, enum.Enum):
    active = "active"
    inactive = "inactive"

class GenderEnum(str, enum.Enum):
    male = "male"
    female = "female"
    other = "other"

class Classroom(Base):
    __tablename__ = "classrooms"

    id = Column(Integer, primary_key=True, index=True)
    class_code = Column(String(50), unique=True, index=True)
    class_name = Column(String(100))
    max_students = Column(Integer)
    status = Column(Enum(StatusEnum), default=StatusEnum.active)

    # Relationship 1-N
    students = relationship("Student", back_populates="classroom")

class Student(Base):
    __tablename__ = "students"

    id = Column(Integer, primary_key=True, index=True)
    student_code = Column(String(20), unique=True, index=True)
    full_name = Column(String(100))
    email = Column(String(100), unique=True, index=True)
    age = Column(Integer)
    gender = Column(Enum(GenderEnum))
    class_id = Column(Integer, ForeignKey("classrooms.id"))

    # Relationship ngược lại
    classroom = relationship("Classroom", back_populates="students")