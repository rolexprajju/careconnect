from flask import Flask, render_template, request, redirect, url_for, flash, session, abort
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps
import sqlite3
from pathlib import Path

app = Flask(__name__)
app.secret_key = "replace-this-with-a-long-random-secret-before-deployment"
DB_PATH = Path(__file__).with_name("careconnect.db")

DOCTORS = [
    ("Dr. Ananya Rao", "General Physician", "MBBS, MD", 500, "Bengaluru", "Online consultation and home visits", "09:00 AM - 01:00 PM"),
    ("Dr. Rahul Mehta", "Pediatrician", "MBBS, DCH", 650, "Bengaluru", "Online consultation", "10:00 AM - 04:00 PM"),
    ("Dr. Farah Khan", "Dermatologist", "MBBS, MD Dermatology", 700, "Bengaluru", "Online consultation and home visits", "11:00 AM - 05:00 PM"),
    ("Dr. Vikram Shetty", "Cardiologist", "MBBS, DM Cardiology", 900, "Bengaluru", "Online consultation", "09:30 AM - 02:00 PM"),
    ("Dr. Meera Iyer", "Geriatric Specialist", "MBBS, MD", 750, "Bengaluru", "Online consultation and home visits", "12:00 PM - 06:00 PM"),
    ("Dr. Karthik Nair", "Orthopedic", "MBBS, MS Orthopedics", 800, "Bengaluru", "Online consultation and home visits", "10:00 AM - 03:00 PM"),
]

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

def init_db():
    with get_db() as db:
        db.execute("""CREATE TABLE IF NOT EXISTS doctors (
            id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL,
            specialty TEXT NOT NULL, qualification TEXT NOT NULL,
            fee INTEGER NOT NULL, location TEXT NOT NULL, services TEXT NOT NULL,
            availability TEXT NOT NULL)""")
        db.execute("""CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE, password_hash TEXT NOT NULL,
            role TEXT NOT NULL CHECK(role IN ('admin','doctor','patient')),
            doctor_id INTEGER, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(doctor_id) REFERENCES doctors(id))""")
        db.execute("""CREATE TABLE IF NOT EXISTS appointments (
            id INTEGER PRIMARY KEY AUTOINCREMENT, patient_name TEXT NOT NULL,
            age INTEGER NOT NULL, phone TEXT NOT NULL, email TEXT,
            doctor_id INTEGER NOT NULL, patient_id INTEGER,
            appointment_date TEXT NOT NULL, appointment_time TEXT NOT NULL,
            service_type TEXT NOT NULL, address TEXT, symptoms TEXT,
            status TEXT DEFAULT 'Requested',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(doctor_id) REFERENCES doctors(id),
            FOREIGN KEY(patient_id) REFERENCES users(id))""")
        if db.execute("SELECT COUNT(*) FROM doctors").fetchone()[0] == 0:
            db.executemany("""INSERT INTO doctors
                (name,specialty,qualification,fee,location,services,availability)
                VALUES (?,?,?,?,?,?,?)""", DOCTORS)

        # Demo administrator account; change this password before any real deployment.
        if not db.execute("SELECT id FROM users WHERE email=?", ("admin@careconnect.demo",)).fetchone():
            db.execute("INSERT INTO users(name,email,password_hash,role) VALUES(?,?,?,?)",
                       ("CareConnect Admin", "admin@careconnect.demo",
                        generate_password_hash("Admin@123"), "admin"))
        # Demo doctor logins are created for the sample doctor profiles.
        doctors = db.execute("SELECT id,name FROM doctors").fetchall()
        for d in doctors:
            email = f"doctor{d['id']}@careconnect.demo"
            if not db.execute("SELECT id FROM users WHERE email=?", (email,)).fetchone():
                db.execute("""INSERT INTO users(name,email,password_hash,role,doctor_id)
                    VALUES(?,?,?,?,?)""",
                    (d["name"], email, generate_password_hash("Doctor@123"), "doctor", d["id"]))

def login_required(*roles):
    def decorator(fn):
        @wraps(fn)
        def wrapped(*args, **kwargs):
            if not session.get("user_id"):
                flash("Please log in to continue.", "error")
                return redirect(url_for("login", next=request.path))
            if roles and session.get("role") not in roles:
                abort(403)
            return fn(*args, **kwargs)
        return wrapped
    return decorator

@app.context_processor
def inject_user():
    return {"current_user": session.get("user_name"), "current_role": session.get("role")}

@app.route("/")
def index():
    specialty = request.args.get("specialty", "").strip()
    search = request.args.get("search", "").strip()
    with get_db() as db:
        specialties = [r["specialty"] for r in db.execute(
            "SELECT DISTINCT specialty FROM doctors ORDER BY specialty").fetchall()]
        query, params = "SELECT * FROM doctors WHERE 1=1", []
        if specialty:
            query += " AND specialty = ?"; params.append(specialty)
        if search:
            query += " AND (name LIKE ? OR specialty LIKE ? OR location LIKE ?)"
            params.extend([f"%{search}%"] * 3)
        doctors = db.execute(query + " ORDER BY name", params).fetchall()
    return render_template("index.html", doctors=doctors, specialties=specialties,
                           selected=specialty, search=search)

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        if not name or not email or len(password) < 8:
            flash("Enter your name, a valid email and a password of at least 8 characters.", "error")
            return render_template("register.html")
        try:
            with get_db() as db:
                db.execute("INSERT INTO users(name,email,password_hash,role) VALUES(?,?,?,?)",
                           (name, email, generate_password_hash(password), "patient"))
            flash("Registration successful. Please log in.", "success")
            return redirect(url_for("login"))
        except sqlite3.IntegrityError:
            flash("That email is already registered. Please log in.", "error")
    return render_template("register.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        with get_db() as db:
            user = db.execute("SELECT * FROM users WHERE email=?", (email,)).fetchone()
        if user and check_password_hash(user["password_hash"], password):
            session.clear()
            session.update(user_id=user["id"], user_name=user["name"],
                           role=user["role"], doctor_id=user["doctor_id"])
            flash(f"Welcome, {user['name']}!", "success")
            if user["role"] == "admin":
                return redirect(url_for("admin_dashboard"))
            if user["role"] == "doctor":
                return redirect(url_for("doctor_dashboard"))
            return redirect(url_for("patient_dashboard"))
        flash("Incorrect email or password.", "error")
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "success")
    return redirect(url_for("index"))

@app.route("/patient/dashboard")
@login_required("patient")
def patient_dashboard():
    with get_db() as db:
        rows = db.execute("""SELECT a.*,d.name AS doctor_name,d.specialty
            FROM appointments a JOIN doctors d ON a.doctor_id=d.id
            WHERE a.patient_id=? ORDER BY a.created_at DESC""",
            (session["user_id"],)).fetchall()
    return render_template("patient_dashboard.html", appointments=rows)

@app.route("/doctor/dashboard")
@login_required("doctor")
def doctor_dashboard():
    with get_db() as db:
        rows = db.execute("""SELECT a.*,d.name AS doctor_name,d.specialty
            FROM appointments a JOIN doctors d ON a.doctor_id=d.id
            WHERE a.doctor_id=? ORDER BY a.appointment_date,a.appointment_time""",
            (session["doctor_id"],)).fetchall()
    return render_template("doctor_dashboard.html", appointments=rows)

@app.route("/admin/dashboard")
@login_required("admin")
def admin_dashboard():
    with get_db() as db:
        doctors = db.execute("SELECT * FROM doctors ORDER BY name").fetchall()
        rows = db.execute("""SELECT a.*,d.name AS doctor_name,d.specialty
            FROM appointments a JOIN doctors d ON a.doctor_id=d.id
            ORDER BY a.created_at DESC""").fetchall()
        counts = {
            "doctors": db.execute("SELECT COUNT(*) FROM doctors").fetchone()[0],
            "patients": db.execute("SELECT COUNT(*) FROM users WHERE role='patient'").fetchone()[0],
            "appointments": db.execute("SELECT COUNT(*) FROM appointments").fetchone()[0],
            "pending": db.execute("SELECT COUNT(*) FROM appointments WHERE status='Requested'").fetchone()[0],
        }
    return render_template("admin_dashboard.html", doctors=doctors, appointments=rows, counts=counts)

@app.post("/appointment/<int:appointment_id>/status")
@login_required("admin", "doctor")
def update_appointment_status(appointment_id):
    status = request.form.get("status", "")
    if status not in ("Approved", "Rejected", "Completed"):
        abort(400)
    with get_db() as db:
        appt = db.execute("SELECT * FROM appointments WHERE id=?", (appointment_id,)).fetchone()
        if not appt:
            abort(404)
        if session["role"] == "doctor" and appt["doctor_id"] != session["doctor_id"]:
            abort(403)
        db.execute("UPDATE appointments SET status=? WHERE id=?", (status, appointment_id))
    flash(f"Appointment #{appointment_id} marked as {status}.", "success")
    return redirect(request.referrer or url_for("admin_dashboard"))

@app.route("/book/<int:doctor_id>", methods=["GET", "POST"])
def book(doctor_id):
    with get_db() as db:
        doctor = db.execute("SELECT * FROM doctors WHERE id=?", (doctor_id,)).fetchone()
    if doctor is None:
        abort(404)
    if request.method == "POST":
        if session.get("role") != "patient":
            flash("Please register or log in as a patient before requesting an appointment.", "error")
            return redirect(url_for("login"))
        fields = ["patient_name", "age", "phone", "email", "appointment_date",
                  "appointment_time", "service_type", "address", "symptoms"]
        data = {key: request.form.get(key, "").strip() for key in fields}
        if not all(data[k] for k in ["patient_name", "age", "phone", "appointment_date",
                                     "appointment_time", "service_type"]):
            flash("Please complete all required fields.", "error")
            return render_template("book.html", doctor=doctor, data=data)
        try:
            age = int(data["age"])
            if age < 0 or age > 120: raise ValueError
        except ValueError:
            flash("Please enter a valid age.", "error")
            return render_template("book.html", doctor=doctor, data=data)
        if data["service_type"] == "Home visit" and not data["address"]:
            flash("Please enter the home visit address.", "error")
            return render_template("book.html", doctor=doctor, data=data)
        with get_db() as db:
            cur = db.execute("""INSERT INTO appointments
                (patient_name,age,phone,email,doctor_id,patient_id,appointment_date,
                 appointment_time,service_type,address,symptoms)
                VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
                (data["patient_name"], age, data["phone"], data["email"], doctor_id,
                 session["user_id"], data["appointment_date"], data["appointment_time"],
                 data["service_type"], data["address"], data["symptoms"]))
            appointment_id = cur.lastrowid
        return redirect(url_for("confirmation", appointment_id=appointment_id))
    return render_template("book.html", doctor=doctor, data={})

@app.route("/confirmation/<int:appointment_id>")
@login_required("patient")
def confirmation(appointment_id):
    with get_db() as db:
        appointment = db.execute("""SELECT a.*,d.name AS doctor_name,d.specialty,d.fee
            FROM appointments a JOIN doctors d ON a.doctor_id=d.id
            WHERE a.id=? AND a.patient_id=?""",
            (appointment_id, session["user_id"])).fetchone()
    if appointment is None: abort(404)
    return render_template("confirmation.html", appointment=appointment)

@app.route("/appointments")
@login_required("admin")
def appointments():
    return redirect(url_for("admin_dashboard"))

@app.route("/about")
def about():
    return render_template("about.html")

@app.errorhandler(403)
def forbidden(error):
    return render_template("error.html", code=403, message="You do not have permission to view this page."), 403

@app.errorhandler(404)
def not_found(error):
    return render_template("error.html", code=404, message="The page or record you requested was not found."), 404

if __name__ == "__main__":
    init_db()
    app.run(debug=True)
