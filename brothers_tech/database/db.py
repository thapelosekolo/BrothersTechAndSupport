import sqlite3, os, hashlib
from datetime import datetime

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
DB_PATH = os.path.join(BASE_DIR, 'bts.db')

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    first_name TEXT NOT NULL,
    last_name  TEXT NOT NULL,
    email      TEXT UNIQUE NOT NULL,
    phone      TEXT,
    password_hash TEXT NOT NULL,

    role       TEXT DEFAULT 'client',
    is_active  INTEGER DEFAULT 1,   

    email_verified INTEGER DEFAULT 0,
    verify_token   TEXT,
    reset_token    TEXT,
    reset_expires  TEXT,

    avatar     TEXT,
    created_at TEXT
);

CREATE TABLE IF NOT EXISTS services (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT NOT NULL,
    description TEXT,
    price_from  TEXT,
    icon        TEXT DEFAULT '🔧',
    active      INTEGER DEFAULT 1,
    sort_order  INTEGER DEFAULT 0
);

CREATE TABLE IF NOT EXISTS service_requests (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    ticket_no        TEXT UNIQUE NOT NULL,
    user_id          INTEGER REFERENCES users(id),
    service_id       INTEGER REFERENCES services(id),
    device_type      TEXT,
    issue_description TEXT,
    urgency          TEXT DEFAULT 'Normal',
    status           TEXT DEFAULT 'Pending',
    assigned_to      INTEGER REFERENCES users(id),
    created_at       TEXT,
    updated_at       TEXT
);

CREATE TABLE IF NOT EXISTS job_notes (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    request_id INTEGER REFERENCES service_requests(id),
    user_id    INTEGER REFERENCES users(id),
    note       TEXT,
    created_at TEXT
);

CREATE TABLE IF NOT EXISTS invoices (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    request_id  INTEGER REFERENCES service_requests(id),
    user_id     INTEGER REFERENCES users(id),
    amount      REAL,
    description TEXT,
    paid        INTEGER DEFAULT 0,
    created_at  TEXT
);

CREATE TABLE IF NOT EXISTS notifications (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id    INTEGER REFERENCES users(id),
    title      TEXT,
    body       TEXT,
    is_read    INTEGER DEFAULT 0,
    created_at TEXT
);

CREATE TABLE IF NOT EXISTS testimonials (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id    INTEGER REFERENCES users(id),
    rating     INTEGER DEFAULT 5,
    message    TEXT,
    approved   INTEGER DEFAULT 0,
    created_at TEXT
);

CREATE TABLE IF NOT EXISTS contact_messages (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    name       TEXT,
    email      TEXT,
    phone      TEXT,
    subject    TEXT,
    message    TEXT,
    is_read    INTEGER DEFAULT 0,
    created_at TEXT
);

CREATE TABLE IF NOT EXISTS faqs (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    question   TEXT,
    answer     TEXT,
    sort_order INTEGER DEFAULT 0
);
"""

def hash_pw(pw):
    return hashlib.sha256(pw.encode()).hexdigest()

SEED = [
    # users
    ("INSERT OR IGNORE INTO users(first_name,last_name,email,phone,password_hash,role,email_verified,created_at) VALUES(?,?,?,?,?,?,?,?)",
     ('Admin', 'BTS', 'admin@brotherstech.co.ls', '58527094', hash_pw('Admin@123'), 'admin', 1, datetime.now().isoformat())),
    ("INSERT OR IGNORE INTO users(first_name,last_name,email,phone,password_hash,role,email_verified,created_at) VALUES(?,?,?,?,?,?,?,?)",
     ('Thapelo', 'Sekolo', 'Thapelosekolo@gmail.com', '58527094', hash_pw('Staff@123'), 'staff', 1, datetime.now().isoformat())),
    ("INSERT OR IGNORE INTO users(first_name,last_name,email,phone,password_hash,role,email_verified,created_at) VALUES(?,?,?,?,?,?,?,?)",
     ('Demo', 'Client', 'client@demo.com', '55001234', hash_pw('Client@123'), 'client', 1, datetime.now().isoformat())),

    # services
    ("INSERT OR IGNORE INTO services(name,description,price_from,icon,active,sort_order) VALUES(?,?,?,?,?,?)",
     ('PC & Laptop Repair', 'Hardware diagnostics, motherboard repair, screen replacement, keyboard, fan cleaning and full system overhaul.', 'M150', '💻', 1, 1)),
    ("INSERT OR IGNORE INTO services(name,description,price_from,icon,active,sort_order) VALUES(?,?,?,?,?,?)",
     ('Phone Repair', 'Screen replacement, battery, charging port, water damage recovery for all major brands.', 'M100', '📱', 1, 2)),
    ("INSERT OR IGNORE INTO services(name,description,price_from,icon,active,sort_order) VALUES(?,?,?,?,?,?)",
     ('Software Installation & Activation', 'Windows, Office, Adobe, AutoCAD and any professional software — genuine keys included.', 'M80', '⚙️', 1, 3)),
    ("INSERT OR IGNORE INTO services(name,description,price_from,icon,active,sort_order) VALUES(?,?,?,?,?,?)",
     ('Virus Removal', 'Deep scan, malware cleanup, ransomware recovery, security hardening and real-time protection setup.', 'M120', '🛡️', 1, 4)),
    ("INSERT OR IGNORE INTO services(name,description,price_from,icon,active,sort_order) VALUES(?,?,?,?,?,?)",
     ('Data Backup & Recovery', 'Recover lost data from hard drives, USB, SD cards. Set up automated cloud and local backups.', 'M200', '💾', 1, 5)),
    ("INSERT OR IGNORE INTO services(name,description,price_from,icon,active,sort_order) VALUES(?,?,?,?,?,?)",
     ('CCTV Installation', 'IP cameras, DVR/NVR setup, remote viewing, night vision, full security system design.', 'M500', '📷', 1, 6)),
    ("INSERT OR IGNORE INTO services(name,description,price_from,icon,active,sort_order) VALUES(?,?,?,?,?,?)",
     ('Networking & WiFi', 'Router setup, WiFi range extension, LAN cabling, fibre configuration, network security.', 'M180', '📡', 1, 7)),
    ("INSERT OR IGNORE INTO services(name,description,price_from,icon,active,sort_order) VALUES(?,?,?,?,?,?)",
     ('IT Consulting', 'Business IT planning, hardware procurement advice, system audits and tech support contracts.', 'M300', '🧠', 1, 8)),

    # FAQs
    ("INSERT OR IGNORE INTO faqs(question,answer,sort_order) VALUES(?,?,?)",
     ('How long does a typical repair take?', 'Most repairs are completed within 24–48 hours. Complex issues like motherboard repairs or data recovery may take 3–5 business days. We always keep you updated via SMS/email.', 1)),
    ("INSERT OR IGNORE INTO faqs(question,answer,sort_order) VALUES(?,?,?)",
     ('Do you offer a warranty on repairs?', 'Yes! All hardware repairs come with a 30-day warranty. Software installations carry a 14-day support guarantee. CCTV systems have a 6-month installation warranty.', 2)),
    ("INSERT OR IGNORE INTO faqs(question,answer,sort_order) VALUES(?,?,?)",
     ('Can you come to my home or office?', 'Absolutely. We offer on-site services across Maseru and surrounding areas. A travel fee may apply for locations outside our primary service zone.', 3)),
    ("INSERT OR IGNORE INTO faqs(question,answer,sort_order) VALUES(?,?,?)",
     ('How do I track my repair?', 'After submitting a request, you receive a unique ticket number. Log in to your dashboard anytime to view real-time status updates and technician notes.', 4)),
    ("INSERT OR IGNORE INTO faqs(question,answer,sort_order) VALUES(?,?,?)",
     ('What payment methods do you accept?', 'We accept cash, EFT bank transfer, and mobile money (M-Pesa, eWallet). Payment is typically due on collection or completion of on-site work.', 5)),
    ("INSERT OR IGNORE INTO faqs(question,answer,sort_order) VALUES(?,?,?)",
     ('Is my data safe during repairs?', 'Your data privacy is paramount. We never access personal files without consent. For sensitive repairs, we offer a "data sealed" service where your drive is not accessed.', 6)),

    # Testimonials (pre-approved)
    ("INSERT OR IGNORE INTO testimonials(user_id,rating,message,approved,created_at) VALUES(?,?,?,?,?)",
     (3, 5, 'Brothers Tech fixed my laptop in under 2 hours. Professional, fast and very affordable. Highly recommend!', 1, datetime.now().isoformat())),
]

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute('PRAGMA foreign_keys = ON')
    return conn

def init_db():
    if not getattr(init_db, '_done', False):
        conn = get_db()
        conn.executescript(SCHEMA)
        conn.commit()
        conn.close()
        init_db._done = True
