import mysql.connector
from datetime import datetime

DB_CONFIG = {
    'host': 'localhost',
    'user': 'root',
    'password': '',
    'database': 'hospital_queue',
    'charset': 'utf8mb4',
    'autocommit': True
}

try:
    print("[DEBUG] Connecting to MySQL...")
    conn = mysql.connector.connect(**DB_CONFIG)
    print("[DEBUG] Connected successfully!")
    
    cursor = conn.cursor()
    
    # Direct insert
    token_no = "DIRECT-TEST-001"
    name = "Direct Test Patient"
    department = "Cardiology"
    symptoms = "Test symptoms"
    time_in = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    
    print(f"[DEBUG] Inserting: token={token_no}, name={name}, time_in={time_in}")
    cursor.execute('''
        INSERT INTO patients (token_no, name, department, symptoms, status, time_in)
        VALUES (%s, %s, %s, %s, %s, %s)
    ''', (token_no, name, department, symptoms, 'Waiting', time_in))
    
    print(f"[DEBUG] Rows affected: {cursor.rowcount}")
    print("[DEBUG] Autocommit is on, data should be committed automatically")
    
    # Verify insert
    cursor.execute("SELECT * FROM patients WHERE token_no = %s", (token_no,))
    result = cursor.fetchone()
    if result:
        print(f"[SUCCESS] Data found in database: {result}")
    else:
        print("[ERROR] Data not found after insert!")
    
    cursor.close()
    conn.close()
except Exception as e:
    print(f"[ERROR] {type(e).__name__}: {e}")
    import traceback
    traceback.print_exc()
