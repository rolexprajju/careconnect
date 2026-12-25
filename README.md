# CareConnect – Extended Flask Project

Healthcare appointment-request portal built using Python Flask, SQLite, HTML, CSS and JavaScript.

## Features
- Public doctor directory, speciality filtering and search
- Patient registration and login
- Doctor login and doctor-specific appointment dashboard
- Admin login and admin dashboard
- Password hashing (Werkzeug)
- Patient appointment request form (login required)
- Doctor/admin approval, rejection and completion status
- Patient dashboard to track request status
- SQLite persistence

## Run on Windows
1. Extract this ZIP and open the `CareConnect` folder in VS Code.
2. (Recommended) Create and activate a virtual environment:
   `py -m venv venv`
   `venv\\Scripts\\activate`
3. Install:
   `pip install -r requirements.txt`
4. Run:
   `py app.py`
5. Open `http://127.0.0.1:5000`

The database is initialized automatically on first run. If you have an old demo database and want a clean start, stop Flask and delete `careconnect.db`; it will be recreated with the sample doctor accounts.

## Demo login credentials
**Admin**
- Email: `admin@careconnect.demo`
- Password: `Admin@123`

**Sample doctor 1**
- Email: `doctor1@careconnect.demo`
- Password: `Doctor@123`

Each sample doctor has a login: `doctor2@careconnect.demo`, `doctor3@careconnect.demo`, etc. All use `Doctor@123`.

**Patient**
- Use Patient Register on the website to create a patient account.

## Project structure
- `app.py` – Flask routes, login, role checks, database operations
- `templates/` – Jinja2 HTML pages
- `static/style.css` – website styles
- `requirements.txt` – dependencies
- `careconnect.db` – generated SQLite database

## Important security / medical limitation
This is a classroom prototype, not a production healthcare platform. It uses sample doctor data and demo credentials. Change the Flask secret key and demo passwords before any deployment. Use HTTPS, CSRF protection, secure cookie settings, rate limiting, stronger password policy, verified doctor onboarding, access/audit logs, privacy/consent controls, secure backups and applicable healthcare/privacy compliance review before real use. Do not enter real patient or health information. Appointment status updates are simulated; no real doctor is contacted and no appointment is clinically verified. No diagnosis, emergency care, live video, payment or actual home-visit dispatch is provided.
