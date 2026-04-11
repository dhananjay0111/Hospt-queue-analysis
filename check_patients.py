import mysql.connector

DB_CONFIG = {
    'host': 'localhost',
    'user': 'root',
    'password': '',
    'database': 'hospital_queue',
    'charset': 'utf8mb4'
}

try:
    conn = mysql.connector.connect(**DB_CONFIG)
    cursor = conn.cursor(dictionary=True)
    
    print("[INFO] Querying patients table...")
    cursor.execute("SELECT * FROM patients ORDER BY id DESC LIMIT 5")
    patients = cursor.fetchall()
    
    if patients:
        print(f"\n[SUCCESS] Found {len(patients)} patient(s):\n")
        for p in patients:
            print(f"  ID: {p['id']}, Token: {p['token_no']}, Name: {p['name']}, Dept: {p['department']}, Status: {p['status']}")
    else:
        print("[WARNING] No patients found in database!")
    
    cursor.close()
    conn.close()
except Exception as e:
    print(f"[ERROR] {type(e).__name__}: {e}")
