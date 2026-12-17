# Health Care PassBook
**Your Health. Our Priority.**

A full-stack first-semester academic healthcare web application built with **Python, Flask, Flask-SQLAlchemy, Flask-Login, SQLite, HTML5, Tailwind CSS, and JavaScript**.

---

## 1. Project Overview (Module 1)

**Health Care PassBook** empowers patients to maintain a personal digital medical passbook while controlling which doctors can inspect their health history.

### Key Implemented Features
- **Landing Page:** Modern lavender/purple startup UI introducing Health Care PassBook with quick Login and Registration actions.
- **Role-Based Authentication:** Secure registration and login for **Patients**, **Doctors**, and **Administrators** with Werkzeug password hashing, session protection, and per-session CSRF tokens.
- **Patient Profile Management:** Full name, date of birth, dynamically calculated age, gender, blood group, allergies, chronic conditions, current medications, and emergency contact details.
- **Health Records Management (Full CRUD):** Create, view, search, filter by category (`Blood Test`, `Prescription`, `Medical Report`, `Doctor Consultation`, `X-ray / Scan`, `Other`), update, and delete records with secure document uploads (`PDF`, `JPG`, `JPEG`, `PNG` up to 5 MB).
- **Consent-Based Doctor Access:** Patients explicitly grant or revoke access to registered doctors; doctors can only inspect permitted patients.
- **Admin Governance Console:** Live database metrics and account activation/deactivation controls.

### Modular Architecture for Semester 2
Blueprints (`routes/main.py`, `routes/auth.py`, `routes/patient.py`, `routes/doctor.py`, `routes/admin.py`) and normalized SQLAlchemy models (`models.py`) are cleanly decoupled so Semester 2 modules (Emergency QR token cards, offline QR wallpapers, SOS alerts, location alerts, and women's health tracking) can be plugged in without rewriting Module 1.

---

## 2. Installation & Execution Instructions (VS Code)

1. **Open the `Health_Care_PassBook` folder in Visual Studio Code.**
2. **Create and activate a Python virtual environment:**

   **Windows (PowerShell / CMD):**
   ```bash
   python -m venv venv
   venv\Scripts\activate
   ```

   **macOS / Linux:**
   ```bash
   python3 -m venv venv
   source venv/bin/activate
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Initialize and seed the SQLite database with sample data:**
   ```bash
   python seed.py
   ```

5. **Run the Flask application:**
   ```bash
   python app.py
   ```

6. **Open in your browser:**
   Navigate to `http://127.0.0.1:5000`

---

## 3. Demo Login Credentials (Fictional Data)

| Role | Name | Email | Password |
| :--- | :--- | :--- | :--- |
| **Admin** | System Administrator | `admin@healthcarepassbook.com` | `Admin@123` |
| **Patient 1** | Aarav Sharma | `aarav.sharma@example.com` | `Patient@123` |
| **Patient 2** | Meera Nair | `meera.nair@example.com` | `Patient@123` |
| **Doctor 1** | Dr. Rohan Deshmukh | `dr.rohan@example.com` | `Doctor@123` |
| **Doctor 2** | Dr. Priya Kulkarni | `dr.priya@example.com` | `Doctor@123` |

*Note: In the seeded database, **Aarav Sharma** has authorized **Dr. Rohan Deshmukh**, whereas **Dr. Priya Kulkarni** has no patient authorizations yet so you can demonstrate both privacy restriction and live consent granting during evaluation.*
