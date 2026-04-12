"""
FastAPI application entry point.

Run locally:
    uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
"""
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from starlette.middleware.sessions import SessionMiddleware

from app.config import get_settings
from app.database import Base, engine
from app.models import Admin, Doctor  # noqa: F401 – ensure models are imported
from app.models import PatientAccount  # noqa: F401
from app.routers import admin, auth, doctor, patient, queue
from app.utils import hash_password


def _safe_migrations() -> None:
    """Add new columns to existing tables without dropping data."""
    migrations = [
        ("patients",       "report_files", "TEXT NULL"),
        ("patient_history","report_files", "TEXT NULL"),
        ("doctors",        "username",     "VARCHAR(50) NULL"),
    ]
    with engine.connect() as conn:
        for table, column, definition in migrations:
            result = conn.execute(
                __import__("sqlalchemy").text(
                    f"SELECT COUNT(*) FROM information_schema.COLUMNS "
                    f"WHERE TABLE_SCHEMA = DATABASE() "
                    f"AND TABLE_NAME = :t AND COLUMN_NAME = :c"
                ),
                {"t": table, "c": column},
            )
            if result.scalar() == 0:
                conn.execute(
                    __import__("sqlalchemy").text(
                        f"ALTER TABLE `{table}` ADD COLUMN `{column}` {definition}"
                    )
                )
                conn.commit()
                print(f"[MIGRATION] Added column {table}.{column}")


@asynccontextmanager
async def lifespan(app: FastAPI):
    # ── create tables ──────────────────────────────────────────────
    Base.metadata.create_all(bind=engine)

    # ── safe column migrations (add if missing) ────────────────────
    _safe_migrations()

    # ── seed default admin ─────────────────────────────────────────
    from app.database import SessionLocal
    from app.models import Admin as AdminModel

    settings = get_settings()
    with SessionLocal() as db:
        # ── seed default admin ─────────────────────────────────────
        if not db.query(AdminModel).filter(AdminModel.email == settings.default_admin_email).first():
            db.add(
                AdminModel(
                    email=settings.default_admin_email,
                    password_hash=hash_password(settings.default_admin_password),
                    full_name=settings.default_admin_name,
                )
            )
            print(f"[SEED] Default admin created: {settings.default_admin_email}")

        # ── seed demo doctor ───────────────────────────────────────
        if not db.query(Doctor).filter(Doctor.username == "doctor_cardio").first():
            db.add(
                Doctor(
                    username="doctor_cardio",
                    email="doctor_cardio@hospital.com",
                    password_hash=hash_password("doctor123"),
                    full_name="Dr. Alex Cardio",
                    department="Cardiology",
                    specialization="Interventional Cardiology",
                    phone_number="555-100-2000",
                )
            )
            print("[SEED] Demo doctor created: doctor_cardio / doctor123")

        # ── seed test patient account ──────────────────────────────
        if not db.query(PatientAccount).filter(PatientAccount.email == "patient@test.com").first():
            db.add(
                PatientAccount(
                    email="patient@test.com",
                    password_hash=hash_password("patient123"),
                    full_name="Test Patient",
                    phone_number="555-000-0001",
                )
            )
            print("[SEED] Test patient created: patient@test.com / patient123")

        db.commit()

    yield  # application runs here


settings = get_settings()

app = FastAPI(
    title=settings.app_name,
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

# ── middleware ─────────────────────────────────────────────────────────
app.add_middleware(
    SessionMiddleware,
    secret_key=settings.secret_key,
    same_site="lax",
    https_only=False,  # set True in production behind HTTPS
)

# ── static files ───────────────────────────────────────────────────────
import os

if os.path.isdir("static"):
    app.mount("/static", StaticFiles(directory="static"), name="static")

# ── uploads (doctor report attachments) ──────────────────────────────
UPLOADS_DIR = "/app/uploads"
os.makedirs(UPLOADS_DIR, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=UPLOADS_DIR), name="uploads")

# ── routers ────────────────────────────────────────────────────────────
app.include_router(auth.router)
app.include_router(admin.router)
app.include_router(doctor.router)
app.include_router(patient.router)
app.include_router(queue.router)
