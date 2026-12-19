# Calvora — Full-Stack Calendar Booking SaaS

A modern, open-source calendar booking application built with **FastAPI**, **SQLite**, and vanilla **HTML/CSS/JS** — zero paid APIs, zero build step, and minimal dependencies.

## Features

- **Dashboard:** Daily, weekly, and monthly interactive calendars, KPI cards, upcoming appointments, today's available slots, and recent customer activity.
- **Calendar Management:** Create, edit, delete, and reschedule appointments, configure weekly working hours & blocked dates, and enforce transaction-safe **double-booking prevention** (`409 Conflict`).
- **Public Customer Booking:** No-login booking pages (`/book/{workspace_slug}` and `/book/{workspace_slug}/{event_slug}`), shareable links, live slot computation, optional staff selection, confirmation codes, `.ics` calendar downloads, and self-service reschedule/cancel links (`/booking/manage/{token}`).
- **Customer CRM:** Contact profiles, tags, notes, search, and full booking history.
- **Users & RBAC:** Registration and login (`scrypt` salted password hashing + HTTP-only cookies), profile & password management, and **Admin** vs **Staff** role permissions.
- **Subscription Plans:** **Free**, **Basic**, and **Premium** monthly plans with backend quota and feature enforcement (local optional billing — no external charges).
- **UI/UX:** Collapsible sidebar, responsive mobile layout, Light & Dark modes, and embeddable `<iframe>` widget.

## Quick Start

### Windows
Double-click `start_calvora.bat`, or run in PowerShell:
```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn app:app --host 127.0.0.1 --port 8000
```

### Linux / macOS
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app:app --host 127.0.0.1 --port 8000
```

## URLs
- **Login / Register:** http://127.0.0.1:8000/bookings/login
- **SaaS Dashboard & Calendar:** http://127.0.0.1:8000/bookings
- **Public Booking Page:** http://127.0.0.1:8000/book/northstar-studio

## Demo Credentials
Automatically seeded when `CALVORA_SEED_DEMO=1` (default):
- **Admin:** `admin@calvora.local` / `CalvoraDemo123!`
- **Staff:** `alex@calvora.local` / `StaffDemo123!`

## Environment Variables
- `MED_DATA_DIR` — Directory where `workspace.sqlite3` is stored (default: `./private_data`)
- `CALVORA_SEED_DEMO` — `1` (default) to seed the demo workspace on first run, `0` to start empty
- `COOKIE_SECURE` — Set to `1` when serving over HTTPS

## Testing
```bash
python test_booking.py
```
Covers authentication, RBAC, calendar CRUD, double-booking prevention, public booking, self-service reschedule/cancel, customer CRM, blocked dates, `.ics` and CSV exports, and Free/Basic/Premium subscription gating.
