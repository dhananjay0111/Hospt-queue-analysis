import re
from typing import Optional

from passlib.context import CryptContext
from sqlalchemy.orm import Session

from app.models import Patient

# ──────────────────────── Password hashing ───────────────────────────

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(plain: str) -> str:
    return pwd_context.hash(plain)


def verify_password(plain: str, hashed: str) -> bool:
    return pwd_context.verify(plain, hashed)


# ──────────────────────── Validation helpers ─────────────────────────

_EMAIL_RE = re.compile(r"^[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}$")


def validate_email(email: str) -> bool:
    return bool(_EMAIL_RE.match(email))


def validate_phone_number(phone: str) -> bool:
    clean = re.sub(r"[^\d+]", "", phone)
    if clean.startswith("+"):
        return len(clean) >= 11
    return len(clean) >= 10


def format_phone_number(phone: str) -> str:
    clean = re.sub(r"\D", "", phone)
    if len(clean) == 10:
        return f"+1{clean}"
    if len(clean) == 11 and clean.startswith("1"):
        return f"+{clean}"
    if phone.strip().startswith("+"):
        return f"+{clean}"
    return phone.strip()


# ──────────────────────── Token generation ───────────────────────────

def get_next_token(department: str, db: Session) -> str:
    """Generate the next sequential token for a given department."""
    last = (
        db.query(Patient)
        .filter(Patient.department == department)
        .order_by(Patient.id.desc())
        .first()
    )
    if last:
        try:
            last_num = int(last.token_no.split("-")[-1])
            next_num = last_num + 1
        except (ValueError, IndexError):
            next_num = 1
    else:
        next_num = 1

    dept_code = department[:5].upper()
    return f"{dept_code}-{next_num:03d}"


# ──────────────────────── SMS (Twilio, optional) ─────────────────────

def send_sms_notification(
    phone_number: str,
    token_no: str,
    message_type: str = "turn",
    account_sid: str = "",
    auth_token: str = "",
    from_number: str = "",
) -> bool:
    """
    Send an SMS notification via Twilio.
    Falls back to a console log when credentials are not configured.
    """
    if not account_sid or account_sid == "your_twilio_account_sid":
        print(f"[SMS-STUB] To {phone_number}: Token {token_no} ({message_type})")
        return True

    try:
        from twilio.rest import Client  # type: ignore

        messages = {
            "turn": (
                f"Your consultation turn is coming up! Token: {token_no}. "
                f"Please report to reception immediately."
            ),
            "consultation": (
                f"You are now being called for consultation! Token: {token_no}. "
                f"Please come to the consultation room."
            ),
        }
        body = messages.get(
            message_type,
            f"Thank you for visiting. Your consultation is complete. Token: {token_no}",
        )
        Client(account_sid, auth_token).messages.create(
            body=body, from_=from_number, to=phone_number
        )
        return True
    except Exception as exc:
        print(f"[SMS-ERROR] {exc}")
        return False


# ──────────────────────── Email (SMTP) ───────────────────────────────

def send_report_email(
    to_email: str,
    patient_name: str,
    token_no: str,
    department: str,
    symptoms: str,
    report: str,
    doctor_name: str,
    smtp_host: str = "",
    smtp_port: int = 587,
    smtp_user: str = "",
    smtp_password: str = "",
    from_name: str = "Hospital Queue System",
    report_files: list | None = None,
) -> bool:
    """
    Send a medical report to the patient's email via SMTP.
    report_files: list of dicts with 'path' and 'original_name' keys.
    Returns False when SMTP is not configured or delivery fails.
    """
    if not smtp_user or not smtp_password:
        print("[EMAIL-ERROR] SMTP_USER and SMTP_PASSWORD are required; report email was not sent.")
        return False

    import smtplib
    import os
    import mimetypes
    from email.mime.multipart import MIMEMultipart
    from email.mime.text import MIMEText
    from email.mime.base import MIMEBase
    from email import encoders
    from email.utils import formataddr

    html_body = f"""
    <html>
    <body style="font-family:Arial,sans-serif;color:#333;max-width:600px;margin:0 auto;">
      <div style="background:linear-gradient(135deg,#667eea,#764ba2);padding:30px;text-align:center;border-radius:10px 10px 0 0;">
        <h1 style="color:white;margin:0;">🏥 Medical Report</h1>
        <p style="color:rgba(255,255,255,0.9);margin:8px 0 0;">Hospital Queue Management System</p>
      </div>
      <div style="padding:30px;background:#f9f9f9;border:1px solid #e0e0e0;">
        <p>Dear <strong>{patient_name}</strong>,</p>
        <p>Your consultation report is ready. Here are the details:</p>
        <table style="width:100%;border-collapse:collapse;margin:20px 0;">
          <tr style="background:#667eea;color:white;">
            <th style="padding:10px;text-align:left;border-radius:5px 0 0 5px;">Field</th>
            <th style="padding:10px;text-align:left;border-radius:0 5px 5px 0;">Details</th>
          </tr>
          <tr style="background:white;"><td style="padding:10px;border-bottom:1px solid #eee;"><strong>Token No.</strong></td><td style="padding:10px;border-bottom:1px solid #eee;">{token_no}</td></tr>
          <tr style="background:#f5f5f5;"><td style="padding:10px;border-bottom:1px solid #eee;"><strong>Department</strong></td><td style="padding:10px;border-bottom:1px solid #eee;">{department}</td></tr>
          <tr style="background:white;"><td style="padding:10px;border-bottom:1px solid #eee;"><strong>Consulting Doctor</strong></td><td style="padding:10px;border-bottom:1px solid #eee;">Dr. {doctor_name}</td></tr>
          <tr style="background:#f5f5f5;"><td style="padding:10px;border-bottom:1px solid #eee;"><strong>Symptoms</strong></td><td style="padding:10px;border-bottom:1px solid #eee;">{symptoms}</td></tr>
          <tr style="background:white;"><td style="padding:10px;"><strong>Doctor's Report</strong></td><td style="padding:10px;white-space:pre-wrap;">{report}</td></tr>
        </table>
        <p style="color:#888;font-size:13px;margin-top:20px;">
          This report was generated automatically. Please keep it for your records.<br>
          If you have questions, contact the hospital reception.
        </p>
      </div>
      <div style="background:#667eea;padding:15px;text-align:center;border-radius:0 0 10px 10px;">
        <p style="color:white;margin:0;font-size:13px;">© Hospital Queue Management System</p>
      </div>
    </body>
    </html>
    """

    try:
        msg = MIMEMultipart("mixed")
        msg["Subject"] = f"Your Medical Report — Token {token_no} | {department}"
        msg["From"] = formataddr((from_name, smtp_user))
        msg["To"] = to_email
        msg.attach(MIMEText(html_body, "html"))

        # Attach report files
        for file_info in (report_files or []):
            file_path = file_info.get("path", "")
            original_name = file_info.get("original_name", os.path.basename(file_path))
            if not file_path or not os.path.exists(file_path):
                print("[EMAIL-ERROR] A report attachment is missing; email was not sent.")
                return False
            mime_type, _ = mimetypes.guess_type(file_path)
            main_type, sub_type = (mime_type or "application/octet-stream").split("/", 1)
            with open(file_path, "rb") as f:
                part = MIMEBase(main_type, sub_type)
                part.set_payload(f.read())
            encoders.encode_base64(part)
            part.add_header("Content-Disposition", "attachment", filename=original_name)
            msg.attach(part)

        with smtplib.SMTP(smtp_host, smtp_port, timeout=10) as server:
            server.ehlo()
            server.starttls()
            server.login(smtp_user, smtp_password)
            refused = server.sendmail(smtp_user, to_email, msg.as_string())
            if refused:
                print("[EMAIL-ERROR] SMTP server refused the patient's address.")
                return False

        print("[EMAIL] Medical report email sent successfully.")
        return True
    except Exception as exc:
        print(f"[EMAIL-ERROR] Report email delivery failed ({type(exc).__name__}).")
        return False


def send_queue_notification_email(
    to_email: str,
    patient_name: str,
    token_no: str,
    department: str,
    position: int,
    smtp_host: str = "",
    smtp_port: int = 587,
    smtp_user: str = "",
    smtp_password: str = "",
    from_name: str = "Hospital Queue System",
) -> bool:
    """
    Notify a patient about their queue position.
    position=0 → they're being called NOW (In Consultation)
    position=1 → they're next in line
    Falls back to console log when SMTP not configured.
    """
    if position == 0:
        subject = f"🔔 You're being called now! Token {token_no}"
        heading = "You're being called NOW!"
        message = (
            f"Dear <strong>{patient_name}</strong>, your token <strong>{token_no}</strong> "
            f"is being called for consultation in <strong>{department}</strong>. "
            f"Please come to the consultation room immediately."
        )
        color = "#e74c3c"
    else:
        subject = f"⏳ You're next in queue — Token {token_no}"
        heading = "You're Next in Queue!"
        message = (
            f"Dear <strong>{patient_name}</strong>, you are <strong>next in line</strong> "
            f"for consultation in <strong>{department}</strong> (Token: <strong>{token_no}</strong>). "
            f"Please be ready and stay near the consultation area."
        )
        color = "#f39c12"

    if not smtp_user or not smtp_password:
        print(f"[EMAIL-STUB] Queue notify → {to_email}: {subject}")
        return True

    import smtplib
    from email.mime.multipart import MIMEMultipart
    from email.mime.text import MIMEText
    from email.utils import formataddr

    html_body = f"""
    <html>
    <body style="font-family:Arial,sans-serif;color:#333;max-width:600px;margin:0 auto;">
      <div style="background:{color};padding:30px;text-align:center;border-radius:10px 10px 0 0;">
        <h1 style="color:white;margin:0;">🏥 {heading}</h1>
        <p style="color:rgba(255,255,255,0.9);margin:8px 0 0;">Hospital Queue Management System</p>
      </div>
      <div style="padding:30px;background:#f9f9f9;border:1px solid #e0e0e0;border-radius:0 0 10px 10px;">
        <p style="font-size:16px;">{message}</p>
        <div style="background:{color};color:white;padding:15px;border-radius:8px;text-align:center;margin:20px 0;">
          <span style="font-size:24px;font-weight:bold;">Token: {token_no}</span><br>
          <span style="font-size:14px;">{department}</span>
        </div>
        <p style="color:#888;font-size:13px;">
          If you are not present when called, you may lose your turn. Please stay nearby.
        </p>
      </div>
    </body>
    </html>
    """

    try:
        msg = MIMEMultipart("alternative")
        msg["Subject"] = subject
        msg["From"] = formataddr((from_name, smtp_user))
        msg["To"] = to_email
        msg.attach(MIMEText(html_body, "html"))

        with smtplib.SMTP(smtp_host, smtp_port, timeout=10) as server:
            server.ehlo()
            server.starttls()
            server.login(smtp_user, smtp_password)
            server.sendmail(smtp_user, to_email, msg.as_string())

        print(f"[EMAIL] Queue notify (pos={position}) sent to {to_email} for token {token_no}")
        return True
    except Exception as exc:
        print(f"[EMAIL-ERROR] Queue notify failed for {to_email}: {exc}")
        return False

