from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user
from models import HealthRecord, PatientDoctorAccess, User, db
from utils.decorators import role_required

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


@admin_bp.route("/dashboard")
@role_required("admin")
def dashboard():
    patients = User.query.filter_by(role="patient").order_by(User.created_at.desc()).all()
    doctors = User.query.filter_by(role="doctor").order_by(User.created_at.desc()).all()

    total_patients = len(patients)
    total_doctors = len(doctors)
    total_records = HealthRecord.query.count()
    active_permissions = PatientDoctorAccess.query.filter_by(is_active=True).count()

    return render_template(
        "admin/dashboard.html",
        patients=patients,
        doctors=doctors,
        total_patients=total_patients,
        total_doctors=total_doctors,
        total_records=total_records,
        active_permissions=active_permissions,
    )


@admin_bp.route("/users/<int:user_id>/toggle-status", methods=["POST"])
@role_required("admin")
def toggle_user_status(user_id):
    target_user = User.query.get_or_404(user_id)

    if target_user.id == current_user.id or target_user.role == "admin":
        flash("Administrator accounts cannot be deactivated.", "error")
        return redirect(url_for("admin.dashboard"))

    target_user.is_active = not target_user.is_active
    db.session.commit()

    state_label = "activated" if target_user.is_active else "deactivated"
    flash(f"Account for {target_user.full_name} ({target_user.role}) has been {state_label}.", "success")
    return redirect(url_for("admin.dashboard"))
