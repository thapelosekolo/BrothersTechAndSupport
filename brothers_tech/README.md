# Brothers Tech & Security — Full Service Management System

A professional IT service management platform built with Python Flask + SQLite.

## 🚀 Quick Start (3 steps)

### Step 1 — Unzip & enter folder
```bash
unzip brothers_tech.zip
cd brothers_tech
```

### Step 2 — Create virtual environment & install
```bash
python3 -m venv venv
source venv/bin/activate       # Linux/macOS
# venv\Scripts\activate        # Windows
pip install -r requirements.txt
```

### Step 3 — Run
```bash
python app.py
```

Open: **http://localhost:5000**

---

## 🔑 Demo Login Credentials

| Role | Email | Password |
|------|-------|----------|
| Admin | admin@brotherstech.co.ls | Admin@123 |
| Staff (Thapelo) | Thapelosekolo@gmail.com | Staff@123 |
| Client | client@demo.com | Client@123 |

---

## 📧 Email Setup (Password Reset)

Edit `app.py` lines 18–19:
```python
MAIL_USERNAME = 'Thapelosekolo@gmail.com'
MAIL_PASSWORD = 'your_gmail_app_password'
```

To get a Gmail App Password:
1. Go to myaccount.google.com → Security
2. Enable 2-Step Verification
3. Go to "App passwords" → Create one for "Mail"
4. Paste that 16-character password in app.py

Without this, the system works fully — email just silently skips.

---

## 🗂️ Features

### Public Website
- ✅ Home page with hero, services, stats, testimonials, FAQ, CTA
- ✅ About Us — 5 brothers, mission, vision, values
- ✅ Services page — all 8 services with descriptions & prices
- ✅ Contact page — form sends email to Thapelosekolo@gmail.com
- ✅ FAQ accordion
- ✅ Testimonials / Reviews page

### Authentication
- ✅ Register with email confirmation
- ✅ Login / Logout
- ✅ Password reset via email with 6-digit code
- ✅ Role-based access (admin / staff / client)

### Client Dashboard
- ✅ Submit service requests (with ticket number)
- ✅ Track real-time status (Pending → In Progress → Completed)
- ✅ View invoices
- ✅ Notifications
- ✅ Leave reviews

### Staff Dashboard
- ✅ View assigned jobs
- ✅ Update job status
- ✅ Add technician notes

### Admin Dashboard
- ✅ Full analytics (users, requests, revenue, pending count)
- ✅ Manage all service requests (assign, update, note, invoice)
- ✅ Manage users (change roles, delete)
- ✅ Manage services (add, toggle, delete)
- ✅ View & reply to contact messages
- ✅ Approve / reject reviews
- ✅ Invoice management with paid/unpaid tracking

---

## 📁 Project Structure
```
brothers_tech/
├── app.py                    # All routes & logic
├── requirements.txt
├── bts.db                    # SQLite (auto-created on first run)
├── database/
│   └── db.py                 # Schema, seed data, connection
├── templates/
│   ├── base.html             # Navbar + footer layout
│   ├── public/               # Home, About, Services, Contact, FAQ, Reviews
│   ├── auth/                 # Login, Register, Forgot/Reset Password
│   ├── client/               # Dashboard, Request, View Request, Review
│   ├── staff/                # Dashboard, Job Detail
│   └── admin/                # Dashboard, Requests, Users, Services,
│                             #   Messages, Reviews, Invoices
└── static/
    ├── css/main.css          # Full dark cyber-industrial theme
    └── js/main.js            # Animations, FAQ, typing effect, counters
```

## 💡 Notes
- Delete `bts.db` to reset all data and reseed
- The app auto-creates the database on first launch
- Contact form emails go to Thapelosekolo@gmail.com
