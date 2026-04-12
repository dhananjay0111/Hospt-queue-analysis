"""
Patient router: dashboard, profile, raise issue.
"""
from datetime import datetime

from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_patient
from app.models import Patient, PatientAccount, PatientHistory
from app.routers.auth import get_flash
from app.templates import templates
from app.utils import get_next_token

router = APIRouter()


# ─────────────────────── patient dashboard ───────────────────────────

@router.get("/patient_dashboard", response_class=HTMLResponse, name="patient_dashboard")
def patient_dashboard(
    request: Request,
    db: Session = Depends(get_db),
    patient_account: PatientAccount = Depends(get_current_patient),
):
    patient_id = patient_account.id

    # Visits tracked via history table
    history_rows = (
        db.query(PatientHistory)
        .filter(PatientHistory.patient_id == patient_id)
        .order_by(PatientHistory.visit_date.desc())
        .all()
    )

    # Active / current queue rows linked by account id
    queue_rows = (
        db.query(Patient)
        .filter(Patient.patient_account_id == patient_id)
        .order_by(Patient.time_in.desc())
        .all()
    )

    # Also find rows matched by name (legacy, no account link)
    name_rows = (
        db.query(Patient)
        .filter(
            Patient.name == patient_account.full_name,
            Patient.patient_account_id.is_(None),
        )
        .order_by(Patient.time_in.desc())
        .limit(10)
        .all()
    )

    existing_tokens = {h.patient_token for h in history_rows if h.patient_token}
    existing_ids = {h.id for h in history_rows}

    visit_history = list(history_rows)
    for row in (*queue_rows, *name_rows):
        if row.token_no in existing_tokens or row.id in existing_ids:
            continue
        visit_history.append(
            PatientHistory(
                id=row.id,
                patient_id=row.patient_account_id,
                patient_token=row.token_no,
                department=row.department,
                symptoms=row.symptoms,
                report=row.report,
                visit_date=row.time_out or row.time_in,
                status=row.status,
                report_files=row.report_files,
            )
        )

    return templates.TemplateResponse(
        "patient_dashboard.html",
        {
            "request": request,
            "flash_messages": get_flash(request),
            "patient_info": patient_account,
            "visit_history": visit_history,
        },
    )


# ─────────────────────── patient profile ─────────────────────────────

@router.get("/patient_profile", response_class=HTMLResponse, name="patient_profile")
def patient_profile(
    request: Request,
    db: Session = Depends(get_db),
    patient_account: PatientAccount = Depends(get_current_patient),
):
    all_visits = (
        db.query(PatientHistory)
        .filter(PatientHistory.patient_id == patient_account.id)
        .order_by(PatientHistory.visit_date.desc())
        .all()
    )
    return templates.TemplateResponse(
        "patient_profile.html",
        {
            "request": request,
            "flash_messages": get_flash(request),
            "patient_info": patient_account,
            "all_visits": all_visits,
        },
    )


# ─────────────────────── raise issue ─────────────────────────────────

@router.post("/patient/raise_issue")
def patient_raise_issue(
    request: Request,
    department: str = Form("General"),
    issue: str = Form("Requested consultation"),
    db: Session = Depends(get_db),
    patient_account: PatientAccount = Depends(get_current_patient),
):
    department = department.strip() or "General"
    issue = issue.strip() or "Requested consultation"

    token_no = get_next_token(department, db)
    visit = Patient(
        token_no=token_no,
        name=patient_account.full_name,
        department=department,
        symptoms=issue,
        status="Waiting",
        time_in=datetime.now(),
        patient_account_id=patient_account.id,
    )
    db.add(visit)
    db.commit()
    return JSONResponse(
        {"success": True, "message": f"Request submitted. Token: {token_no}"},
        status_code=201,
    )
