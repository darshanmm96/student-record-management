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
from functools import wraps

from flask import Flask, abort, flash, g, redirect, render_template, request, session, url_for

app = Flask(__name__)

# Flask uses the secret key to store flash messages in the browser session.
# For a college demo a simple key is fine. Change it before real deployment.
app.config["SECRET_KEY"] = "student-record-demo-secret-key"

# Simple demo login. For a real college system you would store users in a
# database and hash passwords. This keeps the project beginner-friendly.
ADMIN_USERNAME = "admin"
ADMIN_PASSWORD = "admin123"

# database.db is the student_records SQLite database for this project.
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATABASE = os.path.join(BASE_DIR, "database.db")

# Simple lists used by the form drop-downs and by server-side validation.
DEPARTMENTS = ["CSE", "ECE", "EEE", "MECH", "CIVIL", "IT", "Other"]
GENDERS = ["Male", "Female", "Other"]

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
    return g.db


@app.teardown_appcontext
def close_db(error=None):
    """Close the connection when the request is finished."""
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    """Create the students table on first run (safe to call many times)."""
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
        db.commit()


init_db()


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
    session.clear()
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

    return render_template("profile_student.html", student=student, initials=initials)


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

    db.execute("DELETE FROM students WHERE id = ?", (student_id,))
    db.commit()
    flash('Student "' + student["name"] + '" was deleted.', "success")
    return redirect(url_for("students"))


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
              <p class="muted-text">The student you are looking for does not exist or was already deleted.</p>
              <p><a class="btn btn-secondary" href="/">Back to Dashboard</a>
                 <a class="btn btn-primary" href="/students">View Students</a></p>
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
