# Student Record Management System

A simple, beginner-friendly web project to manage student records, subject marks, leave requests and on-duty approvals using **Flask** and **SQLite**. It includes login, full CRUD operations, search, profile cards, dashboard statistics, CSV export, print support, dark mode, and toast notifications.

**GitHub repository:** https://github.com/darshanmm96/student-record-management

---

## Features

- **Login page** — demo account, all pages protected
- **Automatic logout** after 5 minutes without activity (configurable in `app.py`)
- **Dashboard** — total students and department-wise progress bars
- **Add / View / Edit / Delete** student records
- **Search** by student name or register number
- **Profile card** with initials avatar, marks summary and request history
- **Subject-wise marks** — internal out of 25, external out of 75, total out of 100
- **Automatic total, percentage and grade** for every subject and overall
- **Leave and On-Duty requests** — add, search, filter, approve or reject with a remark
- **Dashboard request and marks cards** plus recent request list
- **Validation** for students, marks and request dates
- **Duplicate register number prevention** using SQLite `UNIQUE`
- **Duplicate subject prevention** for each student
- **CSV export** for students, marks and requests, plus **print** buttons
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
│   ├── _sidebar.html       # Shared sidebar menu used by every page
│   ├── index.html          # Dashboard with statistics and recent requests
│   ├── students.html       # Student table, search, export, print, delete modal
│   ├── add_student.html    # Add student form
│   ├── edit_student.html   # Edit student form
│   ├── profile_student.html# Student profile card, marks and requests
│   ├── marks.html          # All students marks overview
│   ├── student_marks.html  # Add and manage marks for one student
│   ├── edit_mark.html      # Edit one subject mark
│   ├── requests.html       # Leave / On-Duty list with approve and reject
│   ├── add_request.html    # Add a leave or on-duty request
│   └── login.html          # Login page
└── static/
    ├── style.css           # All styling, dark theme, print styles
    └── script.js           # Theme, toasts, modal, print/export and auto-logout helpers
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

> **Automatic logout:** the admin is signed out after **5 minutes without activity**, or when the browser is closed. Change `IDLE_TIMEOUT_MINUTES` near the top of `app.py` to use a different timeout.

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
12. Click **Marks** — open any student and add subject marks. Try internal above 25, external above 75 or a duplicate subject to see validation.
13. Check the automatic **total, percentage and grade** on the marks page and the student profile.
14. Use **Download Marks CSV** on the marks overview page.
15. Open **Leave Requests** or **On-Duty Requests** — click **Add** to create a request, then use search/status filters.
16. Type an optional remark and click **Approve** or **Reject**. Try a request where the to date is earlier than the from date to see validation.
17. Use **Download CSV** on a request page and check the status and remark columns.
18. Click the **Dark mode** button — refresh the page to confirm the theme is saved.
19. Click **Logout (admin)** — you return to the login page, and direct URLs redirect back to login.
20. Leave a page idle for 5 minutes — the admin is logged out automatically and the login page shows an inactivity message.

---

## Database

`database.db` is a SQLite file. `init_db()` in `app.py` creates these tables automatically on first run:

```text
students: id, name, register_number, department, year, email, phone, gender
marks: id, student_id, subject, internal_marks, external_marks
requests: id, student_id, request_type, from_date, to_date, reason,
          status, admin_remark, created_at
```

`register_number` is `UNIQUE`, so two students cannot have the same number. `marks` has `UNIQUE(student_id, subject)`, so the same subject cannot be entered twice for one student. Marks and requests use foreign keys with `ON DELETE CASCADE`, and deleting a student also removes their related rows explicitly.

Grade scale: **A+ 90%+, A 80%+, B+ 70%+, B 60%+, C 50%+, D 40%+, F below 40%**. All SQL queries use parameters (`?`) instead of string formatting, which protects against SQL injection.

---

## Security note

This is a **demo project**. The login credentials and `SECRET_KEY` are written directly in `app.py` to keep it easy to understand. For a real college system, store users in the database, hash passwords, and replace the secret key.

---

## Viva explanation (short)

- **Flask** handles URLs (routes), forms, sessions and rendering HTML templates.
- **SQLite** stores student records in a single file, `database.db`.
- `render_template()` connects Python data to HTML pages.
- `flash()` messages are converted into toast notifications by `script.js`.
- **Parameterized queries** and `UNIQUE` constraints keep the data safe and clean.
- Marks totals and grades are calculated in Python from internal (25) and external (75) marks.
- One `requests` table stores both Leave and On Duty, using `request_type` and `status`.
- **localStorage** remembers the chosen theme without a database.
- Delete, approve and reject actions still use **POST**; the modal is only a confirmation step.

---

## GitHub

```text
git clone https://github.com/darshanmm96/student-record-management.git
cd student-record-management
pip install -r requirements.txt
python app.py
```
