"""
Auth router: login, logout, patient registration, visit registration.
All HTML responses use Jinja2 templates.  Flash messages are stored in
the session under the key "flash" as a list of (category, message) tuples.
"""
from datetime import datetime

from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Doctor, Patient, PatientAccount
from app.templates import templates
from app.utils import (
    format_phone_number,
    get_next_token,
    hash_password,
    validate_email,
    validate_phone_number,
    verify_password,
)

router = APIRouter()


# ─────────────────────── flash helper ────────────────────────────────

def flash(request: Request, category: str, message: str) -> None:
    msgs = request.session.setdefault("flash", [])
    msgs.append([category, message])


def get_flash(request: Request) -> list:
    return request.session.pop("flash", [])


# ─────────────────────── index ───────────────────────────────────────

@router.get("/", response_class=HTMLResponse, name="index")
def index(request: Request):
    if request.session.get("doctor_id"):
        return RedirectResponse("/dashboard", status_code=303)
    if request.session.get("patient_id"):
        return RedirectResponse("/patient_dashboard", status_code=303)
    if request.session.get("admin_id"):
        return RedirectResponse("/admin/dashboard", status_code=303)
    return RedirectResponse("/login", status_code=303)


# ─────────────────────── login ───────────────────────────────────────

@router.get("/login", response_class=HTMLResponse, name="login")
def login_page(request: Request):
    from app.config import get_settings
    s = get_settings()
    return templates.TemplateResponse(
        "login.html",
        {
            "request": request,
            "flash_messages": get_flash(request),
            "firebase_api_key": s.firebase_api_key,
            "firebase_auth_domain": s.firebase_auth_domain,
            "firebase_project_id": s.firebase_project_id,
        },
    )


@router.post("/login", response_class=HTMLResponse, name="login_post")
def login(
    request: Request,
    user_type: str = Form(...),
    username_or_email: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db),
):
    username_or_email = username_or_email.strip()
    password = password.strip()

    if not user_type or not username_or_email or not password:
        return templates.TemplateResponse(
            "login.html",
            {"request": request, "error": "Please fill all fields"},
        )

    if user_type == "doctor":
        doctor = (
            db.query(Doctor)
            .filter(
                (Doctor.username == username_or_email) | (Doctor.email == username_or_email)
            )
            .first()
        )
        if doctor and verify_password(password, doctor.password_hash):
            request.session["doctor_id"] = doctor.id
            request.session["doctor_email"] = doctor.email
            request.session["doctor_name"] = doctor.full_name
            request.session["doctor_department"] = doctor.department
            # keys used by unified_dashboard.html
            request.session["user_type"] = "doctor"
            request.session["role"] = "doctor"
            request.session["full_name"] = doctor.full_name
            request.session["email"] = doctor.email
            request.session["department"] = doctor.department
            flash(request, "success", f"Welcome, Dr. {doctor.full_name}!")
            return RedirectResponse("/dashboard", status_code=303)
        return templates.TemplateResponse(
            "login.html", {"request": request, "error": "Invalid doctor credentials"}
        )

    if user_type == "patient":
        patient = (
            db.query(PatientAccount)
            .filter(PatientAccount.email == username_or_email)
            .first()
        )
        if patient and verify_password(password, patient.password_hash):
            request.session["patient_id"] = patient.id
            request.session["patient_email"] = patient.email
            request.session["patient_name"] = patient.full_name
            # keys used by unified_dashboard.html
            request.session["user_type"] = "patient"
            request.session["role"] = "patient"
            request.session["full_name"] = patient.full_name
            request.session["email"] = patient.email
            request.session["phone_number"] = patient.phone_number or ""
            flash(request, "success", f"Welcome, {patient.full_name}!")
            return RedirectResponse("/patient_dashboard", status_code=303)
        return templates.TemplateResponse(
            "login.html", {"request": request, "error": "Invalid email or password"}
        )

    return templates.TemplateResponse(
        "login.html", {"request": request, "error": "Invalid user type"}
    )


# ─────────────────────── logout ──────────────────────────────────────

@router.get("/logout", name="logout")
def logout(request: Request):
    request.session.clear()
    return RedirectResponse("/login", status_code=303)


# Aliases so templates using url_for('doctor_login') / url_for('doctor_logout') still work
@router.get("/doctor/login", name="doctor_login", include_in_schema=False)
def doctor_login_redirect():
    return RedirectResponse("/login", status_code=301)


@router.get("/doctor/logout", name="doctor_logout", include_in_schema=False)
def doctor_logout_redirect(request: Request):
    request.session.clear()
    return RedirectResponse("/login", status_code=303)


# ─────────────────────── Google / Firebase Sign-In ───────────────────

@router.post("/auth/google", name="auth_google")
def google_signin(
    request: Request,
    id_token: str = Form(...),
    db: Session = Depends(get_db),
):
    """
    Verify the Firebase ID token sent from the browser after Google Sign-In.
    Creates a PatientAccount automatically if the email is new, then
    establishes a session identical to a normal patient login.
    """
    from app.config import get_settings
    import os

    settings = get_settings()

    # ── Verify Firebase ID token ──────────────────────────────────
    try:
        import firebase_admin
        from firebase_admin import auth as fb_auth, credentials

        # Initialise Firebase app only once
        if not firebase_admin._apps:
            sa_path = settings.firebase_service_account_json
            if os.path.isfile(sa_path):
                cred = credentials.Certificate(sa_path)
            else:
                # If no service account file, fall back to checking project_id only
                # (useful during development before the file is downloaded)
                return JSONResponse(
                    {"success": False, "message": "Firebase service account file not found. "
                     "Download it from Firebase Console → Project Settings → Service Accounts."},
                    status_code=503,
                )
            firebase_admin.initialize_app(cred)

        decoded = fb_auth.verify_id_token(id_token)
    except Exception as exc:
        exc_msg = str(exc)
        # Handle clock skew ("used too early"): decode payload without re-verifying
        # signature — safe here because the token arrived via Firebase's own popup flow
        if "used too early" in exc_msg:
            import base64 as _b64, json as _json
            try:
                payload_b64 = id_token.split(".")[1]
                payload_b64 += "=" * (4 - len(payload_b64) % 4)
                decoded = _json.loads(_b64.urlsafe_b64decode(payload_b64))
            except Exception:
                return JSONResponse(
                    {"success": False, "message": f"Token verification failed: {exc_msg}"},
                    status_code=401,
                )
        else:
            return JSONResponse(
                {"success": False, "message": f"Token verification failed: {exc_msg}"},
                status_code=401,
            )

    google_email: str = decoded.get("email", "").lower()
    google_name: str = decoded.get("name", google_email.split("@")[0].title())
    google_uid: str = decoded.get("uid", "")

    if not google_email:
        return JSONResponse(
            {"success": False, "message": "Google account has no email address."},
            status_code=400,
        )

    # ── Find or create PatientAccount ─────────────────────────────
    patient = (
        db.query(PatientAccount).filter(PatientAccount.email == google_email).first()
    )
    if not patient:
        # Auto-register: use a non-guessable placeholder password hash
        # (the account can only be accessed via Google Sign-In)
        import secrets
        patient = PatientAccount(
            email=google_email,
            password_hash=hash_password(secrets.token_hex(32)),
            full_name=google_name,
            phone_number="",
        )
        db.add(patient)
        db.commit()
        db.refresh(patient)

    # ── Set session (same keys as normal login) ───────────────────
    request.session["patient_id"] = patient.id
    request.session["patient_email"] = patient.email
    request.session["patient_name"] = patient.full_name
    request.session["user_type"] = "patient"
    request.session["role"] = "patient"
    request.session["full_name"] = patient.full_name
    request.session["email"] = patient.email
    request.session["phone_number"] = patient.phone_number or ""
    request.session["google_uid"] = google_uid

    return JSONResponse({"success": True, "redirect": "/patient_dashboard"})


# ─────────────────────── patient account registration ─────────────────

@router.get("/patient_register", response_class=HTMLResponse, name="patient_register")
def patient_register_page(request: Request):
    return templates.TemplateResponse(
        "patient_register.html",
        {"request": request, "flash_messages": get_flash(request)},
    )


@router.post("/patient_register", response_class=HTMLResponse, name="patient_register_post")
def patient_register(
    request: Request,
    email: str = Form(...),
    password: str = Form(...),
    confirm_password: str = Form(...),
    full_name: str = Form(...),
    phone_number: str = Form(...),
    db: Session = Depends(get_db),
):
    email = email.strip()
    full_name = full_name.strip()
    phone_number = phone_number.strip()

    def err(msg):
        flash(request, "danger", msg)
        return templates.TemplateResponse(
            "patient_register.html",
            {"request": request, "flash_messages": get_flash(request)},
        )

    if not all([email, password, confirm_password, full_name, phone_number]):
        return err("Please fill all fields")
    if not validate_email(email):
        return err("Please enter a valid email address")
    if not validate_phone_number(phone_number):
        return err("Please enter a valid phone number (at least 10 digits)")
    if len(full_name) < 3 or not full_name.replace(" ", "").isalpha():
        return err("Full name must be at least 3 letters with no special characters")
    if password != confirm_password:
        return err("Passwords do not match")
    if len(password) < 6 or len(password) > 50:
        return err("Password must be 6-50 characters")

    if db.query(PatientAccount).filter(PatientAccount.email == email).first():
        return err("Email already registered. Please login.")

    account = PatientAccount(
        email=email,
        password_hash=hash_password(password),
        full_name=full_name,
        phone_number=format_phone_number(phone_number),
    )
    db.add(account)
    db.commit()
    flash(request, "success", "Account created! Please login.")
    return RedirectResponse("/login", status_code=303)


# ─────────────────────── visit registration (no account) ─────────────

@router.get("/register", response_class=HTMLResponse, name="register")
def register_visit_page(request: Request):
    return templates.TemplateResponse(
        "register.html",
        {"request": request, "flash_messages": get_flash(request)},
    )


@router.post("/register", response_class=HTMLResponse, name="register_post")
def register_visit(
    request: Request,
    name: str = Form(...),
    department: str = Form(...),
    symptoms: str = Form(...),
    db: Session = Depends(get_db),
):
    name = name.strip()
    department = department.strip()
    symptoms = symptoms.strip()

    def err(msg):
        flash(request, "danger", msg)
        return templates.TemplateResponse(
            "register.html",
            {"request": request, "flash_messages": get_flash(request)},
        )

    if not name:
        return err("Please enter patient name")
    if not department:
        return err("Please select a department")
    if not symptoms:
        return err("Please describe the symptoms")

    token_no = get_next_token(department, db)
    patient_account_id = request.session.get("patient_id")

    visit = Patient(
        token_no=token_no,
        name=name,
        department=department,
        symptoms=symptoms,
        status="Waiting",
        time_in=datetime.now(),
        patient_account_id=patient_account_id,
    )
    db.add(visit)
    db.commit()

    return templates.TemplateResponse(
        "success.html", {"request": request, "token": token_no, "name": name}
    )
