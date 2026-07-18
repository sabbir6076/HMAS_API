# HMAS API

A simple Hospital Appointment Management System built with Django REST Framework.

## Features
- JWT authentication with registration, login, refresh, forgot password, and reset password
- Profile management for admin, doctor, and patient roles
- Doctor management with filtering, search, ordering, and pagination
- Appointment booking and management with role-based permissions
- Billing for completed appointments
- Dashboard summary endpoint
- Custom request logging middleware

## Setup
1. Create and activate a virtual environment
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```
2. Install dependencies
   ```powershell
   pip install django djangorestframework djangorestframework-simplejwt
   ```
3. Apply migrations
   ```powershell
   python manage.py migrate
   ```
4. Run the server
   ```powershell
   python manage.py runserver
   ```

## API Endpoints
- POST /api/register/
- POST /api/login/
- POST /api/token/refresh/
- POST /api/forgot-password/
- POST /api/reset-password/
- GET/PUT/PATCH /api/profile/
- GET/POST /api/doctors/
- GET/PUT/PATCH/DELETE /api/doctors/<id>/
- GET/POST /api/appointments/
- GET/PUT/PATCH/DELETE /api/appointments/<id>/
- GET/POST /api/bills/
- GET/PUT/PATCH/DELETE /api/bills/<id>/
- GET /api/dashboard/

## Notes
- Use pagination with query parameters such as ?page=2
- Filter doctors by department: /api/doctors/?department=Cardiology
- Filter appointments by status: /api/appointments/?status=Completed
- Search doctors and appointments with /api/doctors/?search=Rahman and /api/appointments/?search=John
