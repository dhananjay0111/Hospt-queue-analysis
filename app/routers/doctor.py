"""
Doctor router: dashboard, patient queue management, reports.
"""
import json
import os
import uuid
from datetime import datetime

from fastapi import APIRouter, Depends, File, Form, Request, UploadFile
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from sqlalchemy import case, func
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_doctor
from app.models import Doctor, Patient, PatientAccount, PatientHistory
from app.routers.auth import flash, get_flash
from app.templates import templates
from app.utils import send_report_email, send_queue_notification_email

UPLOADS_DIR = "/app/uploads"
_ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "gif", "webp", "pdf"}
_MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB per file

router = APIRouter()


# ─────────────────────── dashboard ───────────────────────────────────

@router.get("/dashboard", response_class=HTMLResponse, name="dashboard")
def doctor_dashboard(
    request: Request,
    db: Session = Depends(get_db),
    doctor: Doctor = Depends(get_current_doctor),
):
    dept = doctor.department
    total_waiting = (
        db.query(func.count(Patient.id))
        .filter(Patient.department == dept, Patient.status == "Waiting")
        .scalar() or 0
    )
    in_consultation = (
        db.query(func.count(Patient.id))
        .filter(Patient.department == dept, Patient.status == "In Consultation")
        .scalar() or 0
    )
    total_completed = (
        db.query(func.count(Patient.id))
        .filter(Patient.department == dept, Patient.status == "Completed")
        .scalar() or 0
    )
    return templates.TemplateResponse(
        "unified_dashboard.html",
        {
            "request": request,
            "flash_messages": get_flash(request),
            "doctor": doctor,
            "total_waiting": total_waiting,
            "in_consultation": in_consultation,
            "total_completed": total_completed,
        },
    )


# ─────────────────────── patient queue (JSON) ─────────────────────────

@router.get("/api/doctor/patients")
def api_doctor_patients(
    db: Session = Depends(get_db),
    doctor: Doctor = Depends(get_current_doctor),
):
    """Live queue statistics for the logged-in doctor's department."""
    dept = doctor.department

    status_order = case(
        (Patient.status == "In Consultation", 1),
        (Patient.status == "Waiting", 2),
        (Patient.status == "Completed", 3),
        else_=4,
    )
    patients = (
        db.query(Patient)
        .filter(Patient.department == dept)
        .order_by(status_order, Patient.time_in.asc())
        .all()
    )

    total_waiting = (
        db.query(func.count(Patient.id))
        .filter(Patient.department == dept, Patient.status == "Waiting")
        .scalar()
    )
    total_completed = (
        db.query(func.count(Patient.id))
        .filter(Patient.department == dept, Patient.status == "Completed")
        .scalar()
    )
    in_consultation = (
        db.query(func.count(Patient.id))
        .filter(Patient.department == dept, Patient.status == "In Consultation")
        .scalar()
    )

    return JSONResponse(
        {
            "success": True,
            "patients": [_patient_dict(p) for p in patients],
            "total_waiting": total_waiting,
            "total_completed": total_completed,
            "in_consultation": in_consultation,
        }
    )


@router.get("/doctor/queue")
def doctor_queue(
    db: Session = Depends(get_db),
    doctor: Doctor = Depends(get_current_doctor),
):
    dept = doctor.department
    status_order = case(
        (Patient.status == "In Consultation", 1),
        (Patient.status == "Waiting", 2),
        (Patient.status == "Completed", 3),
        else_=4,
    )
    patients = (
        db.query(Patient)
        .filter(Patient.department == dept)
        .order_by(status_order, Patient.time_in.asc())
        .all()
    )
    return JSONResponse({"success": True, "patients": [_patient_dict(p) for p in patients]})


# ─────────────────────── next / complete patient ─────────────────────

@router.post("/next_patient", name="next_patient")
def next_patient(
    request: Request,
    db: Session = Depends(get_db),
    doctor: Doctor = Depends(get_current_doctor),
):
    patient = (
        db.query(Patient)
        .filter(Patient.status == "Waiting", Patient.department == doctor.department)
        .order_by(Patient.time_in.asc())
        .first()
    )
    if patient:
        patient.status = "In Consultation"
        db.commit()
        flash(request, "success", f"Patient {patient.token_no} called for consultation")

        # ── Email the called patient ────────────────────────────────
        _notify_queue_email(db, patient, position=0)

        # ── Email the next-in-line patient (they're now #1) ─────────
        next_up = (
            db.query(Patient)
            .filter(Patient.status == "Waiting", Patient.department == doctor.department)
            .order_by(Patient.time_in.asc())
            .first()
        )
        if next_up:
            _notify_queue_email(db, next_up, position=1)
    else:
        flash(request, "info", "No patients waiting")
    return RedirectResponse("/dashboard", status_code=303)


@router.post("/complete_patient/{patient_id}", name="complete_patient")
def complete_patient(
    patient_id: int,
    request: Request,
    db: Session = Depends(get_db),
    doctor: Doctor = Depends(get_current_doctor),
):
    patient = db.get(Patient, patient_id)
    if not patient:
        flash(request, "danger", "Patient not found")
        return RedirectResponse("/dashboard", status_code=303)

    now = datetime.now()
    patient.status = "Completed"
    patient.time_out = now
    db.commit()

    _record_history(db, patient, now)
    flash(request, "success", f"Consultation completed for {patient.token_no}")
    return RedirectResponse("/dashboard", status_code=303)


# ─────────────────────── set status (JSON) ───────────────────────────

@router.post("/doctor/set_status")
async def doctor_set_status(
    request: Request,
    db: Session = Depends(get_db),
    doctor: Doctor = Depends(get_current_doctor),
):
    data = await request.json()
    patient_id = data.get("patient_id")
    new_status = data.get("status")

    if not patient_id or not new_status:
        return JSONResponse({"success": False, "message": "Missing parameters"}, status_code=400)

    patient = (
        db.query(Patient)
        .filter(Patient.id == patient_id, Patient.department == doctor.department)
        .first()
    )
    if not patient:
        return JSONResponse({"success": False, "message": "Patient not found"}, status_code=404)

    patient.status = new_status
    if new_status == "Completed":
        patient.time_out = datetime.now()
    db.commit()
    return JSONResponse({"success": True, "message": "Status updated"})


# ─────────────────────── patient detail / report ─────────────────────

@router.get("/patient_detail/{patient_id}", response_class=HTMLResponse, name="patient_detail")
def patient_detail_get(
    patient_id: int,
    request: Request,
    db: Session = Depends(get_db),
    doctor: Doctor = Depends(get_current_doctor),
):
    patient = db.get(Patient, patient_id)
    if not patient:
        flash(request, "danger", "Patient not found")
        return RedirectResponse("/dashboard", status_code=303)
    return templates.TemplateResponse(
        "patient_detail.html",
        {"request": request, "patient": patient, "flash_messages": get_flash(request)},
    )


@router.post("/patient_detail/{patient_id}", response_class=HTMLResponse)
async def patient_detail_post(
    patient_id: int,
    request: Request,
    report: str = Form(...),
    report_attachments: list[UploadFile] = File(default=[]),
    db: Session = Depends(get_db),
    doctor: Doctor = Depends(get_current_doctor),
):
    patient = db.get(Patient, patient_id)
    if not patient:
        flash(request, "danger", "Patient not found")
        return RedirectResponse("/dashboard", status_code=303)

    now = datetime.now()
    patient.report = report.strip()
    patient.report_date = now

    # ── Save uploaded files ────────────────────────────────────────────
    existing_files: list = json.loads(patient.report_files or "[]")
    patient_dir = os.path.join(UPLOADS_DIR, str(patient_id))
    os.makedirs(patient_dir, exist_ok=True)

    for upload in report_attachments:
        if not upload.filename:
            continue
        ext = upload.filename.rsplit(".", 1)[-1].lower() if "." in upload.filename else ""
        if ext not in _ALLOWED_EXTENSIONS:
            flash(request, "warning", f"Skipped '{upload.filename}': unsupported file type")
            continue
        content = await upload.read()
        if len(content) > _MAX_FILE_SIZE:
            flash(request, "warning", f"Skipped '{upload.filename}': file too large (max 10 MB)")
            continue
        safe_name = f"{uuid.uuid4().hex}.{ext}"
        with open(os.path.join(patient_dir, safe_name), "wb") as f:
            f.write(content)
        existing_files.append({"name": upload.filename, "stored": safe_name})

    patient.report_files = json.dumps(existing_files)
    db.commit()

    _record_history(db, patient, now)

    # ── Email report to patient ─────────────────────────────────────
    email_sent = _email_report(db, patient, doctor)
    if email_sent:
        flash(request, "success", "Report saved and emailed to the patient's registered email.")
    else:
        flash(
            request,
            "warning",
            "Report saved, but email was not sent. Check the patient's email and SMTP settings.",
        )
    return templates.TemplateResponse(
        "patient_detail.html",
        {"request": request, "patient": patient, "flash_messages": get_flash(request)},
    )


# ─────────────────────── helpers ─────────────────────────────────────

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
        "report": p.report,
    }


def _email_report(db: Session, patient: Patient, doctor: Doctor) -> bool:
    """Send the doctor's report to the patient's registered email (if any)."""
    import json as _json
    from app.config import get_settings
    account_id = _resolve_patient_account_id(db, patient)
    if not account_id:
        print("[EMAIL-ERROR] No patient account is linked to this visit.")
        return False
    account = db.get(PatientAccount, account_id)
    if not account or not account.email:
        print("[EMAIL-ERROR] The linked patient account has no email address.")
        return False
    settings = get_settings()

    # Parse stored file metadata into list of {path, original_name}
    report_files = []
    try:
        stored_files = _json.loads(patient.report_files or "[]")
    except _json.JSONDecodeError:
        print("[EMAIL-ERROR] Stored report attachment metadata is invalid.")
        return False
    if not isinstance(stored_files, list):
        print("[EMAIL-ERROR] Stored report attachment metadata is invalid.")
        return False

    patient_dir = os.path.join(UPLOADS_DIR, str(patient.id))
    for file_info in stored_files:
        if not isinstance(file_info, dict) or not file_info.get("stored"):
            print("[EMAIL-ERROR] Stored report attachment metadata is invalid.")
            return False
        stored = file_info["stored"]
        report_files.append({
            "path": os.path.join(patient_dir, stored),
            "original_name": file_info.get("name", stored),
        })

    return send_report_email(
        to_email=account.email,
        patient_name=account.full_name,
        token_no=patient.token_no,
        department=patient.department,
        symptoms=patient.symptoms,
        report=patient.report or "",
        doctor_name=doctor.full_name,
        smtp_host=settings.smtp_host,
        smtp_port=settings.smtp_port,
        smtp_user=settings.smtp_user,
        smtp_password=settings.smtp_password,
        from_name=settings.email_from_name,
        report_files=report_files,
    )


def _notify_queue_email(db: Session, patient: Patient, position: int) -> None:
    """Notify a patient by email about their queue position (0=called now, 1=next)."""
    from app.config import get_settings
    account_id = _resolve_patient_account_id(db, patient)
    if not account_id:
        return
    account = db.get(PatientAccount, account_id)
    if not account or not account.email:
        return
    settings = get_settings()
    send_queue_notification_email(
        to_email=account.email,
        patient_name=account.full_name,
        token_no=patient.token_no,
        department=patient.department,
        position=position,
        smtp_host=settings.smtp_host,
        smtp_port=settings.smtp_port,
        smtp_user=settings.smtp_user,
        smtp_password=settings.smtp_password,
        from_name=settings.email_from_name,
    )


def _resolve_patient_account_id(db: Session, patient: Patient) -> int | None:
    """Return patient_account_id, looking up by name if not already linked."""
    if patient.patient_account_id:
        return patient.patient_account_id
    account = (
        db.query(PatientAccount)
        .filter(PatientAccount.full_name == patient.name)
        .first()
    )
    if account:
        patient.patient_account_id = account.id
        db.commit()
        return account.id
    return None


def _record_history(db: Session, patient: Patient, visit_date: datetime) -> None:
    """Insert / upsert a PatientHistory row for a completed or reported visit."""
    account_id = _resolve_patient_account_id(db, patient)
    history = PatientHistory(
        patient_id=account_id,
        patient_token=patient.token_no,
        department=patient.department,
        symptoms=patient.symptoms,
        report=patient.report,
        visit_date=visit_date,
        status=patient.status,
        report_files=patient.report_files,
    )
    db.add(history)
    db.commit()
