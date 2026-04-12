"""
FastAPI dependencies for authentication and database access.
Session-based auth is carried via Starlette's signed-cookie SessionMiddleware.
"""
from fastapi import Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Admin, Doctor, PatientAccount


# ──────────────────────── current-user helpers ────────────────────────

def get_current_doctor(request: Request, db: Session = Depends(get_db)) -> Doctor:
    doctor_id = request.session.get("doctor_id")
    if not doctor_id:
        raise HTTPException(
            status_code=status.HTTP_303_SEE_OTHER,
            headers={"Location": "/login"},
        )
    doctor = db.get(Doctor, doctor_id)
    if not doctor:
        request.session.clear()
        raise HTTPException(
            status_code=status.HTTP_303_SEE_OTHER,
            headers={"Location": "/login"},
        )
    return doctor


def get_current_patient(request: Request, db: Session = Depends(get_db)) -> PatientAccount:
    patient_id = request.session.get("patient_id")
    if not patient_id:
        raise HTTPException(
            status_code=status.HTTP_303_SEE_OTHER,
            headers={"Location": "/login"},
        )
    patient = db.get(PatientAccount, patient_id)
    if not patient:
        request.session.clear()
        raise HTTPException(
            status_code=status.HTTP_303_SEE_OTHER,
            headers={"Location": "/login"},
        )
    return patient


def get_current_admin(request: Request, db: Session = Depends(get_db)) -> Admin:
    admin_id = request.session.get("admin_id")
    if not admin_id:
        raise HTTPException(
            status_code=status.HTTP_303_SEE_OTHER,
            headers={"Location": "/admin/login"},
        )
    admin = db.get(Admin, admin_id)
    if not admin:
        request.session.clear()
        raise HTTPException(
            status_code=status.HTTP_303_SEE_OTHER,
            headers={"Location": "/admin/login"},
        )
    return admin


# ──────────────────────── optional current-user ───────────────────────
# Returns None instead of raising when the user is not authenticated.

def get_optional_doctor(request: Request, db: Session = Depends(get_db)):
    doctor_id = request.session.get("doctor_id")
    if not doctor_id:
        return None
    return db.get(Doctor, doctor_id)


def get_optional_patient(request: Request, db: Session = Depends(get_db)):
    patient_id = request.session.get("patient_id")
    if not patient_id:
        return None
    return db.get(PatientAccount, patient_id)
