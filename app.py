from flask import Flask, render_template, request, redirect, url_for, session, jsonify, flash
from datetime import datetime
import sqlite3
import os
from functools import wraps
app = Flask(__name__)
app.secret_key = 'your-secret-key-change-in-production'

# Database initialization
def init_db():
    conn = sqlite3.connect('hospital.db')
    cursor = conn.cursor()
    
    # Create patients table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS patients (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            token_no TEXT NOT NULL,
            name TEXT NOT NULL,
            department TEXT NOT NULL,
            symptoms TEXT NOT NULL,
            status TEXT DEFAULT 'Waiting',
            time_in TEXT NOT NULL,
            time_out TEXT
        )
    ''')
    
    # Create users table (for old login system)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            role TEXT NOT NULL
        )
    ''')
    
    # Create admin table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS admin (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            role TEXT DEFAULT 'admin',
            created_at TEXT NOT NULL
        )
    ''')
    
    # Create doctors table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS doctors (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            full_name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            department TEXT NOT NULL,
            specialization TEXT,
            phone_number TEXT,
            created_at TEXT NOT NULL
        )
    ''')
    
    # Insert default doctor user if not exists
    cursor.execute('SELECT COUNT(*) FROM users WHERE username = ?', ('doctor',))
    if cursor.fetchone()[0] == 0:
        cursor.execute('''
            INSERT INTO users (username, password, role) 
            VALUES (?, ?, ?)
        ''', ('doctor', 'doctor123', 'doctor'))
    
    # Insert default admin if not exists
    cursor.execute('SELECT COUNT(*) FROM admin WHERE email = ?', ('admin@hospital.com',))
    if cursor.fetchone()[0] == 0:
        cursor.execute('''
            INSERT INTO admin (email, password, role, created_at) 
            VALUES (?, ?, ?, ?)
        ''', ('admin@hospital.com', 'admin123', 'admin', datetime.now().strftime('%Y-%m-%d %H:%M:%S')))
    
    conn.commit()
    conn.close()

# Initialize database on startup
init_db()

def get_db_connection():
    conn = sqlite3.connect('hospital.db')
    conn.row_factory = sqlite3.Row
    return conn

def get_next_token(department):
    """Generate next token number for a department"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Get the last token number for this department
    cursor.execute('''
        SELECT token_no FROM patients 
        WHERE department = ? 
        ORDER BY id DESC LIMIT 1
    ''', (department,))
    
    result = cursor.fetchone()
    conn.close()
    
    if result:
        # Extract number from token (e.g., "CARDIO-001" -> 1)
        last_token = result[0]
        try:
            last_num = int(last_token.split('-')[-1])
            next_num = last_num + 1
        except:
            next_num = 1
    else:
        next_num = 1
    
    # Format token as DEPT-001, DEPT-002, etc.
    dept_code = department[:5].upper()
    token_no = f"{dept_code}-{next_num:03d}"
    return token_no

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

def admin_login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'admin_id' not in session:
            return redirect(url_for('admin_login'))
        return f(*args, **kwargs)
    return decorated_function

def doctor_login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'doctor_id' not in session:
            return redirect(url_for('doctor_login'))
        return f(*args, **kwargs)
    return decorated_function

# ==================== ADMIN ROUTES ====================

@app.route('/admin')
def admin_home():
    return redirect(url_for('admin_login'))

@app.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        
        conn = get_db_connection()
        admin = conn.execute('''
            SELECT * FROM admin WHERE email = ? AND password = ?
        ''', (email, password)).fetchone()
        conn.close()
        
        if admin:
            session['admin_id'] = admin['id']
            session['admin_email'] = admin['email']
            session['admin_name'] = 'Admin'
            flash('✅ Admin login successful!', 'success')
            return redirect(url_for('admin_dashboard'))
        else:
            flash('❌ Invalid email or password', 'danger')
            return render_template('admin_login.html', error='Invalid email or password')
    
    return render_template('admin_login.html')

@app.route('/admin/logout')
def admin_logout():
    session.clear()
    flash('✅ Logged out successfully', 'success')
    return redirect(url_for('admin_login'))

@app.route('/admin/dashboard')
@admin_login_required
def admin_dashboard():
    conn = get_db_connection()
    doctors = conn.execute('SELECT * FROM doctors ORDER BY created_at DESC').fetchall()
    conn.close()
    
    return render_template('admin_dashboard.html', doctors=doctors)

@app.route('/admin/add_doctor', methods=['POST'])
@admin_login_required
def add_doctor():
    try:
        full_name = request.form.get('full_name', '').strip()
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '').strip()
        department = request.form.get('department', '').strip()
        specialization = request.form.get('specialization', '').strip()
        phone_number = request.form.get('phone_number', '').strip()
        
        # Validation
        if not full_name or len(full_name) < 3:
            return jsonify({'success': False, 'message': '❌ Full name must be at least 3 characters'})
        
        if not email or '@' not in email:
            return jsonify({'success': False, 'message': '❌ Valid email is required'})
        
        if not password or len(password) < 6:
            return jsonify({'success': False, 'message': '❌ Password must be at least 6 characters'})
        
        if not department:
            return jsonify({'success': False, 'message': '❌ Department is required'})
        
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Check if email already exists
        cursor.execute('SELECT * FROM doctors WHERE email = ?', (email,))
        if cursor.fetchone():
            conn.close()
            return jsonify({'success': False, 'message': '❌ Email already exists'})
        
        # Insert doctor
        created_at = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        cursor.execute('''
            INSERT INTO doctors (full_name, email, password, department, specialization, phone_number, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (full_name, email, password, department, specialization, phone_number, created_at))
        
        conn.commit()
        conn.close()
        
        return jsonify({'success': True, 'message': f'✅ Doctor {full_name} added successfully!'})
    
    except Exception as e:
        return jsonify({'success': False, 'message': f'❌ Error: {str(e)}'})

@app.route('/admin/delete_doctor/<int:doctor_id>', methods=['POST'])
@admin_login_required
def delete_doctor(doctor_id):
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Get doctor name for confirmation
        cursor.execute('SELECT full_name FROM doctors WHERE id = ?', (doctor_id,))
        doctor = cursor.fetchone()
        
        if not doctor:
            conn.close()
            return jsonify({'success': False, 'message': '❌ Doctor not found'})
        
        # Delete doctor
        cursor.execute('DELETE FROM doctors WHERE id = ?', (doctor_id,))
        conn.commit()
        conn.close()
        
        return jsonify({'success': True, 'message': f'✅ Doctor {doctor["full_name"]} deleted successfully!'})
    
    except Exception as e:
        return jsonify({'success': False, 'message': f'❌ Error: {str(e)}'})

# ==================== DOCTOR ROUTES ====================

@app.route('/doctor')
def doctor_home():
    return redirect(url_for('doctor_login'))

@app.route('/doctor/login', methods=['GET', 'POST'])
def doctor_login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        
        conn = get_db_connection()
        doctor = conn.execute('''
            SELECT * FROM doctors WHERE email = ? AND password = ?
        ''', (email, password)).fetchone()
        conn.close()
        
        if doctor:
            session['doctor_id'] = doctor['id']
            session['doctor_email'] = doctor['email']
            session['doctor_name'] = doctor['full_name']
            session['doctor_department'] = doctor['department']
            flash(f'✅ Welcome, {doctor["full_name"]}!', 'success')
            return redirect(url_for('doctor_dashboard'))
        else:
            flash('❌ Invalid email or password', 'danger')
            return render_template('doctor_login.html', error='Invalid email or password')
    
    return render_template('doctor_login.html')

@app.route('/doctor/logout')
def doctor_logout():
    session.clear()
    flash('✅ Logged out successfully', 'success')
    return redirect(url_for('doctor_login'))

@app.route('/doctor/dashboard')
@doctor_login_required
def doctor_dashboard():
    conn = get_db_connection()
    
    # Get patients for this doctor's department
    department = session.get('doctor_department')
    patients = conn.execute('''
        SELECT * FROM patients 
        WHERE department = ?
        ORDER BY 
            CASE status
                WHEN 'In Consultation' THEN 1
                WHEN 'Waiting' THEN 2
                WHEN 'Completed' THEN 3
                ELSE 4
            END,
            time_in DESC
    ''', (department,)).fetchall()
    
    # Get statistics
    total_waiting = conn.execute('''
        SELECT COUNT(*) FROM patients WHERE status = 'Waiting' AND department = ?
    ''', (department,)).fetchone()[0]
    
    total_completed = conn.execute('''
        SELECT COUNT(*) FROM patients WHERE status = 'Completed' AND department = ?
    ''', (department,)).fetchone()[0]
    
    in_consultation = conn.execute('''
        SELECT COUNT(*) FROM patients WHERE status = 'In Consultation' AND department = ?
    ''', (department,)).fetchone()[0]
    
    conn.close()
    
    return render_template('doctor_dashboard.html', 
                         patients=patients,
                         total_waiting=total_waiting,
                         total_completed=total_completed,
                         in_consultation=in_consultation)

@app.route('/api/doctor/patients')
@doctor_login_required
def api_doctor_patients():
    """API endpoint for live patient queue updates"""
    conn = get_db_connection()
    
    # Get patients for this doctor's department
    department = session.get('doctor_department')
    patients = conn.execute('''
        SELECT * FROM patients 
        WHERE department = ?
        ORDER BY 
            CASE status
                WHEN 'In Consultation' THEN 1
                WHEN 'Waiting' THEN 2
                WHEN 'Completed' THEN 3
                ELSE 4
            END,
            time_in DESC
    ''', (department,)).fetchall()
    
    # Get statistics
    total_waiting = conn.execute('''
        SELECT COUNT(*) FROM patients WHERE status = 'Waiting' AND department = ?
    ''', (department,)).fetchone()[0]
    
    total_completed = conn.execute('''
        SELECT COUNT(*) FROM patients WHERE status = 'Completed' AND department = ?
    ''', (department,)).fetchone()[0]
    
    in_consultation = conn.execute('''
        SELECT COUNT(*) FROM patients WHERE status = 'In Consultation' AND department = ?
    ''', (department,)).fetchone()[0]
    
    conn.close()
    
    # Convert to list of dictionaries
    patients_list = []
    for patient in patients:
        patients_list.append({
            'id': patient['id'],
            'token_no': patient['token_no'],
            'name': patient['name'],
            'symptoms': patient['symptoms'],
            'status': patient['status'],
            'time_in': patient['time_in'],
            'time_out': patient['time_out']
        })
    
    return jsonify({
        'patients': patients_list,
        'total_waiting': total_waiting,
        'total_completed': total_completed,
        'in_consultation': in_consultation
    })

@app.route('/')
def index():
    # Check if user is already logged in
    if 'user_id' in session and 'role' in session:
        role = session.get('role')
        if role == 'doctor':
            return redirect(url_for('dashboard'))
        elif role == 'admin':
            return redirect(url_for('admin_dashboard'))
    
    if 'doctor_id' in session:
        return redirect(url_for('doctor_dashboard'))
    
    if 'admin_id' in session:
        return redirect(url_for('admin_dashboard'))
    
    # Welcome landing page - let users choose their path
    return render_template('welcome.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name = request.form['name']
        department = request.form['department']
        symptoms = request.form['symptoms']
        
        token_no = get_next_token(department)
        time_in = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO patients (token_no, name, department, symptoms, status, time_in)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (token_no, name, department, symptoms, 'Waiting', time_in))
        conn.commit()
        conn.close()
        
        return render_template('success.html', token=token_no, name=name)
    
    return render_template('register.html')

@app.route('/queue')
def queue():
    conn = get_db_connection()
    # Get all patients including completed ones
    patients = conn.execute('''
        SELECT * FROM patients 
        ORDER BY 
            CASE status
                WHEN 'In Consultation' THEN 1
                WHEN 'Waiting' THEN 2
                WHEN 'Completed' THEN 3
                ELSE 4
            END,
            time_in DESC
    ''').fetchall()
    
    # Get completed patients separately for the completed section
    completed_patients = conn.execute('''
        SELECT * FROM patients 
        WHERE status = 'Completed'
        ORDER BY time_out DESC
        LIMIT 10
    ''').fetchall()
    conn.close()
    
    return render_template('queue.html', patients=patients, completed_patients=completed_patients)

@app.route('/api/queue')
def api_queue():
    """API endpoint for AJAX queue updates"""
    conn = get_db_connection()
    # Get all patients including completed ones
    patients = conn.execute('''
        SELECT * FROM patients 
        ORDER BY 
            CASE status
                WHEN 'In Consultation' THEN 1
                WHEN 'Waiting' THEN 2
                WHEN 'Completed' THEN 3
                ELSE 4
            END,
            time_in DESC
    ''').fetchall()
    conn.close()
    
    # Convert to list of dictionaries
    patients_list = []
    for patient in patients:
        # Handle SQLite Row object
        time_out = None
        try:
            time_out = patient['time_out'] if patient['time_out'] else None
        except (KeyError, IndexError):
            pass
        
        patients_list.append({
            'id': patient['id'],
            'token_no': patient['token_no'],
            'name': patient['name'],
            'department': patient['department'],
            'symptoms': patient['symptoms'],
            'status': patient['status'],
            'time_in': patient['time_in'],
            'time_out': time_out
        })
    
    return jsonify(patients_list)

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        conn = get_db_connection()
        user = conn.execute('''
            SELECT * FROM users WHERE username = ? AND password = ?
        ''', (username, password)).fetchone()
        conn.close()
        
        if user:
            session['user_id'] = user['id']
            session['username'] = user['username']
            session['role'] = user['role']
            return redirect(url_for('dashboard'))
        else:
            return render_template('login.html', error='Invalid username or password')
    
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

@app.route('/dashboard')
@login_required
def dashboard():
    conn = get_db_connection()
    
    # Get next waiting patient
    next_patient = conn.execute('''
        SELECT * FROM patients 
        WHERE status = 'Waiting'
        ORDER BY time_in ASC
        LIMIT 1
    ''').fetchone()
    
    # Get current patient in consultation
    current_patient = conn.execute('''
        SELECT * FROM patients 
        WHERE status = 'In Consultation'
        ORDER BY time_in ASC
        LIMIT 1
    ''').fetchone()
    
    # Get statistics
    total_waiting = conn.execute('''
        SELECT COUNT(*) FROM patients WHERE status = 'Waiting'
    ''').fetchone()[0]
    
    total_today = conn.execute('''
        SELECT COUNT(*) FROM patients 
        WHERE DATE(time_in) = DATE('now')
    ''').fetchone()[0]
    
    conn.close()
    
    return render_template('dashboard.html', 
                         next_patient=next_patient,
                         current_patient=current_patient,
                         total_waiting=total_waiting,
                         total_today=total_today)

@app.route('/next_patient', methods=['POST'])
@login_required
def next_patient():
    conn = get_db_connection()
    
    # Get the next waiting patient
    patient = conn.execute('''
        SELECT * FROM patients 
        WHERE status = 'Waiting'
        ORDER BY time_in ASC
        LIMIT 1
    ''').fetchone()
    
    if patient:
        # Update status to 'In Consultation'
        conn.execute('''
            UPDATE patients SET status = 'In Consultation'
            WHERE id = ?
        ''', (patient['id'],))
        conn.commit()
    
    conn.close()
    return redirect(url_for('dashboard'))

@app.route('/complete_patient/<int:patient_id>', methods=['POST'])
@login_required
def complete_patient(patient_id):
    conn = get_db_connection()
    time_out = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    
    conn.execute('''
        UPDATE patients SET status = 'Completed', time_out = ?
        WHERE id = ?
    ''', (time_out, patient_id))
    conn.commit()
    conn.close()
    
    return redirect(url_for('dashboard'))

if __name__ == '__main__':
    # Allow configurable host/port via environment for "go live" scenarios
    host = os.environ.get('FLASK_RUN_HOST', '0.0.0.0')
    port = int(os.environ.get('PORT', 5000))
    debug_flag = os.environ.get('FLASK_DEBUG', 'True').lower() in ('1', 'true', 'yes')
    app.run(host=host, port=port, debug=debug_flag)


