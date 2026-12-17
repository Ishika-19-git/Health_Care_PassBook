import os
from flask import Flask, render_template, request
from flask_login import LoginManager
from werkzeug.exceptions import RequestEntityTooLarge
from config import Config
from models import User, db
from routes.admin import admin_bp
from routes.auth import auth_bp
from routes.doctor import doctor_bp
from routes.main import main_bp
from routes.patient import patient_bp
from utils.security import generate_csrf_token, validate_csrf


def create_app(config_class=Config):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(config_class)

    # Ensure required runtime directories exist
    os.makedirs(app.instance_path, exist_ok=True)
    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

    # Initialize extensions

    db.init_app(app)

    login_manager = LoginManager()
    login_manager.login_view = "auth.login"
    login_manager.login_message = "Please log in to access your Health Care PassBook."
    login_manager.login_message_category = "info"
    login_manager.init_app(app)

    @login_manager.user_loader
    def load_user(user_id):
        return db.session.get(User, int(user_id))

    # CSRF protection & template globals
    app.jinja_env.globals["csrf_token"] = generate_csrf_token

    @app.before_request
    def check_csrf():
        validate_csrf()

    # Register modular Blueprints (ready for Semester 2 module extensions)
    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(patient_bp)
    app.register_blueprint(doctor_bp)
    app.register_blueprint(admin_bp)
    print("\n========== REGISTERED ROUTES ==========")
    for rule in app.url_map.iter_rules():
         print(rule.endpoint, rule.rule)
    print("=======================================\n")

    # Custom error handlers
    @app.errorhandler(403)
    def forbidden_error(error):
        return render_template("errors/403.html", description=getattr(error, "description", None)), 403

    @app.errorhandler(404)
    def not_found_error(error):
        return render_template("errors/404.html"), 404

    @app.errorhandler(RequestEntityTooLarge)
    def file_too_large(error):
        return render_template(
            "errors/500.html",
            custom_title="File Too Large",
            custom_message="Uploaded medical documents must be 5 MB or smaller.",
        ), 413

    @app.errorhandler(500)
    def internal_error(error):
        db.session.rollback()
        return render_template("errors/500.html"), 500

    with app.app_context():
        db.create_all()

    return app


app = create_app()

if __name__ == "__main__":
    app.run(debug=True, host="127.0.0.1", port=5000)
