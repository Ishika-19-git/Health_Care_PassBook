import os
from flask import Blueprint, abort, current_app, redirect, render_template, send_from_directory, url_for
from flask_login import current_user, login_required
from models import HealthRecord, PatientDoctorAccess

main_bp = Blueprint("main", __name__)


def get_dashboard_url_for_role(role: str) -> str:
    if role == "patient":
        return url_for("patient.dashboard")
    if role == "doctor":
        return url_for("doctor.dashboard")
    if role == "admin":
        return url_for("admin.dashboard")
    return url_for("main.landing")


@main_bp.route("/")
def landing():
    if current_user.is_authenticated:
        return redirect(get_dashboard_url_for_role(current_user.role))
    return render_template("landing.html")


@main_bp.route("/files/<int:record_id>")
@login_required
def serve_record_file(record_id):
    """Securely serve uploaded medical documents only to the owning patient,
    an explicitly authorized doctor, or an administrator.
    """
    record = HealthRecord.query.get_or_404(record_id)
    if not record.stored_filename:
        abort(404)

    authorized = False
    if current_user.role == "patient" and record.patient_id == current_user.id:
        authorized = True
    elif current_user.role == "doctor":
        permission = PatientDoctorAccess.query.filter_by(
            patient_id=record.patient_id,
            doctor_id=current_user.id,
            is_active=True,
        ).first()
        if permission:
            authorized = True
    elif current_user.role == "admin":
        authorized = True

    if not authorized:
        abort(403)

    upload_dir = current_app.config["UPLOAD_FOLDER"]
    file_path = os.path.join(upload_dir, record.stored_filename)
    if not os.path.isfile(file_path):
        abort(404)

    return send_from_directory(
        upload_dir,
        record.stored_filename,
        download_name=record.original_filename or record.stored_filename,
        as_attachment=False,
    )
@main_bp.route("/sw.js")
def service_worker():
    return send_from_directory(
        os.path.join(current_app.root_path, "static"),
        "sw.js",
        mimetype="application/javascript",
    )