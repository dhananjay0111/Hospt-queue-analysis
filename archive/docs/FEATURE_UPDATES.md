# Hospital Queue Management System - Feature Updates

## New Features Added

### 1. **Combined Doctor and Patient Login**
- Single login page with user type selection (Doctor/Patient)
- Department-wise doctor login (Cardiology, Neurology, Orthopedic)
- Patient login using email and password

### 2. **Patient Account Management**
- Patient registration with email and phone number
- Patient can create their own account
- Phone number required for SMS notifications

### 3. **Medical Reports & History**
- Doctors can add medical reports/findings for each patient consultation
- Patients can view their complete medical history
- Report download/print functionality for patients
- Reports include doctor's diagnosis, observations, and treatment recommendations

### 4. **Patient Profile & Dashboard**
- Patient dashboard showing recent visit history
- Full patient profile page with complete medical history (accordion view)
- Track all consultations with status (Waiting/In Consultation/Completed)
- View all medical reports from previous consultations

### 5. **SMS Notifications** (Twilio Integration)
- Patients receive SMS when their turn comes for consultation
- Configurable Twilio credentials for SMS sending
- Automatic notification on status change

### 6. **Department-wise Doctor Access**
- Each doctor logs in to their assigned department
- Doctors only see patients from their department
- Department filtering on dashboard and patient lists

## Database Schema Updates

### New Tables:
1. **patient_accounts** - For patient login credentials
   - email (unique)
   - password
   - full_name
   - phone_number
   - created_at, updated_at

2. **patient_history** - For tracking all visits
   - patient_id (FK)
   - patient_token
   - department
   - symptoms
   - report
   - visit_date
   - status

### Updated Tables:
1. **patients** - Added columns:
   - report (doctor's report/findings)
   - report_date (when report was added)

2. **users** - Added column:
   - department (doctor's assigned department)

## Setup Instructions

### 1. Install New Dependencies
```bash
pip install -r requirements.txt
```

The updated requirements.txt includes:
- `twilio==8.10.0` - For SMS notifications

### 2. Configure Twilio (Optional for SMS)
To enable SMS notifications:

1. Create account at https://www.twilio.com/
2. Get your Account SID, Auth Token, and Twilio Phone Number
3. Update in `app_mysql.py`:

```python
TWILIO_ACCOUNT_SID = 'your_twilio_account_sid'
TWILIO_AUTH_TOKEN = 'your_twilio_auth_token'
TWILIO_PHONE_NUMBER = '+1234567890'
```

Note: Without Twilio credentials, the system logs SMS instead of sending.

### 3. Run the Application
```bash
python app_mysql.py
```

The database tables will be automatically created on first run.

## Default Credentials

### Doctor Accounts (Auto-created):
- **Username:** doctor_cardio | **Password:** doctor123 | **Department:** Cardiology
- **Username:** doctor_neuro | **Password:** doctor123 | **Department:** Neurology
- **Username:** doctor_ortho | **Password:** doctor123 | **Department:** Orthopedic

### Patient Accounts:
- Create new account at `/patient_register`
- Use email and password of your choice
- Provide phone number for SMS notifications

## User Routes

### Public Routes:
- `/` - Home (redirects to login or dashboard)
- `/login` - Combined login page
- `/register` - Patient visit registration (without account)
- `/queue` - View public queue
- `/patient_register` - Create patient account

### Doctor Routes (Requires doctor login):
- `/dashboard` - Doctor dashboard with queue management
- `/next_patient` - Call next patient for consultation
- `/patient_detail/<id>` - View patient details and add report
- `/complete_patient/<id>` - Mark consultation as complete

### Patient Routes (Requires patient login):
- `/patient_dashboard` - Patient dashboard with visit history
- `/patient_profile` - Full patient profile with complete medical history

### Both Routes:
- `/logout` - Logout from the system

## Features Breakdown

### Doctor Features:
1. ✅ View patients in their department queue
2. ✅ Call next patient for consultation
3. ✅ Add medical report/findings for each patient
4. ✅ Mark consultation as complete
5. ✅ Department-wise filtering

### Patient Features:
1. ✅ Create account with email/password
2. ✅ View visit history
3. ✅ View all medical reports from doctors
4. ✅ Download/Print medical reports
5. ✅ Receive SMS notifications (when configured)
6. ✅ Track consultation status

### Admin/Public Features:
1. ✅ Patient registration without account
2. ✅ Public queue view
3. ✅ Queue status display (Waiting/In Consultation/Completed)

## SMS Notification System

### When SMS is Sent:
- When patient is called for consultation (status changes to "In Consultation")

### SMS Content:
- Token number
- Consultation status
- Instructions to report to reception

### Configuration:
- Visit https://www.twilio.com/ to get free trial credits
- Set up in app_mysql.py with your credentials
- Phone numbers must be in E.164 format: +1XXXXXXXXXX

## API Endpoints

### For AJAX Queue Updates:
- `GET /api/queue` - Returns all patients in JSON format

## File Structure

```
templates/
├── base.html
├── login.html (UPDATED - Combined login)
├── register.html
├── success.html
├── queue.html
├── dashboard.html (UPDATED - With report link)
├── patient_register.html (NEW)
├── patient_dashboard.html (NEW)
├── patient_profile.html (NEW)
└── patient_detail.html (NEW)

app_mysql.py (UPDATED - All new routes)
requirements.txt (UPDATED - Added Twilio)
```

## Important Notes

1. **Email in Patient Login:** Use the exact email used during registration
2. **Phone Format:** Save phone numbers in international format (+country code)
3. **Report Privacy:** Only the patient who owns the record can view their reports
4. **Department Filtering:** Doctors only see patients from their assigned department
5. **SMS Requires:** Twilio account with credits (free trial available)

## Troubleshooting

### Patients can't see reports:
- Ensure doctor added report in patient detail page
- Check patient is logged in with correct email

### SMS not sending:
- Verify Twilio credentials are correct
- Check phone number format: +1XXXXXXXXXX
- Ensure Twilio account has credits

### Login issues:
- Doctor: Use username (doctor_cardio, etc.)
- Patient: Use email address
- Check password is correct

## Next Steps/Future Enhancements

1. Email notifications instead of (or in addition to) SMS
2. Appointment scheduling system
3. Medical history charts and analytics
4. Prescription management
5. Patient-doctor messaging system
6. Payment/billing integration
7. Two-factor authentication (2FA)

## Support

For issues or questions, check:
1. Console output for error messages
2. MySQL logs for database issues
3. Twilio dashboard for SMS status
