"""
Admin router: login, dashboard, doctor management.
"""
from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_admin
from app.models import Admin, Doctor, Patient, PatientAccount
from app.routers.auth import flash, get_flash
from app.schemas import MessageResponse
from app.templates import templates
from app.utils import hash_password, validate_email, verify_password

router = APIRouter(prefix="/admin")

ALLOWED_STATUS = {"Waiting", "In Progress", "Completed"}


# ─────────────────────── login ───────────────────────────────────────

@router.get("/login", response_class=HTMLResponse, name="admin_login")
def admin_login_page(request: Request):
    return templates.TemplateResponse(
        "admin_login.html",
        {"request": request, "flash_messages": get_flash(request)},
    )


@router.post("/login", response_class=HTMLResponse)
def admin_login(
    request: Request,
    email: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db),
):
    email = email.strip()
    if not email or not password:
        flash(request, "danger", "Please fill all fields")
        return RedirectResponse("/admin/login", status_code=303)

    admin = db.query(Admin).filter(Admin.email == email).first()
    if admin and verify_password(password, admin.password_hash):
        request.session["admin_id"] = admin.id
        request.session["admin_email"] = admin.email
        request.session["admin_name"] = admin.full_name
        # keys used by unified_dashboard.html
        request.session["user_type"] = "admin"
        request.session["role"] = "admin"
        request.session["full_name"] = admin.full_name
        request.session["email"] = admin.email
        flash(request, "success", f"Welcome, {admin.full_name}!")
        return RedirectResponse("/admin/dashboard", status_code=303)

    flash(request, "danger", "Invalid admin credentials")
    return RedirectResponse("/admin/login", status_code=303)


@router.get("/logout", name="admin_logout")
def admin_logout(request: Request):
    request.session.clear()
    return RedirectResponse("/admin/login", status_code=303)


# ─────────────────────── dashboard ───────────────────────────────────

@router.get("/dashboard", response_class=HTMLResponse, name="admin_dashboard")
def admin_dashboard(
    request: Request,
    section: str = "admin-dashboard",
    db: Session = Depends(get_db),
    _admin: Admin = Depends(get_current_admin),
):
    total_doctors = db.query(Doctor).count()
    total_patients = db.query(PatientAccount).count()
    total_appointments = db.query(Patient).count()

    recent_appointments = (
        db.query(
            Patient.name.label("patient_name"),
            Doctor.full_name.label("doctor_name"),
            Patient.token_no,
            Patient.status,
        )
        .outerjoin(Doctor, Doctor.department == Patient.department)
        .order_by(Patient.time_in.desc())
        .limit(5)
        .all()
    )

    doctors = (
        db.query(Doctor)
        .order_by(Doctor.created_at.desc())
        .all()
    )

    users = (
        db.query(PatientAccount)
        .order_by(PatientAccount.created_at.desc())
        .all()
    )

    appointments = (
        db.query(
            Patient.id,
            Patient.name.label("patient_name"),
            Doctor.full_name.label("doctor_name"),
            Patient.token_no,
            Patient.status,
        )
        .outerjoin(Doctor, Doctor.department == Patient.department)
        .order_by(Patient.time_in.desc())
        .all()
    )

    return templates.TemplateResponse(
        "unified_dashboard.html",
        {
            "request": request,
            "flash_messages": get_flash(request),
            "total_doctors": total_doctors,
            "total_patients": total_patients,
            "total_appointments": total_appointments,
            "recent_appointments": recent_appointments,
            "doctors": doctors,
            "users": users,
            "appointments": appointments,
            "admin_section": section,
        },
    )


@router.post("/dashboard", response_class=HTMLResponse)
def admin_dashboard_action(
    request: Request,
    action: str = Form(...),
    doctor_id: int = Form(None),
    user_id: int = Form(None),
    appointment_id: int = Form(None),
    status: str = Form(None),
    db: Session = Depends(get_db),
    _admin: Admin = Depends(get_current_admin),
):
    if action == "delete_doctor" and doctor_id:
        db.query(Doctor).filter(Doctor.id == doctor_id).delete()
        db.commit()
        flash(request, "success", "Doctor deleted successfully")
        return RedirectResponse("/admin/dashboard?section=admin-doctors", status_code=303)

    if action == "delete_user" and user_id:
        db.query(PatientAccount).filter(PatientAccount.id == user_id).delete()
        db.commit()
        flash(request, "success", "User deleted successfully")
        return RedirectResponse("/admin/dashboard?section=admin-users", status_code=303)

    if action == "update_status" and appointment_id and status in ALLOWED_STATUS:
        db.query(Patient).filter(Patient.id == appointment_id).update({"status": status})
        db.commit()
        flash(request, "success", "Appointment status updated")
        return RedirectResponse("/admin/dashboard?section=admin-appointments", status_code=303)

    flash(request, "danger", "Invalid action")
    return RedirectResponse("/admin/dashboard", status_code=303)


# ─────────────────────── doctor management ───────────────────────────

@router.post("/add_doctor")
def add_doctor(
    request: Request,
    email: str = Form(...),
    username: str = Form(""),
    password: str = Form(...),
    full_name: str = Form(...),
    department: str = Form(...),
    specialization: str = Form(""),
    phone_number: str = Form(""),
    db: Session = Depends(get_db),
    _admin: Admin = Depends(get_current_admin),
):
    email = email.strip()
    username = username.strip() or None
    full_name = full_name.strip()
    department = department.strip()

    if not email or not password or not full_name or not department:
        return JSONResponse(
            {"success": False, "message": "Please fill all required fields"}, status_code=400
        )
    if not validate_email(email):
        return JSONResponse(
            {"success": False, "message": "Invalid email format"}, status_code=400
        )
    if len(password) < 6:
        return JSONResponse(
            {"success": False, "message": "Password must be at least 6 characters"}, status_code=400
        )
    if db.query(Doctor).filter(Doctor.email == email).first():
        return JSONResponse(
            {"success": False, "message": "Email already registered"}, status_code=400
        )
    if username and db.query(Doctor).filter(Doctor.username == username).first():
        return JSONResponse(
            {"success": False, "message": "Username already taken"}, status_code=400
        )

    doctor = Doctor(
        email=email,
        username=username,
        password_hash=hash_password(password),
        full_name=full_name,
        department=department,
        specialization=specialization.strip(),
        phone_number=phone_number.strip(),
    )
    db.add(doctor)
    db.commit()
    return JSONResponse({"success": True, "message": f"Doctor {full_name} added successfully!"})


@router.post("/delete_doctor/{doctor_id}", name="delete_doctor")
def delete_doctor(
    doctor_id: int,
    db: Session = Depends(get_db),
    _admin: Admin = Depends(get_current_admin),
):
    doctor = db.get(Doctor, doctor_id)
    if not doctor:
        return JSONResponse({"success": False, "message": "Doctor not found"}, status_code=404)
    db.delete(doctor)
    db.commit()
    return JSONResponse({"success": True, "message": f"Doctor {doctor.full_name} deleted"})
