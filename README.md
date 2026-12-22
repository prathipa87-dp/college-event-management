# College Event Management System
A web app to publish college events and collect student registrations.

## Features
- View events and register (one registration per email per event)
- Admin: log in, add or delete events, view participants

## Tech stack
Python, Flask, SQLite, HTML, CSS

## Run locally
    python -m venv venv
    venv\Scripts\activate        # Windows
    source venv/bin/activate     # macOS/Linux
    pip install -r requirements.txt
    python app.py

Open http://127.0.0.1:5000

The default admin password is `admin123` (for demo only). Set the `ADMIN_PASSWORD` environment variable to change it.
