from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    # Application
    app_name: str = "Hospital Management System"
    secret_key: str = "change-me-in-production-use-a-long-random-string"
    debug: bool = False

    # Database
    db_host: str = "localhost"
    db_port: int = 3306
    db_user: str = "root"
    db_password: str = ""
    db_name: str = "hospital_queue"

    # Twilio (optional SMS notifications)
    twilio_account_sid: str = "your_twilio_account_sid"
    twilio_auth_token: str = "your_twilio_auth_token"
    twilio_phone_number: str = "+1234567890"

    # Firebase (Google Sign-In)
    firebase_api_key: str = ""
    firebase_auth_domain: str = ""
    firebase_project_id: str = ""
    firebase_service_account_json: str = (
        "hospital-queue-managemen-5e455-firebase-adminsdk-fbsvc-3ec742a7bd.json"
    )

    # Email / SMTP
    smtp_host: str = "smtp.gmail.com"
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    email_from_name: str = "Hospital Queue System"

    # Default admin seed
    default_admin_email: str = "admin@hospital.com"
    default_admin_password: str = "admin123"
    default_admin_name: str = "Hospital Admin"

    @property
    def database_url(self) -> str:
        return (
            f"mysql+pymysql://{self.db_user}:{self.db_password}"
            f"@{self.db_host}:{self.db_port}/{self.db_name}"
            f"?charset=utf8mb4"
        )

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


@lru_cache
def get_settings() -> Settings:
    return Settings()
