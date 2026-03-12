"""
Nurse Rounding Alert System - Flask Backend
"""
import os
import sqlite3
from datetime import datetime, timedelta
from flask import Flask, render_template, request, redirect, url_for, session, flash, g
from functools import wraps

app = Flask(__name__)
app.secret_key = 'nurse_rounding_secret_key_2024'

# Database configuration
DATABASE = 'database.db'

def get_db():
    """Get database connection"""
    db = getattr(g, '_database', None)
    if db is None:
        db = g._database = sqlite3.connect(DATABASE)
        db.row_factory = sqlite3.Row
    return db

@app.teardown_appcontext
def close_connection(exception):
    """Close database connection"""
    db = getattr(g, '_database', None)
    if db is not None:
        db.close()

def init_db():
    """Initialize database with tables"""
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()
    
    # Users table for authentication
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            role TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Nurses table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS nurses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            phone TEXT,
            ward TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Patients table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS patients (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            age INTEGER NOT NULL,
            gender TEXT NOT NULL,
            ward TEXT NOT NULL,
            room_number TEXT,
            risk_level TEXT NOT NULL CHECK(risk_level IN ('Low', 'Medium', 'High')),
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Rounds table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS rounds (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nurse_id INTEGER NOT NULL,
            patient_id INTEGER NOT NULL,
            scheduled_time TIMESTAMP NOT NULL,
            status TEXT NOT NULL DEFAULT 'Pending' CHECK(status IN ('Pending', 'Completed', 'Missed')),
            completed_at TIMESTAMP,
            notes TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (nurse_id) REFERENCES nurses(id),
            FOREIGN KEY (patient_id) REFERENCES patients(id),
            UNIQUE(nurse_id, patient_id, scheduled_time)
        )
    ''')
    
    # Insert default users if not exist
    cursor.execute("SELECT COUNT(*) FROM users")
    if cursor.fetchone()[0] == 0:
        cursor.execute("INSERT INTO users (username, password, role) VALUES (?, ?, ?)", 
                       ('admin', 'admin123', 'Admin'))
        cursor.execute("INSERT INTO users (username, password, role) VALUES (?, ?, ?)", 
                       ('nurse', 'nurse123', 'Nurse'))
    
    conn.commit()
    conn.close()

def update_missed_rounds():
    """Update rounds that have passed their scheduled time to Missed"""
    db = get_db()
    current_time = datetime.now()
    cursor = db.cursor()
    cursor.execute('''
        UPDATE rounds 
        SET status = 'Missed' 
        WHERE status = 'Pending' 
        AND scheduled_time < ?
    ''', (current_time,))
    db.commit()

# Login required decorator
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please login first', 'danger')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if session.get('role') != 'Admin':
            flash('Admin access required', 'danger')
            return redirect(url_for('dashboard'))
        return f(*args, **kwargs)
    return decorated_function

# Routes
@app.route('/')
def index():
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        db = get_db()
        cursor = db.cursor()
        cursor.execute("SELECT * FROM users WHERE username = ? AND password = ?", 
                       (username, password))
        user = cursor.fetchone()
        
        if user:
            session['user_id'] = user['id']
            session['username'] = user['username']
            session['role'] = user['role']
            flash(f'Welcome {user["username"]}!', 'success')
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid credentials', 'danger')
    
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('Logged out successfully', 'info')
    return redirect(url_for('login'))

@app.route('/dashboard')
@login_required
def dashboard():
    update_missed_rounds()
    
    db = get_db()
    cursor = db.cursor()
    
    # Get statistics
    cursor.execute("SELECT COUNT(*) as total FROM nurses")
    total_nurses = cursor.fetchone()['total']
    
    cursor.execute("SELECT COUNT(*) as total FROM patients")
    total_patients = cursor.fetchone()['total']
    
    cursor.execute("SELECT COUNT(*) as total FROM rounds")
    total_rounds = cursor.fetchone()['total']
    
    cursor.execute("SELECT COUNT(*) as total FROM rounds WHERE status = 'Completed'")
    completed_rounds = cursor.fetchone()['total']
    
    cursor.execute("SELECT COUNT(*) as total FROM rounds WHERE status = 'Missed'")
    missed_rounds = cursor.fetchone()['total']
    
    # Get recent alerts (missed rounds)
    cursor.execute('''
        SELECT r.*, n.name as nurse_name, p.name as patient_name, p.risk_level
        FROM rounds r
        JOIN nurses n ON r.nurse_id = n.id
        JOIN patients p ON r.patient_id = p.id
        WHERE r.status = 'Missed'
        ORDER BY r.scheduled_time DESC
        LIMIT 5
    ''')
    alerts = cursor.fetchall()
    
    stats = {
        'total_nurses': total_nurses,
        'total_patients': total_patients,
        'total_rounds': total_rounds,
        'completed_rounds': completed_rounds,
        'missed_rounds': missed_rounds,
        'pending_rounds': total_rounds - completed_rounds - missed_rounds
    }
    
    return render_template('dashboard.html', stats=stats, alerts=alerts)

# Nurse Management Routes
@app.route('/nurses')
@login_required
@admin_required
def nurses():
    db = get_db()
    cursor = db.cursor()
    cursor.execute("SELECT * FROM nurses ORDER BY created_at DESC")
    nurse_list = cursor.fetchall()
    return render_template('nurses.html', nurses=nurse_list)

@app.route('/nurses/add', methods=['GET', 'POST'])
@login_required
@admin_required
def add_nurse():
    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        phone = request.form['phone']
        ward = request.form['ward']
        
        db = get_db()
        try:
            cursor = db.cursor()
            cursor.execute("INSERT INTO nurses (name, email, phone, ward) VALUES (?, ?, ?, ?)",
                          (name, email, phone, ward))
            db.commit()
            flash('Nurse added successfully!', 'success')
            return redirect(url_for('nurses'))
        except sqlite3.IntegrityError:
            flash('Email already exists', 'danger')
    
    return render_template('add_nurse.html')

# Patient Management Routes
@app.route('/patients')
@login_required
def patients():
    db = get_db()
    cursor = db.cursor()
    cursor.execute("SELECT * FROM patients ORDER BY risk_level, created_at DESC")
    patient_list = cursor.fetchall()
    return render_template('patients.html', patients=patient_list)

@app.route('/patients/add', methods=['GET', 'POST'])
@login_required
@admin_required
def add_patient():
    if request.method == 'POST':
        name = request.form['name']
        age = request.form['age']
        gender = request.form['gender']
        ward = request.form['ward']
        room_number = request.form['room_number']
        risk_level = request.form['risk_level']
        
        db = get_db()
        cursor = db.cursor()
        cursor.execute('''
            INSERT INTO patients (name, age, gender, ward, room_number, risk_level)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (name, age, gender, ward, room_number, risk_level))
        db.commit()
        flash('Patient added successfully!', 'success')
        return redirect(url_for('patients'))
    
    return render_template('add_patient.html')

# Round Management Routes
@app.route('/rounds')
@login_required
def rounds():
    update_missed_rounds()
    
    db = get_db()
    cursor = db.cursor()
    
    if session.get('role') == 'Nurse':
        # For nurse, show their assigned rounds
        cursor.execute("SELECT id FROM nurses WHERE name = ?", (session.get('username'),))
        nurse = cursor.fetchone()
        if nurse:
            cursor.execute('''
                SELECT r.*, n.name as nurse_name, p.name as patient_name, p.risk_level, p.ward as patient_ward
                FROM rounds r
                JOIN nurses n ON r.nurse_id = n.id
                JOIN patients p ON r.patient_id = p.id
                WHERE r.nurse_id = ?
                ORDER BY r.scheduled_time DESC
            ''', (nurse['id'],))
        else:
            cursor.execute('''
                SELECT r.*, n.name as nurse_name, p.name as patient_name, p.risk_level, p.ward as patient_ward
                FROM rounds r
                JOIN nurses n ON r.nurse_id = n.id
                JOIN patients p ON r.patient_id = p.id
                ORDER BY r.scheduled_time DESC
            ''')
    else:
        cursor.execute('''
            SELECT r.*, n.name as nurse_name, p.name as patient_name, p.risk_level, p.ward as patient_ward
            FROM rounds r
            JOIN nurses n ON r.nurse_id = n.id
            JOIN patients p ON r.patient_id = p.id
            ORDER BY r.scheduled_time DESC
        ''')
    
    round_list = cursor.fetchall()
    return render_template('rounds.html', rounds=round_list)

@app.route('/rounds/schedule', methods=['GET', 'POST'])
@login_required
@admin_required
def schedule_round():
    db = get_db()
    cursor = db.cursor()
    
    if request.method == 'POST':
        nurse_id = request.form['nurse_id']
        patient_id = request.form['patient_id']
        scheduled_time = request.form['scheduled_time']
        notes = request.form.get('notes', '')
        
        # Check for duplicate scheduling
        cursor.execute('''
            SELECT * FROM rounds 
            WHERE nurse_id = ? AND patient_id = ? AND scheduled_time = ?
        ''', (nurse_id, patient_id, scheduled_time))
        
        if cursor.fetchone():
            flash('This round is already scheduled!', 'danger')
        else:
            cursor.execute('''
                INSERT INTO rounds (nurse_id, patient_id, scheduled_time, notes)
                VALUES (?, ?, ?, ?)
            ''', (nurse_id, patient_id, scheduled_time, notes))
            db.commit()
            flash('Round scheduled successfully!', 'success')
            return redirect(url_for('rounds'))
    
    # Get all nurses and patients for dropdowns
    cursor.execute("SELECT * FROM nurses ORDER BY name")
    nurses = cursor.fetchall()
    
    cursor.execute("SELECT * FROM patients ORDER BY name")
    patients = cursor.fetchall()
    
    return render_template('schedule_round.html', nurses=nurses, patients=patients)

@app.route('/rounds/complete/<int:round_id>')
@login_required
def complete_round(round_id):
    db = get_db()
    cursor = db.cursor()
    cursor.execute('''
        UPDATE rounds 
        SET status = 'Completed', completed_at = ?
        WHERE id = ?
    ''', (datetime.now(), round_id))
    db.commit()
    flash('Round marked as completed!', 'success')
    return redirect(url_for('rounds'))

@app.route('/alerts')
@login_required
def alerts():
    update_missed_rounds()
    
    db = get_db()
    cursor = db.cursor()
    cursor.execute('''
        SELECT r.*, n.name as nurse_name, p.name as patient_name, p.risk_level, p.ward
        FROM rounds r
        JOIN nurses n ON r.nurse_id = n.id
        JOIN patients p ON r.patient_id = p.id
        WHERE r.status = 'Missed'
        ORDER BY r.scheduled_time DESC
    ''')
    missed_rounds = cursor.fetchall()
    
    return render_template('alerts.html', missed_rounds=missed_rounds)

if __name__ == '__main__':
    if not os.path.exists(DATABASE):
        init_db()
        print("Database initialized successfully!")
    app.run(debug=True)

