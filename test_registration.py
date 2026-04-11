import requests
import json
import time

BASE_URL = "http://127.0.0.1:5000"

# Create a session for cookies/sessions
session = requests.Session()

try:
    # First, get the register page (to establish session if needed)
    print("[INFO] Navigating to register page...")
    resp = session.get(f"{BASE_URL}/register", timeout=5)
    print(f"[INFO] Status: {resp.status_code}")

    # Submit registration form
    print("\n[INFO] Submitting patient registration...")
    data = {
        'name': 'Test Patient ' + str(int(time.time())),
        'department': 'Cardiology',
        'symptoms': 'Chest pain and shortness of breath'
    }

    resp = session.post(f"{BASE_URL}/register", data=data, allow_redirects=True, timeout=5)
    print(f"[INFO] Status: {resp.status_code}")
    print(f"[INFO] Response URL: {resp.url}")

    # Check if success page appeared
    if 'success.html' in resp.text or 'Token' in resp.text:
        print("[SUCCESS] Registration page returned success response!")
    else:
        print("[WARNING] Response doesn't appear to show success page")

    # Try to fetch the queue to see if patient appears
    print("\n[INFO] Fetching patient queue...")
    resp = session.get(f"{BASE_URL}/queue", timeout=5)
    if data['name'] in resp.text:
        print(f"[SUCCESS] Patient '{data['name']}' found in queue HTML!")
    else:
        print("[INFO] Patient not visible in queue HTML yet")

    print("\n[INFO] Test completed successfully!")
except Exception as e:
    print(f"[ERROR] {type(e).__name__}: {e}")
    import traceback
    traceback.print_exc()
