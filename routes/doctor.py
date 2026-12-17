from flask import Blueprint, abort, render_template, request, redirect, url_for, flash
from flask_login import current_user
from models import (DoctorProfile, HealthRecord, PatientDoctorAccess, DoctorFeedback, User, db)
from utils.decorators import role_required

doctor_bp = Blueprint("doctor", __name__, url_prefix="/doctor")


@doctor_bp.route("/dashboard")
@role_required("doctor")
def dashboard():
    doc_profile = DoctorProfile.query.filter_by(user_id=current_user.id).first()

    # Fetch ONLY patients who have explicitly granted active permission to this doctor
    permitted_links = (
        PatientDoctorAccess.query.filter_by(doctor_id=current_user.id, is_active=True)
        .join(User, PatientDoctorAccess.patient_id == User.id)
        .filter(User.is_active.is_(True))
        .order_by(PatientDoctorAccess.granted_at.desc())
        .all()
    )

    authorized_patients = []
    total_accessible_records = 0
    for link in permitted_links:
        patient_user = link.patient
        record_count = HealthRecord.query.filter_by(patient_id=patient_user.id).count()
        total_accessible_records += record_count
        authorized_patients.append(
            {
                "user": patient_user,
                "profile": patient_user.patient_profile,
                "granted_at": link.granted_at,
                "record_count": record_count,
            }
        )

    return render_template(
        "doctor/dashboard.html",
        doc_profile=doc_profile,
        authorized_patients=authorized_patients,
        total_accessible_records=total_accessible_records,
    )


@doctor_bp.route("/patient/<int:patient_id>")
@role_required("doctor")
def patient_detail(patient_id):
    # Enforce explicit patient-doctor authorization
    permission = PatientDoctorAccess.query.filter_by(
        patient_id=patient_id,
        doctor_id=current_user.id,
        is_active=True,
    ).first()

    if not permission:
        abort(403)

    patient = User.query.filter_by(id=patient_id, role="patient", is_active=True).first_or_404()
    records = (
        HealthRecord.query.filter_by(patient_id=patient.id)
        .order_by(HealthRecord.record_date.desc(), HealthRecord.created_at.desc())
        .all()
    )

    return render_template(
        "doctor/patient_detail.html",
        patient=patient,
        profile=patient.patient_profile,
        permission=permission,
        records=records,
    )
@doctor_bp.route("/patient/<int:patient_id>/feedback", methods=["POST"])
@role_required("doctor")
def give_feedback(patient_id):

    # Check patient permission
    permission = PatientDoctorAccess.query.filter_by(
        patient_id=patient_id,
        doctor_id=current_user.id,
        is_active=True
    ).first()

    if not permission:
        abort(403)

    patient = User.query.filter_by(
        id=patient_id,
        role="patient",
        is_active=True
    ).first_or_404()

    observation = (request.form.get("observation") or "").strip()

    if not observation:
        flash("Please enter your medical observation.", "error")
        return redirect(url_for("doctor.patient_detail", patient_id=patient_id))

    feedback = DoctorFeedback(
        patient_id=patient.id,
        doctor_id=current_user.id,

        record_id=request.form.get("record_id") or None,

        observation=observation,

        medicine_to_avoid=request.form.get("medicine_to_avoid"),

        reason_to_avoid=request.form.get("reason_to_avoid"),

        suggested_replacement=request.form.get("suggested_replacement"),

        additional_advice=request.form.get("additional_advice"),

        follow_up_required=request.form.get("follow_up_required") == "yes"
    )

    db.session.add(feedback)
    db.session.commit()

    flash("Medical feedback successfully sent to the patient.", "success")

    return redirect(url_for("doctor.patient_detail", patient_id=patient_id))