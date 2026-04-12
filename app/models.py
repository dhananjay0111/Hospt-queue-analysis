from datetime import datetime
from typing import Optional

from sqlalchemy import (
    BigInteger, Column, DateTime, ForeignKey, Index, Integer,
    String, Text, func,
)
from sqlalchemy.orm import relationship

from app.database import Base


class PatientAccount(Base):
    __tablename__ = "patient_accounts"

    id = Column(Integer, primary_key=True, autoincrement=True)
    email = Column(String(100), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    full_name = Column(String(100), nullable=False)
    phone_number = Column(String(20), nullable=True)
    created_at = Column(DateTime, default=func.now(), nullable=False)
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now(), nullable=False)

    visits = relationship("Patient", back_populates="patient_account", passive_deletes=True)
    history = relationship("PatientHistory", back_populates="patient_account", passive_deletes=True)


class Doctor(Base):
    __tablename__ = "doctors"

    id = Column(Integer, primary_key=True, autoincrement=True)
    username = Column(String(50), unique=True, nullable=True, index=True)
    email = Column(String(100), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    full_name = Column(String(100), nullable=False)
    department = Column(String(50), nullable=False, index=True)
    phone_number = Column(String(20), nullable=True)
    specialization = Column(String(100), nullable=True)
    created_at = Column(DateTime, default=func.now(), nullable=False)
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now(), nullable=False)


class Admin(Base):
    __tablename__ = "admins"

    id = Column(Integer, primary_key=True, autoincrement=True)
    email = Column(String(100), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    full_name = Column(String(100), nullable=False)
    created_at = Column(DateTime, default=func.now(), nullable=False)


class Patient(Base):
    """Represents a single visit / queue entry."""
    __tablename__ = "patients"

    id = Column(Integer, primary_key=True, autoincrement=True)
    token_no = Column(String(20), nullable=False)
    name = Column(String(100), nullable=False)
    department = Column(String(50), nullable=False, index=True)
    symptoms = Column(Text, nullable=False)
    status = Column(String(20), default="Waiting", nullable=False, index=True)
    time_in = Column(DateTime, default=func.now(), nullable=False, index=True)
    time_out = Column(DateTime, nullable=True)
    report = Column(Text, nullable=True)
    report_date = Column(DateTime, nullable=True)
    report_files = Column(Text, nullable=True)  # JSON list of uploaded filenames
    patient_account_id = Column(
        Integer,
        ForeignKey("patient_accounts.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    patient_account = relationship("PatientAccount", back_populates="visits")


class PatientHistory(Base):
    """Long-term visit history record."""
    __tablename__ = "patient_history"

    id = Column(Integer, primary_key=True, autoincrement=True)
    patient_id = Column(
        Integer,
        ForeignKey("patient_accounts.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )
    patient_token = Column(String(20), nullable=True)
    department = Column(String(50), nullable=True)
    symptoms = Column(Text, nullable=True)
    report = Column(Text, nullable=True)
    visit_date = Column(DateTime, nullable=True)
    status = Column(String(20), nullable=True)
    report_files = Column(Text, nullable=True)  # JSON list copied from Patient

    patient_account = relationship("PatientAccount", back_populates="history")
