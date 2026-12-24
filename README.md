# Vehicle Parking Management System

![Python](https://img.shields.io/badge/Python-3.10%2B-blue?logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-Web%20Framework-000000?logo=flask&logoColor=white)
![SQLite](https://img.shields.io/badge/Database-SQLite-003B57?logo=sqlite&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-green)

A full-stack web application built with **Flask**, **SQLAlchemy**, **Flask-Security**, and **SQLite** for managing multi-lot four-wheeler parking spaces. It supports role-based access control (Admin and User), spot reservation and release workflows, automated parking-cost calculation, OTP-based email verification and password reset, CSV data exports, and interactive dashboard analytics.

---

## Key Features

### Admin Capabilities
- **Parking Lot Management (CRUD):** Create, view, edit, and delete parking lots with location, address, pincode, average price, and capacity limits.
- **Spot Monitoring:** Inspect real-time availability, reservation status, and vehicle details across all lots and spots.
- **Search & Filtering:** Search across users, parking lots, and parking spots.
- **CSV Reports:** Export user, lot, and spot records directly as downloadable CSV files (`/download_user`, `/download_lot`, `/download_spot`).
- **Analytics Dashboard:** Visual summary powered by the `/chart` REST endpoint.

### User Capabilities
- **Account Registration & Email Verification:** Register with hashed passwords and verify accounts using time-bound OTP tokens sent via email.
- **Multiple Reservations:** Reserve and manage parking spots across multiple parking lots.
- **Park & Release Workflow:** Log vehicle details (plate number and company), check in/out, and automatically calculate total parking duration and cost.
- **Profile & Password Management:** Update profile details, change passwords, and recover forgotten passwords through OTP verification.

### Security & Architecture
- **Role-Based Access Control (RBAC):** Powered by `Flask-Security` with separate `admin` and `user` roles.
- **Secure Password Hashing:** Uses `werkzeug.security` (`generate_password_hash` / `check_password_hash`).
- **REST API Integration:** Modular endpoints registered with `Flask-RESTful` and documented with OpenAPI/Swagger (`Parking_app/docs/test.yaml`).
- **Environment-Based Configuration:** Secrets, database URI, and SMTP credentials are cleanly loaded via `python-dotenv`.

---

## Tech Stack

| Category | Technology |
| :--- | :--- |
| **Backend** | Python, Flask, Flask-RESTful |
| **Database / ORM** | SQLite, Flask-SQLAlchemy |
| **Authentication & Security** | Flask-Security-Too, Werkzeug Security |
| **Email Service** | Flask-Mail (SMTP / OTP Verification) |
| **CORS & Config** | Flask-CORS, python-dotenv |
| **Frontend** | HTML5, CSS3, Jinja2 Templates |
| **API Specification** | OpenAPI / YAML (`docs/test.yaml`) |

---

## Project Structure

```text
Vehicle-Parking-App-Formatted/
├── .gitignore
├── LICENSE
├── README.md
└── Parking_app/
    ├── .env.example            # Environment variable template
    ├── .gitignore
    ├── app.py                  # Application factory, DB initialization & seed script
    ├── requirements.txt        # Python dependencies
    ├── Application/
    │   ├── config.py           # Environment-based Flask configuration
    │   ├── controller.py       # Blueprints, page routes & REST API resources
    │   └── model.py            # SQLAlchemy database models
    ├── docs/
    │   └── test.yaml           # OpenAPI/Swagger API specification
    ├── static/
    │   ├── CSS/                # Modular page-specific stylesheets
    │   └── Images/             # UI illustrations and assets
    └── templates/
        ├── Admin/              # Admin dashboard, lot/spot views, search
        ├── Basic/              # Home, login, register pages
        ├── Info/               # Detailed spot & user info views
        ├── Layouts/            # Shared Jinja2 base layouts
        ├── Lot/                # Add, edit, and view parking lots
        ├── Password/           # Change & forgot-password OTP flows
        ├── Spot/               # Park, park-in, release, and spot views
        ├── User/               # User dashboard and profile
        └── Verification/       # Account OTP verification templates
```

---

## Quick Start & Installation

### 1. Clone or Extract the Repository
```bash
cd Vehicle-Parking-App-Formatted/Parking_app
```

### 2. Create and Activate a Virtual Environment
```bash
# Windows
python -m venv venv
venv\Scripts\activate

# macOS / Linux
python3 -m venv venv
source venv/bin/activate
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Configure Environment Variables
Copy `.env.example` to `.env` and fill in your values:
```bash
cp .env.example .env
```
Example `.env` values for local development:
```env
SECRET_KEY=replace-with-a-strong-random-key
SQLALCHEMY_DATABASE_URI=sqlite:///parking.db
SECURITY_LOGIN_URL=/login
SECURITY_REGISTERABLE=True
SECURITY_LOGINABLE=True
Mail_Server=smtp.gmail.com
Mail_Port=587
Mail_Use_TLS=True
Mail_Username=your-email@gmail.com
Mail_Password=your-app-password
```

### 5. Run the Application
```bash
python app.py
```
The app starts at `http://127.0.0.1:5000/`.

> **Note:** On first startup, `app.py` automatically creates the SQLite tables and seeds a default admin account (`parkingmanagment.01@gmail.com`). Be sure to change default credentials before deploying to any shared or production environment.

---

## Key Routes & API Endpoints

| Route | Type | Description |
| :--- | :--- | :--- |
| `/` | Web | Landing page |
| `/login`, `/logout` | Auth | User/Admin session login and logout |
| `/register` | REST / Web | New user registration |
| `/verification`, `/otp_verify/<token>` | Auth | Email OTP account verification |
| `/forget_password_verification`, `/forget_password_otp/<token>`, `/forget_password/<token>` | Auth | OTP-based password reset flow |
| `/password` | REST / Web | Update password for logged-in user |
| `/admin`, `/admin_lot`, `/admin_spot` | Admin | Admin dashboard and management views |
| `/search` | Admin | Search users, lots, and spots |
| `/add_lot`, `/edit_lot`, `/delete_lot` | REST / Admin | CRUD operations on parking lots |
| `/delete_spot` | REST / Admin | Delete a parking spot |
| `/user_dashboard`, `/profile` | User | User dashboard and profile details |
| `/book`, `/book_spot`, `/park`, `/release_spot` | REST / User | Reserve, park in, and release spots |
| `/chart` | REST | Chart analytics data |
| `/download_user`, `/download_lot`, `/download_spot` | REST / Admin | Export records as CSV |

Full API documentation is available in `Parking_app/docs/test.yaml`.

---

## Database ER Diagram
[View ER Diagram](https://drive.google.com/file/d/1YS_lWvpiwZCCQ9cox_jqWNgSt6D7flcm/view?usp=sharing)

---

## Future Enhancements
- Add automated unit and integration tests using `pytest`.
- Migrate from inline SQLite seeding to versioned migrations with `Flask-Migrate`.
- Move default admin credentials entirely to environment variables.
- Add Docker support (`Dockerfile` + `docker-compose.yml`) for one-command deployment.
