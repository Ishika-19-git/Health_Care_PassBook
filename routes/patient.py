from datetime import datetime
from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user
from sqlalchemy import or_
from models import (
    ActivityLog,
    DoctorProfile,
    HealthRecord,
    PatientDoctorAccess,
    DoctorFeedback,
    PatientProfile,
    User,
    db,
)
from utils.decorators import role_required
from utils.security import delete_uploaded_document, is_valid_email, save_uploaded_document

patient_bp = Blueprint("patient", __name__, url_prefix="/patient")

BLOOD_GROUPS = ["A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-"]
GENDERS = ["Female", "Male", "Non-binary", "Prefer not to say"]


def _get_or_create_profile(user: User) -> PatientProfile:
    if not user.patient_profile:
        profile = PatientProfile(user_id=user.id)
        db.session.add(profile)
        db.session.commit()
    return user.patient_profile


@patient_bp.route("/dashboard")
@role_required("patient")
def dashboard():
    profile = _get_or_create_profile(current_user)
    records = (
        HealthRecord.query.filter_by(patient_id=current_user.id)
        .order_by(HealthRecord.record_date.desc(), HealthRecord.created_at.desc())
        .all()
    )
    recent_records = records[:4]
    total_records = len(records)

    authorized_doctors_count = PatientDoctorAccess.query.filter_by(
        patient_id=current_user.id, is_active=True
    ).count()

    recent_activities = (
        ActivityLog.query.filter_by(user_id=current_user.id)
        .order_by(ActivityLog.timestamp.desc())
        .limit(5)
        .all()
    )

    return render_template(
        "patient/dashboard.html",
        profile=profile,
        recent_records=recent_records,
        total_records=total_records,
        authorized_doctors_count=authorized_doctors_count,
        recent_activities=recent_activities,
    )


@patient_bp.route("/profile", methods=["GET", "POST"])
@role_required("patient")
def profile():
    profile_obj = _get_or_create_profile(current_user)

    if request.method == "POST":
        full_name = (request.form.get("full_name") or "").strip()
        email = (request.form.get("email") or "").strip().lower()
        dob_str = (request.form.get("date_of_birth") or "").strip()
        gender = (request.form.get("gender") or "").strip()
        blood_group = (request.form.get("blood_group") or "").strip()
        allergies = (request.form.get("allergies") or "").strip()
        chronic_conditions = (request.form.get("chronic_conditions") or "").strip()
        current_medications = (request.form.get("current_medications") or "").strip()
        emergency_contact_name = (request.form.get("emergency_contact_name") or "").strip()
        emergency_contact_number = (request.form.get("emergency_contact_number") or "").strip()

        if len(full_name) < 2:
            flash("Full name must be at least 2 characters.", "error")
            return render_template(
                "patient/profile.html",
                profile=profile_obj,
                blood_groups=BLOOD_GROUPS,
                genders=GENDERS,
            )

        if not is_valid_email(email):
            flash("Please provide a valid email address.", "error")
            return render_template(
                "patient/profile.html",
                profile=profile_obj,
                blood_groups=BLOOD_GROUPS,
                genders=GENDERS,
            )

        existing_user = User.query.filter(User.email == email, User.id != current_user.id).first()
        if existing_user:
            flash("That email address is already registered to another user.", "error")
            return render_template(
                "patient/profile.html",
                profile=profile_obj,
                blood_groups=BLOOD_GROUPS,
                genders=GENDERS,
            )

        dob_val = None
        if dob_str:
            try:
                dob_val = datetime.strptime(dob_str, "%Y-%m-%d").date()
            except ValueError:
                flash("Invalid date of birth provided.", "error")
                return render_template(
                    "patient/profile.html",
                    profile=profile_obj,
                    blood_groups=BLOOD_GROUPS,
                    genders=GENDERS,
                )

        if blood_group and blood_group not in BLOOD_GROUPS:
            flash("Please select a valid blood group.", "error")
            return render_template(
                "patient/profile.html",
                profile=profile_obj,
                blood_groups=BLOOD_GROUPS,
                genders=GENDERS,
            )

        current_user.full_name = full_name
        current_user.email = email
        profile_obj.date_of_birth = dob_val
        profile_obj.gender = gender or None
        profile_obj.blood_group = blood_group or None
        profile_obj.allergies = allergies or None
        profile_obj.chronic_conditions = chronic_conditions or None
        profile_obj.current_medications = current_medications or None
        profile_obj.emergency_contact_name = emergency_contact_name or None
        profile_obj.emergency_contact_number = emergency_contact_number or None

        db.session.add(
            ActivityLog(
                user_id=current_user.id,
                action="Profile Updated",
                details="Updated personal medical profile and emergency contact details.",
            )
        )
        db.session.commit()
        flash("Your Health Care PassBook profile has been updated.", "success")
        return redirect(url_for("patient.profile"))

    return render_template(
        "patient/profile.html",
        profile=profile_obj,
        blood_groups=BLOOD_GROUPS,
        genders=GENDERS,
    )


@patient_bp.route("/records")
@role_required("patient")
def records():
    search_query = (request.args.get("q") or "").strip()
    selected_category = (request.args.get("category") or "").strip()

    query = HealthRecord.query.filter_by(patient_id=current_user.id)

    if selected_category and selected_category in HealthRecord.CATEGORIES:
        query = query.filter(HealthRecord.category == selected_category)

    if search_query:
        like_term = f"%{search_query}%"
        query = query.filter(
            or_(
                HealthRecord.title.ilike(like_term),
                HealthRecord.description.ilike(like_term),
                HealthRecord.doctor_or_hospital.ilike(like_term),
            )
        )

    all_records = query.order_by(HealthRecord.record_date.desc(), HealthRecord.created_at.desc()).all()

    return render_template(
        "patient/records.html",
        records=all_records,
        categories=HealthRecord.CATEGORIES,
        search_query=search_query,
        selected_category=selected_category,
    )


@patient_bp.route("/records/new", methods=["GET", "POST"])
@role_required("patient")
def create_record():
    if request.method == "POST":
        title = (request.form.get("title") or "").strip()
        category = (request.form.get("category") or "").strip()
        description = (request.form.get("description") or "").strip()
        doctor_or_hospital = (request.form.get("doctor_or_hospital") or "").strip()
        record_date_str = (request.form.get("record_date") or "").strip()
        uploaded_file = request.files.get("document")

        if not title:
            flash("Record title is required.", "error")
            return render_template(
                "patient/record_form.html",
                mode="create",
                record=None,
                categories=HealthRecord.CATEGORIES,
                form_data=request.form.to_dict(),
            )

        if category not in HealthRecord.CATEGORIES:
            flash("Please choose a valid record category.", "error")
            return render_template(
                "patient/record_form.html",
                mode="create",
                record=None,
                categories=HealthRecord.CATEGORIES,
                form_data=request.form.to_dict(),
            )

        try:
            record_date = datetime.strptime(record_date_str, "%Y-%m-%d").date()
        except ValueError:
            flash("Please provide a valid medical record date.", "error")
            return render_template(
                "patient/record_form.html",
                mode="create",
                record=None,
                categories=HealthRecord.CATEGORIES,
                form_data=request.form.to_dict(),
            )

        try:
            stored_filename, original_filename, file_ext = save_uploaded_document(uploaded_file)
        except ValueError as exc:
            flash(str(exc), "error")
            return render_template(
                "patient/record_form.html",
                mode="create",
                record=None,
                categories=HealthRecord.CATEGORIES,
                form_data=request.form.to_dict(),
            )

        record = HealthRecord(
            patient_id=current_user.id,
            title=title,
            category=category,
            description=description or None,
            doctor_or_hospital=doctor_or_hospital or None,
            record_date=record_date,
            stored_filename=stored_filename,
            original_filename=original_filename,
            file_ext=file_ext,
        )
        db.session.add(record)
        db.session.add(
            ActivityLog(
                user_id=current_user.id,
                action="Added Health Record",
                details=f"{title} ({category})",
            )
        )
        db.session.commit()
        flash("Health record added successfully.", "success")
        return redirect(url_for("patient.records"))

    return render_template(
        "patient/record_form.html",
        mode="create",
        record=None,
        categories=HealthRecord.CATEGORIES,
        form_data={},
    )


@patient_bp.route("/records/<int:record_id>")
@role_required("patient")
def view_record(record_id):
    record = HealthRecord.query.get_or_404(record_id)
    if record.patient_id != current_user.id:
        abort(403)
    return render_template("patient/record_detail.html", record=record)


@patient_bp.route("/records/<int:record_id>/edit", methods=["GET", "POST"])
@role_required("patient")
def edit_record(record_id):
    record = HealthRecord.query.get_or_404(record_id)
    if record.patient_id != current_user.id:
        abort(403)

    if request.method == "POST":
        title = (request.form.get("title") or "").strip()
        category = (request.form.get("category") or "").strip()
        description = (request.form.get("description") or "").strip()
        doctor_or_hospital = (request.form.get("doctor_or_hospital") or "").strip()
        record_date_str = (request.form.get("record_date") or "").strip()
        uploaded_file = request.files.get("document")

        if not title or category not in HealthRecord.CATEGORIES:
            flash("Please provide a valid title and category.", "error")
            return render_template(
                "patient/record_form.html",
                mode="edit",
                record=record,
                categories=HealthRecord.CATEGORIES,
                form_data=request.form.to_dict(),
            )

        try:
            record_date = datetime.strptime(record_date_str, "%Y-%m-%d").date()
        except ValueError:
            flash("Please enter a valid date.", "error")
            return render_template(
                "patient/record_form.html",
                mode="edit",
                record=record,
                categories=HealthRecord.CATEGORIES,
                form_data=request.form.to_dict(),
            )

        if uploaded_file and uploaded_file.filename:
            try:
                stored_filename, original_filename, file_ext = save_uploaded_document(uploaded_file)
                delete_uploaded_document(record.stored_filename)
                record.stored_filename = stored_filename
                record.original_filename = original_filename
                record.file_ext = file_ext
            except ValueError as exc:
                flash(str(exc), "error")
                return render_template(
                    "patient/record_form.html",
                    mode="edit",
                    record=record,
                    categories=HealthRecord.CATEGORIES,
                    form_data=request.form.to_dict(),
                )

        record.title = title
        record.category = category
        record.description = description or None
        record.doctor_or_hospital = doctor_or_hospital or None
        record.record_date = record_date

        db.session.add(
            ActivityLog(
                user_id=current_user.id,
                action="Updated Health Record",
                details=f"{title} ({category})",
            )
        )
        db.session.commit()
        flash("Health record updated successfully.", "success")
        return redirect(url_for("patient.view_record", record_id=record.id))

    return render_template(
        "patient/record_form.html",
        mode="edit",
        record=record,
        categories=HealthRecord.CATEGORIES,
        form_data={},
    )


@patient_bp.route("/records/<int:record_id>/delete", methods=["POST"])
@role_required("patient")
def delete_record(record_id):
    record = HealthRecord.query.get_or_404(record_id)
    if record.patient_id != current_user.id:
        abort(403)

    title = record.title
    delete_uploaded_document(record.stored_filename)
    db.session.delete(record)
    db.session.add(
        ActivityLog(
            user_id=current_user.id,
            action="Deleted Health Record",
            details=title,
        )
    )
    db.session.commit()
    flash(f'Record "{title}" has been deleted.', "info")
    return redirect(url_for("patient.records"))


@patient_bp.route("/permissions", methods=["GET", "POST"])
@role_required("patient")
def permissions():
    if request.method == "POST":
        doctor_id = request.form.get("doctor_id", type=int)
        action = (request.form.get("action") or "").strip().lower()

        doctor = User.query.filter_by(id=doctor_id, role="doctor", is_active=True).first()
        if not doctor:
            flash("Selected doctor account was not found.", "error")
            return redirect(url_for("patient.permissions"))

        link = PatientDoctorAccess.query.filter_by(
            patient_id=current_user.id, doctor_id=doctor.id
        ).first()

        if action == "grant":
            if not link:
                link = PatientDoctorAccess(
                    patient_id=current_user.id,
                    doctor_id=doctor.id,
                    is_active=True,
                    granted_at=datetime.utcnow(),
                )
                db.session.add(link)
            else:
                link.is_active = True
                link.granted_at = datetime.utcnow()
                link.revoked_at = None

            db.session.add(
                ActivityLog(
                    user_id=current_user.id,
                    action="Granted Doctor Access",
                    details=f"Authorized {doctor.full_name}",
                )
            )
            db.session.commit()
            flash(f"Access granted to {doctor.full_name}.", "success")

        elif action == "revoke" and link:
            link.is_active = False
            link.revoked_at = datetime.utcnow()
            db.session.add(
                ActivityLog(
                    user_id=current_user.id,
                    action="Revoked Doctor Access",
                    details=f"Revoked access for {doctor.full_name}",
                )
            )
            db.session.commit()
            flash(f"Access revoked for {doctor.full_name}.", "info")

        return redirect(url_for("patient.permissions"))

    doctors = (
        User.query.filter_by(role="doctor", is_active=True)
        .join(DoctorProfile)
        .order_by(User.full_name.asc())
        .all()
    )
    active_links = {
        link.doctor_id: link
        for link in PatientDoctorAccess.query.filter_by(
            patient_id=current_user.id, is_active=True
        ).all()
    }

    return render_template(
        "patient/permissions.html",
        doctors=doctors,
        active_links=active_links,
    )
# =====================================================
# PATIENT - DOCTOR MEDICAL FEEDBACK
# =====================================================

@patient_bp.route("/feedback")
@role_required("patient")
def doctor_feedback():

    feedback_items = (
        DoctorFeedback.query
        .filter_by(patient_id=current_user.id)
        .order_by(DoctorFeedback.created_at.desc())
        .all()
    )

    doctor_ids = list(set(f.doctor_id for f in feedback_items))

    doctors = User.query.filter(User.id.in_(doctor_ids)).all() if doctor_ids else []

    doctor_names = {doctor.id: doctor.full_name for doctor in doctors}
    return render_template(
        "patient/feedback.html",
        feedback_items=feedback_items,
        doctor_names=doctor_names
)

    