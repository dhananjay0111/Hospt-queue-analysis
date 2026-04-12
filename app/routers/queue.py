"""
Queue router: public queue view and JSON API endpoint.
"""
from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse, JSONResponse
from sqlalchemy import case
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Patient
from app.templates import templates

router = APIRouter()

_STATUS_ORDER = case(
    (Patient.status == "In Consultation", 1),
    (Patient.status == "Waiting", 2),
    (Patient.status == "Completed", 3),
    else_=4,
)


def _patient_dict(p: Patient) -> dict:
    return {
        "id": p.id,
        "token_no": p.token_no,
        "name": p.name,
        "department": p.department,
        "symptoms": p.symptoms,
        "status": p.status,
        "time_in": p.time_in.isoformat() if p.time_in else None,
        "time_out": p.time_out.isoformat() if p.time_out else None,
    }


@router.get("/queue", response_class=HTMLResponse, name="queue")
def queue_page(request: Request, db: Session = Depends(get_db)):
    patients = (
        db.query(Patient)
        .order_by(_STATUS_ORDER, Patient.time_in.desc())
        .all()
    )
    completed_patients = (
        db.query(Patient)
        .filter(Patient.status == "Completed")
        .order_by(Patient.time_out.desc())
        .limit(10)
        .all()
    )
    return templates.TemplateResponse(
        "queue.html",
        {
            "request": request,
            "patients": patients,
            "completed_patients": completed_patients,
        },
    )


@router.get("/api/queue")
def api_queue(db: Session = Depends(get_db)):
    patients = (
        db.query(Patient)
        .order_by(_STATUS_ORDER, Patient.time_in.desc())
        .all()
    )
    return JSONResponse([_patient_dict(p) for p in patients])
