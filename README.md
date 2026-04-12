# Hospital Patient Queue Management System

A web-based patient queue management system built with **FastAPI** (Python backend), **SQLAlchemy + MySQL** (database), and **Bootstrap 5** (frontend).

## Features

- Patient registration with auto-generated department tokens
- Real-time queue display with polling (every 10 seconds)
- Doctor dashboard — call next patient, update status, add reports
- Admin dashboard — manage doctors and patient accounts
- Patient account — register, login, view visit history and reports
- Department-wise queue management
- Optional SMS notifications via Twilio
- Interactive API docs at `/docs` (Swagger UI)

## Technology Stack

- **Backend**: FastAPI + Uvicorn
- **Database**: MySQL 8 via SQLAlchemy ORM (PyMySQL driver)
- **Auth**: Session cookies (Starlette `SessionMiddleware`) + bcrypt passwords
- **Config**: Pydantic Settings (`.env` file)
- **Frontend**: Jinja2 templates, Bootstrap 5, Bootstrap Icons
- **Container**: Docker + Docker Compose

## Project Structure

```
hospt-mgmt-sys/
├── app/
│   ├── main.py            # FastAPI app, lifespan (DB init + seed)
│   ├── config.py          # Pydantic Settings
│   ├── database.py        # SQLAlchemy engine & session
│   ├── models.py          # ORM models
│   ├── schemas.py         # Pydantic request/response schemas
│   ├── dependencies.py    # Auth dependency injection
│   ├── templates.py       # Jinja2Templates singleton
│   ├── utils.py           # bcrypt, validators, token generator, SMS
│   └── routers/
│       ├── auth.py        # /, /login, /logout, /register, /patient_register
│       ├── admin.py       # /admin/*
│       ├── doctor.py      # /dashboard, /next_patient, /complete_patient, ...
│       ├── patient.py     # /patient_dashboard, /patient_profile, /patient/raise_issue
│       └── queue.py       # /queue, /api/queue
├── templates/             # Jinja2 HTML templates
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
├── .env.example
└── README.md
```

## Quick Start (Docker)

```bash
cp .env.example .env       # fill in SECRET_KEY and DB credentials
docker compose up --build
```

- App: http://localhost:8000
- API docs: http://localhost:8000/docs

## Quick Start (Local)

### 1. Create and activate a virtual environment

```bash
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure environment

```bash
cp .env.example .env
# Edit .env — set SECRET_KEY, DB_HOST, DB_USER, DB_PASSWORD, DB_NAME
```

### 4. Run

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

The app will auto-create the MySQL database and tables on first startup.

## Default Credentials

| Role | Email | Password |
|------|-------|----------|
| Admin | admin@hospital.com | admin123 |

Admin can add doctor accounts from the Admin Dashboard.
│
└── templates/            # HTML templates
    ├── base.html         # Base template with navigation
    ├── register.html     # Patient registration form
    ├── success.html      # Registration success page
    ├── queue.html        # Queue display page
    ├── login.html        # Doctor login page
    └── dashboard.html    # Doctor dashboard
```

## Usage

### For Patients:
1. Visit the home page
2. Fill out the registration form
3. Receive a token number
4. View the queue to see your position

### For Doctors:
1. Login using the doctor credentials
2. View dashboard with statistics
3. Click "Call Next Patient" to start consultation
4. Click "Mark as Completed" when done

## Database Schema

### Patients Table
- `id` - Primary key
- `token_no` - Auto-generated token (e.g., CARDIO-001)
- `name` - Patient name
- `department` - Department name
- `symptoms` - Patient symptoms
- `status` - Waiting / In Consultation / Completed
- `time_in` - Registration time
- `time_out` - Completion time

### Users Table
- `id` - Primary key
- `username` - Login username
- `password` - Login password
- `role` - User role (doctor/admin)

## API Endpoints

- `GET /` - Redirects to registration
- `GET /register` - Patient registration form
- `POST /register` - Submit patient registration
- `GET /queue` - Display patient queue
- `GET /api/queue` - JSON API for queue (AJAX)
- `GET /login` - Doctor login form
- `POST /login` - Authenticate doctor
- `GET /dashboard` - Doctor dashboard
- `POST /next_patient` - Call next patient
- `POST /complete_patient/<id>` - Complete patient consultation
- `GET /logout` - Logout

## Features Explained

### Token Generation
- Tokens are auto-generated based on department
- Format: `DEPT-001`, `DEPT-002`, etc.
- Example: `CARDIO-001`, `ORTHO-001`

### Auto-Refresh Queue
- Queue page automatically refreshes every 10 seconds
- Uses AJAX to fetch latest data without page reload
- Visual indicator shows refresh status

### Status Flow
1. **Waiting** - Patient registered, waiting for consultation
2. **In Consultation** - Doctor called the patient
3. **Completed** - Consultation finished

## Customization

### Add More Departments
Edit `templates/register.html` and add options to the department select dropdown.

### Change Auto-Refresh Interval
Edit `templates/queue.html` and change the `setInterval` value (currently 10000ms = 10 seconds).

### Modify Token Format
Edit the `get_next_token()` function in `app.py`.

## Notes

- Database is automatically created on first run
- Default doctor user is created automatically
- All times are stored in local timezone
- For production, change the `secret_key` in `app.py`

## License

This project is created for educational purposes.



