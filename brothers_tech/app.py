"""
Brothers Tech & Security — Full Service Management System
Flask + SQLite (no external deps beyond Flask itself)
"""
from flask import (Flask, render_template, request, redirect, url_for,
                   flash, session, g, jsonify, abort)
from database.db import init_db, get_db
from datetime import datetime, timedelta
import hashlib, secrets, smtplib, sqlite3, os, re
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from functools import wraps

app = Flask(__name__)
app.secret_key = 'bts_super_secret_key_2024_brothers_tech'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16 MB

# ── Email config ─────────────────────────────────────────────────────────────
MAIL_SERVER   = 'smtp.gmail.com'
MAIL_PORT     = 587
MAIL_USERNAME = 'thapelosekolo@gmail.com'
MAIL_PASSWORD = 'vrrnuwxpbvubkfji'   # set real App Password
COMPANY_NAME  = 'Brothers Tech & Support'
COMPANY_PHONE = '58527094'
COMPANY_EMAIL = 'thapelosekolo@gmail.com'

# ── Helpers ───────────────────────────────────────────────────────────────────
def hash_password(pw):
    return hashlib.sha256(pw.encode()).hexdigest()

def send_email(to, subject, html_body):
    """Send email via Gmail SMTP. Silent-fail in dev if creds not set."""
    try:
        msg = MIMEMultipart('alternative')
        msg['Subject'] = subject
        msg['From']    = f'{COMPANY_NAME} <{MAIL_USERNAME}>'
        msg['To']      = to
        msg.attach(MIMEText(html_body, 'html'))
        with smtplib.SMTP(MAIL_SERVER, MAIL_PORT, timeout=10) as s:
            s.starttls()
            s.login(MAIL_USERNAME, MAIL_PASSWORD)
            s.send_message(msg)
        return True
    except Exception as e:
        print(f'[MAIL] {e}')
        return False

# ── Auth decorators ───────────────────────────────────────────────────────────
def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please log in to continue.', 'warning')
            return redirect(url_for('login', next=request.url))
        return f(*args, **kwargs)
    return decorated

def role_required(*roles):
    def decorator(f):
        @wraps(f)
        def decorated(*args, **kwargs):
            if 'user_id' not in session:
                return redirect(url_for('login'))
            if session.get('role') not in roles:
                flash('Access denied.', 'danger')
                return redirect(url_for('index'))
            return f(*args, **kwargs)
        return decorated
    return decorator

@app.before_request
def load_user():
    g.user = None
    if 'user_id' in session:
        db = get_db()
        g.user = db.execute('SELECT * FROM users WHERE id=?',
                             (session['user_id'],)).fetchone()
        db.close()

@app.context_processor
def inject_globals():
    db = get_db()
    notif_count = 0
    if g.user:
        notif_count = db.execute(
            'SELECT COUNT(*) FROM notifications WHERE user_id=? AND is_read=0',
            (g.user['id'],)).fetchone()[0]
    db.close()
    return dict(current_user=g.user, notif_count=notif_count,
                company_name=COMPANY_NAME, company_phone=COMPANY_PHONE,
                company_email=COMPANY_EMAIL)

# ═══════════════════════════════════════════════════════════════════════
# PUBLIC PAGES
# ═══════════════════════════════════════════════════════════════════════
@app.route('/')
def index():
    db = get_db()
    testimonials = db.execute(
        'SELECT t.*, u.first_name, u.last_name FROM testimonials t '
        'JOIN users u ON t.user_id=u.id WHERE t.approved=1 '
        'ORDER BY t.created_at DESC LIMIT 6').fetchall()
    faqs = db.execute('SELECT * FROM faqs ORDER BY sort_order').fetchall()
    services = db.execute('SELECT * FROM services WHERE active=1 ORDER BY sort_order').fetchall()
    stats = {
        'jobs_done':  db.execute("SELECT COUNT(*) FROM service_requests WHERE status='Completed'").fetchone()[0],
        'clients':    db.execute("SELECT COUNT(*) FROM users WHERE role='client'").fetchone()[0],
        'services':   db.execute("SELECT COUNT(*) FROM services WHERE active=1").fetchone()[0],
        'experience': 5,
    }
    db.close()
    return render_template('public/index.html', testimonials=testimonials,
                           faqs=faqs, services=services, stats=stats)

@app.route('/about')
def about():
    return render_template('public/about.html')

@app.route('/services')
def services_page():
    db = get_db()
    services = db.execute('SELECT * FROM services WHERE active=1 ORDER BY sort_order').fetchall()
    db.close()
    return render_template('public/services.html', services=services)

@app.route('/contact', methods=['GET', 'POST'])
def contact():
    if request.method == 'POST':
        f = request.form
        db = get_db()
        db.execute('INSERT INTO contact_messages (name,email,phone,subject,message,created_at) VALUES(?,?,?,?,?,?)',
                   (f['name'], f['email'], f.get('phone',''), f['subject'], f['message'],
                    datetime.now().isoformat()))
        db.commit()
        db.close()
        # Email notification to company
        html = f"""
        <h2>New Contact Message — {COMPANY_NAME}</h2>
        <p><b>From:</b> {f['name']} ({f['email']})</p>
        <p><b>Phone:</b> {f.get('phone','N/A')}</p>
        <p><b>Subject:</b> {f['subject']}</p>
        <hr><p>{f['message']}</p>"""
        send_email(COMPANY_EMAIL, f"Contact: {f['subject']}", html)
        flash('Message sent! We\'ll get back to you within 24 hours.', 'success')
        return redirect(url_for('contact'))
    return render_template('public/contact.html')

@app.route('/faq')
def faq():
    db = get_db()
    faqs = db.execute('SELECT * FROM faqs ORDER BY sort_order').fetchall()
    db.close()
    return render_template('public/faq.html', faqs=faqs)

@app.route('/testimonials')
def testimonials_page():
    db = get_db()
    items = db.execute(
        'SELECT t.*, u.first_name, u.last_name FROM testimonials t '
        'JOIN users u ON t.user_id=u.id WHERE t.approved=1 '
        'ORDER BY t.created_at DESC').fetchall()
    db.close()
    return render_template('public/testimonials.html', testimonials=items)

# ═══════════════════════════════════════════════════════════════════════
# AUTH
# ═══════════════════════════════════════════════════════════════════════
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        f = request.form
        if f['password'] != f['confirm_password']:
            flash('Passwords do not match.', 'danger')
            return redirect(url_for('register'))
        db = get_db()
        exists = db.execute('SELECT id FROM users WHERE email=?', (f['email'],)).fetchone()
        if exists:
            flash('Email already registered. Please login.', 'warning')
            db.close()
            return redirect(url_for('login'))
        verify_token = secrets.token_urlsafe(32)
        db.execute('''INSERT INTO users
            (first_name,last_name,email,phone,password_hash,role,
             verify_token,email_verified,created_at)
            VALUES(?,?,?,?,?,?,?,?,?)''',
            (f['first_name'], f['last_name'], f['email'], f.get('phone',''),
             hash_password(f['password']), 'client',
             verify_token, 0, datetime.now().isoformat()))
        db.commit()
        uid = db.execute('SELECT id FROM users WHERE email=?', (f['email'],)).fetchone()['id']
        # Welcome notification
        db.execute('INSERT INTO notifications (user_id,title,body,created_at) VALUES(?,?,?,?)',
                   (uid, 'Welcome to Brothers Tech!',
                    'Your account has been created. Verify your email to get started.',
                    datetime.now().isoformat()))
        db.commit()
        db.close()
        # Send verification email
        verify_url = url_for('verify_email', token=verify_token, _external=True)
        html = f"""
        <div style="font-family:sans-serif;max-width:600px;margin:auto">
        <h1 style="color:#00d4ff">Welcome to {COMPANY_NAME}!</h1>
        <p>Hi {f['first_name']}, thanks for registering.</p>
        <p>Click below to verify your email:</p>
        <a href="{verify_url}" style="background:#00d4ff;color:#000;padding:12px 28px;border-radius:6px;text-decoration:none;font-weight:bold;display:inline-block;margin:16px 0">Verify Email</a>
        <p>If you didn't register, ignore this email.</p>
        <hr><p style="color:#888">{COMPANY_NAME} | {COMPANY_EMAIL}</p>
        </div>"""
        send_email(f['email'], f'Verify your email — {COMPANY_NAME}', html)
        flash('Registration successful! Check your email to verify your account.', 'success')
        return redirect(url_for('login'))
    return render_template('auth/register.html')

@app.route('/verify/<token>')
def verify_email(token):
    db = get_db()
    user = db.execute('SELECT * FROM users WHERE verify_token=?', (token,)).fetchone()
    if user:
        db.execute('UPDATE users SET email_verified=1, verify_token=NULL WHERE id=?', (user['id'],))
        db.commit()
        flash('Email verified! You can now log in.', 'success')
    else:
        flash('Invalid or expired verification link.', 'danger')
    db.close()
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        f = request.form
        db = get_db()

        user = db.execute(
            'SELECT * FROM users WHERE email=?',
            (f['email'],)
        ).fetchone()

        db.close()

        # ❌ Invalid login
        if not user or user['password_hash'] != hash_password(f['password']):
            flash('Invalid email or password.', 'danger')
            return redirect(url_for('login'))

        # 🚫 BLOCKED USER (no access at all)
        if user['is_active'] == 0:
            flash("Your account is blocked. Contact admin.", "danger")
            return redirect(url_for('login'))

        # ✅ LOGIN USER
        session['user_id'] = user['id']
        session['role'] = user['role']
        session['name'] = user['first_name']

        flash(f'Welcome back, {user["first_name"]}!', 'success')

        # 🎯 Redirect to correct dashboard
        if user['role'] == 'admin':
            return redirect(url_for('admin_dashboard'))
        elif user['role'] == 'staff':
            return redirect(url_for('staff_dashboard'))
        else:
            return redirect(url_for('client_dashboard'))

    return render_template('auth/login.html')
    
@app.route('/logout')
def logout():
    session.clear()
    flash('Logged out successfully.', 'info')
    return redirect(url_for('index'))

@app.route('/forgot-password', methods=['GET', 'POST'])
def forgot_password():
    if request.method == 'POST':
        email = request.form['email']
        db = get_db()
        user = db.execute('SELECT * FROM users WHERE email=?', (email,)).fetchone()
        if user:
            reset_token = secrets.token_urlsafe(32)
            expires = (datetime.now() + timedelta(hours=2)).isoformat()
            db.execute('UPDATE users SET reset_token=?, reset_expires=? WHERE id=?',
                       (reset_token, expires, user['id']))
            db.commit()
            reset_url = url_for('reset_password', token=reset_token, _external=True)
            html = f"""
            <div style="font-family:sans-serif;max-width:600px;margin:auto">
            <h1 style="color:#00d4ff">Password Reset</h1>
            <p>Hi {user['first_name']}, we received a request to reset your password.</p>
            <p>Click the button below (valid for 2 hours):</p>
            <a href="{reset_url}" style="background:#ff6b35;color:#fff;padding:12px 28px;border-radius:6px;text-decoration:none;font-weight:bold;display:inline-block;margin:16px 0">Reset Password</a>
            <p>If you didn't request this, ignore this email. Your password won't change.</p>
            <hr>
            <p>Your reset code: <b style="font-size:20px;letter-spacing:4px">{reset_token[:6].upper()}</b></p>
            <hr><p style="color:#888">{COMPANY_NAME} | {COMPANY_EMAIL}</p>
            </div>"""
            send_email(email, f'Password Reset — {COMPANY_NAME}', html)
        db.close()
        flash('If that email is registered, a reset link has been sent.', 'info')
        return redirect(url_for('forgot_password'))
    return render_template('auth/forgot_password.html')

@app.route('/reset-password/<token>', methods=['GET', 'POST'])
def reset_password(token):
    db = get_db()
    user = db.execute('SELECT * FROM users WHERE reset_token=?', (token,)).fetchone()
    if not user or (user['reset_expires'] and
                    datetime.fromisoformat(user['reset_expires']) < datetime.now()):
        db.close()
        flash('Reset link expired or invalid.', 'danger')
        return redirect(url_for('forgot_password'))
    if request.method == 'POST':
        pw = request.form['password']
        if pw != request.form['confirm']:
            flash('Passwords do not match.', 'danger')
            return redirect(request.url)
        db.execute('UPDATE users SET password_hash=?, reset_token=NULL, reset_expires=NULL WHERE id=?',
                   (hash_password(pw), user['id']))
        db.commit()
        db.close()
        flash('Password reset successfully! Please log in.', 'success')
        return redirect(url_for('login'))
    db.close()
    return render_template('auth/reset_password.html', token=token)

# ═══════════════════════════════════════════════════════════════════════
# CLIENT DASHBOARD
# ═══════════════════════════════════════════════════════════════════════
@app.route('/dashboard')
@login_required
@role_required('client')
def client_dashboard():
    db = get_db()
    uid = session['user_id']
    requests_ = db.execute(
        'SELECT sr.*, s.name AS service_name FROM service_requests sr '
        'JOIN services s ON sr.service_id=s.id '
        'WHERE sr.user_id=? ORDER BY sr.created_at DESC', (uid,)).fetchall()
    notifs = db.execute(
        'SELECT * FROM notifications WHERE user_id=? ORDER BY created_at DESC LIMIT 10', (uid,)).fetchall()
    stats = {
        'total':     len(requests_),
        'pending':   sum(1 for r in requests_ if r['status'] == 'Pending'),
        'progress':  sum(1 for r in requests_ if r['status'] == 'In Progress'),
        'completed': sum(1 for r in requests_ if r['status'] == 'Completed'),
    }
    invoices = db.execute(
        'SELECT * FROM invoices WHERE user_id=? ORDER BY created_at DESC', (uid,)).fetchall()
    # Mark notifications read
    db.execute('UPDATE notifications SET is_read=1 WHERE user_id=?', (uid,))
    db.commit()
    db.close()
    return render_template('client/dashboard.html', requests=requests_,
                           notifications=notifs, stats=stats, invoices=invoices)

@app.route('/request-service', methods=['GET', 'POST'])
@login_required
@role_required('client')
def request_service():
    db = get_db()
    if request.method == 'POST':
        f = request.form
        uid = session['user_id']
        ticket = 'BTS-' + secrets.token_hex(3).upper()
        db.execute('''INSERT INTO service_requests
            (ticket_no, user_id, service_id, device_type, issue_description,
             urgency, status, created_at)
            VALUES(?,?,?,?,?,?,?,?)''',
            (ticket, uid, f['service_id'], f.get('device_type',''),
             f['issue_description'], f.get('urgency','Normal'), 'Pending',
             datetime.now().isoformat()))
        db.commit()
        req_id = db.execute('SELECT id FROM service_requests WHERE ticket_no=?', (ticket,)).fetchone()['id']
        # Notification for client
        db.execute('INSERT INTO notifications(user_id,title,body,created_at) VALUES(?,?,?,?)',
                   (uid, 'Service Request Received',
                    f'Your request #{ticket} has been received and is pending review.',
                    datetime.now().isoformat()))
        # Notify all admins
        admins = db.execute("SELECT id FROM users WHERE role='admin'").fetchall()
        for adm in admins:
            db.execute('INSERT INTO notifications(user_id,title,body,created_at) VALUES(?,?,?,?)',
                       (adm['id'], 'New Service Request',
                        f'New request {ticket} from client. Assign a technician.',
                        datetime.now().isoformat()))
        db.commit()
        user = db.execute('SELECT * FROM users WHERE id=?', (uid,)).fetchone()
        service = db.execute('SELECT name FROM services WHERE id=?', (f['service_id'],)).fetchone()
        # Email client confirmation
        html = f"""
        <div style="font-family:sans-serif;max-width:600px;margin:auto">
        <h1 style="color:#00d4ff">{COMPANY_NAME}</h1>
        <h2>Service Request Received ✓</h2>
        <p>Hi {user['first_name']},</p>
        <p>We've received your request for <b>{service['name']}</b>.</p>
        <table style="border-collapse:collapse;width:100%">
          <tr><td style="padding:8px;background:#111;color:#fff"><b>Ticket #</b></td>
              <td style="padding:8px;background:#1a1a1a;color:#00d4ff;font-size:20px"><b>{ticket}</b></td></tr>
          <tr><td style="padding:8px;background:#111;color:#fff"><b>Status</b></td>
              <td style="padding:8px;background:#1a1a1a;color:#ffd700">Pending Review</td></tr>
        </table>
        <p style="margin-top:16px">Our team will contact you shortly. Track status on your dashboard.</p>
        <hr><p style="color:#888">{COMPANY_NAME} | {COMPANY_EMAIL} | {COMPANY_PHONE}</p>
        </div>"""
        send_email(user['email'], f'Request Received #{ticket} — {COMPANY_NAME}', html)
        db.close()
        flash(f'Request submitted! Ticket: {ticket}', 'success')
        return redirect(url_for('client_dashboard'))
    services = db.execute('SELECT * FROM services WHERE active=1 ORDER BY sort_order').fetchall()
    db.close()
    return render_template('client/request_service.html', services=services)

@app.route('/my-requests/<int:req_id>')
@login_required
@role_required('client')
def view_request(req_id):
    db = get_db()
    req = db.execute(
        'SELECT sr.*, s.name AS service_name, '
        'u2.first_name||" "||u2.last_name AS staff_name '
        'FROM service_requests sr '
        'JOIN services s ON sr.service_id=s.id '
        'LEFT JOIN users u2 ON sr.assigned_to=u2.id '
        'WHERE sr.id=? AND sr.user_id=?',
        (req_id, session['user_id'])).fetchone()
    if not req:
        abort(404)
    notes = db.execute(
        'SELECT n.*, u.first_name, u.last_name FROM job_notes n '
        'JOIN users u ON n.user_id=u.id '
        'WHERE n.request_id=? ORDER BY n.created_at', (req_id,)).fetchall()
    invoice = db.execute('SELECT * FROM invoices WHERE request_id=?', (req_id,)).fetchone()
    db.close()
    return render_template('client/view_request.html', req=req, notes=notes, invoice=invoice)

@app.route('/leave-review', methods=['GET', 'POST'])
@login_required
@role_required('client')
def leave_review():
    if request.method == 'POST':
        f = request.form
        db = get_db()
        db.execute('INSERT INTO testimonials(user_id,rating,message,approved,created_at) VALUES(?,?,?,?,?)',
                   (session['user_id'], int(f['rating']), f['message'], 0,
                    datetime.now().isoformat()))
        db.commit()
        db.close()
        flash('Thanks for your review! It will appear after moderation.', 'success')
        return redirect(url_for('client_dashboard'))
    return render_template('client/leave_review.html')

# ═══════════════════════════════════════════════════════════════════════
# STAFF DASHBOARD
# ═══════════════════════════════════════════════════════════════════════
@app.route('/staff')
@login_required
@role_required('staff', 'admin')
def staff_dashboard():
    db = get_db()
    uid = session['user_id']
    assigned = db.execute(
        'SELECT sr.*, s.name AS service_name, '
        'u.first_name||" "||u.last_name AS client_name '
        'FROM service_requests sr '
        'JOIN services s ON sr.service_id=s.id '
        'JOIN users u ON sr.user_id=u.id '
        'WHERE sr.assigned_to=? ORDER BY sr.created_at DESC', (uid,)).fetchall()
    stats = {
        'total':     len(assigned),
        'pending':   sum(1 for r in assigned if r['status'] == 'Pending'),
        'progress':  sum(1 for r in assigned if r['status'] == 'In Progress'),
        'completed': sum(1 for r in assigned if r['status'] == 'Completed'),
    }
    db.close()
    return render_template('staff/dashboard.html', jobs=assigned, stats=stats)

@app.route('/staff/job/<int:req_id>', methods=['GET', 'POST'])
@login_required
@role_required('staff', 'admin')
def staff_job(req_id):
    db = get_db()
    if request.method == 'POST':
        action = request.form.get('action')
        if action == 'update_status':
            new_status = request.form['status']
            db.execute('UPDATE service_requests SET status=? WHERE id=?', (new_status, req_id))
            # Notify client
            req = db.execute('SELECT * FROM service_requests WHERE id=?', (req_id,)).fetchone()
            db.execute('INSERT INTO notifications(user_id,title,body,created_at) VALUES(?,?,?,?)',
                       (req['user_id'], 'Job Status Updated',
                        f'Your request #{req["ticket_no"]} status changed to: {new_status}',
                        datetime.now().isoformat()))
        elif action == 'add_note':
            db.execute('INSERT INTO job_notes(request_id,user_id,note,created_at) VALUES(?,?,?,?)',
                       (req_id, session['user_id'], request.form['note'],
                        datetime.now().isoformat()))
        db.commit()
        flash('Updated!', 'success')
        return redirect(url_for('staff_job', req_id=req_id))
    req = db.execute(
        'SELECT sr.*, s.name AS service_name, '
        'u.first_name||" "||u.last_name AS client_name, u.email AS client_email, '
        'u.phone AS client_phone '
        'FROM service_requests sr '
        'JOIN services s ON sr.service_id=s.id '
        'JOIN users u ON sr.user_id=u.id '
        'WHERE sr.id=?', (req_id,)).fetchone()
    notes = db.execute(
        'SELECT n.*, u.first_name||" "||u.last_name AS author '
        'FROM job_notes n JOIN users u ON n.user_id=u.id '
        'WHERE n.request_id=? ORDER BY n.created_at', (req_id,)).fetchall()
    db.close()
    return render_template('staff/job.html', req=req, notes=notes)

# ═══════════════════════════════════════════════════════════════════════
# ADMIN DASHBOARD
# ═══════════════════════════════════════════════════════════════════════
@app.route('/admin')
@login_required
@role_required('admin')
def admin_dashboard():
    db = get_db()
    stats = {
        'total_users':    db.execute("SELECT COUNT(*) FROM users WHERE role='client'").fetchone()[0],
        'total_requests': db.execute("SELECT COUNT(*) FROM service_requests").fetchone()[0],
        'pending':        db.execute("SELECT COUNT(*) FROM service_requests WHERE status='Pending'").fetchone()[0],
        'completed':      db.execute("SELECT COUNT(*) FROM service_requests WHERE status='Completed'").fetchone()[0],
        'in_progress':    db.execute("SELECT COUNT(*) FROM service_requests WHERE status='In Progress'").fetchone()[0],
        'revenue':        db.execute("SELECT COALESCE(SUM(amount),0) FROM invoices WHERE paid=1").fetchone()[0],
        'messages':       db.execute("SELECT COUNT(*) FROM contact_messages WHERE is_read=0").fetchone()[0],
        'reviews':        db.execute("SELECT COUNT(*) FROM testimonials WHERE approved=0").fetchone()[0],
    }
    recent_requests = db.execute(
        'SELECT sr.*, s.name AS service_name, '
        'u.first_name||" "||u.last_name AS client_name '
        'FROM service_requests sr '
        'JOIN services s ON sr.service_id=s.id '
        'JOIN users u ON sr.user_id=u.id '
        'ORDER BY sr.created_at DESC LIMIT 10').fetchall()
    service_stats = db.execute(
        'SELECT s.name, COUNT(sr.id) AS cnt FROM services s '
        'LEFT JOIN service_requests sr ON s.id=sr.service_id '
        'GROUP BY s.id ORDER BY cnt DESC').fetchall()
    staff = db.execute("SELECT * FROM users WHERE role IN ('staff','admin')").fetchall()
    db.close()
    return render_template('admin/dashboard.html', stats=stats,
                           recent_requests=recent_requests,
                           service_stats=service_stats, staff=staff)

@app.route('/admin/requests')
@login_required
@role_required('admin')
def admin_requests():
    db = get_db()
    status_f = request.args.get('status','')
    q = request.args.get('q','')
    sql = ('SELECT sr.*, s.name AS service_name, '
           'u.first_name||" "||u.last_name AS client_name, '
           'u2.first_name||" "||u2.last_name AS staff_name '
           'FROM service_requests sr '
           'JOIN services s ON sr.service_id=s.id '
           'JOIN users u ON sr.user_id=u.id '
           'LEFT JOIN users u2 ON sr.assigned_to=u2.id WHERE 1=1')
    params = []
    if status_f:
        sql += ' AND sr.status=?'; params.append(status_f)
    if q:
        sql += ' AND (sr.ticket_no LIKE ? OR u.first_name LIKE ? OR u.last_name LIKE ?)'
        params += [f'%{q}%', f'%{q}%', f'%{q}%']
    sql += ' ORDER BY sr.created_at DESC'
    requests_ = db.execute(sql, params).fetchall()
    staff = db.execute("SELECT * FROM users WHERE role IN ('staff','admin')").fetchall()
    db.close()
    return render_template('admin/requests.html', requests=requests_,
                           staff=staff, status_f=status_f, q=q)

@app.route('/admin/requests/<int:req_id>', methods=['GET', 'POST'])
@login_required
@role_required('admin')
def admin_request_detail(req_id):
    db = get_db()
    if request.method == 'POST':
        action = request.form.get('action')
        if action == 'assign':
            staff_id = request.form['staff_id']
            db.execute('UPDATE service_requests SET assigned_to=?, status="In Progress" WHERE id=?',
                       (staff_id, req_id))
            req = db.execute('SELECT * FROM service_requests WHERE id=?', (req_id,)).fetchone()
            db.execute('INSERT INTO notifications(user_id,title,body,created_at) VALUES(?,?,?,?)',
                       (staff_id, 'New Job Assigned',
                        f'Job #{req["ticket_no"]} has been assigned to you.',
                        datetime.now().isoformat()))
            db.execute('INSERT INTO notifications(user_id,title,body,created_at) VALUES(?,?,?,?)',
                       (req['user_id'], 'Technician Assigned',
                        f'A technician has been assigned to your request #{req["ticket_no"]}.',
                        datetime.now().isoformat()))
        elif action == 'status':
            db.execute('UPDATE service_requests SET status=? WHERE id=?',
                       (request.form['status'], req_id))
            req = db.execute('SELECT * FROM service_requests WHERE id=?', (req_id,)).fetchone()
            db.execute('INSERT INTO notifications(user_id,title,body,created_at) VALUES(?,?,?,?)',
                       (req['user_id'], 'Status Update',
                        f'Request #{req["ticket_no"]} → {request.form["status"]}',
                        datetime.now().isoformat()))
        elif action == 'invoice':
            db.execute('INSERT OR REPLACE INTO invoices(request_id,user_id,amount,description,paid,created_at) VALUES(?,?,?,?,?,?)',
                       (req_id,
                        db.execute('SELECT user_id FROM service_requests WHERE id=?',(req_id,)).fetchone()['user_id'],
                        float(request.form['amount']), request.form['description'],
                        0, datetime.now().isoformat()))
        elif action == 'add_note':
            db.execute('INSERT INTO job_notes(request_id,user_id,note,created_at) VALUES(?,?,?,?)',
                       (req_id, session['user_id'], request.form['note'],
                        datetime.now().isoformat()))
        db.commit()
        flash('Updated!', 'success')
        return redirect(url_for('admin_request_detail', req_id=req_id))
    req = db.execute(
        'SELECT sr.*, s.name AS service_name, '
        'u.first_name||" "||u.last_name AS client_name, u.email AS client_email, u.phone AS client_phone, '
        'u2.first_name||" "||u2.last_name AS staff_name '
        'FROM service_requests sr '
        'JOIN services s ON sr.service_id=s.id '
        'JOIN users u ON sr.user_id=u.id '
        'LEFT JOIN users u2 ON sr.assigned_to=u2.id '
        'WHERE sr.id=?', (req_id,)).fetchone()
    notes = db.execute(
        'SELECT n.*, u.first_name||" "||u.last_name AS author FROM job_notes n '
        'JOIN users u ON n.user_id=u.id WHERE n.request_id=? ORDER BY n.created_at',
        (req_id,)).fetchall()
    staff = db.execute("SELECT * FROM users WHERE role IN ('staff','admin')").fetchall()
    invoice = db.execute('SELECT * FROM invoices WHERE request_id=?', (req_id,)).fetchone()
    db.close()
    return render_template('admin/request_detail.html', req=req, notes=notes,
                           staff=staff, invoice=invoice)

@app.route('/admin/users')
@login_required
@role_required('admin')
def admin_users():
    db = get_db()
    role_f = request.args.get('role','')
    q = request.args.get('q','')
    sql = 'SELECT * FROM users WHERE 1=1'
    params = []
    if role_f:
        sql += ' AND role=?'; params.append(role_f)
    if q:
        sql += ' AND (first_name LIKE ? OR last_name LIKE ? OR email LIKE ?)'
        params += [f'%{q}%', f'%{q}%', f'%{q}%']
    users = db.execute(sql + ' ORDER BY created_at DESC', params).fetchall()
    db.close()
    return render_template('admin/users.html', users=users, role_f=role_f, q=q)

@app.route('/admin/users/<int:uid>/role', methods=['POST'])
@login_required
@role_required('admin')
def change_user_role(uid):
    db = get_db()
    db.execute('UPDATE users SET role=? WHERE id=?', (request.form['role'], uid))
    db.commit()
    db.close()
    flash('Role updated.', 'success')
    return redirect(url_for('admin_users'))

@app.route('/admin/users/<int:uid>/delete', methods=['POST'])
@login_required
@role_required('admin')
def delete_user(uid):
    db = get_db()
    db.execute('DELETE FROM users WHERE id=?', (uid,))
    db.commit()
    db.close()
    flash('User deleted.', 'info')
    return redirect(url_for('admin_users'))

@app.route('/admin/messages')
@login_required
@role_required('admin')
def admin_messages():
    db = get_db()
    msgs = db.execute('SELECT * FROM contact_messages ORDER BY created_at DESC').fetchall()
    db.execute('UPDATE contact_messages SET is_read=1')
    db.commit()
    db.close()
    return render_template('admin/messages.html', messages=msgs)

@app.route('/admin/reviews')
@login_required
@role_required('admin')
def admin_reviews():
    db = get_db()
    reviews = db.execute(
        'SELECT t.*, u.first_name, u.last_name, u.email '
        'FROM testimonials t JOIN users u ON t.user_id=u.id '
        'ORDER BY t.created_at DESC').fetchall()
    db.close()
    return render_template('admin/reviews.html', reviews=reviews)

@app.route('/admin/reviews/<int:rid>/approve', methods=['POST'])
@login_required
@role_required('admin')
def approve_review(rid):
    db = get_db()
    db.execute('UPDATE testimonials SET approved=1 WHERE id=?', (rid,))
    db.commit()
    db.close()
    flash('Review approved.', 'success')
    return redirect(url_for('admin_reviews'))

@app.route('/admin/reviews/<int:rid>/delete', methods=['POST'])
@login_required
@role_required('admin')
def delete_review(rid):
    db = get_db()
    db.execute('DELETE FROM testimonials WHERE id=?', (rid,))
    db.commit()
    db.close()
    flash('Review deleted.', 'info')
    return redirect(url_for('admin_reviews'))

@app.route('/admin/services', methods=['GET', 'POST'])
@login_required
@role_required('admin')
def admin_services():

    db = get_db()

    if request.method == 'POST':

        f = request.form
        action = f.get('action')

        # ADD SERVICE
        if action == 'add':

            db.execute(
                '''
                INSERT INTO services
                (
                    name,
                    description,
                    price_from,
                    icon,
                    active,
                    sort_order
                )
                VALUES(?,?,?,?,?,?)
                ''',
                (
                    f['name'],
                    f.get('description', ''),
                    f.get('price_from', ''),
                    f.get('icon', '🔧'),
                    1,

                    db.execute(
                        '''
                        SELECT COALESCE(MAX(sort_order),0)+1
                        FROM services
                        '''
                    ).fetchone()[0]
                )
            )

            flash('Service added successfully.', 'success')

        # EDIT SERVICE
        elif action == 'edit':

            service_id = f.get('service_id')

            db.execute(
                '''
                UPDATE services
                SET
                    name = ?,
                    description = ?,
                    price_from = ?,
                    icon = ?
                WHERE id = ?
                ''',
                (
                    f.get('name'),
                    f.get('description'),
                    f.get('price_from'),
                    f.get('icon'),
                    service_id
                )
            )

            flash('Service updated successfully.', 'success')

        # TOGGLE SERVICE
        elif action == 'toggle':

            sid = f.get('service_id')

            current = db.execute(
                'SELECT active FROM services WHERE id=?',
                (sid,)
            ).fetchone()

            if current:

                db.execute(
                    '''
                    UPDATE services
                    SET active=?
                    WHERE id=?
                    ''',
                    (
                        1 - current['active'],
                        sid
                    )
                )

                flash('Service visibility updated.', 'success')

        # DELETE SERVICE
        elif action == 'delete':

            db.execute(
                'DELETE FROM services WHERE id=?',
                (f.get('service_id'),)
            )

            flash('Service deleted successfully.', 'success')

        db.commit()
        db.close()

        return redirect(url_for('admin_services'))

    services = db.execute(
        '''
        SELECT *
        FROM services
        ORDER BY sort_order
        '''
    ).fetchall()

    db.close()

    return render_template(
        'admin/services.html',
        services=services
    )

@app.route('/admin/invoices')
@login_required
@role_required('admin')
def admin_invoices():
    db = get_db()
    invoices = db.execute(
        'SELECT i.*, u.first_name||" "||u.last_name AS client_name, '
        'sr.ticket_no FROM invoices i '
        'JOIN users u ON i.user_id=u.id '
        'JOIN service_requests sr ON i.request_id=sr.id '
        'ORDER BY i.created_at DESC').fetchall()
    db.close()
    return render_template('admin/invoices.html', invoices=invoices)

@app.route('/admin/invoices/<int:iid>/mark-paid', methods=['POST'])
@login_required
@role_required('admin')
def mark_invoice_paid(iid):
    db = get_db()
    db.execute('UPDATE invoices SET paid=1 WHERE id=?', (iid,))
    db.commit()
    db.close()
    flash('Invoice marked as paid.', 'success')
    return redirect(url_for('admin_invoices'))

# ── API ────────────────────────────────────────────────────────────────────────
@app.route('/api/admin/stats')
@login_required
@role_required('admin')
def api_admin_stats():
    db = get_db()
    monthly = db.execute(
        "SELECT strftime('%Y-%m', created_at) AS m, COUNT(*) AS c "
        "FROM service_requests GROUP BY m ORDER BY m DESC LIMIT 6").fetchall()
    by_service = db.execute(
        "SELECT s.name, COUNT(sr.id) AS c FROM services s "
        "LEFT JOIN service_requests sr ON s.id=sr.service_id GROUP BY s.id").fetchall()
    db.close()
    return jsonify({
        'monthly': [dict(r) for r in monthly],
        'by_service': [dict(r) for r in by_service]
    })


@app.route('/admin/users/<int:uid>/toggle', methods=['POST'])
def toggle_user_status(uid):
    conn = get_db()
    
    user = conn.execute("SELECT is_active FROM users WHERE id = ?", (uid,)).fetchone()
    
    if not user:
        flash("User not found", "danger")
        return redirect(url_for('admin_users'))

    new_status = 0 if user['is_active'] else 1

    conn.execute("UPDATE users SET is_active = ? WHERE id = ?", (new_status, uid))
    conn.commit()
    conn.close()

    flash("User status updated", "success")
    return redirect(url_for('admin_users'))

@app.route('/admin/users/update/<int:uid>', methods=['POST'])
@login_required
@role_required('admin')
def update_user(uid):
    db = get_db()

    first_name = request.form['first_name']
    last_name  = request.form['last_name']
    email      = request.form['email']
    phone      = request.form.get('phone', '')
    role       = request.form['role']
    is_active  = int(request.form.get('is_active', 1))
    email_verified = int(request.form.get('email_verified', 0))

    db.execute("""
        UPDATE users 
        SET first_name=?, last_name=?, email=?, phone=?, role=?, 
            is_active=?, email_verified=?
        WHERE id=?
    """, (first_name, last_name, email, phone, role,
          is_active, email_verified, uid))

    db.commit()
    db.close()

    flash("User updated successfully", "success")
    return redirect(url_for('admin_users'))

if __name__ == '__main__':
    init_db() # run ONLY once when app starts
    app.run(debug=True, port=5000)
