from pydantic import BaseModel, EmailStr
from datetime import datetime
from typing import Optional, List

# --- Student Schemas ---
class StudentCreate(BaseModel):
    student_code: str
    full_name: str
    email: str
    status: Optional[str] = "ACTIVE"

class StudentResponse(BaseModel):
    id: int
    student_code: str
    full_name: str
    email: str
    status: str

    class Config:
        from_attributes = True

# --- Workshop Schemas ---
class WorkshopCreate(BaseModel):
    title: str
    description: Optional[str] = None
    maximum_participants: int
    status: Optional[str] = "OPEN"
    start_time: datetime

class WorkshopResponse(BaseModel):
    id: int
    title: str
    description: Optional[str]
    maximum_participants: int
    status: str
    start_time: datetime

    class Config:
        from_attributes = True

# --- Registration Schemas ---
class RegistrationCreate(BaseModel):
    student_id: int
    workshop_id: int

class RegistrationResponse(BaseModel):
    id: int
    student_id: int
    workshop_id: int
    registered_at: datetime
    status: str

    class Config:
        from_attributes = True

# --- Nested / Relational Response Schemas ---
class RegistrationWithWorkshopResponse(BaseModel):
    id: int
    registered_at: datetime
    status: str
    workshop: WorkshopResponse

    class Config:
        from_attributes = True

class RegistrationWithStudentResponse(BaseModel):
    id: int
    registered_at: datetime
    status: str
    student: StudentResponse

    class Config:
        from_attributes = True

class StudentWorkshopsResponse(BaseModel):
    student_id: int
    student_code: str
    full_name: str
    registrations: List[RegistrationWithWorkshopResponse]

class WorkshopStudentsResponse(BaseModel):
    workshop_id: int
    title: str
    maximum_participants: int
    total_active_registrations: int
    registrations: List[RegistrationWithStudentResponse]
