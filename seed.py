import os
import uuid
from datetime import date, datetime, timedelta
from app import create_app
from models import (
    ActivityLog,
    DoctorProfile,
    HealthRecord,
    PatientDoctorAccess,
    PatientProfile,
    User,
    db,
)


def _create_sample_pdf(upload_dir: str, title: str, patient_name: str, summary: str) -> str:
    """Create a valid minimal PDF document in uploads/ so demo downloads work immediately."""
    stored_name = f"{uuid.uuid4().hex}.pdf"
    file_path = os.path.join(upload_dir, stored_name)

    text_lines = [
        "HEALTH CARE PASSBOOK - CLINICAL DOCUMENT",
        f"Record: {title}",
        f"Patient: {patient_name}",
        f"Notes: {summary}",
    ]
    stream_ops = ["BT", "/F1 12 Tf", "50 740 Td"]
    for idx, line in enumerate(text_lines):
        safe_line = line.replace("(", "[").replace(")", "]")
        if idx > 0:
            stream_ops.append("0 -22 Td")
        stream_ops.append(f"({safe_line}) Tj")
    stream_ops.append("ET")
    stream_content = "\n".join(stream_ops).encode("latin-1", errors="ignore")

    objects = [
        b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n",
        b"2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n",
        b"3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>\nendobj\n",
        f"4 0 obj\n<< /Length {len(stream_content)} >>\nstream\n".encode("latin-1")
        + stream_content
        + b"\nendstream\nendobj\n",
        b"5 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>\nendobj\n",
    ]

    pdf_bytes = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for obj in objects:
        offsets.append(len(pdf_bytes))
        pdf_bytes.extend(obj)

    xref_offset = len(pdf_bytes)
    pdf_bytes.extend(f"xref\n0 {len(offsets)}\n".encode("latin-1"))
    pdf_bytes.extend(b"0000000000 65535 f \n")
    for off in offsets[1:]:
        pdf_bytes.extend(f"{off:010d} 00000 n \n".encode("latin-1"))

    pdf_bytes.extend(
        f"trailer\n<< /Size {len(offsets)} /Root 1 0 R >>\nstartxref\n{xref_offset}\n%%EOF\n".encode(
            "latin-1"
        )
    )

    with open(file_path, "wb") as f:
        f.write(pdf_bytes)

    return stored_name


def seed_database():
    app = create_app()
    with app.app_context():
        print("Resetting and seeding Health Care PassBook database...")
        db.drop_all()
        db.create_all()

        upload_dir = app.config["UPLOAD_FOLDER"]
        os.makedirs(upload_dir, exist_ok=True)

        # 1. Admin Account
        admin_email = os.environ.get("ADMIN_EMAIL")
        admin_password = os.environ.get("ADMIN_PASSWORD")
        if not admin_email or not admin_password:
            raise RuntimeError("Admin credentials must be configured.")
        admin = User(
            full_name="System Administrator",
            email=admin_email,
            role="admin",
            is_active=True,
            )
        admin.set_password(admin_password)
        db.session.add(admin)

        # 2. Patient Accounts (Fictional Sample Data)
        patient1 = User(
            full_name="Aarav Sharma",
            email="aarav.sharma@example.com",
            role="patient",
            is_active=True,
        )
        patient1.set_password("Patient@123")

        patient2 = User(
            full_name="Meera Nair",
            email="meera.nair@example.com",
            role="patient",
            is_active=True,
        )
        patient2.set_password("Patient@123")

        db.session.add_all([patient1, patient2])
        db.session.flush()

        p1_profile = PatientProfile(
            user_id=patient1.id,
            date_of_birth=date(2004, 5, 14),
            gender="Male",
            blood_group="B+",
            allergies="Penicillin, Dust Mites",
            chronic_conditions="Mild Seasonal Asthma",
            current_medications="Salbutamol Inhaler (SOS), Vitamin D3 60,000 IU (Weekly)",
            emergency_contact_name="Rajesh Sharma (Father)",
            emergency_contact_number="+91 98201 44510",
        )

        p2_profile = PatientProfile(
            user_id=patient2.id,
            date_of_birth=date(2001, 11, 22),
            gender="Female",
            blood_group="O+",
            allergies="None Known",
            chronic_conditions="Iron Deficiency Anemia (Resolved)",
            current_medications="Ferrous Ascorbate + Folic Acid (Once daily)",
            emergency_contact_name="Sunita Nair (Mother)",
            emergency_contact_number="+91 98765 43210",
        )
        db.session.add_all([p1_profile, p2_profile])

        # 3. Doctor Accounts (Fictional Sample Data)
        doctor1 = User(
            full_name="Dr. Rohan Deshmukh",
            email="dr.rohan@example.com",
            role="doctor",
            is_active=True,
        )
        doctor1.set_password("Doctor@123")

        doctor2 = User(
            full_name="Dr. Priya Kulkarni",
            email="dr.priya@example.com",
            role="doctor",
            is_active=True,
        )
        doctor2.set_password("Doctor@123")

        db.session.add_all([doctor1, doctor2])
        db.session.flush()

        d1_profile = DoctorProfile(
            user_id=doctor1.id,
            specialization="General Medicine & Internal Care",
            license_number="MMC-2019-48291",
            hospital_name="Lotus Multispeciality Hospital, Mumbai",
            phone="+91 98211 77890",
        )
        d2_profile = DoctorProfile(
            user_id=doctor2.id,
            specialization="Cardiology & Preventive Health",
            license_number="MMC-2020-59104",
            hospital_name="CarePlus Heart & Wellness Clinic",
            phone="+91 98330 66120",
        )
        db.session.add_all([d1_profile, d2_profile])

        # 4. Sample Health Records with attached PDF documents
        file1 = _create_sample_pdf(
            upload_dir,
            "Complete Blood Count (CBC) & Vitamin Profile",
            "Aarav Sharma",
            "Hemoglobin 14.6 g/dL, WBC 6,800 /uL, Vitamin D 34 ng/mL - All values within normal range.",
        )
        file2 = _create_sample_pdf(
            upload_dir,
            "Pulmonology Follow-up Prescription",
            "Aarav Sharma",
            "Continue preventive steam inhalation and SOS Salbutamol inhaler during monsoon.",
        )
        file3 = _create_sample_pdf(
            upload_dir,
            "Chest X-Ray PA View Report",
            "Aarav Sharma",
            "Clear lung fields, normal cardiac silhouette, no acute cardiopulmonary abnormality.",
        )
        file4 = _create_sample_pdf(
            upload_dir,
            "Annual Wellness & Lipid Panel",
            "Meera Nair",
            "Total Cholesterol 168 mg/dL, HDL 56 mg/dL, Hemoglobin 12.8 g/dL.",
        )
        file5 = _create_sample_pdf(
            upload_dir,
            "General Physician Consultation Summary",
            "Meera Nair",
            "Advised hydration, balanced iron-rich diet, and follow-up after 8 weeks.",
        )

        records = [
            HealthRecord(
                patient_id=patient1.id,
                title="Complete Blood Count (CBC) & Vitamin Profile",
                category="Blood Test",
                description="Routine quarterly hematology and Vitamin D3 panel. Hemoglobin at 14.6 g/dL; all parameters stable.",
                doctor_or_hospital="Metropolis Diagnostic Center",
                record_date=date.today() - timedelta(days=12),
                stored_filename=file1,
                original_filename="Aarav_CBC_Report_2026.pdf",
                file_ext="pdf",
            ),
            HealthRecord(
                patient_id=patient1.id,
                title="Pulmonology Follow-up Prescription",
                category="Prescription",
                description="Seasonal asthma review. Prescribed SOS Salbutamol inhaler and weekly Vitamin D3 supplement.",
                doctor_or_hospital="Dr. Rohan Deshmukh - Lotus Hospital",
                record_date=date.today() - timedelta(days=28),
                stored_filename=file2,
                original_filename="Pulmonology_Prescription.pdf",
                file_ext="pdf",
            ),
            HealthRecord(
                patient_id=patient1.id,
                title="Chest X-Ray PA View Report",
                category="X-ray / Scan",
                description="Digital chest radiograph showing clear bilateral lung fields and normal cardiothoracic ratio.",
                doctor_or_hospital="Lotus Imaging & Radiology Wing",
                record_date=date.today() - timedelta(days=65),
                stored_filename=file3,
                original_filename="Chest_XRay_Report.pdf",
                file_ext="pdf",
            ),
            HealthRecord(
                patient_id=patient2.id,
                title="Annual Wellness & Lipid Panel",
                category="Blood Test",
                description="Comprehensive metabolic, thyroid, and lipid profile. Hemoglobin improved to 12.8 g/dL.",
                doctor_or_hospital="SRL Diagnostics, Mumbai",
                record_date=date.today() - timedelta(days=9),
                stored_filename=file4,
                original_filename="Meera_Wellness_Blood_Panel.pdf",
                file_ext="pdf",
            ),
            HealthRecord(
                patient_id=patient2.id,
                title="General Physician Consultation Summary",
                category="Doctor Consultation",
                description="Routine checkup and nutritional counseling for iron maintenance.",
                doctor_or_hospital="Dr. Priya Kulkarni - CarePlus Clinic",
                record_date=date.today() - timedelta(days=20),
                stored_filename=file5,
                original_filename="Consultation_Note.pdf",
                file_ext="pdf",
            ),
        ]
        db.session.add_all(records)

        # 5. Pre-configure explicit Patient-Doctor access permission for demonstration
        # Aarav Sharma authorizes Dr. Rohan Deshmukh; Dr. Priya Kulkarni remains unauthorized until granted!
        access1 = PatientDoctorAccess(
            patient_id=patient1.id,
            doctor_id=doctor1.id,
            is_active=True,
            granted_at=datetime.utcnow() - timedelta(days=5),
        )
        db.session.add(access1)

        # 6. Seed realistic activity logs for Patient 1
        activities = [
            ActivityLog(
                user_id=patient1.id,
                action="Added Health Record",
                details="Complete Blood Count (CBC) & Vitamin Profile (Blood Test)",
                timestamp=datetime.utcnow() - timedelta(days=12),
            ),
            ActivityLog(
                user_id=patient1.id,
                action="Granted Doctor Access",
                details="Authorized Dr. Rohan Deshmukh",
                timestamp=datetime.utcnow() - timedelta(days=5),
            ),
            ActivityLog(
                user_id=patient1.id,
                action="Profile Updated",
                details="Verified blood group (B+) and emergency contact details.",
                timestamp=datetime.utcnow() - timedelta(days=2),
            ),
        ]
        db.session.add_all(activities)

        db.session.commit()
        print("Seed completed successfully!")
        print("Demo Credentials:")
        print("  Patient1: aarav.sharma@example.com / Patient@123")
        print("  Patient2: meera.nair@example.com / Patient@123")
        print("  Doctor1 : dr.rohan@example.com / Doctor@123")
        print("  Doctor2 : dr.priya@example.com / Doctor@123")


if __name__ == "__main__":
    seed_database()
