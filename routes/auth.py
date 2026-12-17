from datetime import datetime
from flask import Blueprint, flash, redirect, render_template, request, session, url_for
from flask_login import current_user, login_required, login_user, logout_user
from models import ActivityLog, DoctorProfile, PatientProfile, User, db
from routes.main import get_dashboard_url_for_role
from utils.security import is_valid_email

auth_bp = Blueprint("auth", __name__, url_prefix="/auth")


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(get_dashboard_url_for_role(current_user.role))

    if request.method == "POST":
        email = (request.form.get("email") or "").strip().lower()
        password = request.form.get("password") or ""

        if not email or not password:
            flash("Please enter both your email address and password.", "error")
            return render_template("auth/login.html", email=email)

        user = User.query.filter_by(email=email).first()
        if not user or not user.check_password(password):
            flash("Invalid email or password. Please check your credentials.", "error")
            return render_template("auth/login.html", email=email)

        if not user.is_active:
            flash("Your account is currently deactivated. Contact the system administrator.", "error")
            return render_template("auth/login.html", email=email)

        session.permanent = True
        login_user(user)
        flash(f"Welcome back, {user.full_name}!", "success")
        return redirect(get_dashboard_url_for_role(user.role))

    return render_template("auth/login.html", email="")


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(get_dashboard_url_for_role(current_user.role))

    selected_role = request.args.get("role", "patient")
    if selected_role not in {"patient", "doctor"}:
        selected_role = "patient"

    if request.method == "POST":
        role = (request.form.get("role") or "patient").strip().lower()
        full_name = (request.form.get("full_name") or "").strip()
        email = (request.form.get("email") or "").strip().lower()
        password = request.form.get("password") or ""
        confirm_password = request.form.get("confirm_password") or ""

        form_data = request.form.to_dict()

        if role not in {"patient", "doctor"}:
            flash("Please select a valid account role (Patient or Doctor).", "error")
            return render_template("auth/register.html", selected_role="patient", form_data=form_data)

        if len(full_name) < 2:
            flash("Please enter your full name (at least 2 characters).", "error")
            return render_template("auth/register.html", selected_role=role, form_data=form_data)

        if not is_valid_email(email):
            flash("Please provide a valid email address.", "error")
            return render_template("auth/register.html", selected_role=role, form_data=form_data)

        if len(password) < 6:
            flash("Password must be at least 6 characters long.", "error")
            return render_template("auth/register.html", selected_role=role, form_data=form_data)

        if password != confirm_password:
            flash("Password and Confirm Password do not match.", "error")
            return render_template("auth/register.html", selected_role=role, form_data=form_data)

        if User.query.filter_by(email=email).first():
            flash("An account with this email already exists. Please log in.", "error")
            return render_template("auth/register.html", selected_role=role, form_data=form_data)

        # Role-specific validation
        if role == "doctor":
            specialization = (request.form.get("specialization") or "").strip()
            license_number = (request.form.get("license_number") or "").strip()
            hospital_name = (request.form.get("hospital_name") or "").strip()
            phone = (request.form.get("phone") or "").strip()

            if not specialization or not license_number:
                flash("Doctors must provide their medical specialization and license number.", "error")
                return render_template("auth/register.html", selected_role=role, form_data=form_data)

        user = User(full_name=full_name, email=email, role=role, is_active=True)
        user.set_password(password)
        db.session.add(user)
        db.session.flush()

        if role == "patient":
            dob_str = (request.form.get("date_of_birth") or "").strip()
            dob_val = None
            if dob_str:
                try:
                    dob_val = datetime.strptime(dob_str, "%Y-%m-%d").date()
                except ValueError:
                    flash("Invalid date of birth format.", "error")
                    db.session.rollback()
                    return render_template("auth/register.html", selected_role=role, form_data=form_data)

            profile = PatientProfile(
                user_id=user.id,
                date_of_birth=dob_val,
                gender=(request.form.get("gender") or "").strip() or None,
                blood_group=(request.form.get("blood_group") or "").strip() or None,
            )
            db.session.add(profile)
            db.session.add(
                ActivityLog(
                    user_id=user.id,
                    action="Account Created",
                    details="Registered new Health Care PassBook patient profile.",
                )
            )
        else:
            doc_profile = DoctorProfile(
                user_id=user.id,
                specialization=(request.form.get("specialization") or "").strip(),
                license_number=(request.form.get("license_number") or "").strip(),
                hospital_name=(request.form.get("hospital_name") or "").strip() or None,
                phone=(request.form.get("phone") or "").strip() or None,
            )
            db.session.add(doc_profile)

        db.session.commit()
        flash("Registration successful! Please log in with your new credentials.", "success")
        return redirect(url_for("auth.login"))

    return render_template("auth/register.html", selected_role=selected_role, form_data={})


@auth_bp.route("/logout", methods=["GET", "POST"])
@login_required
def logout():
    logout_user()
    flash("You have been logged out securely.", "info")
    return redirect(url_for("main.landing"))
