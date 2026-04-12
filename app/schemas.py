from datetime import datetime
from typing import Optional

from pydantic import BaseModel, EmailStr, field_validator, model_validator


# ─────────────────────────────── Auth ────────────────────────────────

class LoginForm(BaseModel):
    user_type: str
    username_or_email: str
    password: str


class AdminLoginForm(BaseModel):
    email: EmailStr
    password: str


# ─────────────────────────────── Patient Account ──────────────────────

class PatientRegisterForm(BaseModel):
    email: EmailStr
    password: str
    confirm_password: str
    full_name: str
    phone_number: str

    @field_validator("full_name")
    @classmethod
    def validate_name(cls, v: str) -> str:
        v = v.strip()
        if len(v) < 3:
            raise ValueError("Full name must be at least 3 characters")
        if not v.replace(" ", "").isalpha():
            raise ValueError("Full name should contain only letters and spaces")
        return v

    @field_validator("password")
    @classmethod
    def validate_password(cls, v: str) -> str:
        if len(v) < 6:
            raise ValueError("Password must be at least 6 characters")
        if len(v) > 50:
            raise ValueError("Password must be at most 50 characters")
        return v

    @model_validator(mode="after")
    def passwords_match(self) -> "PatientRegisterForm":
        if self.password != self.confirm_password:
            raise ValueError("Passwords do not match")
        return self


class PatientAccountOut(BaseModel):
    id: int
    email: str
    full_name: str
    phone_number: Optional[str]
    created_at: datetime

    model_config = {"from_attributes": True}


# ─────────────────────────────── Visit Registration ───────────────────

class VisitRegisterForm(BaseModel):
    name: str
    department: str
    symptoms: str

    @field_validator("name", "department", "symptoms")
    @classmethod
    def not_empty(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("Field cannot be empty")
        return v


class PatientOut(BaseModel):
    id: int
    token_no: str
    name: str
    department: str
    symptoms: str
    status: str
    time_in: Optional[datetime]
    time_out: Optional[datetime]
    report: Optional[str] = None
    report_date: Optional[datetime] = None

    model_config = {"from_attributes": True}


# ─────────────────────────────── Doctor ───────────────────────────────

class DoctorAddForm(BaseModel):
    email: EmailStr
    password: str
    full_name: str
    department: str
    specialization: Optional[str] = ""
    phone_number: Optional[str] = ""

    @field_validator("full_name", "department")
    @classmethod
    def not_empty(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("Field cannot be empty")
        return v

    @field_validator("password")
    @classmethod
    def validate_password(cls, v: str) -> str:
        if len(v) < 6:
            raise ValueError("Password must be at least 6 characters")
        return v


class DoctorOut(BaseModel):
    id: int
    email: str
    full_name: str
    department: str
    specialization: Optional[str]
    phone_number: Optional[str]
    created_at: datetime

    model_config = {"from_attributes": True}


# ─────────────────────────────── Queue / Status ───────────────────────

class SetStatusRequest(BaseModel):
    patient_id: int
    status: str


class RaiseIssueForm(BaseModel):
    department: str = "General"
    issue: str = "Requested consultation"


class ReportForm(BaseModel):
    report: str


# ─────────────────────────────── Generic Response ─────────────────────

class MessageResponse(BaseModel):
    success: bool
    message: str
