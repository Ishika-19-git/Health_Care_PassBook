import os
import re
import secrets
import uuid
from flask import abort, current_app, request, session
from werkzeug.utils import secure_filename


def generate_csrf_token() -> str:
    """Generate or retrieve a per-session CSRF token."""
    if "_csrf_token" not in session:
        session["_csrf_token"] = secrets.token_hex(32)
    return session["_csrf_token"]


def validate_csrf() -> None:
    """Validate CSRF token on state-changing HTTP requests."""
    if request.method in {"POST", "PUT", "PATCH", "DELETE"}:
        session_token = session.get("_csrf_token")
        form_token = request.form.get("csrf_token") or request.headers.get("X-CSRFToken")
        if not session_token or not form_token or not secrets.compare_digest(session_token, form_token):
            abort(403, description="Invalid or missing CSRF security token.")


def allowed_file(filename: str) -> bool:
    if "." not in filename:
        return False
    ext = filename.rsplit(".", 1)[1].lower()
    return ext in current_app.config["ALLOWED_EXTENSIONS"]


def save_uploaded_document(file_storage):
    """Validate and securely store an uploaded medical file with a UUID prefix.
    Returns (stored_filename, original_filename, extension) or (None, None, None).
    """
    if not file_storage or not file_storage.filename:
        return None, None, None

    original_name = secure_filename(file_storage.filename)
    if not original_name or not allowed_file(original_name):
        raise ValueError("Unsupported file type. Allowed formats: PDF, PNG, JPG, JPEG.")

    ext = original_name.rsplit(".", 1)[1].lower()
    stored_name = f"{uuid.uuid4().hex}.{ext}"
    upload_dir = current_app.config["UPLOAD_FOLDER"]
    os.makedirs(upload_dir, exist_ok=True)
    file_path = os.path.join(upload_dir, stored_name)
    file_storage.save(file_path)
    return stored_name, original_name, ext


def delete_uploaded_document(stored_filename: str) -> None:
    """Safely remove an uploaded file from disk if it exists."""
    if not stored_filename:
        return
    upload_dir = current_app.config["UPLOAD_FOLDER"]
    safe_name = os.path.basename(stored_filename)
    full_path = os.path.join(upload_dir, safe_name)
    if os.path.isfile(full_path):
        os.remove(full_path)


def is_valid_email(email: str) -> bool:
    return bool(re.match(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$", email or ""))
