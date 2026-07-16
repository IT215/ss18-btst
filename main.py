from fastapi import FastAPI, Depends, HTTPException, status
from sqlalchemy.orm import Session
from datetime import datetime
from typing import List

import models
import schemas
from database import engine, get_db

# Create database tables
models.Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Session 18 - Exercise 5 Workshop API",
    description="API for managing student workshop registrations with advanced business logic validations."
)

# --- Students API ---

@app.post("/students", response_model=schemas.StudentResponse, status_code=status.HTTP_201_CREATED, tags=["Students"])
def create_student(student: schemas.StudentCreate, db: Session = Depends(get_db)):
    """
    Create a new student. Checks for duplicate student_code or email.
    """
    # Check if student_code already exists
    existing_code = db.query(models.Student).filter(models.Student.student_code == student.student_code).first()
    if existing_code:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Student code already exists"
        )
    
    # Check if email already exists
    existing_email = db.query(models.Student).filter(models.Student.email == student.email).first()
    if existing_email:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email already exists"
        )

    db_student = models.Student(
        student_code=student.student_code,
        full_name=student.full_name,
        email=student.email,
        status=student.status
    )
    db.add(db_student)
    db.commit()
    db.refresh(db_student)
    return db_student

@app.get("/students", response_model=List[schemas.StudentResponse], tags=["Students"])
def list_students(db: Session = Depends(get_db)):
    """
    List all students.
    """
    return db.query(models.Student).all()


# --- Workshops API ---

@app.post("/workshops", response_model=schemas.WorkshopResponse, status_code=status.HTTP_201_CREATED, tags=["Workshops"])
def create_workshop(workshop: schemas.WorkshopCreate, db: Session = Depends(get_db)):
    """
    Create a new workshop.
    """
    db_workshop = models.Workshop(
        title=workshop.title,
        description=workshop.description,
        maximum_participants=workshop.maximum_participants,
        status=workshop.status,
        start_time=workshop.start_time
    )
    db.add(db_workshop)
    db.commit()
    db.refresh(db_workshop)
    return db_workshop

@app.get("/workshops", response_model=List[schemas.WorkshopResponse], tags=["Workshops"])
def list_workshops(db: Session = Depends(get_db)):
    """
    List all workshops.
    """
    return db.query(models.Workshop).all()

@app.get("/workshops/{id}", response_model=schemas.WorkshopResponse, tags=["Workshops"])
def get_workshop(id: int, db: Session = Depends(get_db)):
    """
    Get detailed information of a workshop. Returns 404 if not found.
    """
    db_workshop = db.query(models.Workshop).filter(models.Workshop.id == id).first()
    if not db_workshop:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Workshop not found"
        )
    return db_workshop


# --- Registrations API ---

@app.post("/registrations", response_model=schemas.RegistrationResponse, status_code=status.HTTP_201_CREATED, tags=["Registrations"])
def create_registration(reg: schemas.RegistrationCreate, db: Session = Depends(get_db)):
    """
    Register a student to a workshop with full business rules validation.
    """
    # 1. Check if student exists
    student = db.query(models.Student).filter(models.Student.id == reg.student_id).first()
    if not student:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Student not found"
        )

    # 2. Check if student is ACTIVE
    if student.status != "ACTIVE":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only active students are allowed to register for workshops"
        )

    # 3. Check if workshop exists
    workshop = db.query(models.Workshop).filter(models.Workshop.id == reg.workshop_id).first()
    if not workshop:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Workshop not found"
        )

    # 4. Check if workshop is OPEN
    if workshop.status != "OPEN":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot register for this workshop because its status is '{workshop.status}'"
        )

    # 5. Check if workshop has already started (using timezone-naive comparison with current system time)
    if workshop.start_time <= datetime.now():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot register for a workshop that has already started"
        )

    # 6. Check if student has already registered for this workshop (ACTIVE registrations)
    existing_reg = db.query(models.Registration).filter(
        models.Registration.student_id == reg.student_id,
        models.Registration.workshop_id == reg.workshop_id,
        models.Registration.status == "REGISTERED"
    ).first()
    if existing_reg:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Student is already registered for this workshop"
        )

    # 7. Check capacity (count all current active registrations for this workshop)
    active_reg_count = db.query(models.Registration).filter(
        models.Registration.workshop_id == reg.workshop_id,
        models.Registration.status == "REGISTERED"
    ).count()
    if active_reg_count >= workshop.maximum_participants:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Workshop has reached its maximum capacity limit"
        )

    # 8. All guards passed, create registration
    db_reg = models.Registration(
        student_id=reg.student_id,
        workshop_id=reg.workshop_id,
        registered_at=datetime.now(),
        status="REGISTERED"
    )
    db.add(db_reg)
    db.commit()
    db.refresh(db_reg)
    return db_reg


@app.get("/students/{id}/workshops", response_model=schemas.StudentWorkshopsResponse, tags=["Students"])
def get_student_workshops(id: int, db: Session = Depends(get_db)):
    """
    Get all workshops registered by a specific student.
    """
    student = db.query(models.Student).filter(models.Student.id == id).first()
    if not student:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Student not found"
        )

    # Load registrations with their workshop relations
    registrations = db.query(models.Registration).filter(
        models.Registration.student_id == id
    ).all()

    return {
        "student_id": student.id,
        "student_code": student.student_code,
        "full_name": student.full_name,
        "registrations": registrations
    }


@app.get("/workshops/{id}/students", response_model=schemas.WorkshopStudentsResponse, tags=["Workshops"])
def get_workshop_students(id: int, db: Session = Depends(get_db)):
    """
    Get all students registered for a specific workshop.
    """
    workshop = db.query(models.Workshop).filter(models.Workshop.id == id).first()
    if not workshop:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Workshop not found"
        )

    registrations = db.query(models.Registration).filter(
        models.Registration.workshop_id == id
    ).all()

    total_active = sum(1 for r in registrations if r.status == "REGISTERED")

    return {
        "workshop_id": workshop.id,
        "title": workshop.title,
        "maximum_participants": workshop.maximum_participants,
        "total_registered": total_active,  # Supporting total_registered mapping
        "total_active_registrations": total_active,
        "registrations": registrations
    }


@app.delete("/registrations/{id}", response_model=schemas.RegistrationResponse, tags=["Registrations"])
def cancel_registration_delete(id: int, db: Session = Depends(get_db)):
    """
    Cancel a workshop registration (using soft-delete via status change to CANCELLED).
    """
    reg = db.query(models.Registration).filter(models.Registration.id == id).first()
    if not reg:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Registration not found"
        )
    
    if reg.status == "CANCELLED":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Registration is already cancelled"
        )

    reg.status = "CANCELLED"
    db.commit()
    db.refresh(reg)
    return reg


@app.put("/registrations/{id}", response_model=schemas.RegistrationResponse, tags=["Registrations"])
def cancel_registration_put(id: int, db: Session = Depends(get_db)):
    """
    Cancel a workshop registration (alternative PUT endpoint).
    """
    return cancel_registration_delete(id, db)
