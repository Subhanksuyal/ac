# Nurse Rounding Alert System

A complete full-stack web application for managing nurse rounding schedules in healthcare facilities.

## Tech Stack
- Python Flask backend
- SQLite database
- HTML, CSS, Bootstrap frontend
- Jinja templates

## Features
- Authentication System with Role-based access (Admin and Nurse)
- Admin Dashboard with statistics and charts
- Nurse Management (Add, View, Assign to wards)
- Patient Management with Risk levels (Low, Medium, High)
- Round Scheduling System with duplicate prevention
- Round Tracking with automatic timestamp
- Missed Round Detection with alerts
- Modern Bootstrap UI with status color indicators

## Project Structure
```
yyy/
├── app.py
├── templates/
│   ├── base.html
│   ├── login.html
│   ├── dashboard.html
│   ├── nurses.html
│   ├── add_nurse.html
│   ├── patients.html
│   ├── add_patient.html
│   ├── rounds.html
│   ├── schedule_round.html
│   └── alerts.html
├── static/
│   └── style.css
└── database.db (auto-generated)
```

## Installation & Running
1. Install dependencies:
   ```
   pip install flask
   ```

2. Run the application:
   ```
   python app.py
   ```

3. Open browser at: http://127.0.0.1:5000

## Default Login Credentials
- Admin: admin / admin123
- Nurse: nurse / nurse123

