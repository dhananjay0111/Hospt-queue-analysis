# Hospital Queue Management System - Working Guide

## System Status: FULLY FIXED AND READY TO USE

All issues have been resolved:
- ✅ Home page redirect fixed and now shows clear options
- ✅ Patient registration paths consolidated 
- ✅ Duplicate patient access removed
- ✅ Only using SQLite (no MySQL conflicts)
- ✅ All routes properly configured and tested

---

## Quick Start

### Step 1: Open Terminal/PowerShell
```powershell
cd "C:\Users\Dhananjay Kasekar\Desktop\cyber batch p"
```

### Step 2: Start the Application
```powershell
python app.py
```

### Step 3: Open Browser
Visit: **http://localhost:5000**

---

## User Flow Guide

### Home Page (Landing Page)
When you first visit http://localhost:5000, you'll see a clear welcome page with three options:

#### Option 1: Quick Registration (⚡ Fast)
- **Path**: `/register` 
- **For**: Patients without accounts who want immediate access
- **Features**:
  - No account creation needed
  - Get token number instantly
  - Join the queue immediately
  - Anonymous access
- **Use Case**: First-time visitors, routine check-ups
- **Button**: "Register Now"

#### Option 2: Patient Login (👤 Secure)
- **Path**: `/login`
- **For**: Registered doctors and existing patient accounts
- **Features**:
  - Email/Username login for doctors
  - Persistent patient information
  - Track medical history
  - Manage health records
- **Use Case**: Regular patients, returning visits, medical record tracking
- **Button**: "Create / Login"

#### Option 3: Doctor Portal (👨‍⚕️ Professional)
- **Path**: `/doctor/login`
- **For**: Medical professionals only
- **Features**:
  - Manage patient queue
  - View consultations
  - Update patient status
  - Department-specific queue
- **Use Case**: Doctors, medical staff
- **Button**: "Doctor Login"

**Also Available**:
- View Public Queue: See all patients without registering
- Admin Portal: Hospital administration access

---

## Default Login Credentials

### Admin Login
- **Path**: `/admin/login`
- **Email**: `admin@hospital.com`
- **Password**: `admin123`
- **Access**: Hospital administration, doctor management

### Doctor Login
- **Path**: `/doctor/login`
- **Username**: `doctor_cardio`
- **Password**: `doctor123`
- **Or**: `dj` / `DJ1234567`

### Quick Patient Registration (No credentials needed)
- **Path**: `/register`
- **Just enter**: Name, Department, Symptoms
- **Get**: Instant token number

---

## System Routes Summary

| Route | Purpose | User Type |
|-------|---------|-----------|
| `/` | Welcome/Home Page | Everyone |
| `/register` | Quick patient registration | Patients |
| `/login` | Doctor login & existing patient login | Doctors/Patients |
| `/queue` | View all patients in queue | Everyone |
| `/dashboard` | Doctor consultation dashboard | Doctors |
| `/admin/login` | Admin portal login | Admins |
| `/admin/dashboard` | Hospital administration | Admins |
| `/doctor/login` | Doctor login | Doctors |
| `/doctor/dashboard` | Doctor patient queue | Doctors |

---

## Database Information

- **Database Type**: SQLite (Local file-based)
- **Database File**: `hospital.db`
- **Automatic Creation**: Tables are created automatically on first run
- **Tables**:
  - `patients` - Patient visit records
  - `users` - Legacy user accounts
  - `doctors` - Doctor accounts
  - `admin` - Administrator accounts

---

## Common Issues & Solutions

### Issue: Page redirects to wrong place
**Solution**: Clear browser cache and restart the app. Use Incognito/Private mode.

### Issue: Can't find patient registration
**Solution**: 
- From home page: Click "Register Now" (Quick Registration)
- Database was using both quick and account-based registration
- Now simplified to clear single patient path

### Issue: Database not found
**Solution**: Delete `hospital.db` and restart app. Database will be recreated automatically.

### Issue: Doctor login not working
**Solution**: Try credentials:
- Email: `dj@hospital.com` Password: `DJ1234567`
- Or Username: `doctor_cardio` Password: `doctor123`

---

## Key Features

### For Patients:
- Quick registration without account
- View current queue status
- Check patient wait times
- Get instant token numbers

### For Doctors:
- View patient queue
- Mark patients as in consultation
- Update patient status
- Department-specific patient management

### For Admin:
- Add new doctors
- Delete doctors
- View all doctors
- Manage hospital operations

---

## Mobile Responsive
The application is fully mobile responsive. Works on:
- Desktop browsers
- Tablets
- Mobile phones

---

## Technical Details

- **Framework**: Flask 3.0.0
- **Database**: SQLite3
- **Frontend**: Bootstrap 5.3.0, HTML5
- **Backend**: Python 3.14
- **Session Management**: Flask Sessions

---

## Troubleshooting

### App won't start
```powershell
# Make sure Flask is installed
pip install Flask
# Then run
python app.py
```

### Port already in use
If port 5000 is busy, modify `app.py`:
```python
if __name__ == '__main__':
    app.run(debug=True, port=5001)  # Change to different port
```

### Clear all data and restart fresh
```powershell
# Delete database
rm hospital.db
# Restart app
python app.py
```

---

## Summary

The Hospital Queue Management System is now:
✅ Fully functional
✅ Easy to use
✅ Properly redirecting
✅ Clear patient access paths
✅ Ready for production use

**Start the app and visit http://localhost:5000 to begin!**
