"""
PHAN 1: PHAN TICH

Input:
- student_id (int)
- course_id (int)

Du lieu can truy van:
- Student theo id
- Course theo id
- Enrollment de kiem tra trung
- Dem so luong dang ky

Loi 404:
- Student khong ton tai
- Course khong ton tai

Loi 400:
- Student khong ACTIVE
- Course khong OPEN
- Dang ky trung
- Course da day

Dieu kien tao Enrollment:
- Tat ca dieu kien hop le
"""

from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy import Column, Integer, String, ForeignKey, DateTime, create_engine
from sqlalchemy.orm import relationship, declarative_base, sessionmaker, Session
from datetime import datetime
from pydantic import BaseModel

DATABASE_URL = "mysql+pymysql://root:123456@localhost:3306/course_db"

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(bind=engine)

Base = declarative_base()

app = FastAPI()

class Student(Base):
    __tablename__ = "students"

    id = Column(Integer, primary_key=True)
    full_name = Column(String(255))
    status = Column(String(50))

    enrollments = relationship("Enrollment", back_populates="student")


class Course(Base):
    __tablename__ = "courses"

    id = Column(Integer, primary_key=True)
    name = Column(String(255))
    max_students = Column(Integer)
    status = Column(String(50))

    enrollments = relationship("Enrollment", back_populates="course")


class Enrollment(Base):
    __tablename__ = "enrollments"

    id = Column(Integer, primary_key=True)
    student_id = Column(Integer, ForeignKey("students.id"))
    course_id = Column(Integer, ForeignKey("courses.id"))
    enrolled_at = Column(DateTime, default=datetime.utcnow)

    student = relationship("Student", back_populates="enrollments")
    course = relationship("Course", back_populates="enrollments")


class EnrollmentCreate(BaseModel):
    student_id: int
    course_id: int


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@app.post("/enrollments", status_code=201)
def create_enrollment(data: EnrollmentCreate, db: Session = Depends(get_db)):
    student = db.query(Student).filter(Student.id == data.student_id).first()
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")

    course = db.query(Course).filter(Course.id == data.course_id).first()
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")

    if student.status != "ACTIVE":
        raise HTTPException(status_code=400, detail="Student is not ACTIVE")

    if course.status != "OPEN":
        raise HTTPException(status_code=400, detail="Course is not OPEN")

    existed = db.query(Enrollment).filter(
        Enrollment.student_id == data.student_id,
        Enrollment.course_id == data.course_id
    ).first()

    if existed:
        raise HTTPException(status_code=400, detail="Already enrolled")

    count = db.query(Enrollment).filter(
        Enrollment.course_id == data.course_id
    ).count()

    if count >= course.max_students:
        raise HTTPException(status_code=400, detail="Course is full")

    enrollment = Enrollment(
        student_id=data.student_id,
        course_id=data.course_id
    )

    db.add(enrollment)
    db.commit()
    db.refresh(enrollment)

    return enrollment


@app.get("/students/{student_id}/courses")
def get_student_courses(student_id: int, db: Session = Depends(get_db)):
    student = db.query(Student).filter(Student.id == student_id).first()
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")

    courses = []
    for e in student.enrollments:
        courses.append({
            "id": e.course.id,
            "name": e.course.name
        })

    return {
        "student_id": student.id,
        "full_name": student.full_name,
        "courses": courses
    }


if __name__ == "__main__":
    Base.metadata.create_all(bind=engine)
    print("OK")