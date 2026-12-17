from datetime import date, datetime
from flask_login import UserMixin
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import check_password_hash, generate_password_hash

db = SQLAlchemy()


class User(UserMixin, db.Model):
    """Core authentication and role model for Patients, Doctors, and Admins."""

    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(256), nullable=False)
    role = db.Column(db.String(20), nullable=False, default="patient")  # patient | doctor | admin
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)

    # Relationships
    patient_profile = db.relationship(
        "PatientProfile",
        back_populates="user",
        uselist=False,
        cascade="all, delete-orphan",
    )
    doctor_profile = db.relationship(
        "DoctorProfile",
        back_populates="user",
        uselist=False,
        cascade="all, delete-orphan",
    )
    health_records = db.relationship(
        "HealthRecord",
        back_populates="patient",
        cascade="all, delete-orphan",
        order_by="desc(HealthRecord.record_date)",
    )
    activities = db.relationship(
        "ActivityLog",
        back_populates="user",
        cascade="all, delete-orphan",
        order_by="desc(ActivityLog.timestamp)",
    )

    def set_password(self, raw_password: str) -> None:
        self.password_hash = generate_password_hash(raw_password)

    def check_password(self, raw_password: str) -> bool:
        return check_password_hash(self.password_hash, raw_password)

    def get_id(self) -> str:
        return str(self.id)

    def __repr__(self) -> str:
        return f"<User {self.email} ({self.role})>"


class PatientProfile(db.Model):
    """Extended medical & emergency profile belonging to a Patient user.
    Modular design allows Semester 2 extensions (e.g., emergency QR tokens,
    women's health tracking) without altering core authentication.
    """

    __tablename__ = "patient_profiles"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), unique=True, nullable=False)
    date_of_birth = db.Column(db.Date, nullable=True)
    gender = db.Column(db.String(30), nullable=True)
    blood_group = db.Column(db.String(10), nullable=True)
    allergies = db.Column(db.Text, nullable=True)
    chronic_conditions = db.Column(db.Text, nullable=True)
    current_medications = db.Column(db.Text, nullable=True)
    emergency_contact_name = db.Column(db.String(120), nullable=True)
    emergency_contact_number = db.Column(db.String(30), nullable=True)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    user = db.relationship("User", back_populates="patient_profile")

    @property
    def age(self):
        """Dynamically calculate exact age in years from date_of_birth."""
        if not self.date_of_birth:
            return None
        today = date.today()
        return (
            today.year
            - self.date_of_birth.year
            - ((today.month, today.day) < (self.date_of_birth.month, self.date_of_birth.day))
        )


class DoctorProfile(db.Model):
    """Professional credentials for registered Doctors."""

    __tablename__ = "doctor_profiles"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), unique=True, nullable=False)
    specialization = db.Column(db.String(120), nullable=False, default="General Physician")
    license_number = db.Column(db.String(80), nullable=False)
    hospital_name = db.Column(db.String(150), nullable=True)
    phone = db.Column(db.String(30), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    user = db.relationship("User", back_populates="doctor_profile")


class HealthRecord(db.Model):
    """Individual medical record & optional supporting document owned by a Patient."""

    __tablename__ = "health_records"

    CATEGORIES = [
        "Blood Test",
        "Prescription",
        "Medical Report",
        "Doctor Consultation",
        "X-ray / Scan",
        "Other",
    ]

    id = db.Column(db.Integer, primary_key=True)
    patient_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    title = db.Column(db.String(160), nullable=False)
    category = db.Column(db.String(60), nullable=False, index=True)
    description = db.Column(db.Text, nullable=True)
    doctor_or_hospital = db.Column(db.String(160), nullable=True)
    record_date = db.Column(db.Date, nullable=False, default=date.today)
    stored_filename = db.Column(db.String(255), nullable=True)
    original_filename = db.Column(db.String(255), nullable=True)
    file_ext = db.Column(db.String(15), nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)

    patient = db.relationship("User", back_populates="health_records")


class PatientDoctorAccess(db.Model):
    """Explicit access control table mapping Patient consent to specific Doctors."""

    __tablename__ = "patient_doctor_access"

    id = db.Column(db.Integer, primary_key=True)
    patient_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    doctor_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    granted_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    revoked_at = db.Column(db.DateTime, nullable=True)

    patient = db.relationship("User", foreign_keys=[patient_id], backref="granted_doctor_links")
    doctor = db.relationship("User", foreign_keys=[doctor_id], backref="authorized_patient_links")

    __table_args__ = (
        db.UniqueConstraint("patient_id", "doctor_id", name="uq_patient_doctor_pair"),
    )


class ActivityLog(db.Model):
    """Audit trail of user actions displayed on the Patient Dashboard."""

    __tablename__ = "activity_logs"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    action = db.Column(db.String(100), nullable=False)
    details = db.Column(db.String(255), nullable=True)
    timestamp = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)

    user = db.relationship("User", back_populates="activities")
# =====================================================
# DOCTOR MEDICAL FEEDBACK
# =====================================================

class DoctorFeedback(db.Model):

    __tablename__ = "doctor_feedback"

    id = db.Column(db.Integer, primary_key=True)

    patient_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=False
    )

    doctor_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=False
    )

    record_id = db.Column(
        db.Integer,
        db.ForeignKey("health_records.id"),
        nullable=True
    )

    observation = db.Column(db.Text, nullable=False)

    medicine_to_avoid = db.Column(db.Text, nullable=True)

    reason_to_avoid = db.Column(db.Text, nullable=True)

    suggested_replacement = db.Column(db.Text, nullable=True)

    additional_advice = db.Column(db.Text, nullable=True)

    follow_up_required = db.Column(
        db.Boolean,
        default=False
    )

    created_at = db.Column(
        db.DateTime,
        default=datetime.utcnow
    )


# =====================================================
# PATIENT - DOCTOR MESSAGES
# =====================================================

class PatientDoctorMessage(db.Model):

    __tablename__ = "patient_doctor_messages"

    id = db.Column(db.Integer, primary_key=True)

    patient_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=False
    )

    doctor_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=False
    )

    sender_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=False
    )

    message = db.Column(
        db.Text,
        nullable=False
    )

    created_at = db.Column(
        db.DateTime,
        default=datetime.utcnow
    )

    is_read = db.Column(
        db.Boolean,
        default=False
    )