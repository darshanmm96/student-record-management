# Student Record Management System

A simple, beginner-friendly web project to manage student records using **Flask** and **SQLite**. It includes login, full CRUD operations, search, a student profile card, dashboard statistics, CSV export, print support, dark mode, and toast notifications.

**GitHub repository:** https://github.com/darshanmm96/student-record-management

---

## Features

- **Login page** — demo account, all pages protected
- **Dashboard** — total students and department-wise progress bars
- **Add / View / Edit / Delete** student records
- **Search** by student name or register number
- **Profile card** with initials avatar and all student details
- **Validation** for name, email, phone and year
- **Duplicate register number prevention** using SQLite `UNIQUE`
- **CSV export** and **print records** button
- **Dark mode** saved in the browser (`localStorage`)
- **Toast notifications** and a delete confirmation modal
- **Responsive** blue/white sidebar design

---

## Tech stack

| Layer | Technology |
|---|---|
| Backend | Python 3, Flask 3.1.0 |
| Database | SQLite 3 (`database.db`) |
| Frontend | HTML5, CSS3, JavaScript |

No React, Node.js, MongoDB or AI/ML is used.

---

## Project structure

```text
student-record-management/
├── app.py                  # Flask routes, validation, login and database code
├── database.db             # SQLite database (created automatically)
├── requirements.txt        # Python dependency (Flask)
├── .gitignore              # Ignores __pycache__ and .pyc files
├── templates/
│   ├── index.html          # Dashboard with statistics
│   ├── students.html       # Student table, search, export, print, delete modal
│   ├── add_student.html    # Add student form
│   ├── edit_student.html   # Edit student form
│   ├── profile_student.html# Student profile card
│   └── login.html          # Login page
└── static/
    ├── style.css           # All styling, dark theme, print styles
    └── script.js           # Theme toggle, toasts, modal, print/export helpers
```

---

## Run the project (Windows CMD)

Open **Command Prompt** and run:

```cmd
cd C:\Users\Asus\student-record-management
python app.py
```

Then open this address in your browser:

```text
http://127.0.0.1:5001
```

### Login credentials

```text
Username: admin
Password: admin123
```

> **Why port 5001?** Port 5000 is often used by other local tools. This project runs on **5001** so it works without conflicts.

### On a fresh computer

Install Flask once before running:

```cmd
pip install -r requirements.txt
```

To stop the server, press **Ctrl + C** in the CMD window.

---

## Sample records

The database already contains four demo students:

| Register No. | Name | Department | Year |
|---|---|---|---|
| 2024CSE101 | Aarav Patel | CSE | 1 |
| 2023ECE102 | Diya Nair | ECE | 2 |
| 2022MECH103 | Kabir Khan | MECH | 3 |
| 2021IT104 | Meera Iyer | IT | 4 |

---

## How to test every feature

1. Open `http://127.0.0.1:5001` — you should be redirected to **login**.
2. Try a wrong password — a red error toast appears.
3. Log in with `admin` / `admin123` — dashboard opens with a success toast.
4. Check the dashboard cards and **department progress bars**.
5. Click **Add Student** — fill the form and save. Try an invalid email or a duplicate register number to see validation.
6. Click **View Students** — use the **search** box for a name or register number.
7. Click a student name — the **profile card** opens with an initials avatar.
8. Click **Edit** on a student — change details and save.
9. Click **Delete** — confirm in the modal and verify the row is removed.
10. Click **Download CSV** — a `.csv` file downloads.
11. Click **Print Records** — the browser print dialog opens.
12. Click the **Dark mode** button — refresh the page to confirm the theme is saved.
13. Click **Logout (admin)** — you return to the login page, and direct URLs redirect back to login.

---

## Database

`database.db` is a SQLite file. The `students` table is created automatically by `init_db()` in `app.py` with these columns:

```text
id, name, register_number, department, year, email, phone, gender
```

`register_number` is `UNIQUE`, so two students cannot have the same number. All SQL queries use parameters (`?`) instead of string formatting, which protects against SQL injection.

---

## Security note

This is a **demo project**. The login credentials and `SECRET_KEY` are written directly in `app.py` to keep it easy to understand. For a real college system, store users in the database, hash passwords, and replace the secret key.

---

## Viva explanation (short)

- **Flask** handles URLs (routes), forms, sessions and rendering HTML templates.
- **SQLite** stores student records in a single file, `database.db`.
- `render_template()` connects Python data to HTML pages.
- `flash()` messages are converted into toast notifications by `script.js`.
- **Parameterized queries** and a `UNIQUE` register number keep the data safe and clean.
- **localStorage** remembers the chosen theme without a database.
- The delete form still uses **POST**; the modal is only a confirmation step.

---

## GitHub

```text
git clone https://github.com/darshanmm96/student-record-management.git
cd student-record-management
pip install -r requirements.txt
python app.py
```
