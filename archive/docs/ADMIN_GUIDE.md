# 🔐 Admin Portal - Complete Guide

## Overview

The Hospital Queue Management System now includes a complete **Admin Portal** for managing doctor accounts and credentials.

---

## 🔑 Admin Login Credentials

```
Email:    admin@hospital.com
Password: admin123
```

**⚠️ IMPORTANT:** Change the admin password immediately after first login!

---

## 📍 Access Points

### From Login Page
1. Go to `http://localhost:5000`
2. Click the **"Admin Portal"** button at the bottom
3. Login with admin credentials above

### Direct Link
```
http://localhost:5000/admin/login
```

---

## 👨‍💼 Admin Dashboard Features

### 1. View All Doctors
- See complete list of all registered doctors
- View doctor details including:
  - Full Name
  - Email Address
  - Department
  - Specialization
  - Phone Number
  - Date Added

### 2. Add New Doctor
Fill the form with doctor details:

| Field | Description | Example |
|-------|-------------|---------|
| **Full Name** * | Doctor's full name | Dr. Sarah Johnson |
| **Email** * | Doctor's login email | sarah.johnson@hospital.com |
| **Password** * | Minimum 6 characters | SecurePass123 |
| **Department** * | Medical department | Cardiology |
| **Specialization** | Area of expertise | Heart Surgery |
| **Phone Number** | Contact number | 555-123-4567 |

*Fields marked with * are required

### 3. Delete Doctor
- Click the **"Delete"** button on any doctor card
- Confirm deletion
- Doctor account will be removed from the system

---

## 🏥 Database Structure

### Doctors Table
```sql
CREATE TABLE doctors (
    id INT AUTO_INCREMENT PRIMARY KEY,
    email VARCHAR(100) UNIQUE NOT NULL,
    password VARCHAR(100) NOT NULL,
    full_name VARCHAR(100) NOT NULL,
    department VARCHAR(50) NOT NULL,
    phone_number VARCHAR(20),
    specialization VARCHAR(100),
    created_at DATETIME,
    updated_at DATETIME
);
```

### Admins Table
```sql
CREATE TABLE admins (
    id INT AUTO_INCREMENT PRIMARY KEY,
    email VARCHAR(100) UNIQUE NOT NULL,
    password VARCHAR(100) NOT NULL,
    full_name VARCHAR(100) NOT NULL,
    created_at DATETIME
);
```

---

## 👨‍⚕️ Doctor Login Flow

### After Admin Creates Doctor

1. **Admin** adds doctor in admin dashboard
   - Email: `doctor@hospital.com`
   - Password: `securepass123`
   - Department: `Cardiology`

2. **Doctor** logs in at main login page
   - Go to `http://localhost:5000`
   - Select **"Doctor"** from dropdown
   - Enter Email: `doctor@hospital.com`
   - Enter Password: `securepass123`
   - Click **"Login"**

3. **Doctor** lands on dashboard
   - View patient queue
   - Call next patient
   - Write medical reports
   - Complete consultation

---

## 🔒 Security Features

### Authentication
- ✅ Email-based doctor login (instead of username)
- ✅ Admin-only access to doctor management
- ✅ Session-based authentication
- ✅ Logout functionality

### Access Control
- 🔐 Only admins can access `/admin/dashboard`
- 🔐 Only admins can add/delete doctors
- 🔐 Only admins can see all doctor information
- 🔐 Doctor registration is disabled from public

### Data Validation
- Email format validation
- Password minimum 6 characters
- Required field validation
- Duplicate email prevention

---

## 📊 Admin Dashboard Statistics

The dashboard shows:
- **Total Active Doctors** - Count of all registered doctors
- **Departments Covered** - Number of different medical departments

---

## 🚀 Complete Workflow Example

### Scenario: New Doctor Registration

1. **Admin logs in**
   ```
   URL: http://localhost:5000/admin/login
   Email: admin@hospital.com
   Password: admin123
   ```

2. **Admin sees dashboard**
   - Current doctor count: 0
   - Add New Doctor form on left side

3. **Admin fills doctor form**
   - Full Name: Dr. James Smith
   - Email: james.smith@hospital.com
   - Password: James@2024
   - Department: Neurology
   - Specialization: Neurosurgery
   - Phone: 555-987-6543

4. **Click "Add Doctor"**
   - Validation occurs
   - Success message shown
   - Doctor added to list

5. **Doctor logs in (Day 1)**
   ```
   URL: http://localhost:5000
   Select: Doctor
   Email: james.smith@hospital.com
   Password: James@2024
   ```

6. **Doctor can now:**
   - View patient queue
   - Call next patient
   - Write medical reports
   - Manage consultations
   - Access dashboard features

---

## 🛠️ API Routes

### Admin Routes
```
GET    /admin/login              - Admin login page
POST   /admin/login              - Process admin login
GET    /admin/dashboard          - Admin dashboard (requires auth)
POST   /admin/add_doctor         - Add new doctor (requires auth)
POST   /admin/delete_doctor/<id> - Delete doctor (requires auth)
GET    /admin/logout             - Logout from admin
```

---

## ✨ Features

| Feature | Admin | Doctor | Patient | Public |
|---------|-------|--------|---------|--------|
| Login | ✅ | ✅ | ✅ | ❌ |
| View Doctors | ✅ | ❌ | ❌ | ❌ |
| Add Doctor | ✅ | ❌ | ❌ | ❌ |
| Delete Doctor | ✅ | ❌ | ❌ | ❌ |
| Manage Queue | ❌ | ✅ | ❌ | ❌ |
| View Profile | ❌ | ✅ | ✅ | ❌ |
| Write Reports | ❌ | ✅ | ❌ | ❌ |
| View Queue | ❌ | ❌ | ❌ | ✅ |
| Register (Walk-in) | ❌ | ❌ | ❌ | ✅ |

---

## 🎨 UI/UX Features

### Dashboard Design
- **Gradient Header** - Professional blue-purple gradient
- **Cards Layout** - Clean card-based design
- **Real-time Validation** - Form validation with error messages
- **Smooth Animations** - Fade-in and slide-up effects
- **Responsive Design** - Works on mobile, tablet, desktop
- **Color-coded** - Easy to scan and navigate

### Doctor Cards
- Doctor name and email
- Department and specialization
- Phone number
- Date added
- Quick delete button

### Form Validation
- ❌ Empty fields detection
- ❌ Email format validation
- ❌ Password length check (minimum 6 chars)
- ❌ Department selection required
- ✅ Success messages with emoji
- ✅ Error messages with emoji

---

## 📝 Common Tasks

### Add a Doctor
1. Login to admin portal
2. Fill the form on the right
3. Click "Add Doctor"
4. See confirmation message
5. Doctor appears in list

### Delete a Doctor
1. Find doctor in the list
2. Click "Delete" button
3. Confirm deletion in popup
4. Doctor removed from system

### Change Admin Password
⚠️ **Not yet implemented** - Contact development team

### View Doctor Details
1. All doctors visible in list
2. Hover over card for details
3. See all information immediately

---

## 🐛 Troubleshooting

### Doctor can't login
- **Check:** Email is correct
- **Check:** Password is correct
- **Check:** Account was added in admin panel
- **Check:** No special characters in password

### Admin can't login
- **Default Email:** admin@hospital.com
- **Default Password:** admin123
- **Check:** You're on /admin/login page

### Form doesn't submit
- Fill all required fields (marked with *)
- Email must be valid format
- Password minimum 6 characters
- Select a department

### Doctor not appearing in list
- Check success message was shown
- Refresh page (F5)
- Clear browser cache
- Check database connection

---

## 🔄 Database Sync

### New Tables Created
- `doctors` - Doctor accounts with email/password
- `admins` - Admin accounts

### Updated Tables
- `users` - Kept for backward compatibility with old doctor system
- `patient_accounts` - Patient login accounts
- `patients` - Walk-in registrations

---

## ⚙️ Configuration

### Default Credentials
```python
# Admin
email = 'admin@hospital.com'
password = 'admin123'

# Doctor (Example)
email = 'doctor@hospital.com'
password = 'doctorpass123'
```

### Department Options
- Cardiology
- Neurology
- Orthopedic
- Pediatrics
- Dermatology
- General Practice

---

## 📞 Support

**Need help?**
- Check this guide first
- Verify credentials are correct
- Clear browser cache and try again
- Check database is running

---

## 🎯 Next Steps

1. ✅ Login as admin: `admin@hospital.com` / `admin123`
2. ✅ Add your first doctor
3. ✅ Have doctor login with new credentials
4. ✅ Doctor can now manage patient queue
5. ✅ Track all consultations and reports

---

**System Version:** 2.1 (With Admin Portal)  
**Last Updated:** January 30, 2026  
**Status:** ✅ Ready to Use
