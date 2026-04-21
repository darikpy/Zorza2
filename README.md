
# Zorza 2

> *(/'zɔʐa/ ZAW-zha — Polish for **aurora**)* \> **A modern school information and timetable system built with FastAPI.**

-----

## ✨ Features

  * **Full async** backend with FastAPI and SQLAlchemy
  * **Convenient** admin panel for managing timetables, substitutions, and documents
  * **View** class, group, teacher, and classroom timetables
  * **Set a default** timetable for quick access
  * **See upcoming** schedule changes, canceled lessons, and teacher substitutions
  * **Fast, Prerender + JS frontend** with strong caching (Redis)
  * **No registration required** for public access
  * **Responsive design** for all devices
  * **Check classroom occupancy** in real time
  * **Access** school documents and files
  * **Public display mode** for substitutions and break timers
  * **Separate panels** for admin and teacher-level admins
  * **API documentation** detailed with Swagger UI
  * **Automated cleanup** of expired records

-----

## Screenshots

<details>
  <summary><b>Click to show</b></summary>
  <br />

  <p align="center">
    <img src="assets/Timetable.png" alt="Timetable" />
  </p>
  <p align="center">
    <img src="assets/Mobile-timetable.png" alt="Mobile timetable" />
  </p>
  <p align="center">
    <img src="assets/Teacher-plan.png" alt="Teacher plan" />
  </p>
  <p align="center">
    <img src="assets/Interclass-matches.png" alt="Interclass matches" />
  </p>
  <p align="center">
    <img src="assets/Admin-panel.png" alt="Admin dashboard" />
  </p>
</details>

-----

## 🚀 Quick Start

### 1\. Requirements

  * **Python 3.12+**
  * **Redis** (running on `localhost:6379`)
  * **SQLite** (default) or other DB supported by SQLAlchemy
  * **FastAPI**

### 2\. Installation (Ubuntu example)

```bash
apt update
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
apt install redis-server
systemctl restart redis-server
```

### 3\. Environment Setup

Create a `.env` file in the project root:

```env
SECRET_KEY=<your-secret-key>
```

Put SMTP credentials if you want email notifications:

```env
SMTP_FROM_EMAIL=example@gmail.com
SMTP_PASSWORD=<your-smtp-password> # (Not email password)
```

### 4\. Database Migrations

```bash
python manage.py migrate                           # Simple migration runner 
alembic revision --autogenerate -m "description"   # Generate new migration
alembic upgrade head                               # Apply all pending migrations
```

### 5\. Run the Server

```bash
python run.py
```

> 💡 *Server will be available at `http://host:port` (set defaults in config)*

-----

## 📂 Project Structure

```text
.
├── app/
│   ├── api/
│   │   ├── admin/            # Admin-protected CRUD endpoints
│   │   └── public/           # Public read-only endpoints
│   ├── core/
│   │   ├── authorisation.py  # JWT, password hashing, admin/teacher verification
│   │   ├── cache.py          # Redis helpers, @cache_response decorator
│   │   └── config.py         # All config as class attributes
│   ├── db/
│   │   ├── models.py         # SQLAlchemy ORM models
│   │   ├── database.py       # Async engine, session helpers
│   │   └── configure.py      # Pruning stale records
│   ├── pages/                # HTML routers (admin, public, login)
│   ├── schemas/              # Pydantic models for API
│   └── services/             # One *DB class per entity, re-exported from __init__.py
├── frontend/                 # HTML/CSS/JS for public and admin
├── storage/                  # Uploaded documents
├── migrations/               # Alembic migrations
├── samples/                  # Seed helpers
├── scripts/                  # Standalone import scripts
├── run.py                    # Entry point, runs migrations and starts server
├── setup.py                  # App setup, middleware, scheduler
└── manage.py                 # CLI for admin/user/data import
```

-----

## 🏛️ Architecture

  * **Dual FastAPI apps:** public and admin, mounted together
  * **JWT Auth:** issued on login, stored as httponly cookie, IP-locked
  * **Async SQLAlchemy:** all DB access is async
  * **Redis Caching:** `@cache_response` decorator, manual invalidation after mutations
  * **Scheduler:** daily cleanup of expired records
  * **Config:** all settings in `app/core/config.py` and `.env`
  * **Static & Media:** frontend in `frontend/`, documents in `storage/`, served at `/media/documents` *(Could be changed in config)*
  * **Documentation:** Swagger UI at `/admin/docs` (admin) and `/docs` (public)

-----

## ⚙️ Admin & Data Management

Use `manage.py` for admin and data import tasks:

```bash
python manage.py createadmin            # Create full admin (interactive)
python manage.py createteacheradmin     # Create teacher-level admin (interactive)
python manage.py deleteadmin            # Delete admin by ID (interactive)
python manage.py showadmins             # List all admins
python manage.py importxml <file.xml>   # Import timetable from ASC Timetables XML
python manage.py importcsv <file.csv>   # Import substitutions from CSV
```

You can also run fast parser from running site or old database with:

```bash
python manage.py importdatabase <file.db>
python manage.py parsezorzasite
```

> **Note:** Web pages `/admin` and `/admin/teacher_menu` are also available for admin management and data import via web forms.

-----

## ⚡ Caching

  * Redis is required and must be running on `localhost:6379`
  * Use `@cache_response` for endpoints

-----

## 📦 Deployment Notes

  * All config via `.env` and `app/core/config.py`
  * For production, set `Main.DEBUG = False` in config
  * Static/media directories must be served by your web server
  * **Example Nginx config:**


```nginx
location /media {
    alias /path/to/storage;
}

location /static {
    alias /path/to/frontend;
}
```

-----

## 📝 License and Credits

  * Licensed under **AGPLv3**
  * Header image and logo font credits as in original project

