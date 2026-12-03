"""
Student Record Management System
A beginner-friendly Flask + SQLite application.

Run this file with:  python app.py
Then open:           http://127.0.0.1:5001

Port 5001 is used because port 5000 is often taken by other local tools
(such as OpenCode's own server).
"""

import csv
import io
import os
import re
import sqlite3
import time
from datetime import datetime
from functools import wraps

from flask import Flask, abort, flash, g, redirect, render_template, request, session, url_for

app = Flask(__name__)

# Flask uses the secret key to store flash messages in the browser session.
# For a college demo a simple key is fine. Change it before real deployment.
app.config["SECRET_KEY"] = "student-record-demo-secret-key"

# The login cookie lasts only while the browser is open, so closing the
# browser also logs the admin out.
app.config["SESSION_PERMANENT"] = False

# Simple demo login. For a real college system you would store users in a
# database and hash passwords. This keeps the project beginner-friendly.
ADMIN_USERNAME = "admin"
ADMIN_PASSWORD = "admin123"

# Automatically log the admin out after this many minutes without activity.
# Change this value if you want a longer or shorter timeout for your demo.
IDLE_TIMEOUT_MINUTES = 5
IDLE_TIMEOUT_SECONDS = IDLE_TIMEOUT_MINUTES * 60

# database.db is the student_records SQLite database for this project.
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATABASE = os.path.join(BASE_DIR, "database.db")

# Simple lists used by the form drop-downs and by server-side validation.
DEPARTMENTS = ["CSE", "ECE", "EEE", "MECH", "CIVIL", "IT", "Other"]
GENDERS = ["Male", "Female", "Other"]

# Marks are stored as internal (out of 25) + external (out of 75).
# The total of one subject is therefore out of 100.
INTERNAL_MAX = 25
EXTERNAL_MAX = 75
TOTAL_MAX = INTERNAL_MAX + EXTERNAL_MAX

# Subject suggestions for the marks form. The field still accepts any subject.
SUBJECT_SUGGESTIONS = [
    "Mathematics",
    "Physics",
    "Chemistry",
    "English",
    "Programming",
    "Data Structures",
    "Electronics",
    "Mechanical Engineering",
]

# Leave and On-Duty requests share one table because they have the same fields.
REQUEST_TYPES = ["Leave", "On Duty"]
REQUEST_STATUSES = ["Pending", "Approved", "Rejected"]

EMAIL_PATTERN = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")
PHONE_PATTERN = re.compile(r"^[0-9]{7,15}$")


# ---------------------------------------------------------------------------
# Database helpers
# ---------------------------------------------------------------------------
def get_db():
    """Open one database connection per request and reuse it."""
    if "db" not in g:
        g.db = sqlite3.connect(DATABASE)
        g.db.row_factory = sqlite3.Row  # lets us use row["name"] in Python
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


@app.teardown_appcontext
def close_db(error=None):
    """Close the connection when the request is finished."""
    db = g.pop("db", None)
    if db is not None:
        db.close()


def seed_demo_marks(db):
    """Add a few example marks the first time the marks table is created."""
    demo_marks = {
        "2024CSE101": [
            ("Mathematics", 22, 68),
            ("Physics", 20, 65),
            ("Programming", 24, 72),
        ],
        "2023ECE102": [
            ("Mathematics", 19, 62),
            ("Electronics", 21, 70),
        ],
    }

    for register_number, subjects in demo_marks.items():
        student = db.execute(
            "SELECT id FROM students WHERE register_number = ?", (register_number,)
        ).fetchone()
        if student is None:
            continue

        for subject, internal, external in subjects:
            db.execute(
                """
                INSERT OR IGNORE INTO marks
                    (student_id, subject, internal_marks, external_marks)
                VALUES (?, ?, ?, ?)
                """,
                (student["id"], subject, internal, external),
            )


def seed_demo_requests(db):
    """Add a few example leave/on-duty requests the first time the table is created."""
    demo_requests = [
        (
            "2023ECE102", "Leave", "2026-12-10", "2026-12-11",
            "Family function at hometown.", "Pending", "",
        ),
        (
            "2022MECH103", "On Duty", "2026-12-05", "2026-12-05",
            "Representing the college in the inter-college sports meet.",
            "Approved", "Approved by the Head of Department.",
        ),
        (
            "2021IT104", "Leave", "2026-12-08", "2026-12-09",
            "Medical appointment.", "Rejected",
            "Please attach a medical certificate and apply again.",
        ),
    ]

    for register_number, kind, from_date, to_date, reason, status, remark in demo_requests:
        student = db.execute(
            "SELECT id FROM students WHERE register_number = ?", (register_number,)
        ).fetchone()
        if student is None:
            continue

        db.execute(
            """
            INSERT INTO requests
                (student_id, request_type, from_date, to_date, reason, status, admin_remark)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (student["id"], kind, from_date, to_date, reason, status, remark),
        )


def init_db():
    """Create all tables on first run (safe to call many times)."""
    with app.app_context():
        db = get_db()

        db.execute(
            """
            CREATE TABLE IF NOT EXISTS students (
                id               INTEGER PRIMARY KEY AUTOINCREMENT,
                name             TEXT    NOT NULL,
                register_number  TEXT    NOT NULL UNIQUE,
                department       TEXT    NOT NULL,
                year             INTEGER NOT NULL,
                email            TEXT    NOT NULL,
                phone            TEXT    NOT NULL,
                gender           TEXT    NOT NULL
            )
            """
        )

        marks_existed = db.execute(
            "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'marks'"
        ).fetchone() is not None
        db.execute(
            """
            CREATE TABLE IF NOT EXISTS marks (
                id               INTEGER PRIMARY KEY AUTOINCREMENT,
                student_id       INTEGER NOT NULL,
                subject          TEXT    NOT NULL,
                internal_marks   INTEGER NOT NULL,
                external_marks   INTEGER NOT NULL,
                FOREIGN KEY (student_id) REFERENCES students(id) ON DELETE CASCADE,
                UNIQUE (student_id, subject)
            )
            """
        )

        requests_existed = db.execute(
            "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'requests'"
        ).fetchone() is not None
        db.execute(
            """
            CREATE TABLE IF NOT EXISTS requests (
                id           INTEGER PRIMARY KEY AUTOINCREMENT,
                student_id   INTEGER NOT NULL,
                request_type TEXT    NOT NULL,
                from_date    TEXT    NOT NULL,
                to_date      TEXT    NOT NULL,
                reason       TEXT    NOT NULL,
                status       TEXT    NOT NULL DEFAULT 'Pending',
                admin_remark TEXT    NOT NULL DEFAULT '',
                created_at   TEXT    NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (student_id) REFERENCES students(id) ON DELETE CASCADE
            )
            """
        )
        db.commit()

        # Only seed when the table is brand new, so deleted demo data stays deleted.
        if not marks_existed:
            seed_demo_marks(db)
        if not requests_existed:
            seed_demo_requests(db)
        db.commit()


init_db()


@app.context_processor
def inject_session_settings():
    """Make the auto-logout settings available to templates."""
    return {
        "idle_timeout_seconds": IDLE_TIMEOUT_SECONDS,
        "idle_timeout_minutes": IDLE_TIMEOUT_MINUTES,
    }


@app.before_request
def enforce_idle_timeout():
    """Log out an idle admin, even if JavaScript is disabled."""
    if request.endpoint in ("login", "logout", "static"):
        return None

    if session.get("logged_in"):
        now = time.time()
        last_activity = session.get("last_activity")

        if last_activity is not None and now - float(last_activity) > IDLE_TIMEOUT_SECONDS:
            return redirect(url_for("logout", timeout=1))

        # Every click or page request counts as activity.
        session["last_activity"] = now

    return None


# ---------------------------------------------------------------------------
# Validation helper (used by both Add and Edit)
# ---------------------------------------------------------------------------
def clean(value):
    """Remove leading/trailing spaces from a form value."""
    return (value or "").strip()


def login_required(view):
    """Send visitors to the login page unless they are signed in."""
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("logged_in"):
            flash("Please log in to continue.", "error")
            return redirect(url_for("login", next=request.path))
        return view(*args, **kwargs)
    return wrapped


def validate_student(form, exclude_id=None):
    """
    Check the submitted form and return (data, errors).

    exclude_id is used while editing: the student being edited is allowed to
    keep their own register number, but nobody else may use it.
    """
    errors = []
    data = {
        "name": clean(form.get("name")),
        "register_number": clean(form.get("register_number")),
        "department": clean(form.get("department")),
        "year_raw": clean(form.get("year")),
        "email": clean(form.get("email")),
        "phone": clean(form.get("phone")),
        "gender": clean(form.get("gender")),
    }

    if not data["name"]:
        errors.append("Student name is required.")
    elif len(data["name"]) > 100:
        errors.append("Student name must be 100 characters or fewer.")

    if not data["register_number"]:
        errors.append("Register number is required.")
    elif len(data["register_number"]) > 50:
        errors.append("Register number must be 50 characters or fewer.")
    elif not re.fullmatch(r"[A-Za-z0-9\-/]+", data["register_number"]):
        errors.append("Register number may contain only letters, numbers, '-' and '/'.")

    if data["department"] not in DEPARTMENTS:
        errors.append("Please select a valid department.")

    year = None
    if not data["year_raw"]:
        errors.append("Year of study is required.")
    else:
        try:
            year = int(data["year_raw"])
        except ValueError:
            errors.append("Year of study must be a number from 1 to 5.")
        else:
            if year not in (1, 2, 3, 4, 5):
                errors.append("Year of study must be between 1 and 5.")
    data["year"] = year

    if not data["email"]:
        errors.append("Email address is required.")
    elif len(data["email"]) > 150:
        errors.append("Email address must be 150 characters or fewer.")
    elif not EMAIL_PATTERN.fullmatch(data["email"]):
        errors.append("Enter a valid email address, for example student@college.edu.")

    if not data["phone"]:
        errors.append("Phone number is required.")
    elif not PHONE_PATTERN.fullmatch(data["phone"]):
        errors.append("Phone number must contain 7 to 15 digits only.")

    if data["gender"] not in GENDERS:
        errors.append("Please select a valid gender.")

    # Duplicate check only when the other fields are already valid.
    # The '?' placeholders are parameterised SQL (protects against SQL injection).
    if not errors:
        query = "SELECT id FROM students WHERE register_number = ?"
        params = [data["register_number"]]
        if exclude_id is not None:
            query += " AND id != ?"
            params.append(exclude_id)
        if get_db().execute(query, params).fetchone() is not None:
            errors.append("A student with this register number already exists.")

    return data, errors


# ---------------------------------------------------------------------------
# Marks helpers
# ---------------------------------------------------------------------------
def grade_for(percentage):
    """Turn a percentage into a simple letter grade."""
    if percentage >= 90:
        return "A+"
    if percentage >= 80:
        return "A"
    if percentage >= 70:
        return "B+"
    if percentage >= 60:
        return "B"
    if percentage >= 50:
        return "C"
    if percentage >= 40:
        return "D"
    return "F"


def marks_summary(student_id):
    """
    Return (mark rows with totals, overall summary) for one student.

    Each subject is out of 100: internal 25 + external 75.
    """
    rows = get_db().execute(
        "SELECT * FROM marks WHERE student_id = ? ORDER BY subject COLLATE NOCASE",
        (student_id,),
    ).fetchall()

    marks = []
    total_obtained = 0

    for row in rows:
        item = dict(row)
        item["total"] = item["internal_marks"] + item["external_marks"]
        item["percentage"] = round(item["total"] / TOTAL_MAX * 100, 1)
        item["grade"] = grade_for(item["percentage"])
        total_obtained += item["total"]
        marks.append(item)

    subject_count = len(marks)
    total_max = subject_count * TOTAL_MAX
    overall_percentage = round(total_obtained / total_max * 100, 1) if total_max else 0

    summary = {
        "subject_count": subject_count,
        "total_obtained": total_obtained,
        "total_max": total_max,
        "percentage": overall_percentage,
        "grade": grade_for(overall_percentage) if subject_count else "-",
    }
    return marks, summary


def validate_mark(form, student_id, exclude_id=None):
    """Validate the marks form and return (data, errors)."""
    errors = []
    data = {
        "subject": clean(form.get("subject")),
        "internal_raw": clean(form.get("internal_marks")),
        "external_raw": clean(form.get("external_marks")),
    }

    if not data["subject"]:
        errors.append("Subject name is required.")
    elif len(data["subject"]) > 80:
        errors.append("Subject name must be 80 characters or fewer.")

    internal = None
    if not data["internal_raw"]:
        errors.append("Internal marks are required.")
    else:
        try:
            internal = int(data["internal_raw"])
        except ValueError:
            errors.append("Internal marks must be a whole number.")
        else:
            if internal < 0 or internal > INTERNAL_MAX:
                errors.append(
                    "Internal marks must be between 0 and " + str(INTERNAL_MAX) + "."
                )
    data["internal"] = internal

    external = None
    if not data["external_raw"]:
        errors.append("External marks are required.")
    else:
        try:
            external = int(data["external_raw"])
        except ValueError:
            errors.append("External marks must be a whole number.")
        else:
            if external < 0 or external > EXTERNAL_MAX:
                errors.append(
                    "External marks must be between 0 and " + str(EXTERNAL_MAX) + "."
                )
    data["external"] = external

    if not errors:
        query = (
            "SELECT id FROM marks "
            "WHERE student_id = ? AND LOWER(subject) = LOWER(?)"
        )
        params = [student_id, data["subject"]]
        if exclude_id is not None:
            query += " AND id != ?"
            params.append(exclude_id)
        if get_db().execute(query, params).fetchone() is not None:
            errors.append("Marks for this subject already exist for this student.")

    return data, errors


# ---------------------------------------------------------------------------
# Leave / On-Duty request helpers
# ---------------------------------------------------------------------------
def parse_date(value):
    """Return a date object for YYYY-MM-DD, or None when the date is invalid."""
    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except (TypeError, ValueError):
        return None


def validate_request(form):
    """Validate a leave or on-duty request form and return (data, errors)."""
    errors = []
    data = {
        "student_id_raw": clean(form.get("student_id")),
        "request_type": clean(form.get("request_type")),
        "from_date": clean(form.get("from_date")),
        "to_date": clean(form.get("to_date")),
        "reason": clean(form.get("reason")),
    }

    student_id = None
    if not data["student_id_raw"]:
        errors.append("Please select a student.")
    else:
        try:
            student_id = int(data["student_id_raw"])
        except ValueError:
            errors.append("Please select a valid student.")
        else:
            if get_db().execute(
                "SELECT id FROM students WHERE id = ?", (student_id,)
            ).fetchone() is None:
                errors.append("The selected student does not exist.")
    data["student_id"] = student_id

    if data["request_type"] not in REQUEST_TYPES:
        errors.append("Please select Leave or On Duty.")

    from_date = parse_date(data["from_date"])
    to_date = parse_date(data["to_date"])

    if not data["from_date"]:
        errors.append("From date is required.")
    elif from_date is None:
        errors.append("From date must be a valid date.")

    if not data["to_date"]:
        errors.append("To date is required.")
    elif to_date is None:
        errors.append("To date must be a valid date.")

    if from_date and to_date and to_date < from_date:
        errors.append("The to date cannot be earlier than the from date.")

    if not data["reason"]:
        errors.append("Reason is required.")
    elif len(data["reason"]) > 500:
        errors.append("Reason must be 500 characters or fewer.")

    data["from_date_value"] = from_date
    data["to_date_value"] = to_date
    return data, errors


def request_list_endpoint(request_type):
    """Return the route name used to list a request type."""
    return "leave_requests" if request_type == "Leave" else "on_duty_requests"


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------
@app.route("/login", methods=["GET", "POST"])
def login():
    """Show the login form and check the demo credentials."""
    next_page = clean(request.args.get("next"))

    if request.method == "POST":
        username = clean(request.form.get("username"))
        password = request.form.get("password") or ""
        next_page = clean(request.form.get("next"))

        if username == ADMIN_USERNAME and password == ADMIN_PASSWORD:
            session["logged_in"] = True
            session["user"] = username
            session["last_activity"] = time.time()
            flash("Login successful. Welcome back!", "success")

            # Only allow local paths after login (prevents open redirects).
            if not next_page.startswith("/") or next_page.startswith("//"):
                next_page = url_for("dashboard")
            return redirect(next_page)

        flash("Invalid username or password. Please try again.", "error")
        return render_template(
            "login.html", error=True, username=username, next_page=next_page
        )

    return render_template("login.html", error=False, username="", next_page=next_page)


@app.route("/logout")
def logout():
    """Clear the session and return to the login page."""
    timed_out = request.args.get("timeout") == "1"
    session.clear()

    if timed_out:
        flash(
            f"You were logged out automatically after {IDLE_TIMEOUT_MINUTES} "
            "minutes of inactivity.",
            "error",
        )
    else:
        flash("You have been logged out.", "success")

    return redirect(url_for("login"))


@app.route("/")
@login_required
def dashboard():
    """Show the welcome page and summary cards."""
    db = get_db()
    total = db.execute("SELECT COUNT(*) FROM students").fetchone()[0]
    departments = db.execute("SELECT COUNT(DISTINCT department) FROM students").fetchone()[0]
    male_count = db.execute("SELECT COUNT(*) FROM students WHERE gender = ?", ("Male",)).fetchone()[0]
    female_count = db.execute("SELECT COUNT(*) FROM students WHERE gender = ?", ("Female",)).fetchone()[0]
    recent = db.execute(
        "SELECT name, register_number, department FROM students ORDER BY id DESC LIMIT 5"
    ).fetchall()

    pending_requests = db.execute(
        "SELECT COUNT(*) FROM requests WHERE status = ?", ("Pending",)
    ).fetchone()[0]
    approved_requests = db.execute(
        "SELECT COUNT(*) FROM requests WHERE status = ?", ("Approved",)
    ).fetchone()[0]
    marks_entries = db.execute("SELECT COUNT(*) FROM marks").fetchone()[0]
    students_with_marks = db.execute(
        "SELECT COUNT(DISTINCT student_id) FROM marks"
    ).fetchone()[0]

    recent_requests = db.execute(
        """
        SELECT r.*, s.name AS student_name, s.register_number
        FROM requests r
        JOIN students s ON s.id = r.student_id
        ORDER BY r.id DESC
        LIMIT 5
        """
    ).fetchall()

    # Department-wise counts. These are calculated on every dashboard visit,
    # so the progress bars always reflect the current database contents.
    department_rows = db.execute(
        "SELECT department, COUNT(*) AS count FROM students "
        "GROUP BY department ORDER BY count DESC, department"
    ).fetchall()

    department_stats = []
    for row in department_rows:
        department_stats.append(
            {
                "department": row["department"],
                "count": row["count"],
                "percent": int(row["count"] * 100 / total) if total else 0,
            }
        )

    return render_template(
        "index.html",
        total=total,
        departments=departments,
        male_count=male_count,
        female_count=female_count,
        recent=recent,
        department_stats=department_stats,
        pending_requests=pending_requests,
        approved_requests=approved_requests,
        marks_entries=marks_entries,
        students_with_marks=students_with_marks,
        recent_requests=recent_requests,
    )


@app.route("/students")
@login_required
def students():
    """List all students, or only the ones matching the search box."""
    search = clean(request.args.get("q"))
    db = get_db()

    if search:
        like = "%" + search + "%"
        records = db.execute(
            "SELECT * FROM students WHERE name LIKE ? OR register_number LIKE ? ORDER BY id DESC",
            (like, like),
        ).fetchall()
    else:
        records = db.execute("SELECT * FROM students ORDER BY id DESC").fetchall()

    return render_template("students.html", students=records, search=search)


@app.route("/students/profile/<int:student_id>")
@login_required
def student_profile(student_id):
    """Show one student in an attractive profile card."""
    student = get_db().execute(
        "SELECT * FROM students WHERE id = ?", (student_id,)
    ).fetchone()

    if student is None:
        abort(404)

    # First letter of the first two words, e.g. "Ananya Sharma" -> "AS".
    parts = student["name"].split()
    initials = "".join(part[0] for part in parts[:2]).upper()

    mark_rows, mark_summary = marks_summary(student_id)
    student_requests = get_db().execute(
        "SELECT * FROM requests WHERE student_id = ? ORDER BY id DESC",
        (student_id,),
    ).fetchall()

    return render_template(
        "profile_student.html",
        student=student,
        initials=initials,
        marks=mark_rows,
        summary=mark_summary,
        requests=student_requests,
    )


@app.route("/students/export")
@login_required
def export_students():
    """Download all student records as a CSV file."""
    rows = get_db().execute(
        "SELECT name, register_number, department, year, email, phone, gender "
        "FROM students ORDER BY id"
    ).fetchall()

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["Name", "Register Number", "Department", "Year", "Email", "Phone", "Gender"])
    for row in rows:
        writer.writerow(
            [
                row["name"],
                row["register_number"],
                row["department"],
                row["year"],
                row["email"],
                row["phone"],
                row["gender"],
            ]
        )

    response = app.response_class(output.getvalue(), mimetype="text/csv")
    response.headers["Content-Disposition"] = 'attachment; filename="student_records.csv"'
    return response


@app.route("/students/add", methods=["GET", "POST"])
@login_required
def add_student():
    """Show the add form (GET) and save a new student (POST)."""
    if request.method == "POST":
        data, errors = validate_student(request.form)

        if errors:
            return render_template(
                "add_student.html",
                errors=errors,
                form=request.form,
                departments=DEPARTMENTS,
                genders=GENDERS,
            )

        get_db().execute(
            """
            INSERT INTO students (name, register_number, department, year, email, phone, gender)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                data["name"],
                data["register_number"],
                data["department"],
                data["year"],
                data["email"],
                data["phone"],
                data["gender"],
            ),
        )
        get_db().commit()
        flash("Student added successfully.", "success")
        return redirect(url_for("students"))

    return render_template(
        "add_student.html",
        errors=[],
        form={},
        departments=DEPARTMENTS,
        genders=GENDERS,
    )


@app.route("/students/edit/<int:student_id>", methods=["GET", "POST"])
@login_required
def edit_student(student_id):
    """Show the edit form (GET) and save changes (POST)."""
    db = get_db()
    student = db.execute("SELECT * FROM students WHERE id = ?", (student_id,)).fetchone()

    if student is None:
        abort(404)

    if request.method == "POST":
        data, errors = validate_student(request.form, exclude_id=student_id)

        if errors:
            return render_template(
                "edit_student.html",
                errors=errors,
                student=student,
                form=request.form,
                departments=DEPARTMENTS,
                genders=GENDERS,
            )

        db.execute(
            """
            UPDATE students
            SET name = ?, register_number = ?, department = ?, year = ?,
                email = ?, phone = ?, gender = ?
            WHERE id = ?
            """,
            (
                data["name"],
                data["register_number"],
                data["department"],
                data["year"],
                data["email"],
                data["phone"],
                data["gender"],
                student_id,
            ),
        )
        db.commit()
        flash("Student details updated successfully.", "success")
        return redirect(url_for("students"))

    return render_template(
        "edit_student.html",
        errors=[],
        student=student,
        form={},
        departments=DEPARTMENTS,
        genders=GENDERS,
    )


@app.route("/students/delete/<int:student_id>", methods=["POST"])
@login_required
def delete_student(student_id):
    """Delete a student after the in-app confirmation dialog."""
    db = get_db()
    student = db.execute("SELECT name FROM students WHERE id = ?", (student_id,)).fetchone()

    if student is None:
        abort(404)

    # Remove related rows first. This also works on older SQLite versions
    # where foreign-key cascades may not be enabled.
    db.execute("DELETE FROM marks WHERE student_id = ?", (student_id,))
    db.execute("DELETE FROM requests WHERE student_id = ?", (student_id,))
    db.execute("DELETE FROM students WHERE id = ?", (student_id,))
    db.commit()
    flash('Student "' + student["name"] + '" was deleted.', "success")
    return redirect(url_for("students"))


# ---------------------------------------------------------------------------
# Marks routes
# ---------------------------------------------------------------------------
@app.route("/marks")
@login_required
def marks():
    """Show all students with their overall marks summary."""
    search = clean(request.args.get("q"))
    db = get_db()

    query = """
        SELECT s.id, s.name, s.register_number, s.department, s.year,
               COUNT(m.id) AS subject_count,
               COALESCE(SUM(m.internal_marks + m.external_marks), 0) AS total_obtained
        FROM students s
        LEFT JOIN marks m ON m.student_id = s.id
    """
    params = []
    if search:
        like = "%" + search + "%"
        query += " WHERE s.name LIKE ? OR s.register_number LIKE ?"
        params = [like, like]
    query += " GROUP BY s.id ORDER BY s.name COLLATE NOCASE"

    rows = db.execute(query, params).fetchall()
    students = []
    for row in rows:
        item = dict(row)
        subject_count = item["subject_count"]
        item["percentage"] = (
            round(item["total_obtained"] / (subject_count * TOTAL_MAX) * 100, 1)
            if subject_count
            else 0
        )
        item["grade"] = grade_for(item["percentage"]) if subject_count else "-"
        students.append(item)

    overall = db.execute(
        "SELECT COUNT(*) AS entries, COUNT(DISTINCT student_id) AS student_count, "
        "AVG(internal_marks + external_marks) AS average FROM marks"
    ).fetchone()

    return render_template(
        "marks.html",
        students=students,
        search=search,
        total_entries=overall["entries"] or 0,
        total_students=overall["student_count"] or 0,
        average_marks=round(overall["average"], 1) if overall["average"] else 0,
        internal_max=INTERNAL_MAX,
        external_max=EXTERNAL_MAX,
        total_max=TOTAL_MAX,
    )


@app.route("/marks/export")
@login_required
def export_marks():
    """Download every subject mark as a CSV file."""
    rows = get_db().execute(
        """
        SELECT s.name, s.register_number, s.department, m.subject,
               m.internal_marks, m.external_marks
        FROM marks m
        JOIN students s ON s.id = m.student_id
        ORDER BY s.name COLLATE NOCASE, m.subject COLLATE NOCASE
        """
    ).fetchall()

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(
        [
            "Student Name",
            "Register Number",
            "Department",
            "Subject",
            "Internal (" + str(INTERNAL_MAX) + ")",
            "External (" + str(EXTERNAL_MAX) + ")",
            "Total (" + str(TOTAL_MAX) + ")",
            "Percentage",
            "Grade",
        ]
    )
    for row in rows:
        total = row["internal_marks"] + row["external_marks"]
        percentage = round(total / TOTAL_MAX * 100, 1)
        writer.writerow(
            [
                row["name"],
                row["register_number"],
                row["department"],
                row["subject"],
                row["internal_marks"],
                row["external_marks"],
                total,
                percentage,
                grade_for(percentage),
            ]
        )

    response = app.response_class(output.getvalue(), mimetype="text/csv")
    response.headers["Content-Disposition"] = 'attachment; filename="student_marks.csv"'
    return response


@app.route("/students/marks/<int:student_id>")
@login_required
def student_marks(student_id):
    """Show and manage all subject marks for one student."""
    db = get_db()
    student = db.execute(
        "SELECT * FROM students WHERE id = ?", (student_id,)
    ).fetchone()
    if student is None:
        abort(404)

    mark_rows, summary = marks_summary(student_id)

    return render_template(
        "student_marks.html",
        student=student,
        marks=mark_rows,
        summary=summary,
        errors=[],
        form={},
        subjects=SUBJECT_SUGGESTIONS,
        internal_max=INTERNAL_MAX,
        external_max=EXTERNAL_MAX,
        total_max=TOTAL_MAX,
    )


@app.route("/students/marks/<int:student_id>/add", methods=["POST"])
@login_required
def add_mark(student_id):
    """Save one subject's internal and external marks."""
    db = get_db()
    student = db.execute(
        "SELECT * FROM students WHERE id = ?", (student_id,)
    ).fetchone()
    if student is None:
        abort(404)

    data, errors = validate_mark(request.form, student_id)

    if errors:
        mark_rows, summary = marks_summary(student_id)
        return render_template(
            "student_marks.html",
            student=student,
            marks=mark_rows,
            summary=summary,
            errors=errors,
            form=request.form,
            subjects=SUBJECT_SUGGESTIONS,
            internal_max=INTERNAL_MAX,
            external_max=EXTERNAL_MAX,
            total_max=TOTAL_MAX,
        )

    db.execute(
        """
        INSERT INTO marks (student_id, subject, internal_marks, external_marks)
        VALUES (?, ?, ?, ?)
        """,
        (student_id, data["subject"], data["internal"], data["external"]),
    )
    db.commit()
    flash('Marks for "' + data["subject"] + '" added successfully.', "success")
    return redirect(url_for("student_marks", student_id=student_id))


@app.route(
    "/students/marks/<int:student_id>/edit/<int:mark_id>",
    methods=["GET", "POST"],
)
@login_required
def edit_mark(student_id, mark_id):
    """Edit one subject's marks."""
    db = get_db()
    student = db.execute(
        "SELECT * FROM students WHERE id = ?", (student_id,)
    ).fetchone()
    if student is None:
        abort(404)

    mark = db.execute(
        "SELECT * FROM marks WHERE id = ? AND student_id = ?",
        (mark_id, student_id),
    ).fetchone()
    if mark is None:
        abort(404)

    if request.method == "POST":
        data, errors = validate_mark(request.form, student_id, exclude_id=mark_id)

        if errors:
            return render_template(
                "edit_mark.html",
                student=student,
                mark=mark,
                errors=errors,
                form=request.form,
                subjects=SUBJECT_SUGGESTIONS,
                internal_max=INTERNAL_MAX,
                external_max=EXTERNAL_MAX,
                total_max=TOTAL_MAX,
            )

        db.execute(
            """
            UPDATE marks
            SET subject = ?, internal_marks = ?, external_marks = ?
            WHERE id = ? AND student_id = ?
            """,
            (
                data["subject"],
                data["internal"],
                data["external"],
                mark_id,
                student_id,
            ),
        )
        db.commit()
        flash('Marks for "' + data["subject"] + '" updated successfully.', "success")
        return redirect(url_for("student_marks", student_id=student_id))

    return render_template(
        "edit_mark.html",
        student=student,
        mark=mark,
        errors=[],
        form={},
        subjects=SUBJECT_SUGGESTIONS,
        internal_max=INTERNAL_MAX,
        external_max=EXTERNAL_MAX,
        total_max=TOTAL_MAX,
    )


@app.route(
    "/students/marks/<int:student_id>/delete/<int:mark_id>",
    methods=["POST"],
)
@login_required
def delete_mark(student_id, mark_id):
    """Delete one subject's marks."""
    db = get_db()
    mark = db.execute(
        "SELECT subject FROM marks WHERE id = ? AND student_id = ?",
        (mark_id, student_id),
    ).fetchone()
    if mark is None:
        abort(404)

    db.execute(
        "DELETE FROM marks WHERE id = ? AND student_id = ?", (mark_id, student_id)
    )
    db.commit()
    flash('Marks for "' + mark["subject"] + '" were deleted.', "success")
    return redirect(url_for("student_marks", student_id=student_id))


# ---------------------------------------------------------------------------
# Leave / On-Duty request routes
# ---------------------------------------------------------------------------
def render_request_page(request_type):
    """Shared list page for Leave and On-Duty requests."""
    db = get_db()
    search = clean(request.args.get("q"))
    status = clean(request.args.get("status"))

    query = """
        SELECT r.*, s.name AS student_name, s.register_number, s.department
        FROM requests r
        JOIN students s ON s.id = r.student_id
        WHERE r.request_type = ?
    """
    params = [request_type]

    if status in REQUEST_STATUSES:
        query += " AND r.status = ?"
        params.append(status)

    if search:
        like = "%" + search + "%"
        query += " AND (s.name LIKE ? OR s.register_number LIKE ?)"
        params.extend([like, like])

    query += """
        ORDER BY CASE r.status
                    WHEN 'Pending' THEN 0
                    WHEN 'Approved' THEN 1
                    ELSE 2
                 END,
                 r.from_date DESC, r.id DESC
    """

    request_rows = db.execute(query, params).fetchall()

    counts = {status_name: 0 for status_name in REQUEST_STATUSES}
    for row in db.execute(
        "SELECT status, COUNT(*) AS count FROM requests "
        "WHERE request_type = ? GROUP BY status",
        (request_type,),
    ).fetchall():
        counts[row["status"]] = row["count"]

    return render_template(
        "requests.html",
        requests=request_rows,
        request_type=request_type,
        search=search,
        status_filter=status,
        statuses=REQUEST_STATUSES,
        counts=counts,
    )


@app.route("/requests/leave")
@login_required
def leave_requests():
    """Show all leave requests."""
    return render_request_page("Leave")


@app.route("/requests/on-duty")
@login_required
def on_duty_requests():
    """Show all on-duty requests."""
    return render_request_page("On Duty")


@app.route("/requests/add", methods=["GET", "POST"])
@login_required
def add_request():
    """Add a leave or on-duty request for a student."""
    db = get_db()
    request_type = (
        clean(request.args.get("type"))
        or clean(request.form.get("request_type"))
        or "Leave"
    )
    if request_type not in REQUEST_TYPES:
        request_type = "Leave"

    students = db.execute(
        "SELECT id, name, register_number, department "
        "FROM students ORDER BY name COLLATE NOCASE"
    ).fetchall()

    if request.method == "POST":
        data, errors = validate_request(request.form)
        selected_type = (
            data["request_type"]
            if data["request_type"] in REQUEST_TYPES
            else request_type
        )

        if errors:
            return render_template(
                "add_request.html",
                errors=errors,
                form=request.form,
                students=students,
                request_types=REQUEST_TYPES,
                request_type=selected_type,
            )

        db.execute(
            """
            INSERT INTO requests
                (student_id, request_type, from_date, to_date, reason)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                data["student_id"],
                data["request_type"],
                data["from_date"],
                data["to_date"],
                data["reason"],
            ),
        )
        db.commit()

        student = db.execute(
            "SELECT name FROM students WHERE id = ?", (data["student_id"],)
        ).fetchone()
        student_name = student["name"] if student else "the student"
        flash(
            data["request_type"] + " request added for " + student_name + ".",
            "success",
        )
        return redirect(url_for(request_list_endpoint(data["request_type"])))

    return render_template(
        "add_request.html",
        errors=[],
        form={"request_type": request_type},
        students=students,
        request_types=REQUEST_TYPES,
        request_type=request_type,
    )


def decide_request(request_id, status):
    """Approve or reject one request and save the admin remark."""
    db = get_db()
    row = db.execute(
        "SELECT request_type FROM requests WHERE id = ?", (request_id,)
    ).fetchone()
    if row is None:
        abort(404)

    list_endpoint = request_list_endpoint(row["request_type"])
    remark = clean(request.form.get("admin_remark"))

    if len(remark) > 300:
        flash("Admin remark must be 300 characters or fewer.", "error")
        return redirect(url_for(list_endpoint))

    db.execute(
        "UPDATE requests SET status = ?, admin_remark = ? WHERE id = ?",
        (status, remark, request_id),
    )
    db.commit()
    flash("Request " + status.lower() + " successfully.", "success")
    return redirect(url_for(list_endpoint))


@app.route("/requests/<int:request_id>/approve", methods=["POST"])
@login_required
def approve_request(request_id):
    """Approve a leave/on-duty request."""
    return decide_request(request_id, "Approved")


@app.route("/requests/<int:request_id>/reject", methods=["POST"])
@login_required
def reject_request(request_id):
    """Reject a leave/on-duty request."""
    return decide_request(request_id, "Rejected")


@app.route("/requests/<int:request_id>/delete", methods=["POST"])
@login_required
def delete_request(request_id):
    """Delete a leave/on-duty request."""
    db = get_db()
    row = db.execute(
        "SELECT request_type, student_id FROM requests WHERE id = ?", (request_id,)
    ).fetchone()
    if row is None:
        abort(404)

    db.execute("DELETE FROM requests WHERE id = ?", (request_id,))
    db.commit()
    flash("Request deleted.", "success")
    return redirect(url_for(request_list_endpoint(row["request_type"])))


@app.route("/requests/export")
@login_required
def export_requests():
    """Download leave/on-duty requests as a CSV file."""
    request_type = clean(request.args.get("type"))
    db = get_db()

    query = """
        SELECT s.name, s.register_number, s.department, r.request_type,
               r.from_date, r.to_date, r.reason, r.status, r.admin_remark,
               r.created_at
        FROM requests r
        JOIN students s ON s.id = r.student_id
    """
    params = []
    if request_type in REQUEST_TYPES:
        query += " WHERE r.request_type = ?"
        params.append(request_type)
    query += " ORDER BY r.id"

    rows = db.execute(query, params).fetchall()

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(
        [
            "Student Name",
            "Register Number",
            "Department",
            "Request Type",
            "From Date",
            "To Date",
            "Reason",
            "Status",
            "Admin Remark",
            "Created At",
        ]
    )
    for row in rows:
        writer.writerow(
            [
                row["name"],
                row["register_number"],
                row["department"],
                row["request_type"],
                row["from_date"],
                row["to_date"],
                row["reason"],
                row["status"],
                row["admin_remark"],
                row["created_at"],
            ]
        )

    if request_type == "Leave":
        filename = "leave_requests.csv"
    elif request_type == "On Duty":
        filename = "on_duty_requests.csv"
    else:
        filename = "all_requests.csv"

    response = app.response_class(output.getvalue(), mimetype="text/csv")
    response.headers["Content-Disposition"] = 'attachment; filename="' + filename + '"'
    return response


@app.errorhandler(404)
def not_found(error):
    """Friendly page when a record or link does not exist."""
    return (
        """
        <!doctype html>
        <html lang="en">
        <head>
          <meta charset="utf-8">
          <meta name="viewport" content="width=device-width, initial-scale=1">
          <title>Not found | SRMS</title>
          <script>
            var savedTheme = localStorage.getItem("srms-theme");
            if (savedTheme === "dark") {
              document.documentElement.setAttribute("data-theme", "dark");
            }
          </script>
          <link rel="stylesheet" href="/static/style.css">
        </head>
        <body>
          <main class="main-content" style="max-width:620px;margin:70px auto">
            <div class="card" style="text-align:center">
              <h1 style="color:var(--blue-deep)">404 - Record not found</h1>
              <p class="muted-text">The record you are looking for does not exist or was already deleted.</p>
              <p><a class="btn btn-secondary" href="/">Back to Dashboard</a>
                 <a class="btn btn-primary" href="/students">View Students</a></p>
              <p><a class="btn btn-secondary" href="/marks">Marks</a>
                 <a class="btn btn-secondary" href="/requests/leave">Leave Requests</a>
                 <a class="btn btn-secondary" href="/requests/on-duty">On-Duty Requests</a></p>
            </div>
          </main>
        </body></html>
        """,
        404,
    )


if __name__ == "__main__":
    # debug=True restarts the server automatically when you edit a file.
    # Port 5001 avoids a clash with other local tools that use 5000.
    app.run(debug=True, port=5001)
