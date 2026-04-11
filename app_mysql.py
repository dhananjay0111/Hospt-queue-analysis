from flask import Flask, render_template, request, redirect, url_for, session, jsonify, flash
from datetime import datetime
import mysql.connector
from mysql.connector import Error
from functools import wraps
import os
from twilio.rest import Client
import re

app = Flask(__name__)
app.secret_key = 'your-secret-key-change-in-production'
app.jinja_env.globals.update(chr=chr)

# MySQL Database Configuration
DB_CONFIG = {
    'host': 'localhost',
    'user': 'root',
    'password': '',
    'database': 'hospital_queue',
    'charset': 'utf8mb4',
    'autocommit': True
}

# Twilio Configuration for SMS Notifications
# Update these with your Twilio credentials from https://www.twilio.com/
TWILIO_ACCOUNT_SID = 'your_twilio_account_sid'
TWILIO_AUTH_TOKEN = 'your_twilio_auth_token'
TWILIO_PHONE_NUMBER = '+1234567890'  # Your Twilio phone number

def validate_email(email):
    """Validate email format"""
    email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return re.match(email_pattern, email) is not None

def validate_phone_number(phone):
    """Validate phone number - accepts common formats"""
    # Remove any non-digit characters except + at the start
    phone_clean = re.sub(r'[^\d+]', '', phone)
    # Check if it has at least 10 digits and starts with + or has country code
    if phone_clean.startswith('+'):
        return len(phone_clean) >= 11  # +1234567890 format
    else:
        # For plain numbers, accept 10+ digits
        return len(phone_clean) >= 10

def format_phone_number(phone):
    """Format phone number to standard format"""
    # Remove all non-digit characters
    phone_clean = re.sub(r'\D', '', phone)
    
    # If it's 10 digits, assume US format
    if len(phone_clean) == 10:
        return f"+1{phone_clean}"
    # If it's 11 digits and starts with 1, add +
    elif len(phone_clean) == 11 and phone_clean.startswith('1'):
        return f"+{phone_clean}"
    # Otherwise keep the original with + if it had it
    elif phone.strip().startswith('+'):
        return f"+{phone_clean}"
    else:
        # For international numbers without +, assume it's valid
        return phone.strip()


def send_sms_notification(phone_number, token_no, message_type='turn'):
    """Send SMS notification to patient"""
    try:
        if TWILIO_ACCOUNT_SID == 'your_twilio_account_sid':
            print(f"[INFO] SMS would be sent to {phone_number}: Token {token_no}")
            return True
        
        client = Client(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN)
        
        if message_type == 'turn':
            body = f"Your consultation turn is coming up! Token: {token_no}. Please report to the reception immediately."
        elif message_type == 'consultation':
            body = f"You are now being called for consultation! Token: {token_no}. Please come to the consultation room."
        else:
            body = f"Thank you for visiting us. Your consultation is complete. Token: {token_no}"
        
        message = client.messages.create(
            body=body,
            from_=TWILIO_PHONE_NUMBER,
            to=phone_number
        )
        return True
    except Exception as e:
        print(f"Error sending SMS: {e}")
        return False

def create_database_if_not_exists():
    """Create database if it doesn't exist"""
    try:
        config_without_db = {k: v for k, v in DB_CONFIG.items() if k not in ['database', 'autocommit']}
        conn = mysql.connector.connect(**config_without_db)
        cursor = conn.cursor()
        cursor.execute(f"CREATE DATABASE IF NOT EXISTS {DB_CONFIG['database']} CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci")
        conn.commit()
        cursor.close()
        conn.close()
        return True
    except Error as e:
        print(f"Error creating database: {e}")
        return False

def get_db_connection():
    """Create and return MySQL database connection"""
    try:
        conn = mysql.connector.connect(**DB_CONFIG)
        return conn
    except Error as e:
        if e.errno == 1049:
            print(f"Database not found. Attempting to create database...")
            if create_database_if_not_exists():
                try:
                    conn = mysql.connector.connect(**DB_CONFIG)
                    return conn
                except Error as e2:
                    print(f"Error connecting after database creation: {e2}")
                    return None
        else:
            print(f"Error connecting to MySQL: {e}")
        return None

def init_db():
    """Initialize database and create tables if they don't exist"""
    conn = get_db_connection()
    if conn is None:
        print("Failed to connect to database. Please check your MySQL configuration.")
        return
    
    cursor = conn.cursor()
    
    try:
        # Create patients table (for visit registration)
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS patients (
                id INT AUTO_INCREMENT PRIMARY KEY,
                token_no VARCHAR(20) NOT NULL,
                name VARCHAR(100) NOT NULL,
                department VARCHAR(50) NOT NULL,
                symptoms TEXT NOT NULL,
                status VARCHAR(20) DEFAULT 'Waiting',
                time_in DATETIME NOT NULL,
                time_out DATETIME NULL,
                report TEXT NULL,
                report_date DATETIME NULL,
                patient_account_id INT NULL,
                INDEX idx_status (status),
                INDEX idx_department (department),
                INDEX idx_time_in (time_in),
                INDEX idx_patient_account_id (patient_account_id),
                FOREIGN KEY (patient_account_id) REFERENCES patient_accounts(id) ON DELETE SET NULL
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
        ''')
        
        # MIGRATION: Add missing columns if they don't exist
        cursor.execute("SHOW COLUMNS FROM patients LIKE 'report'")
        if not cursor.fetchone():
            cursor.execute('ALTER TABLE patients ADD COLUMN report TEXT NULL')
            print("[MIGRATION] Added report column to patients table")
        
        cursor.execute("SHOW COLUMNS FROM patients LIKE 'report_date'")
        if not cursor.fetchone():
            cursor.execute('ALTER TABLE patients ADD COLUMN report_date DATETIME NULL')
            print("[MIGRATION] Added report_date column to patients table")
        
        cursor.execute("SHOW COLUMNS FROM patients LIKE 'patient_account_id'")
        if not cursor.fetchone():
            cursor.execute('ALTER TABLE patients ADD COLUMN patient_account_id INT NULL')
            print("[MIGRATION] Added patient_account_id column to patients table")
        
        conn.commit()
        
        # Create users table (for doctor login)
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INT AUTO_INCREMENT PRIMARY KEY,
                username VARCHAR(50) UNIQUE NOT NULL,
                password VARCHAR(100) NOT NULL,
                role VARCHAR(20) NOT NULL,
                department VARCHAR(50)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
        ''')
        
        # Create patient_accounts table (for patient login)
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS patient_accounts (
                id INT AUTO_INCREMENT PRIMARY KEY,
                email VARCHAR(100) UNIQUE NOT NULL,
                password VARCHAR(100) NOT NULL,
                full_name VARCHAR(100) NOT NULL,
                phone_number VARCHAR(20),
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
        ''')
        
        # Create patient_history table (to track all visits)
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS patient_history (
                id INT AUTO_INCREMENT PRIMARY KEY,
                patient_id INT NULL,
                patient_token VARCHAR(20),
                department VARCHAR(50),
                symptoms TEXT,
                report TEXT,
                visit_date DATETIME,
                status VARCHAR(20),
                INDEX idx_patient_id (patient_id),
                FOREIGN KEY (patient_id) REFERENCES patient_accounts(id) ON DELETE CASCADE
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
        ''')
        
        # Create doctors table (for email-based doctor login)
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS doctors (
                id INT AUTO_INCREMENT PRIMARY KEY,
                email VARCHAR(100) UNIQUE NOT NULL,
                password VARCHAR(100) NOT NULL,
                full_name VARCHAR(100) NOT NULL,
                department VARCHAR(50) NOT NULL,
                phone_number VARCHAR(20),
                specialization VARCHAR(100),
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                INDEX idx_email (email),
                INDEX idx_department (department)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
        ''')
        
        # Create admins table (for admin login)
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS admins (
                id INT AUTO_INCREMENT PRIMARY KEY,
                email VARCHAR(100) UNIQUE NOT NULL,
                password VARCHAR(100) NOT NULL,
                full_name VARCHAR(100) NOT NULL,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                INDEX idx_email (email)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
        ''')
        
        # Insert default admin if not exists
        cursor.execute('SELECT COUNT(*) FROM admins WHERE email = %s', ('admin@hospital.com',))
        if cursor.fetchone()[0] == 0:
            cursor.execute('''
                INSERT INTO admins (email, password, full_name) 
                VALUES (%s, %s, %s)
            ''', ('admin@hospital.com', 'admin123', 'Hospital Admin'))
        
        # Insert default doctors in new doctors table
        cursor.execute('SELECT COUNT(*) FROM doctors WHERE email = %s', ('dj@hospital.com',))
        if cursor.fetchone()[0] == 0:
            cursor.execute('''
                INSERT INTO doctors (email, password, full_name, department, specialization) 
                VALUES (%s, %s, %s, %s, %s)
            ''', ('dj@hospital.com', 'DJ1234567', 'DJ', 'General', 'General Physician'))
        
        # Insert default doctor users if not exists
        cursor.execute('SELECT COUNT(*) FROM users WHERE username = %s', ('doctor_cardio',))
        if cursor.fetchone()[0] == 0:
            cursor.execute('''
                INSERT INTO users (username, password, role, department) 
                VALUES (%s, %s, %s, %s)
            ''', ('doctor_cardio', 'doctor123', 'doctor', 'Cardiology'))
            
            cursor.execute('''
                INSERT INTO users (username, password, role, department) 
                VALUES (%s, %s, %s, %s)
            ''', ('doctor_neuro', 'doctor123', 'doctor', 'Neurology'))
            
            cursor.execute('''
                INSERT INTO users (username, password, role, department) 
                VALUES (%s, %s, %s, %s)
            ''', ('doctor_ortho', 'doctor123', 'doctor', 'Orthopedic'))
            
            # Add DJ doctor to old system as well
            cursor.execute('''
                INSERT INTO users (username, password, role, department) 
                VALUES (%s, %s, %s, %s)
            ''', ('dj', 'DJ1234567', 'doctor', 'General'))
        
        conn.commit()
        print("Database initialized successfully!")
        
    except Error as e:
        print(f"Error initializing database: {e}")
    finally:
        cursor.close()
        conn.close()

# Initialize database on startup
init_db()

def get_next_token(department):
    """Generate next token number for a department"""
    conn = get_db_connection()
    if conn is None:
        return None
    
    cursor = conn.cursor()
    
    try:
        cursor.execute('''
            SELECT token_no FROM patients 
            WHERE department = %s 
            ORDER BY id DESC LIMIT 1
        ''', (department,))
        
        result = cursor.fetchone()
        
        if result:
            last_token = result[0]
            try:
                last_num = int(last_token.split('-')[-1])
                next_num = last_num + 1
            except:
                next_num = 1
        else:
            next_num = 1
        
        dept_code = department[:5].upper()
        token_no = f"{dept_code}-{next_num:03d}"
        return token_no
        
    except Error as e:
        print(f"Error generating token: {e}")
        return None
    finally:
        cursor.close()
        conn.close()

# Authentication Decorators
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session or 'user_type' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

def doctor_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session or session.get('user_type') != 'doctor':
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

def patient_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session or session.get('user_type') != 'patient':
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'admin_id' not in session:
            flash('❌ You must be logged in as admin to access this page', 'danger')
            return redirect(url_for('admin_login'))
        return f(*args, **kwargs)
    return decorated_function

# Routes
@app.route('/')
def index():
    if 'user_id' in session and 'user_type' in session:
        if session['user_type'] == 'doctor':
            return redirect(url_for('dashboard'))
        elif session['user_type'] == 'patient':
            return redirect(url_for('patient_dashboard'))
    return redirect(url_for('login'))

@app.route('/register', methods=['GET', 'POST'])
def register():
    """Patient visit registration (without account)"""
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        department = request.form.get('department', '').strip()
        symptoms = request.form.get('symptoms', '').strip()
        
        if not name:
            flash('Please enter patient name', 'danger')
            return render_template('register.html')
        if not department:
            flash('Please select a department', 'danger')
            return render_template('register.html')
        if not symptoms:
            flash('Please describe the symptoms', 'danger')
            return render_template('register.html')
        
        token_no = get_next_token(department)
        if not token_no:
            flash('Error generating token. Please try again.', 'danger')
            return render_template('register.html')
        
        time_in = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        
        conn = get_db_connection()
        if conn is None:
            flash('Database connection failed. Please check if MySQL is running.', 'danger')
            return render_template('register.html')
        
        cursor = conn.cursor()
        try:
            # Guarantee patient_account_id column exists for relationships
            cursor.execute("SHOW COLUMNS FROM patients LIKE 'patient_account_id'")
            if not cursor.fetchone():
                cursor.execute('ALTER TABLE patients ADD COLUMN patient_account_id INT NULL')

            patient_account_id = None
            if session.get('user_type') == 'patient':
                patient_account_id = session.get('user_id')

            cursor.execute('''
                INSERT INTO patients (token_no, name, department, symptoms, status, time_in, patient_account_id)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
            ''', (token_no, name, department, symptoms, 'Waiting', time_in, patient_account_id))
            conn.commit()
            flash(f'Patient registered successfully! Token: {token_no}', 'success')
            return render_template('success.html', token=token_no, name=name)
        except Error as e:
            print(f"Error inserting patient: {e}")
            conn.rollback()
            flash('Failed to register patient. Please try again.', 'danger')
            return render_template('register.html')
        finally:
            cursor.close()
            conn.close()
    
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    """Combined login for Doctor and Patient"""
    if request.method == 'POST':
        user_type = request.form.get('user_type', '').strip()
        username_or_email = request.form.get('username_or_email', '').strip()
        password = request.form.get('password', '').strip()
        
        if not user_type or not username_or_email or not password:
            return render_template('login.html', error='Please fill all fields')
        
        conn = get_db_connection()
        if conn is None:
            return render_template('login.html', error='Database connection failed.')
        
        # Use buffered cursor to avoid "Unread result found" if result set is not fully consumed
        cursor = conn.cursor(dictionary=True, buffered=True)
        try:
            if user_type == 'doctor':
                print(f"DEBUG: Attempting doctor login with: {username_or_email}")
                # First try to find doctor by email (new system)
                cursor.execute('''
                    SELECT * FROM doctors WHERE email = %s AND password = %s
                ''', (username_or_email, password))
                user = cursor.fetchone()
                print(f"DEBUG: Email search result: {user}")
                
                if user:
                    session['user_id'] = user['id']
                    session['email'] = user['email']
                    session['full_name'] = user['full_name']
                    session['role'] = 'doctor'
                    session['department'] = user['department']
                    session['user_type'] = 'doctor'
                    flash(f'Welcome, Dr. {user["full_name"]}!', 'success')
                    return redirect(url_for('dashboard'))
                else:
                    # Fall back to old username system for backward compatibility
                    cursor.execute('''
                        SELECT * FROM users WHERE username = %s AND password = %s AND role = 'doctor'
                    ''', (username_or_email, password))
                    legacy_user = cursor.fetchone()
                    print(f"DEBUG: Username search result: {legacy_user}")
                    
                    if legacy_user:
                        session['user_id'] = legacy_user['id']
                        session['username'] = legacy_user['username']
                        session['role'] = legacy_user['role']
                        session['department'] = legacy_user['department']
                        session['user_type'] = 'doctor'
                        flash(f'Welcome, Dr. {legacy_user["username"]}!', 'success')
                        return redirect(url_for('dashboard'))
                    else:
                        print(f"DEBUG: No doctor found with credentials")
                        return render_template('login.html', error='Invalid doctor credentials')
            
            elif user_type == 'patient':
                cursor.execute('''
                    SELECT * FROM patient_accounts WHERE email = %s AND password = %s
                ''', (username_or_email, password))
                patient = cursor.fetchone()
                
                if patient:
                    session['user_id'] = patient['id']
                    session['email'] = patient['email']
                    session['full_name'] = patient['full_name']
                    session['phone_number'] = patient['phone_number']
                    session['user_type'] = 'patient'
                    flash(f'Welcome, {patient["full_name"]}!', 'success')
                    # Auto-enqueue patient if not already waiting or in consultation
                    try:
                        cursor.execute('''
                            SELECT COUNT(*) AS count FROM patients WHERE name = %s AND status IN ('Waiting', 'In Consultation')
                        ''', (patient['full_name'],))
                        existing = cursor.fetchone()
                        if not existing or existing.get('count', 0) == 0:
                            # Default department if patient has no chosen department
                            dept = 'General'
                            token_no = get_next_token(dept) or f"{dept[:5].upper()}-001"
                            time_in = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                            cursor2 = conn.cursor()
                            try:
                                cursor2.execute('''
                                    INSERT INTO patients (token_no, name, department, symptoms, status, time_in, patient_account_id)
                                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                                ''', (token_no, patient['full_name'], dept, 'Registered via account login', 'Waiting', time_in, patient['id']))
                                conn.commit()
                            except Error as e:
                                print(f"Error auto-enqueueing patient: {e}")
                                conn.rollback()
                            finally:
                                cursor2.close()
                    except Error as e:
                        print(f"Error checking existing patient queue: {e}")

                    return redirect(url_for('patient_dashboard'))
                else:
                    return render_template('login.html', error='Invalid email or password')
        except Error as e:
            print(f"Error during login: {e}")
            return render_template('login.html', error='Database error')
        finally:
            cursor.close()
            conn.close()
    
    return render_template('login.html')

@app.route('/patient_register', methods=['GET', 'POST'])
def patient_register():
    """Patient account registration"""
    if request.method == 'POST':
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '').strip()
        confirm_password = request.form.get('confirm_password', '').strip()
        full_name = request.form.get('full_name', '').strip()
        phone_number = request.form.get('phone_number', '').strip()
        
        # Validation
        if not all([email, password, confirm_password, full_name, phone_number]):
            flash('❌ Please fill all fields', 'danger')
            return render_template('patient_register.html')
        
        # Validate email format
        if not validate_email(email):
            flash('❌ Please enter a valid email address (e.g., patient@example.com)', 'danger')
            return render_template('patient_register.html')
        
        # Validate phone number
        if not validate_phone_number(phone_number):
            flash('❌ Please enter a valid phone number (at least 10 digits)', 'danger')
            return render_template('patient_register.html')
        
        # Format phone number
        formatted_phone = format_phone_number(phone_number)
        
        # Validate full name
        if len(full_name) < 3:
            flash('❌ Full name must be at least 3 characters long', 'danger')
            return render_template('patient_register.html')
        
        if not full_name.replace(' ', '').isalpha():
            flash('❌ Full name should contain only letters and spaces', 'danger')
            return render_template('patient_register.html')
        
        if password != confirm_password:
            flash('❌ Passwords do not match', 'danger')
            return render_template('patient_register.html')
        
        if len(password) < 6:
            flash('❌ Password must be at least 6 characters long', 'danger')
            return render_template('patient_register.html')
        
        if len(password) > 50:
            flash('❌ Password is too long (max 50 characters)', 'danger')
            return render_template('patient_register.html')
        
        conn = get_db_connection()
        if conn is None:
            flash('❌ Database connection failed. Please try again later', 'danger')
            return render_template('patient_register.html')
        
        cursor = conn.cursor()
        try:
            # Check if email already exists
            cursor.execute('''
                SELECT id FROM patient_accounts WHERE email = %s
            ''', (email,))
            if cursor.fetchone():
                flash('❌ Email already registered. Please use a different email or login', 'danger')
                return render_template('patient_register.html')
            
            # Insert new patient account
            cursor.execute('''
                INSERT INTO patient_accounts (email, password, full_name, phone_number)
                VALUES (%s, %s, %s, %s)
            ''', (email, password, full_name, formatted_phone))
            conn.commit()
            
            flash('✅ Account created successfully! Please login with your email and password', 'success')
            return redirect(url_for('login'))
        except Error as e:
            conn.rollback()
            print(f"Database error: {e}")
            flash('❌ Error creating account. Please try again', 'danger')
            return render_template('patient_register.html')
        finally:
            cursor.close()
            conn.close()
    
    return render_template('patient_register.html')


@app.route('/patient/raise_issue', methods=['POST'])
@patient_required
def patient_raise_issue():
    """Patient raises an issue / requests doctor consultation"""
    department = request.form.get('department', '').strip() or 'General'
    issue = request.form.get('issue', '').strip() or 'Requested consultation'

    conn = get_db_connection()
    if conn is None:
        return jsonify({'success': False, 'message': 'Database connection failed'}), 500

    cursor = conn.cursor()
    try:
        # ensure patients table has patient_account_id
        cursor.execute("SHOW COLUMNS FROM patients LIKE 'patient_account_id'")
        if not cursor.fetchone():
            cursor.execute('ALTER TABLE patients ADD COLUMN patient_account_id INT NULL')

        token_no = get_next_token(department) or f"{department[:5].upper()}-001"
        time_in = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        cursor.execute('''
            INSERT INTO patients (token_no, name, department, symptoms, status, time_in, patient_account_id)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
        ''', (token_no, session.get('full_name'), department, issue, 'Waiting', time_in, session.get('user_id')))
        conn.commit()
        return jsonify({'success': True, 'message': f'Request submitted. Token: {token_no}'}), 201
    except Error as e:
        print(f"Error raising issue: {e}")
        conn.rollback()
        return jsonify({'success': False, 'message': str(e)}), 500
    finally:
        cursor.close()
        conn.close()

@app.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out', 'success')
    return redirect(url_for('login'))

@app.route('/doctor_logout')
def doctor_logout():
    return redirect(url_for('logout'))

# Doctor Routes
@app.route('/dashboard')
@doctor_required
def dashboard():
    """Doctor dashboard - unified unified_dashboard"""
    return render_template('unified_dashboard.html')

@app.route('/next_patient', methods=['POST'])
@doctor_required
def next_patient():
    """Call next patient for consultation"""
    conn = get_db_connection()
    if conn is None:
        flash('Database connection failed', 'danger')
        return redirect(url_for('dashboard'))
    
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute('''
            SELECT * FROM patients 
            WHERE status = 'Waiting' AND department = %s
            ORDER BY time_in ASC
            LIMIT 1
        ''', (session.get('department'),))
        patient = cursor.fetchone()
        
        if patient:
            cursor.execute('''
                UPDATE patients SET status = 'In Consultation'
                WHERE id = %s
            ''', (patient['id'],))
            conn.commit()
            flash(f'Patient {patient["token_no"]} called for consultation', 'success')
        else:
            flash('No patients waiting', 'info')
    except Error as e:
        print(f"Error: {e}")
        conn.rollback()
        flash('Error calling next patient', 'danger')
    finally:
        cursor.close()
        conn.close()
    
    return redirect(url_for('dashboard'))

@app.route('/doctor/queue', methods=['GET'])
@doctor_required
def doctor_queue():
    """Return JSON list of patients for the logged-in doctor's department"""
    conn = get_db_connection()
    if conn is None:
        return jsonify({'success': False, 'message': 'Database connection failed', 'patients': []}), 500

    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute('''
            SELECT id, token_no, name, department, symptoms, status, time_in, time_out
            FROM patients
            WHERE department = %s
            ORDER BY 
                CASE status
                    WHEN 'In Consultation' THEN 1
                    WHEN 'Waiting' THEN 2
                    WHEN 'Completed' THEN 3
                    ELSE 4
                END,
                time_in ASC
        ''', (session.get('department'),))
        patients = cursor.fetchall()
        return jsonify({'success': True, 'patients': patients})
    except Error as e:
        print(f"Error fetching doctor queue: {e}")
        return jsonify({'success': False, 'message': str(e), 'patients': []}), 500
    finally:
        cursor.close()
        conn.close()


@app.route('/api/doctor/patients')
@doctor_required
def api_doctor_patients():
    """API endpoint for live patient queue updates with statistics"""
    conn = get_db_connection()
    if conn is None:
        return jsonify({'success': False, 'message': 'Database connection failed', 'patients': [], 'total_waiting': 0, 'total_completed': 0, 'in_consultation': 0}), 500

    cursor = conn.cursor(dictionary=True)
    try:
        # Get all patients for the doctor's department
        cursor.execute('''
            SELECT id, token_no, name, department, symptoms, status, time_in, time_out
            FROM patients
            WHERE department = %s
            ORDER BY 
                CASE status
                    WHEN 'In Consultation' THEN 1
                    WHEN 'Waiting' THEN 2
                    WHEN 'Completed' THEN 3
                    ELSE 4
                END,
                time_in ASC
        ''', (session.get('department'),))
        patients = cursor.fetchall()
        
        # Get statistics
        cursor.execute('SELECT COUNT(*) as count FROM patients WHERE status = "Waiting" AND department = %s', (session.get('department'),))
        total_waiting = cursor.fetchone()['count']
        
        cursor.execute('SELECT COUNT(*) as count FROM patients WHERE status = "Completed" AND department = %s', (session.get('department'),))
        total_completed = cursor.fetchone()['count']
        
        cursor.execute('SELECT COUNT(*) as count FROM patients WHERE status = "In Consultation" AND department = %s', (session.get('department'),))
        in_consultation = cursor.fetchone()['count']
        
        return jsonify({
            'success': True, 
            'patients': patients,
            'total_waiting': total_waiting,
            'total_completed': total_completed,
            'in_consultation': in_consultation
        })
    except Error as e:
        print(f"Error fetching doctor queue stats: {e}")
        return jsonify({'success': False, 'message': str(e), 'patients': [], 'total_waiting': 0, 'total_completed': 0, 'in_consultation': 0}), 500
    finally:
        cursor.close()
        conn.close()


@app.route('/doctor/set_status', methods=['POST'])
@doctor_required
def doctor_set_status():
    """Set patient status (In Consultation / Completed) by doctor action"""
    data = request.get_json() or {}
    patient_id = data.get('patient_id')
    new_status = data.get('status')
    if not patient_id or not new_status:
        return jsonify({'success': False, 'message': 'Missing parameters'}), 400

    conn = get_db_connection()
    if conn is None:
        return jsonify({'success': False, 'message': 'Database connection failed'}), 500

    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute('SELECT * FROM patients WHERE id = %s AND department = %s', (patient_id, session.get('department')))
        patient = cursor.fetchone()
        if not patient:
            return jsonify({'success': False, 'message': 'Patient not found'}), 404

        if new_status == 'In Consultation':
            cursor.execute('UPDATE patients SET status = %s WHERE id = %s', (new_status, patient_id))
        elif new_status == 'Completed':
            time_out = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            cursor.execute('UPDATE patients SET status = %s, time_out = %s WHERE id = %s', (new_status, time_out, patient_id))
        else:
            cursor.execute('UPDATE patients SET status = %s WHERE id = %s', (new_status, patient_id))

        conn.commit()
        return jsonify({'success': True, 'message': 'Status updated'})
    except Error as e:
        print(f"Error updating patient status: {e}")
        conn.rollback()
        return jsonify({'success': False, 'message': str(e)}), 500
    finally:
        cursor.close()
        conn.close()

@app.route('/patient_detail/<int:patient_id>', methods=['GET', 'POST'])
@doctor_required
def patient_detail(patient_id):
    """View and add report for patient"""
    conn = get_db_connection()
    if conn is None:
        flash('Database connection failed', 'danger')
        return redirect(url_for('dashboard'))
    
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute('SELECT * FROM patients WHERE id = %s', (patient_id,))
        patient = cursor.fetchone()
        
        if not patient:
            flash('Patient not found', 'danger')
            return redirect(url_for('dashboard'))
        
        if request.method == 'POST':
            report = request.form.get('report', '').strip()
            if report:
                report_date = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                # First: Update patients table with report
                cursor.execute('''
                    UPDATE patients SET report = %s, report_date = %s
                    WHERE id = %s
                ''', (report, report_date, patient_id))
                conn.commit()
                flash('Report added successfully', 'success')
                patient['report'] = report
                patient['report_date'] = report_date

                # Second: Also insert into patient_history for long-term record keeping (always use token matching)
                try:
                    patient_token = patient.get('token_no')
                    patient_account_id = patient.get('patient_account_id')
                    
                    # If no direct link, try to find account by name
                    if not patient_account_id:
                        cursor_account = conn.cursor(dictionary=True, buffered=True)
                        try:
                            cursor_account.execute('''
                                SELECT id FROM patient_accounts WHERE full_name = %s LIMIT 1
                            ''', (patient.get('name'),))
                            account = cursor_account.fetchone()
                            if account:
                                patient_account_id = account['id']
                                cursor.execute('UPDATE patients SET patient_account_id = %s WHERE id = %s', (patient_account_id, patient_id))
                                conn.commit()
                        except Error as e:
                            print(f"Error resolving patient account for history: {e}")
                        finally:
                            cursor_account.close()
                    
                    # Always insert to patient_history - use token as backup for linking
                    cursor_hist = conn.cursor(buffered=True)
                    try:
                        cursor_hist.execute('''
                            INSERT INTO patient_history (patient_id, patient_token, department, symptoms, report, visit_date, status)
                            VALUES (%s, %s, %s, %s, %s, %s, %s)
                        ''', (
                            patient_account_id,
                            patient_token,
                            patient.get('department'),
                            patient.get('symptoms'),
                            report,
                            report_date,
                            patient.get('status') or 'Completed'
                        ))
                        conn.commit()
                        print(f"[DEBUG] Inserted into patient_history: patient_id={patient_account_id}, token={patient_token}")
                    except Error as e:
                        print(f"Error inserting into patient_history: {e}")
                        conn.rollback()
                    finally:
                        cursor_hist.close()
                        
                except Error as e:
                    print(f"Error in report process: {e}")
        
        return render_template('patient_detail.html', patient=patient)
    except Error as e:
        print(f"Error: {e}")
        flash('Error processing request', 'danger')
        return redirect(url_for('dashboard'))
    finally:
        cursor.close()
        conn.close()

@app.route('/complete_patient/<int:patient_id>', methods=['POST'])
@doctor_required
def complete_patient(patient_id):
    """Mark patient consultation as complete"""
    conn = get_db_connection()
    if conn is None:
        flash('Database connection failed', 'danger')
        return redirect(url_for('dashboard'))
    
    time_out = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute('SELECT * FROM patients WHERE id = %s', (patient_id,))
        patient = cursor.fetchone()
        
        if patient:
            cursor.execute('''
                UPDATE patients SET status = 'Completed', time_out = %s
                WHERE id = %s
            ''', (time_out, patient_id))
            conn.commit()

            # Ensure that this visit is recorded in patient_history for patient dashboard
            try:
                patient_account_id = patient.get('patient_account_id')
                if not patient_account_id:
                    account_cursor = conn.cursor(dictionary=True)
                    try:
                        account_cursor.execute('SELECT id FROM patient_accounts WHERE full_name = %s LIMIT 1', (patient.get('name'),))
                        account_row = account_cursor.fetchone()
                        if account_row:
                            patient_account_id = account_row['id']
                            cursor.execute('UPDATE patients SET patient_account_id = %s WHERE id = %s', (patient_account_id, patient_id))
                            conn.commit()
                    except Error as e:
                        print(f"Error resolving patient account for completion history: {e}")
                    finally:
                        account_cursor.close()

                hist_cursor = conn.cursor()
                hist_cursor.execute('''
                    INSERT INTO patient_history (patient_id, patient_token, department, symptoms, report, visit_date, status)
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                ''', (
                    patient_account_id,
                    patient.get('token_no'),
                    patient.get('department'),
                    patient.get('symptoms'),
                    patient.get('report'),
                    time_out,
                    'Completed'
                ))
                conn.commit()
            except Error as e:
                print(f"Error inserting completed visit into patient_history: {e}")
                conn.rollback()
            finally:
                try:
                    hist_cursor.close()
                except:
                    pass

            flash(f'Consultation completed for {patient["token_no"]}', 'success')
        else:
            flash('Patient not found', 'danger')
    except Error as e:
        print(f"Error: {e}")
        conn.rollback()
        flash('Error completing consultation', 'danger')
    finally:
        cursor.close()
        conn.close()
    
    return redirect(url_for('dashboard'))

@app.route('/queue')
def queue():
    """Public queue view"""
    conn = get_db_connection()
    if conn is None:
        return render_template('queue.html', patients=[], completed_patients=[])
    
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute('''
            SELECT * FROM patients 
            ORDER BY 
                CASE status
                    WHEN 'In Consultation' THEN 1
                    WHEN 'Waiting' THEN 2
                    WHEN 'Completed' THEN 3
                    ELSE 4
                END,
                time_in DESC
        ''')
        patients = cursor.fetchall()
        
        cursor.execute('''
            SELECT * FROM patients 
            WHERE status = 'Completed'
            ORDER BY time_out DESC
            LIMIT 10
        ''')
        completed_patients = cursor.fetchall()
        
        return render_template('queue.html', patients=patients, completed_patients=completed_patients)
    except Error as e:
        print(f"Error: {e}")
        return render_template('queue.html', patients=[], completed_patients=[])
    finally:
        cursor.close()
        conn.close()

@app.route('/api/queue')
def api_queue():
    """API endpoint for AJAX queue updates"""
    conn = get_db_connection()
    if conn is None:
        return jsonify([])
    
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute('''
            SELECT * FROM patients 
            ORDER BY 
                CASE status
                    WHEN 'In Consultation' THEN 1
                    WHEN 'Waiting' THEN 2
                    WHEN 'Completed' THEN 3
                    ELSE 4
                END,
                time_in DESC
        ''')
        patients = cursor.fetchall()
        
        patients_list = []
        for patient in patients:
            time_in_str = None
            time_out_str = None
            
            try:
                if patient['time_in']:
                    if isinstance(patient['time_in'], str):
                        time_in_str = patient['time_in']
                    else:
                        time_in_str = patient['time_in'].strftime('%Y-%m-%d %H:%M:%S')
            except:
                pass
            
            try:
                if patient.get('time_out'):
                    if isinstance(patient['time_out'], str):
                        time_out_str = patient['time_out']
                    else:
                        time_out_str = patient['time_out'].strftime('%Y-%m-%d %H:%M:%S')
            except:
                pass
            
            patients_list.append({
                'id': patient['id'],
                'token_no': patient['token_no'],
                'name': patient['name'],
                'department': patient['department'],
                'symptoms': patient['symptoms'],
                'status': patient['status'],
                'time_in': time_in_str,
                'time_out': time_out_str
            })
        
        return jsonify(patients_list)
    except Error as e:
        print(f"Error: {e}")
        return jsonify([])
    finally:
        cursor.close()
        conn.close()

# Patient Routes
@app.route('/patient_dashboard')
@patient_required
def patient_dashboard():
    """Patient dashboard showing profile and visit history"""
    conn = get_db_connection()
    if conn is None:
        return render_template('patient_dashboard.html', patient_info=None, visit_history=[])

    cursor = conn.cursor(dictionary=True)
    try:
        patient_id = session['user_id']

        cursor.execute('''
            SELECT * FROM patient_accounts WHERE id = %s
        ''', (patient_id,))
        patient_info = cursor.fetchone()

        # Get visit history from patient_history table, always include records bound by patient_id or linked patient token
        cursor.execute('''
            SELECT * FROM patient_history
            WHERE patient_id = %s
            OR patient_token IN (
                SELECT token_no FROM patients WHERE patient_account_id = %s
            )
            ORDER BY visit_date DESC
        ''', (patient_id, patient_id))
        visit_history = cursor.fetchall() or []

        # Also include active queue rows from patients table (for current/pending visits)
        cursor.execute('''
            SELECT * FROM patients
            WHERE patient_account_id = %s
            ORDER BY time_in DESC
        ''', (patient_id,))
        patient_rows = cursor.fetchall() or []

        # Also check for visits registered by patient NAME (fallback for old registrations without account link)
        if patient_info and patient_info.get('full_name'):
            cursor.execute('''
                SELECT * FROM patients
                WHERE name = %s AND patient_account_id IS NULL
                ORDER BY time_in DESC
                LIMIT 10
            ''', (patient_info.get('full_name'),))
            name_matched_rows = cursor.fetchall() or []
            patient_rows.extend(name_matched_rows)

        # Merge patient queue rows - avoid duplication by token and ID
        existing_tokens = {x.get('patient_token') for x in visit_history if x.get('patient_token')}
        existing_ids = {x.get('id') for x in visit_history if x.get('id')}

        for row in patient_rows:
            token_no = row.get('token_no')
            row_id = row.get('id')
            if (not token_no or token_no in existing_tokens) or (row_id and row_id in existing_ids):
                continue
            
            # Extract report - ensure it's present even if None
            report_text = row.get('report')
            visit_entry = {
                'id': row.get('id'),
                'patient_id': row.get('patient_account_id'),
                'patient_token': token_no,
                'department': row.get('department'),
                'symptoms': row.get('symptoms'),
                'report': report_text,  # Explicitly assign report from patients table
                'visit_date': row.get('time_out') or row.get('time_in'),
                'status': row.get('status')
            }
            visit_history.append(visit_entry)
            if report_text:
                print(f"[DEBUG] Merged patient row with report: token={token_no}, report_preview={report_text[:50]}")


        return render_template('patient_dashboard.html', 
                             patient_info=patient_info,
                             visit_history=visit_history)
    except Error as e:
        print(f"Error: {e}")
        return render_template('patient_dashboard.html', 
                             patient_info=None,
                             visit_history=[])
    finally:
        cursor.close()
        conn.close()

@app.route('/patient_profile')
@patient_required
def patient_profile():
    """Patient profile with full history and reports"""
    conn = get_db_connection()
    if conn is None:
        return render_template('patient_profile.html', 
                             patient_info=None,
                             all_visits=[])
    
    cursor = conn.cursor(dictionary=True)
    try:
        patient_id = session['user_id']
        
        cursor.execute('''
            SELECT * FROM patient_accounts WHERE id = %s
        ''', (patient_id,))
        patient_info = cursor.fetchone()
        
        # Get all visits including reports
        cursor.execute('''
            SELECT * FROM patient_history 
            WHERE patient_id = %s
            ORDER BY visit_date DESC
        ''', (patient_id,))
        all_visits = cursor.fetchall()
        
        return render_template('patient_profile.html', 
                             patient_info=patient_info,
                             all_visits=all_visits)
    except Error as e:
        print(f"Error: {e}")
        return render_template('patient_profile.html', 
                             patient_info=None,
                             all_visits=[])
    finally:
        cursor.close()
        conn.close()

# =============== ADMIN ROUTES ===============

@app.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    """Admin login page"""
    if request.method == 'POST':
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '').strip()
        
        if not email or not password:
            flash('❌ Please fill all fields', 'danger')
            return render_template('admin_login.html')
        
        conn = get_db_connection()
        if conn is None:
            flash('❌ Database connection failed', 'danger')
            return render_template('admin_login.html')
        
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute('''
                SELECT * FROM admins WHERE email = %s AND password = %s
            ''', (email, password))
            admin = cursor.fetchone()
            
            if admin:
                session['admin_id'] = admin['id']
                session['admin_email'] = admin['email']
                session['admin_name'] = admin['full_name']
                session['admin'] = True
                session['role'] = 'admin'
                flash(f'✅ Welcome, {admin["full_name"]}!', 'success')
                return redirect(url_for('admin_dashboard'))
            else:
                flash('❌ Invalid admin credentials', 'danger')
        except Error as e:
            print(f"Error during admin login: {e}")
            flash('❌ Database error', 'danger')
        finally:
            cursor.close()
            conn.close()
    
    return render_template('admin_login.html')

@app.route('/admin/dashboard', methods=['GET', 'POST'])
@admin_required
def admin_dashboard():
    """Admin dashboard with doctor, user, and appointment management"""
    if 'admin' not in session and 'admin_id' not in session:
        return redirect(url_for('admin_login'))

    conn = get_db_connection()
    if conn is None:
        flash('❌ Database connection failed', 'danger')
        return render_template(
            'unified_dashboard.html',
            total_doctors=0,
            total_patients=0,
            total_appointments=0,
            recent_appointments=[],
            doctors=[],
            users=[],
            appointments=[],
            admin_section='admin-dashboard'
        )

    cursor = conn.cursor(dictionary=True)
    allowed_status = {'Waiting', 'In Progress', 'Completed'}

    try:
        if request.method == 'POST':
            action = request.form.get('action', '').strip()

            if action == 'delete_doctor':
                doctor_id = request.form.get('doctor_id', type=int)
                if doctor_id:
                    cursor.execute('DELETE FROM doctors WHERE id = %s', (doctor_id,))
                    conn.commit()
                    flash('✅ Doctor deleted successfully', 'success')
                else:
                    flash('❌ Invalid doctor selected', 'danger')
                return redirect(url_for('admin_dashboard', section='admin-doctors'))

            if action == 'delete_user':
                user_id = request.form.get('user_id', type=int)
                if user_id:
                    cursor.execute('DELETE FROM patient_accounts WHERE id = %s', (user_id,))
                    conn.commit()
                    flash('✅ User deleted successfully', 'success')
                else:
                    flash('❌ Invalid user selected', 'danger')
                return redirect(url_for('admin_dashboard', section='admin-users'))

            if action == 'update_status':
                appointment_id = request.form.get('appointment_id', type=int)
                new_status = request.form.get('status', '').strip()
                if appointment_id and new_status in allowed_status:
                    cursor.execute(
                        'UPDATE patients SET status = %s WHERE id = %s',
                        (new_status, appointment_id)
                    )
                    conn.commit()
                    flash('✅ Appointment status updated', 'success')
                else:
                    flash('❌ Invalid appointment or status', 'danger')
                return redirect(url_for('admin_dashboard', section='admin-appointments'))

        cursor.execute('SELECT COUNT(*) AS total FROM doctors')
        total_doctors = cursor.fetchone()['total']

        cursor.execute('SELECT COUNT(*) AS total FROM patient_accounts')
        total_patients = cursor.fetchone()['total']

        cursor.execute('SELECT COUNT(*) AS total FROM patients')
        total_appointments = cursor.fetchone()['total']

        cursor.execute('''
            SELECT p.name AS patient_name,
                   d.full_name AS doctor_name,
                   p.token_no,
                   p.status
            FROM patients p
            LEFT JOIN doctors d ON d.department = p.department
            ORDER BY p.time_in DESC
            LIMIT 5
        ''')
        recent_appointments = cursor.fetchall()

        cursor.execute('''
            SELECT id, full_name, specialization, department
            FROM doctors
            ORDER BY created_at DESC
        ''')
        doctors = cursor.fetchall()

        cursor.execute('''
            SELECT id, full_name, email
            FROM patient_accounts
            ORDER BY created_at DESC
        ''')
        users = cursor.fetchall()

        cursor.execute('''
            SELECT p.id,
                   p.name AS patient_name,
                   d.full_name AS doctor_name,
                   p.token_no,
                   p.status
            FROM patients p
            LEFT JOIN doctors d ON d.department = p.department
            ORDER BY p.time_in DESC
        ''')
        appointments = cursor.fetchall()

        selected_section = request.args.get('section', 'admin-dashboard')
        return render_template(
            'unified_dashboard.html',
            total_doctors=total_doctors,
            total_patients=total_patients,
            total_appointments=total_appointments,
            recent_appointments=recent_appointments,
            doctors=doctors,
            users=users,
            appointments=appointments,
            admin_section=selected_section
        )
    except Error as e:
        print(f"Error in admin dashboard: {e}")
        flash('❌ Failed to load admin dashboard data', 'danger')
        return render_template(
            'unified_dashboard.html',
            total_doctors=0,
            total_patients=0,
            total_appointments=0,
            recent_appointments=[],
            doctors=[],
            users=[],
            appointments=[],
            admin_section='admin-dashboard'
        )
    finally:
        cursor.close()
        conn.close()

@app.route('/admin/add_doctor', methods=['POST'])
@admin_required
def add_doctor():
    """Add new doctor"""
    email = request.form.get('email', '').strip()
    password = request.form.get('password', '').strip()
    full_name = request.form.get('full_name', '').strip()
    department = request.form.get('department', '').strip()
    specialization = request.form.get('specialization', '').strip()
    phone_number = request.form.get('phone_number', '').strip()
    
    # Validation
    if not email or not password or not full_name or not department:
        return jsonify({'success': False, 'message': '❌ Please fill all required fields'}), 400
    
    if not validate_email(email):
        return jsonify({'success': False, 'message': '❌ Invalid email format'}), 400
    
    if len(password) < 6:
        return jsonify({'success': False, 'message': '❌ Password must be at least 6 characters'}), 400
    
    conn = get_db_connection()
    if conn is None:
        return jsonify({'success': False, 'message': '❌ Database connection failed'}), 500
    
    cursor = conn.cursor(dictionary=True)
    try:
        # Check if email already exists
        cursor.execute('SELECT id FROM doctors WHERE email = %s', (email,))
        if cursor.fetchone():
            return jsonify({'success': False, 'message': '❌ Email already registered'}), 400
        
        # Insert new doctor
        cursor.execute('''
            INSERT INTO doctors (email, password, full_name, department, specialization, phone_number)
            VALUES (%s, %s, %s, %s, %s, %s)
        ''', (email, password, full_name, department, specialization, phone_number))
        
        conn.commit()
        return jsonify({
            'success': True, 
            'message': f'✅ Doctor {full_name} added successfully!'
        }), 201
        
    except Error as e:
        print(f"Error adding doctor: {e}")
        return jsonify({'success': False, 'message': f'❌ Database error: {str(e)}'}), 500
    finally:
        cursor.close()
        conn.close()

@app.route('/admin/delete_doctor/<int:doctor_id>', methods=['POST'])
@admin_required
def delete_doctor(doctor_id):
    """Delete a doctor"""
    conn = get_db_connection()
    if conn is None:
        return jsonify({'success': False, 'message': '❌ Database connection failed'}), 500
    
    cursor = conn.cursor(dictionary=True)
    try:
        # Get doctor name before deleting
        cursor.execute('SELECT full_name FROM doctors WHERE id = %s', (doctor_id,))
        doctor = cursor.fetchone()
        
        if not doctor:
            return jsonify({'success': False, 'message': '❌ Doctor not found'}), 404
        
        # Delete the doctor
        cursor.execute('DELETE FROM doctors WHERE id = %s', (doctor_id,))
        conn.commit()
        
        return jsonify({
            'success': True,
            'message': f'✅ Doctor {doctor["full_name"]} deleted successfully!'
        }), 200
        
    except Error as e:
        print(f"Error deleting doctor: {e}")
        return jsonify({'success': False, 'message': f'❌ Database error'}), 500
    finally:
        cursor.close()
        conn.close()

@app.route('/admin/logout')
def admin_logout():
    """Admin logout"""
    session.clear()
    flash('✅ You have been logged out', 'success')
    return redirect(url_for('admin_login'))

if __name__ == '__main__':
    # Allow configurable host/port via environment for XAMPP / local proxy scenarios
    host = os.environ.get('FLASK_RUN_HOST', '127.0.0.1')
    port = int(os.environ.get('PORT', 5000))
    debug_flag = os.environ.get('FLASK_DEBUG', 'False').lower() in ('1', 'true', 'yes')
    app.run(host=host, port=port, debug=debug_flag)
