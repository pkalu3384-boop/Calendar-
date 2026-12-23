"""
Calvora Calendar Booking SaaS backend router.
Reuses the existing FastAPI application and SQLite database (workspace.sqlite3)
with isolated bk_* tables and zero extra dependencies.
"""
from __future__ import annotations

import csv
import hashlib
import hmac
import io
import json
import os
import re
import secrets
import sqlite3
import time
import uuid
from contextlib import contextmanager
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import FileResponse, JSONResponse, RedirectResponse, Response

ROOT = Path(__file__).resolve().parent
COOKIE_NAME = "calvora_session"
SESSION_TTL = 7 * 24 * 3600  # 7 days

PLANS: dict[str, dict[str, Any]] = {
    "free": {
        "id": "free",
        "name": "Free",
        "price_monthly": 0,
        "amount_cents": 0,
        "max_staff": 1,
        "max_event_types": 2,
        "max_monthly_bookings": 25,
        "csv_export": False,
        "blocked_dates": False,
        "ics_export": True,
        "team_selection": False,
        "audit_log": False,
        "custom_slug": False,
        "tagline": "For solo professionals getting started",
        "features": [
            "1 staff member",
            "Up to 2 event types",
            "25 bookings / month",
            "Public booking page & link",
            "Double-booking prevention",
            ".ics calendar downloads",
        ],
    },
    "basic": {
        "id": "basic",
        "name": "Basic",
        "price_monthly": 12,
        "amount_cents": 1200,
        "max_staff": 5,
        "max_event_types": 10,
        "max_monthly_bookings": 250,
        "csv_export": True,
        "blocked_dates": True,
        "ics_export": True,
        "team_selection": True,
        "audit_log": False,
        "custom_slug": False,
        "tagline": "For growing teams managing daily schedules",
        "features": [
            "Up to 5 staff members",
            "Up to 10 event types",
            "250 bookings / month",
            "Blocked dates & time off",
            "CSV booking export",
            "Customer notes & staff selection",
        ],
    },
    "premium": {
        "id": "premium",
        "name": "Premium",
        "price_monthly": 29,
        "amount_cents": 2900,
        "max_staff": 999999,
        "max_event_types": 999999,
        "max_monthly_bookings": 999999,
        "csv_export": True,
        "blocked_dates": True,
        "ics_export": True,
        "team_selection": True,
        "audit_log": True,
        "custom_slug": True,
        "tagline": "Unlimited scheduling for full organizations",
        "features": [
            "Unlimited staff members",
            "Unlimited event types",
            "Unlimited bookings / month",
            "Custom workspace booking slug",
            "Full workspace activity log",
            "All Basic features included",
        ],
    },
}

VALID_STATUSES = {"confirmed", "pending", "completed", "cancelled", "no_show"}
AVATAR_COLORS = ["#234E4B", "#EC6745", "#2B6CB0", "#6B46C1", "#2F855A", "#B7791F", "#C53030"]
EVENT_COLORS = ["#234E4B", "#EC6745", "#2563EB", "#7C3AED", "#059669", "#D97706", "#DC2626"]
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
TIME_RE = re.compile(r"^([01]\d|2[0-3]):([0-5]\d)$")
SLUG_RE = re.compile(r"[^a-z0-9]+")

router = APIRouter(tags=["booking"])


# ---------------------------------------------------------------------------
# Database helpers
# ---------------------------------------------------------------------------
def _db_path() -> Path:
    default_dir = "/tmp/calvora_data" if os.getenv("VERCEL") else str(ROOT / "private_data")
    data_dir = Path(os.getenv("MED_DATA_DIR", default_dir))
    data_dir.mkdir(mode=0o700, parents=True, exist_ok=True)
    return data_dir / "workspace.sqlite3"


@contextmanager
def bdb(immediate: bool = False):
    db_file = _db_path()
    conn = sqlite3.connect(db_file, timeout=15, isolation_level=None if immediate else "")
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys=ON")
    try:
        if immediate:
            conn.execute("BEGIN IMMEDIATE")
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def _hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    dk = hashlib.scrypt(password.encode("utf-8"), salt=salt.encode("utf-8"), n=16384, r=8, p=1)
    return f"scrypt${salt}${dk.hex()}"


def _verify_password(password: str, stored: str) -> bool:
    try:
        algo, salt, hex_hash = stored.split("$", 2)
        if algo != "scrypt":
            return False
        dk = hashlib.scrypt(password.encode("utf-8"), salt=salt.encode("utf-8"), n=16384, r=8, p=1)
        return hmac.compare_digest(dk.hex(), hex_hash)
    except Exception:
        return False


def _slugify(value: str, fallback: str = "item") -> str:
    s = SLUG_RE.sub("-", (value or "").lower().strip()).strip("-")
    return (s or fallback)[:60]


def _to_minutes(hhmm: str) -> int:
    if not isinstance(hhmm, str) or not TIME_RE.match(hhmm):
        raise HTTPException(400, f"Invalid time format '{hhmm}'. Use HH:MM (24-hour).")
    h, m = hhmm.split(":")
    return int(h) * 60 + int(m)


def _from_minutes(total: int) -> str:
    return f"{total // 60:02d}:{total % 60:02d}"


def _valid_date(date_str: str) -> str:
    try:
        return date.fromisoformat(str(date_str)).isoformat()
    except Exception:
        raise HTTPException(400, "Invalid date format. Use YYYY-MM-DD.")


def _valid_email(email: str) -> str:
    e = str(email or "").strip().lower()
    if not e or len(e) > 254 or not EMAIL_RE.match(e):
        raise HTTPException(400, "Enter a valid email address.")
    return e


def _month_bounds(ref: date | None = None) -> tuple[str, str]:
    d = ref or date.today()
    first = d.replace(day=1)
    if first.month == 12:
        next_first = first.replace(year=first.year + 1, month=1)
    else:
        next_first = first.replace(month=first.month + 1)
    last = next_first - timedelta(days=1)
    return first.isoformat(), last.isoformat()


def _log_activity(conn: sqlite3.Connection, workspace_id: str, user_id: Optional[str], actor: str, kind: str, message: str, meta: dict | None = None):
    conn.execute(
        "INSERT INTO bk_activity(id, workspace_id, user_id, actor, kind, message, meta_json, created_at) VALUES(?,?,?,?,?,?,?,?)",
        (uuid.uuid4().hex, workspace_id, user_id, actor[:120], kind[:40], message[:400], json.dumps(meta or {}), int(time.time())),
    )


def _default_availability(conn: sqlite3.Connection, workspace_id: str, user_id: str):
    for wd in range(7):
        enabled = 1 if wd < 5 else 0
        conn.execute(
            "INSERT OR IGNORE INTO bk_availability(id, workspace_id, user_id, weekday, enabled, start_time, end_time) VALUES(?,?,?,?,?,?,?)",
            (uuid.uuid4().hex, workspace_id, user_id, wd, enabled, "09:00", "17:00"),
        )


def _make_code() -> str:
    alphabet = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
    return "CLV-" + "".join(secrets.choice(alphabet) for _ in range(6))


def _unique_workspace_slug(conn: sqlite3.Connection, base: str) -> str:
    slug = _slugify(base, "workspace")
    candidate = slug
    idx = 2
    while conn.execute("SELECT 1 FROM bk_workspaces WHERE slug=?", (candidate,)).fetchone():
        candidate = f"{slug}-{idx}"
        idx += 1
    return candidate


def _unique_event_slug(conn: sqlite3.Connection, workspace_id: str, base: str, exclude_id: str | None = None) -> str:
    slug = _slugify(base, "meeting")
    candidate = slug
    idx = 2
    while True:
        if exclude_id:
            row = conn.execute(
                "SELECT 1 FROM bk_event_types WHERE workspace_id=? AND slug=? AND id!=?",
                (workspace_id, candidate, exclude_id),
            ).fetchone()
        else:
            row = conn.execute(
                "SELECT 1 FROM bk_event_types WHERE workspace_id=? AND slug=?",
                (workspace_id, candidate),
            ).fetchone()
        if not row:
            return candidate
        candidate = f"{slug}-{idx}"
        idx += 1


def _unique_user_slug(conn: sqlite3.Connection, workspace_id: str, base: str) -> str:
    slug = _slugify(base, "staff")
    candidate = slug
    idx = 2
    while conn.execute(
        "SELECT 1 FROM bk_users WHERE workspace_id=? AND slug=?",
        (workspace_id, candidate),
    ).fetchone():
        candidate = f"{slug}-{idx}"
        idx += 1
    return candidate


# ---------------------------------------------------------------------------
# Schema initialization & optional demo seed
# ---------------------------------------------------------------------------
def init_booking_db():
    with bdb() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS bk_workspaces (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                slug TEXT UNIQUE NOT NULL,
                timezone TEXT NOT NULL DEFAULT 'UTC',
                description TEXT DEFAULT '',
                plan TEXT NOT NULL DEFAULT 'free',
                billing_cycle TEXT NOT NULL DEFAULT 'monthly',
                plan_status TEXT NOT NULL DEFAULT 'active',
                plan_renews_at INTEGER,
                created_at INTEGER NOT NULL
            );

            CREATE TABLE IF NOT EXISTS bk_users (
                id TEXT PRIMARY KEY,
                workspace_id TEXT NOT NULL REFERENCES bk_workspaces(id) ON DELETE CASCADE,
                email TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                name TEXT NOT NULL,
                role TEXT NOT NULL DEFAULT 'staff',
                title TEXT DEFAULT '',
                slug TEXT NOT NULL,
                timezone TEXT NOT NULL DEFAULT 'UTC',
                avatar_color TEXT NOT NULL DEFAULT '#234E4B',
                active INTEGER NOT NULL DEFAULT 1,
                created_at INTEGER NOT NULL
            );

            CREATE TABLE IF NOT EXISTS bk_sessions (
                id TEXT PRIMARY KEY,
                user_id TEXT NOT NULL REFERENCES bk_users(id) ON DELETE CASCADE,
                workspace_id TEXT NOT NULL REFERENCES bk_workspaces(id) ON DELETE CASCADE,
                expires INTEGER NOT NULL
            );

            CREATE TABLE IF NOT EXISTS bk_event_types (
                id TEXT PRIMARY KEY,
                workspace_id TEXT NOT NULL REFERENCES bk_workspaces(id) ON DELETE CASCADE,
                name TEXT NOT NULL,
                slug TEXT NOT NULL,
                description TEXT DEFAULT '',
                duration_min INTEGER NOT NULL DEFAULT 30,
                buffer_min INTEGER NOT NULL DEFAULT 0,
                price_cents INTEGER NOT NULL DEFAULT 0,
                currency TEXT NOT NULL DEFAULT 'USD',
                location TEXT DEFAULT 'Video call',
                color TEXT NOT NULL DEFAULT '#234E4B',
                active INTEGER NOT NULL DEFAULT 1,
                created_at INTEGER NOT NULL,
                UNIQUE(workspace_id, slug)
            );

            CREATE TABLE IF NOT EXISTS bk_availability (
                id TEXT PRIMARY KEY,
                workspace_id TEXT NOT NULL REFERENCES bk_workspaces(id) ON DELETE CASCADE,
                user_id TEXT NOT NULL REFERENCES bk_users(id) ON DELETE CASCADE,
                weekday INTEGER NOT NULL,
                enabled INTEGER NOT NULL DEFAULT 1,
                start_time TEXT NOT NULL DEFAULT '09:00',
                end_time TEXT NOT NULL DEFAULT '17:00',
                UNIQUE(user_id, weekday)
            );

            CREATE TABLE IF NOT EXISTS bk_blocked_dates (
                id TEXT PRIMARY KEY,
                workspace_id TEXT NOT NULL REFERENCES bk_workspaces(id) ON DELETE CASCADE,
                user_id TEXT REFERENCES bk_users(id) ON DELETE CASCADE,
                date_str TEXT NOT NULL,
                start_time TEXT,
                end_time TEXT,
                reason TEXT DEFAULT '',
                created_at INTEGER NOT NULL
            );

            CREATE TABLE IF NOT EXISTS bk_customers (
                id TEXT PRIMARY KEY,
                workspace_id TEXT NOT NULL REFERENCES bk_workspaces(id) ON DELETE CASCADE,
                name TEXT NOT NULL,
                email TEXT NOT NULL,
                phone TEXT DEFAULT '',
                company TEXT DEFAULT '',
                notes TEXT DEFAULT '',
                tags TEXT DEFAULT '',
                created_at INTEGER NOT NULL,
                updated_at INTEGER NOT NULL
            );

            CREATE TABLE IF NOT EXISTS bk_appointments (
                id TEXT PRIMARY KEY,
                workspace_id TEXT NOT NULL REFERENCES bk_workspaces(id) ON DELETE CASCADE,
                event_type_id TEXT REFERENCES bk_event_types(id) ON DELETE SET NULL,
                staff_id TEXT NOT NULL REFERENCES bk_users(id) ON DELETE CASCADE,
                customer_id TEXT REFERENCES bk_customers(id) ON DELETE SET NULL,
                code TEXT UNIQUE NOT NULL,
                manage_token TEXT UNIQUE NOT NULL,
                date_str TEXT NOT NULL,
                start_time TEXT NOT NULL,
                end_time TEXT NOT NULL,
                duration_min INTEGER NOT NULL,
                status TEXT NOT NULL DEFAULT 'confirmed',
                location TEXT DEFAULT '',
                notes TEXT DEFAULT '',
                source TEXT NOT NULL DEFAULT 'dashboard',
                created_at INTEGER NOT NULL,
                updated_at INTEGER NOT NULL
            );

            CREATE TABLE IF NOT EXISTS bk_activity (
                id TEXT PRIMARY KEY,
                workspace_id TEXT NOT NULL REFERENCES bk_workspaces(id) ON DELETE CASCADE,
                user_id TEXT,
                actor TEXT NOT NULL,
                kind TEXT NOT NULL,
                message TEXT NOT NULL,
                meta_json TEXT DEFAULT '{}',
                created_at INTEGER NOT NULL
            );

            CREATE TABLE IF NOT EXISTS bk_subscriptions (
                id TEXT PRIMARY KEY,
                workspace_id TEXT NOT NULL REFERENCES bk_workspaces(id) ON DELETE CASCADE,
                plan TEXT NOT NULL,
                previous_plan TEXT,
                action TEXT NOT NULL,
                amount_cents INTEGER NOT NULL DEFAULT 0,
                note TEXT DEFAULT '',
                created_at INTEGER NOT NULL
            );

            CREATE INDEX IF NOT EXISTS idx_bk_appt_ws_date ON bk_appointments(workspace_id, date_str);
            CREATE INDEX IF NOT EXISTS idx_bk_appt_staff_date ON bk_appointments(staff_id, date_str);
            CREATE INDEX IF NOT EXISTS idx_bk_cust_ws ON bk_customers(workspace_id, email);
            """
        )
        conn.execute("DELETE FROM bk_sessions WHERE expires < ?", (int(time.time()),))

        if os.getenv("CALVORA_SEED_DEMO", "1") == "1":
            has_ws = conn.execute("SELECT 1 FROM bk_workspaces LIMIT 1").fetchone()
            if not has_ws:
                _seed_demo(conn)


def _seed_demo(conn: sqlite3.Connection):
    now = int(time.time())
    ws_id = uuid.uuid4().hex
    conn.execute(
        "INSERT INTO bk_workspaces VALUES(?,?,?,?,?,?,?,?,?,?)",
        (
            ws_id,
            "Northstar Studio",
            "northstar-studio",
            "Asia/Kolkata",
            "Design, strategy, and product consultations. Book a time that fits your schedule.",
            "basic",
            "monthly",
            "active",
            now + 30 * 86400,
            now,
        ),
    )
    conn.execute(
        "INSERT INTO bk_subscriptions VALUES(?,?,?,?,?,?,?,?)",
        (uuid.uuid4().hex, ws_id, "basic", "free", "seeded_demo", 1200, "Demo workspace initialized on Basic plan (no card required).", now),
    )

    admin_id = uuid.uuid4().hex
    staff_id = uuid.uuid4().hex
    conn.execute(
        "INSERT INTO bk_users VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
        (admin_id, ws_id, "admin@calvora.local", _hash_password("CalvoraDemo123!"), "Maya Rao", "admin", "Principal Consultant", "maya-rao", "Asia/Kolkata", "#234E4B", 1, now),
    )
    conn.execute(
        "INSERT INTO bk_users VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
        (staff_id, ws_id, "alex@calvora.local", _hash_password("StaffDemo123!"), "Alex Rivera", "staff", "Product Specialist", "alex-rivera", "Asia/Kolkata", "#EC6745", 1, now),
    )
    _default_availability(conn, ws_id, admin_id)
    _default_availability(conn, ws_id, staff_id)

    ev1 = uuid.uuid4().hex
    ev2 = uuid.uuid4().hex
    ev3 = uuid.uuid4().hex
    conn.execute(
        "INSERT INTO bk_event_types VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
        (ev1, ws_id, "Discovery Call", "discovery-call", "Quick 30-minute intro to review your goals and timeline.", 30, 10, 0, "USD", "Video call", "#234E4B", 1, now),
    )
    conn.execute(
        "INSERT INTO bk_event_types VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
        (ev2, ws_id, "Strategy Workshop", "strategy-workshop", "Deep-dive 60-minute planning and architecture session.", 60, 15, 9500, "USD", "Google Meet / Zoom", "#EC6745", 1, now),
    )
    conn.execute(
        "INSERT INTO bk_event_types VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
        (ev3, ws_id, "Quick Check-In", "quick-check-in", "15-minute status sync for existing clients.", 15, 5, 0, "USD", "Phone call", "#2563EB", 1, now),
    )

    customers_data = [
        ("Priya Nair", "priya.nair@example.com", "+91 98400 11223", "Kiteworks Labs", "Interested in Q1 redesign.", "VIP,Enterprise"),
        ("Daniel Kim", "daniel.kim@example.com", "+1 415 555 0148", "Harbor Analytics", "Prefers morning slots.", "Returning"),
        ("Sophia Patel", "sophia.patel@example.com", "+44 20 7946 0192", "Meridian Health", "Booked via public link.", "Inbound"),
        ("Marcus Chen", "marcus.chen@example.com", "+1 646 555 0175", "Fieldnote Co.", "Needs technical review.", "Lead"),
        ("Elena Gomez", "elena.gomez@example.com", "+34 91 555 0134", "Solstice Studio", "Monthly retainer client.", "Retainer,VIP"),
    ]
    cids = []
    for name, email, phone, company, notes, tags in customers_data:
        cid = uuid.uuid4().hex
        cids.append((cid, name))
        conn.execute(
            "INSERT INTO bk_customers VALUES(?,?,?,?,?,?,?,?,?,?)",
            (cid, ws_id, name, email, phone, company, notes, tags, now - 86400 * 3, now - 3600),
        )

    today = date.today()
    def _next_workday(offset: int) -> str:
        d = today + timedelta(days=offset)
        if offset >= 0:
            while d.weekday() >= 5:
                d += timedelta(days=1)
        return d.isoformat()

    appts = [
        (ev1, admin_id, cids[0][0], _next_workday(0), "10:00", "10:30", 30, "confirmed", "Video call", "Kickoff alignment", "public"),
        (ev2, admin_id, cids[1][0], _next_workday(0), "14:00", "15:00", 60, "confirmed", "Google Meet / Zoom", "Roadmap workshop", "dashboard"),
        (ev3, staff_id, cids[2][0], _next_workday(0), "11:30", "11:45", 15, "pending", "Phone call", "Follow-up questions", "public"),
        (ev1, staff_id, cids[3][0], _next_workday(1), "09:30", "10:00", 30, "confirmed", "Video call", "API walkthrough", "public"),
        (ev2, admin_id, cids[4][0], _next_workday(2), "15:00", "16:00", 60, "confirmed", "Google Meet / Zoom", "Monthly review", "dashboard"),
        (ev1, admin_id, cids[0][0], (today - timedelta(days=2)).isoformat(), "11:00", "11:30", 30, "completed", "Video call", "Initial scope call", "public"),
    ]
    for ev_id, st_id, cust_id, ds, start, end, dur, status, loc, notes, source in appts:
        conn.execute(
            "INSERT INTO bk_appointments VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (
                uuid.uuid4().hex, ws_id, ev_id, st_id, cust_id,
                _make_code(), secrets.token_urlsafe(24),
                ds, start, end, dur, status, loc, notes, source, now - 7200, now - 3600,
            ),
        )

    _log_activity(conn, ws_id, admin_id, "Priya Nair", "booking_created", "Booked Discovery Call with Maya Rao for today at 10:00.")
    _log_activity(conn, ws_id, admin_id, "Maya Rao", "booking_created", "Scheduled Strategy Workshop with Daniel Kim.")
    _log_activity(conn, ws_id, staff_id, "Sophia Patel", "booking_created", "Requested Quick Check-In with Alex Rivera.")
    _log_activity(conn, ws_id, admin_id, "Maya Rao", "workspace_ready", "Northstar Studio workspace initialized.")


init_booking_db()


# ---------------------------------------------------------------------------
# Auth & authorization helpers
# ---------------------------------------------------------------------------
def _get_session_user(request: Request) -> dict[str, Any]:
    token = request.cookies.get(COOKIE_NAME, "")
    if not token:
        raise HTTPException(401, "Sign in to your Calvora workspace.")
    with bdb() as conn:
        row = conn.execute(
            """
            SELECT u.id, u.workspace_id, u.email, u.name, u.role, u.title, u.slug,
                   u.timezone, u.avatar_color, u.active,
                   w.name AS workspace_name, w.slug AS workspace_slug,
                   w.plan AS workspace_plan, w.plan_status AS workspace_plan_status,
                   w.timezone AS workspace_timezone, w.description AS workspace_description,
                   w.plan_renews_at AS workspace_plan_renews_at,
                   s.id AS session_id
            FROM bk_sessions s
            JOIN bk_users u ON u.id = s.user_id
            JOIN bk_workspaces w ON w.id = s.workspace_id
            WHERE s.id = ? AND s.expires > ? AND u.active = 1
            """,
            (token, int(time.time())),
        ).fetchone()
    if not row:
        raise HTTPException(401, "Session expired. Please sign in again.")
    return dict(row)


def _require_admin(user: dict[str, Any] = Depends(_get_session_user)) -> dict[str, Any]:
    if user["role"] != "admin":
        raise HTTPException(403, "Admin permissions are required for this action.")
    return user


def _workspace_plan(conn: sqlite3.Connection, workspace_id: str) -> dict[str, Any]:
    row = conn.execute("SELECT plan, plan_status FROM bk_workspaces WHERE id=?", (workspace_id,)).fetchone()
    if not row:
        return PLANS["free"]
    plan_key = row["plan"] if row["plan"] in PLANS else "free"
    return PLANS[plan_key]


def _usage_counts(conn: sqlite3.Connection, workspace_id: str) -> dict[str, int]:
    m_start, m_end = _month_bounds()
    staff = conn.execute("SELECT COUNT(*) FROM bk_users WHERE workspace_id=? AND active=1", (workspace_id,)).fetchone()[0]
    event_types = conn.execute("SELECT COUNT(*) FROM bk_event_types WHERE workspace_id=?", (workspace_id,)).fetchone()[0]
    monthly_bookings = conn.execute(
        "SELECT COUNT(*) FROM bk_appointments WHERE workspace_id=? AND date_str BETWEEN ? AND ? AND status!='cancelled'",
        (workspace_id, m_start, m_end),
    ).fetchone()[0]
    return {"staff": staff, "event_types": event_types, "monthly_bookings": monthly_bookings}


def _assert_booking_limit(conn: sqlite3.Connection, workspace_id: str, date_str: str):
    plan = _workspace_plan(conn, workspace_id)
    d = date.fromisoformat(date_str)
    m_start, m_end = _month_bounds(d)
    cnt = conn.execute(
        "SELECT COUNT(*) FROM bk_appointments WHERE workspace_id=? AND date_str BETWEEN ? AND ? AND status!='cancelled'",
        (workspace_id, m_start, m_end),
    ).fetchone()[0]
    if cnt >= plan["max_monthly_bookings"]:
        raise HTTPException(
            402,
            f"Your {plan['name']} plan allows up to {plan['max_monthly_bookings']} bookings per month. Upgrade to continue booking.",
        )


def _check_conflict(
    conn: sqlite3.Connection,
    staff_id: str,
    date_str: str,
    start_min: int,
    end_min: int,
    exclude_appt_id: str | None = None,
) -> Optional[dict[str, Any]]:
    sql = """
        SELECT id, code, start_time, end_time, status
        FROM bk_appointments
        WHERE staff_id = ? AND date_str = ? AND status != 'cancelled'
    """
    params: list[Any] = [staff_id, date_str]
    if exclude_appt_id:
        sql += " AND id != ?"
        params.append(exclude_appt_id)
    for row in conn.execute(sql, params).fetchall():
        rs = _to_minutes(row["start_time"])
        re_ = _to_minutes(row["end_time"])
        if start_min < re_ and end_min > rs:
            return dict(row)
    return None


def _compute_slots(
    conn: sqlite3.Connection,
    workspace_id: str,
    staff_id: str,
    date_str: str,
    duration_min: int,
    buffer_min: int = 0,
    exclude_appt_id: str | None = None,
) -> list[dict[str, str]]:
    d = date.fromisoformat(date_str)
    wd = d.weekday()
    avail = conn.execute(
        "SELECT enabled, start_time, end_time FROM bk_availability WHERE workspace_id=? AND user_id=? AND weekday=?",
        (workspace_id, staff_id, wd),
    ).fetchone()
    if not avail or not avail["enabled"]:
        return []

    win_start = _to_minutes(avail["start_time"])
    win_end = _to_minutes(avail["end_time"])
    if win_end - win_start < duration_min:
        return []

    # Check blocked dates (full-day or partial range)
    blocks = conn.execute(
        "SELECT start_time, end_time FROM bk_blocked_dates WHERE workspace_id=? AND (user_id=? OR user_id IS NULL) AND date_str=?",
        (workspace_id, staff_id, date_str),
    ).fetchall()
    blocked_ranges: list[tuple[int, int]] = []
    for b in blocks:
        if not b["start_time"] or not b["end_time"]:
            return []
        blocked_ranges.append((_to_minutes(b["start_time"]), _to_minutes(b["end_time"])))

    # Existing active bookings (include buffer around existing appointments)
    sql = "SELECT start_time, end_time FROM bk_appointments WHERE staff_id=? AND date_str=? AND status!='cancelled'"
    params: list[Any] = [staff_id, date_str]
    if exclude_appt_id:
        sql += " AND id!=?"
        params.append(exclude_appt_id)
    booked_ranges = [(_to_minutes(r["start_time"]), _to_minutes(r["end_time"])) for r in conn.execute(sql, params).fetchall()]

    step = 30 if duration_min >= 30 else 15
    slots: list[dict[str, str]] = []
    t = win_start
    while t + duration_min <= win_end:
        s_min, e_min = t, t + duration_min
        pad_s, pad_e = s_min - buffer_min, e_min + buffer_min
        conflict = False
        for bs, be in blocked_ranges:
            if s_min < be and e_min > bs:
                conflict = True
                break
        if not conflict:
            for as_, ae in booked_ranges:
                if pad_s < ae and pad_e > as_:
                    conflict = True
                    break
        if not conflict:
            slots.append({"start": _from_minutes(s_min), "end": _from_minutes(e_min)})
        t += step
    return slots


def _serialize_appointment(row: sqlite3.Row) -> dict[str, Any]:
    return dict(row)


def _appointment_select_sql() -> str:
    return """
        SELECT a.id, a.workspace_id, a.event_type_id, a.staff_id, a.customer_id,
               a.code, a.manage_token, a.date_str, a.start_time, a.end_time,
               a.duration_min, a.status, a.location, a.notes, a.source,
               a.created_at, a.updated_at,
               u.name AS staff_name, u.avatar_color AS staff_color, u.email AS staff_email,
               c.name AS customer_name, c.email AS customer_email, c.phone AS customer_phone, c.company AS customer_company,
               e.name AS event_name, e.color AS event_color, e.slug AS event_slug, e.price_cents AS event_price_cents, e.buffer_min AS event_buffer_min
        FROM bk_appointments a
        LEFT JOIN bk_users u ON u.id = a.staff_id
        LEFT JOIN bk_customers c ON c.id = a.customer_id
        LEFT JOIN bk_event_types e ON e.id = a.event_type_id
    """


def _build_ics(appt: dict[str, Any], workspace_name: str) -> str:
    dt_start = datetime.strptime(f"{appt['date_str']} {appt['start_time']}", "%Y-%m-%d %H:%M")
    dt_end = datetime.strptime(f"{appt['date_str']} {appt['end_time']}", "%Y-%m-%d %H:%M")
    now_str = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    summary = (appt.get("event_name") or "Appointment").replace("\n", " ")
    desc_parts = [
        f"Code: {appt['code']}",
        f"Host: {appt.get('staff_name') or 'Team'}",
        f"Guest: {appt.get('customer_name') or ''}",
    ]
    if appt.get("notes"):
        desc_parts.append(f"Notes: {appt['notes']}")
    description = "\\n".join(desc_parts).replace("\r", "").replace("\n", " ")
    location = (appt.get("location") or workspace_name).replace("\n", " ")
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//Calvora//Calendar Booking//EN",
        "CALSCALE:GREGORIAN",
        "METHOD:PUBLISH",
        "BEGIN:VEVENT",
        f"UID:{appt['id']}@calvora.local",
        f"DTSTAMP:{now_str}",
        f"DTSTART:{dt_start.strftime('%Y%m%dT%H%M%S')}",
        f"DTEND:{dt_end.strftime('%Y%m%dT%H%M%S')}",
        f"SUMMARY:{summary} — {workspace_name}",
        f"DESCRIPTION:{description}",
        f"LOCATION:{location}",
        f"STATUS:{'CANCELLED' if appt.get('status') == 'cancelled' else 'CONFIRMED'}",
        "END:VEVENT",
        "END:VCALENDAR",
    ]
    return "\r\n".join(lines) + "\r\n"


def _set_session_cookie(resp: JSONResponse, sid: str):
    resp.set_cookie(
        COOKIE_NAME,
        sid,
        httponly=True,
        samesite="strict",
        max_age=SESSION_TTL,
        secure=os.getenv("COOKIE_SECURE") == "1",
    )


def _public_user_payload(u: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": u["id"],
        "workspace_id": u["workspace_id"],
        "email": u["email"],
        "name": u["name"],
        "role": u["role"],
        "title": u["title"],
        "slug": u["slug"],
        "timezone": u["timezone"],
        "avatar_color": u["avatar_color"],
        "workspace": {
            "id": u["workspace_id"],
            "name": u["workspace_name"],
            "slug": u["workspace_slug"],
            "plan": u["workspace_plan"],
            "plan_status": u["workspace_plan_status"],
            "timezone": u["workspace_timezone"],
            "description": u["workspace_description"],
            "plan_renews_at": u["workspace_plan_renews_at"],
        },
    }


# ---------------------------------------------------------------------------
# HTML Page Routes
# ---------------------------------------------------------------------------
@router.get("/bookings/login")
def booking_login_page():
    return FileResponse(ROOT / "static/booking_auth.html")


@router.get("/bookings")
def booking_app_page(request: Request):
    try:
        _get_session_user(request)
    except HTTPException:
        return RedirectResponse("/bookings/login")
    return FileResponse(ROOT / "static/booking.html")


@router.get("/book")
def public_booking_root():
    with bdb() as conn:
        row = conn.execute("SELECT slug FROM bk_workspaces ORDER BY created_at ASC LIMIT 1").fetchone()
    if not row:
        return RedirectResponse("/bookings/login")
    return RedirectResponse(f"/book/{row['slug']}")


@router.get("/book/{workspace_slug}")
def public_booking_page(workspace_slug: str):
    return FileResponse(ROOT / "static/public_booking.html")


@router.get("/book/{workspace_slug}/{event_slug}")
def public_booking_event_page(workspace_slug: str, event_slug: str):
    return FileResponse(ROOT / "static/public_booking.html")


@router.get("/booking/manage/{token}")
def public_booking_manage_page(token: str):
    return FileResponse(ROOT / "static/public_booking.html")


# ---------------------------------------------------------------------------
# Authentication & Profile API
# ---------------------------------------------------------------------------
@router.post("/api/booking/auth/register")
def booking_register(data: dict):
    name = str(data.get("name", "")).strip()[:100]
    email = _valid_email(data.get("email", ""))
    password = str(data.get("password", ""))
    ws_name = str(data.get("workspace_name", "")).strip()[:100] or f"{name.split()[0] if name else 'My'} Workspace"
    tz = str(data.get("timezone", "UTC")).strip()[:60] or "UTC"
    if len(name) < 2:
        raise HTTPException(400, "Enter your full name (at least 2 characters).")
    if len(password) < 8:
        raise HTTPException(400, "Password must be at least 8 characters.")

    now = int(time.time())
    ws_id = uuid.uuid4().hex
    uid = uuid.uuid4().hex
    sid = secrets.token_urlsafe(32)
    with bdb(immediate=True) as conn:
        if conn.execute("SELECT 1 FROM bk_users WHERE email=?", (email,)).fetchone():
            raise HTTPException(409, "An account with this email already exists.")
        ws_slug = _unique_workspace_slug(conn, ws_name)
        u_slug = _unique_user_slug(conn, ws_id, name)
        conn.execute(
            "INSERT INTO bk_workspaces VALUES(?,?,?,?,?,?,?,?,?,?)",
            (ws_id, ws_name, ws_slug, tz, f"Schedule time with {ws_name}.", "free", "monthly", "active", None, now),
        )
        conn.execute(
            "INSERT INTO bk_users VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
            (uid, ws_id, email, _hash_password(password), name, "admin", "Owner", u_slug, tz, "#234E4B", 1, now),
        )
        _default_availability(conn, ws_id, uid)
        conn.execute(
            "INSERT INTO bk_event_types VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (uuid.uuid4().hex, ws_id, "30-Minute Meeting", "30-minute-meeting", "Quick introductory call.", 30, 5, 0, "USD", "Video call", "#234E4B", 1, now),
        )
        conn.execute(
            "INSERT INTO bk_subscriptions VALUES(?,?,?,?,?,?,?,?)",
            (uuid.uuid4().hex, ws_id, "free", None, "signup", 0, "Started on Free plan.", now),
        )
        conn.execute("INSERT INTO bk_sessions VALUES(?,?,?,?)", (sid, uid, ws_id, now + SESSION_TTL))
        _log_activity(conn, ws_id, uid, name, "workspace_created", f"Created workspace {ws_name}.")

    resp = JSONResponse({"ok": True, "workspace_slug": ws_slug, "redirect": "/bookings"}, status_code=201)
    _set_session_cookie(resp, sid)
    return resp


@router.post("/api/booking/auth/login")
def booking_login(data: dict, request: Request):
    email = _valid_email(data.get("email", ""))
    password = str(data.get("password", ""))
    if not password:
        raise HTTPException(400, "Enter your password.")
    with bdb() as conn:
        row = conn.execute(
            "SELECT * FROM bk_users WHERE email=? AND active=1",
            (email,),
        ).fetchone()
        if not row or not _verify_password(password, row["password_hash"]):
            raise HTTPException(401, "Invalid email or password.")
        sid = secrets.token_urlsafe(32)
        old = request.cookies.get(COOKIE_NAME, "")
        conn.execute("DELETE FROM bk_sessions WHERE expires < ? OR id=?", (int(time.time()), old))
        conn.execute("INSERT INTO bk_sessions VALUES(?,?,?,?)", (sid, row["id"], row["workspace_id"], int(time.time()) + SESSION_TTL))
    resp = JSONResponse({"ok": True, "redirect": "/bookings"})
    _set_session_cookie(resp, sid)
    return resp


@router.post("/api/booking/auth/logout")
def booking_logout(request: Request):
    token = request.cookies.get(COOKIE_NAME, "")
    if token:
        with bdb() as conn:
            conn.execute("DELETE FROM bk_sessions WHERE id=?", (token,))
    resp = JSONResponse({"ok": True})
    resp.delete_cookie(COOKIE_NAME)
    return resp


@router.get("/api/booking/auth/me")
def booking_me(user: dict[str, Any] = Depends(_get_session_user)):
    with bdb() as conn:
        usage = _usage_counts(conn, user["workspace_id"])
        plan = PLANS.get(user["workspace_plan"], PLANS["free"])
    return {**_public_user_payload(user), "plan_details": plan, "usage": usage}


@router.put("/api/booking/profile")
def update_profile(data: dict, user: dict[str, Any] = Depends(_get_session_user)):
    name = str(data.get("name", user["name"])).strip()[:100]
    title = str(data.get("title", user["title"])).strip()[:100]
    tz = str(data.get("timezone", user["timezone"])).strip()[:60] or "UTC"
    color = str(data.get("avatar_color", user["avatar_color"])).strip()[:20]
    if len(name) < 2:
        raise HTTPException(400, "Name must be at least 2 characters.")
    if not re.match(r"^#[0-9a-fA-F]{6}$", color):
        color = user["avatar_color"]
    with bdb() as conn:
        conn.execute(
            "UPDATE bk_users SET name=?, title=?, timezone=?, avatar_color=? WHERE id=?",
            (name, title, tz, color, user["id"]),
        )
        _log_activity(conn, user["workspace_id"], user["id"], name, "profile_updated", "Updated profile settings.")
    return {"ok": True}


@router.post("/api/booking/profile/password")
def change_password(data: dict, user: dict[str, Any] = Depends(_get_session_user)):
    current = str(data.get("current_password", ""))
    new_pw = str(data.get("new_password", ""))
    if len(new_pw) < 8:
        raise HTTPException(400, "New password must be at least 8 characters.")
    with bdb() as conn:
        row = conn.execute("SELECT password_hash FROM bk_users WHERE id=?", (user["id"],)).fetchone()
        if not row or not _verify_password(current, row["password_hash"]):
            raise HTTPException(400, "Current password is incorrect.")
        conn.execute("UPDATE bk_users SET password_hash=? WHERE id=?", (_hash_password(new_pw), user["id"]))
        _log_activity(conn, user["workspace_id"], user["id"], user["name"], "password_changed", "Changed account password.")
    return {"ok": True}


# ---------------------------------------------------------------------------
# Dashboard API
# ---------------------------------------------------------------------------
@router.get("/api/booking/dashboard")
def get_dashboard(
    ref_date: Optional[str] = Query(None, alias="date"),
    user: dict[str, Any] = Depends(_get_session_user),
):
    today_str = _valid_date(ref_date) if ref_date else date.today().isoformat()
    ws_id = user["workspace_id"]
    is_admin = user["role"] == "admin"
    scope_clause = "" if is_admin else "AND a.staff_id = ?"
    scope_params = (ws_id,) if is_admin else (ws_id, user["id"])

    with bdb() as conn:
        total_bookings = conn.execute(
            f"SELECT COUNT(*) FROM bk_appointments a WHERE a.workspace_id=? {scope_clause}", scope_params
        ).fetchone()[0]
        confirmed_count = conn.execute(
            f"SELECT COUNT(*) FROM bk_appointments a WHERE a.workspace_id=? AND a.status='confirmed' {scope_clause}", scope_params
        ).fetchone()[0]
        pending_count = conn.execute(
            f"SELECT COUNT(*) FROM bk_appointments a WHERE a.workspace_id=? AND a.status='pending' {scope_clause}", scope_params
        ).fetchone()[0]
        cancelled_count = conn.execute(
            f"SELECT COUNT(*) FROM bk_appointments a WHERE a.workspace_id=? AND a.status='cancelled' {scope_clause}", scope_params
        ).fetchone()[0]
        customers_count = conn.execute("SELECT COUNT(*) FROM bk_customers WHERE workspace_id=?", (ws_id,)).fetchone()[0]

        upcoming = [
            dict(r)
            for r in conn.execute(
                f"{_appointment_select_sql()} WHERE a.workspace_id=? AND a.date_str>=? AND a.status IN ('confirmed','pending') {scope_clause} ORDER BY a.date_str ASC, a.start_time ASC LIMIT 8",
                (ws_id, today_str) + (() if is_admin else (user["id"],)),
            ).fetchall()
        ]
        today_slots = _compute_slots(conn, ws_id, user["id"], today_str, 30, 0)
        activity = [
            dict(r)
            for r in conn.execute(
                "SELECT id, actor, kind, message, created_at FROM bk_activity WHERE workspace_id=? ORDER BY created_at DESC LIMIT 10",
                (ws_id,),
            ).fetchall()
        ]
        usage = _usage_counts(conn, ws_id)
        plan = _workspace_plan(conn, ws_id)

        m_start, m_end = _month_bounds(date.fromisoformat(today_str))
        monthly_revenue_cents = conn.execute(
            f"""
            SELECT COALESCE(SUM(COALESCE(e.price_cents, 0)), 0)
            FROM bk_appointments a
            LEFT JOIN bk_event_types e ON e.id = a.event_type_id
            WHERE a.workspace_id=? AND a.date_str BETWEEN ? AND ? AND a.status IN ('confirmed','completed') {scope_clause}
            """,
            (ws_id, m_start, m_end) + (() if is_admin else (user["id"],)),
        ).fetchone()[0]

    return {
        "today": today_str,
        "kpis": {
            "total_bookings": total_bookings,
            "confirmed": confirmed_count,
            "pending": pending_count,
            "cancelled": cancelled_count,
            "customers": customers_count,
            "available_slots_today": len(today_slots),
            "monthly_revenue_cents": monthly_revenue_cents,
        },
        "upcoming": upcoming,
        "available_slots_today": today_slots[:16],
        "activity": activity,
        "plan": plan,
        "usage": usage,
    }


# ---------------------------------------------------------------------------
# Appointments & Calendar API
# ---------------------------------------------------------------------------
@router.get("/api/booking/slots")
def get_available_slots(
    date_str: str = Query(..., alias="date"),
    event_type_id: Optional[str] = Query(None),
    staff_id: Optional[str] = Query(None),
    exclude_id: Optional[str] = Query(None),
    user: dict[str, Any] = Depends(_get_session_user),
):
    ds = _valid_date(date_str)
    target_staff = staff_id or user["id"]
    with bdb() as conn:
        st = conn.execute("SELECT id FROM bk_users WHERE id=? AND workspace_id=? AND active=1", (target_staff, user["workspace_id"])).fetchone()
        if not st:
            raise HTTPException(404, "Staff member not found.")
        duration = 30
        buffer_min = 0
        if event_type_id:
            ev = conn.execute("SELECT duration_min, buffer_min FROM bk_event_types WHERE id=? AND workspace_id=?", (event_type_id, user["workspace_id"])).fetchone()
            if ev:
                duration, buffer_min = ev["duration_min"], ev["buffer_min"]
        slots = _compute_slots(conn, user["workspace_id"], target_staff, ds, duration, buffer_min, exclude_id)
    return {"date": ds, "staff_id": target_staff, "duration_min": duration, "buffer_min": buffer_min, "slots": slots}


@router.get("/api/booking/appointments")
def list_appointments(
    start: Optional[str] = Query(None),
    end: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    staff_id: Optional[str] = Query(None),
    customer_id: Optional[str] = Query(None),
    q: Optional[str] = Query(None),
    user: dict[str, Any] = Depends(_get_session_user),
):
    ws_id = user["workspace_id"]
    clauses = ["a.workspace_id = ?"]
    params: list[Any] = [ws_id]
    if user["role"] != "admin":
        clauses.append("a.staff_id = ?")
        params.append(user["id"])
    elif staff_id:
        clauses.append("a.staff_id = ?")
        params.append(staff_id)
    if start:
        clauses.append("a.date_str >= ?")
        params.append(_valid_date(start))
    if end:
        clauses.append("a.date_str <= ?")
        params.append(_valid_date(end))
    if status and status in VALID_STATUSES:
        clauses.append("a.status = ?")
        params.append(status)
    if customer_id:
        clauses.append("a.customer_id = ?")
        params.append(customer_id)
    if q and q.strip():
        like = f"%{q.strip()}%"
        clauses.append("(a.code LIKE ? OR c.name LIKE ? OR c.email LIKE ? OR e.name LIKE ? OR a.notes LIKE ?)")
        params.extend([like, like, like, like, like])
    sql = f"{_appointment_select_sql()} WHERE {' AND '.join(clauses)} ORDER BY a.date_str ASC, a.start_time ASC"
    with bdb() as conn:
        rows = [dict(r) for r in conn.execute(sql, params).fetchall()]
    return {"appointments": rows}


@router.post("/api/booking/appointments")
def create_appointment(data: dict, user: dict[str, Any] = Depends(_get_session_user)):
    ws_id = user["workspace_id"]
    ds = _valid_date(data.get("date_str", ""))
    start_time = str(data.get("start_time", ""))
    start_min = _to_minutes(start_time)
    status = str(data.get("status", "confirmed"))
    if status not in VALID_STATUSES:
        raise HTTPException(400, "Invalid booking status.")

    staff_id = str(data.get("staff_id") or user["id"])
    if user["role"] != "admin" and staff_id != user["id"]:
        raise HTTPException(403, "Staff members can only create bookings on their own calendar.")

    event_type_id = data.get("event_type_id") or None
    customer_id = data.get("customer_id") or None
    location = str(data.get("location", "")).strip()[:160]
    notes = str(data.get("notes", "")).strip()[:1000]
    now = int(time.time())

    with bdb(immediate=True) as conn:
        _assert_booking_limit(conn, ws_id, ds)
        st = conn.execute("SELECT id, name FROM bk_users WHERE id=? AND workspace_id=? AND active=1", (staff_id, ws_id)).fetchone()
        if not st:
            raise HTTPException(404, "Selected staff member not found.")

        duration = int(data.get("duration_min") or 30)
        if event_type_id:
            ev = conn.execute("SELECT * FROM bk_event_types WHERE id=? AND workspace_id=?", (event_type_id, ws_id)).fetchone()
            if not ev:
                raise HTTPException(404, "Selected event type not found.")
            duration = int(data.get("duration_min") or ev["duration_min"])
            if not location:
                location = ev["location"]
        if not (5 <= duration <= 480):
            raise HTTPException(400, "Duration must be between 5 and 480 minutes.")
        end_min = start_min + duration
        if end_min > 24 * 60:
            raise HTTPException(400, "Appointment cannot extend past midnight.")
        end_time = _from_minutes(end_min)

        if status != "cancelled":
            conflict = _check_conflict(conn, staff_id, ds, start_min, end_min)
            if conflict:
                raise HTTPException(
                    409,
                    f"Time slot conflicts with existing booking {conflict['code']} ({conflict['start_time']}–{conflict['end_time']}). Double booking is not allowed.",
                )

        # Upsert or validate customer
        cust_name = ""
        if customer_id:
            c_row = conn.execute("SELECT id, name FROM bk_customers WHERE id=? AND workspace_id=?", (customer_id, ws_id)).fetchone()
            if not c_row:
                raise HTTPException(404, "Selected customer not found.")
            cust_name = c_row["name"]
        else:
            cname = str(data.get("customer_name", "")).strip()[:120]
            cemail = _valid_email(data.get("customer_email", ""))
            cphone = str(data.get("customer_phone", "")).strip()[:40]
            if not cname:
                raise HTTPException(400, "Enter a customer name or select an existing customer.")
            existing_c = conn.execute("SELECT id, name FROM bk_customers WHERE workspace_id=? AND lower(email)=?", (ws_id, cemail)).fetchone()
            if existing_c:
                customer_id = existing_c["id"]
                cust_name = existing_c["name"]
            else:
                customer_id = uuid.uuid4().hex
                cust_name = cname
                conn.execute(
                    "INSERT INTO bk_customers VALUES(?,?,?,?,?,?,?,?,?,?)",
                    (customer_id, ws_id, cname, cemail, cphone, "", "", "Dashboard", now, now),
                )

        aid = uuid.uuid4().hex
        code = _make_code()
        token = secrets.token_urlsafe(24)
        conn.execute(
            "INSERT INTO bk_appointments VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (aid, ws_id, event_type_id, staff_id, customer_id, code, token, ds, start_time, end_time, duration, status, location, notes, "dashboard", now, now),
        )
        _log_activity(conn, ws_id, user["id"], user["name"], "booking_created", f"Created booking {code} for {cust_name} on {ds} at {start_time}.")
        row = conn.execute(f"{_appointment_select_sql()} WHERE a.id=?", (aid,)).fetchone()
    return {"appointment": _serialize_appointment(row)}


@router.get("/api/booking/appointments/export/csv")
def export_appointments_csv(user: dict[str, Any] = Depends(_get_session_user)):
    ws_id = user["workspace_id"]
    with bdb() as conn:
        plan = _workspace_plan(conn, ws_id)
        if not plan["csv_export"]:
            raise HTTPException(403, "CSV export is available on Basic and Premium plans. Upgrade to unlock.")
        scope = "" if user["role"] == "admin" else "AND a.staff_id=?"
        params = (ws_id,) if user["role"] == "admin" else (ws_id, user["id"])
        rows = conn.execute(f"{_appointment_select_sql()} WHERE a.workspace_id=? {scope} ORDER BY a.date_str DESC, a.start_time DESC", params).fetchall()

    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["Code", "Date", "Start", "End", "Duration (min)", "Status", "Event Type", "Staff", "Customer", "Customer Email", "Customer Phone", "Location", "Source", "Notes"])
    for r in rows:
        writer.writerow([r["code"], r["date_str"], r["start_time"], r["end_time"], r["duration_min"], r["status"], r["event_name"] or "", r["staff_name"] or "", r["customer_name"] or "", r["customer_email"] or "", r["customer_phone"] or "", r["location"] or "", r["source"], r["notes"] or ""])
    return Response(
        buf.getvalue(),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="calvora-bookings.csv"'},
    )


@router.get("/api/booking/appointments/{aid}")
def get_appointment(aid: str, user: dict[str, Any] = Depends(_get_session_user)):
    with bdb() as conn:
        row = conn.execute(f"{_appointment_select_sql()} WHERE a.id=? AND a.workspace_id=?", (aid, user["workspace_id"])).fetchone()
    if not row:
        raise HTTPException(404, "Appointment not found.")
    if user["role"] != "admin" and row["staff_id"] != user["id"]:
        raise HTTPException(403, "You can only view your own appointments.")
    return {"appointment": _serialize_appointment(row)}


@router.put("/api/booking/appointments/{aid}")
def update_appointment(aid: str, data: dict, user: dict[str, Any] = Depends(_get_session_user)):
    ws_id = user["workspace_id"]
    with bdb(immediate=True) as conn:
        existing = conn.execute("SELECT * FROM bk_appointments WHERE id=? AND workspace_id=?", (aid, ws_id)).fetchone()
        if not existing:
            raise HTTPException(404, "Appointment not found.")
        if user["role"] != "admin" and existing["staff_id"] != user["id"]:
            raise HTTPException(403, "You can only edit your own appointments.")

        ds = _valid_date(data.get("date_str", existing["date_str"]))
        start_time = str(data.get("start_time", existing["start_time"]))
        start_min = _to_minutes(start_time)
        duration = int(data.get("duration_min", existing["duration_min"]))
        if not (5 <= duration <= 480):
            raise HTTPException(400, "Duration must be between 5 and 480 minutes.")
        end_min = start_min + duration
        if end_min > 24 * 60:
            raise HTTPException(400, "Appointment cannot extend past midnight.")
        end_time = _from_minutes(end_min)

        staff_id = str(data.get("staff_id", existing["staff_id"]))
        if user["role"] != "admin" and staff_id != user["id"]:
            raise HTTPException(403, "Staff members cannot reassign appointments to others.")
        status = str(data.get("status", existing["status"]))
        if status not in VALID_STATUSES:
            raise HTTPException(400, "Invalid booking status.")

        if status != "cancelled":
            conflict = _check_conflict(conn, staff_id, ds, start_min, end_min, exclude_appt_id=aid)
            if conflict:
                raise HTTPException(409, f"Time slot conflicts with {conflict['code']} ({conflict['start_time']}–{conflict['end_time']}).")

        event_type_id = data.get("event_type_id", existing["event_type_id"]) or None
        location = str(data.get("location", existing["location"])).strip()[:160]
        notes = str(data.get("notes", existing["notes"])).strip()[:1000]
        conn.execute(
            """
            UPDATE bk_appointments
            SET event_type_id=?, staff_id=?, date_str=?, start_time=?, end_time=?,
                duration_min=?, status=?, location=?, notes=?, updated_at=?
            WHERE id=? AND workspace_id=?
            """,
            (event_type_id, staff_id, ds, start_time, end_time, duration, status, location, notes, int(time.time()), aid, ws_id),
        )
        _log_activity(conn, ws_id, user["id"], user["name"], "booking_updated", f"Updated booking {existing['code']} ({status}, {ds} {start_time}).")
        row = conn.execute(f"{_appointment_select_sql()} WHERE a.id=?", (aid,)).fetchone()
    return {"appointment": _serialize_appointment(row)}


@router.post("/api/booking/appointments/{aid}/reschedule")
def reschedule_appointment(aid: str, data: dict, user: dict[str, Any] = Depends(_get_session_user)):
    ds = _valid_date(data.get("date_str", ""))
    start_time = str(data.get("start_time", ""))
    start_min = _to_minutes(start_time)
    with bdb(immediate=True) as conn:
        existing = conn.execute("SELECT * FROM bk_appointments WHERE id=? AND workspace_id=?", (aid, user["workspace_id"])).fetchone()
        if not existing:
            raise HTTPException(404, "Appointment not found.")
        if user["role"] != "admin" and existing["staff_id"] != user["id"]:
            raise HTTPException(403, "You can only reschedule your own appointments.")
        staff_id = str(data.get("staff_id", existing["staff_id"]))
        if user["role"] != "admin" and staff_id != user["id"]:
            raise HTTPException(403, "Cannot reassign booking to another staff member.")
        duration = int(existing["duration_min"])
        end_min = start_min + duration
        if end_min > 24 * 60:
            raise HTTPException(400, "Appointment cannot extend past midnight.")
        conflict = _check_conflict(conn, staff_id, ds, start_min, end_min, exclude_appt_id=aid)
        if conflict:
            raise HTTPException(409, f"Selected time conflicts with {conflict['code']} ({conflict['start_time']}–{conflict['end_time']}).")
        conn.execute(
            "UPDATE bk_appointments SET staff_id=?, date_str=?, start_time=?, end_time=?, status='confirmed', updated_at=? WHERE id=?",
            (staff_id, ds, start_time, _from_minutes(end_min), int(time.time()), aid),
        )
        _log_activity(conn, user["workspace_id"], user["id"], user["name"], "booking_rescheduled", f"Rescheduled {existing['code']} to {ds} at {start_time}.")
        row = conn.execute(f"{_appointment_select_sql()} WHERE a.id=?", (aid,)).fetchone()
    return {"appointment": _serialize_appointment(row)}


@router.delete("/api/booking/appointments/{aid}")
def delete_appointment(aid: str, user: dict[str, Any] = Depends(_get_session_user)):
    with bdb(immediate=True) as conn:
        existing = conn.execute("SELECT id, code, staff_id FROM bk_appointments WHERE id=? AND workspace_id=?", (aid, user["workspace_id"])).fetchone()
        if not existing:
            raise HTTPException(404, "Appointment not found.")
        if user["role"] != "admin" and existing["staff_id"] != user["id"]:
            raise HTTPException(403, "You can only delete your own appointments.")
        conn.execute("DELETE FROM bk_appointments WHERE id=?", (aid,))
        _log_activity(conn, user["workspace_id"], user["id"], user["name"], "booking_deleted", f"Deleted booking {existing['code']}.")
    return {"ok": True}


@router.get("/api/booking/appointments/{aid}/ics")
def download_appointment_ics(aid: str, user: dict[str, Any] = Depends(_get_session_user)):
    with bdb() as conn:
        row = conn.execute(f"{_appointment_select_sql()} WHERE a.id=? AND a.workspace_id=?", (aid, user["workspace_id"])).fetchone()
    if not row:
        raise HTTPException(404, "Appointment not found.")
    if user["role"] != "admin" and row["staff_id"] != user["id"]:
        raise HTTPException(403, "Forbidden.")
    ics = _build_ics(dict(row), user["workspace_name"])
    return Response(ics, media_type="text/calendar; charset=utf-8", headers={"Content-Disposition": f'attachment; filename="{row["code"]}.ics"'})


# ---------------------------------------------------------------------------
# Event Types API
# ---------------------------------------------------------------------------
@router.get("/api/booking/event-types")
def list_event_types(user: dict[str, Any] = Depends(_get_session_user)):
    with bdb() as conn:
        rows = [
            dict(r)
            for r in conn.execute(
                "SELECT * FROM bk_event_types WHERE workspace_id=? ORDER BY created_at ASC",
                (user["workspace_id"],),
            ).fetchall()
        ]
        plan = _workspace_plan(conn, user["workspace_id"])
    return {"event_types": rows, "limit": plan["max_event_types"]}


@router.post("/api/booking/event-types")
def create_event_type(data: dict, user: dict[str, Any] = Depends(_require_admin)):
    ws_id = user["workspace_id"]
    name = str(data.get("name", "")).strip()[:100]
    if len(name) < 2:
        raise HTTPException(400, "Event type name is required.")
    duration = int(data.get("duration_min", 30))
    buffer_min = int(data.get("buffer_min", 0))
    price_cents = max(0, int(round(float(data.get("price", 0)) * 100))) if "price" in data else max(0, int(data.get("price_cents", 0)))
    if not (5 <= duration <= 480):
        raise HTTPException(400, "Duration must be between 5 and 480 minutes.")
    if not (0 <= buffer_min <= 120):
        raise HTTPException(400, "Buffer must be between 0 and 120 minutes.")
    color = str(data.get("color", "#234E4B")).strip()
    if not re.match(r"^#[0-9a-fA-F]{6}$", color):
        color = "#234E4B"

    with bdb(immediate=True) as conn:
        plan = _workspace_plan(conn, ws_id)
        cnt = conn.execute("SELECT COUNT(*) FROM bk_event_types WHERE workspace_id=?", (ws_id,)).fetchone()[0]
        if cnt >= plan["max_event_types"]:
            raise HTTPException(
                402,
                f"Your {plan['name']} plan allows up to {plan['max_event_types']} event types. Upgrade to add more.",
            )
        slug = _unique_event_slug(conn, ws_id, data.get("slug") or name)
        eid = uuid.uuid4().hex
        conn.execute(
            "INSERT INTO bk_event_types VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (
                eid, ws_id, name, slug, str(data.get("description", "")).strip()[:500],
                duration, buffer_min, price_cents, str(data.get("currency", "USD")).upper()[:3] or "USD",
                str(data.get("location", "Video call")).strip()[:160], color, 1 if data.get("active", True) else 0, int(time.time()),
            ),
        )
        _log_activity(conn, ws_id, user["id"], user["name"], "event_type_created", f"Created event type '{name}'.")
        row = conn.execute("SELECT * FROM bk_event_types WHERE id=?", (eid,)).fetchone()
    return {"event_type": dict(row)}


@router.put("/api/booking/event-types/{eid}")
def update_event_type(eid: str, data: dict, user: dict[str, Any] = Depends(_require_admin)):
    ws_id = user["workspace_id"]
    with bdb(immediate=True) as conn:
        existing = conn.execute("SELECT * FROM bk_event_types WHERE id=? AND workspace_id=?", (eid, ws_id)).fetchone()
        if not existing:
            raise HTTPException(404, "Event type not found.")
        name = str(data.get("name", existing["name"])).strip()[:100]
        duration = int(data.get("duration_min", existing["duration_min"]))
        buffer_min = int(data.get("buffer_min", existing["buffer_min"]))
        if not (5 <= duration <= 480) or not (0 <= buffer_min <= 120):
            raise HTTPException(400, "Invalid duration or buffer value.")
        price_cents = existing["price_cents"]
        if "price" in data:
            price_cents = max(0, int(round(float(data["price"]) * 100)))
        elif "price_cents" in data:
            price_cents = max(0, int(data["price_cents"]))
        color = str(data.get("color", existing["color"])).strip()
        if not re.match(r"^#[0-9a-fA-F]{6}$", color):
            color = existing["color"]
        slug = _unique_event_slug(conn, ws_id, data.get("slug") or name, exclude_id=eid) if ("slug" in data or "name" in data) else existing["slug"]
        active = 1 if data.get("active", bool(existing["active"])) else 0
        conn.execute(
            """
            UPDATE bk_event_types
            SET name=?, slug=?, description=?, duration_min=?, buffer_min=?,
                price_cents=?, location=?, color=?, active=?
            WHERE id=? AND workspace_id=?
            """,
            (name, slug, str(data.get("description", existing["description"])).strip()[:500], duration, buffer_min, price_cents, str(data.get("location", existing["location"])).strip()[:160], color, active, eid, ws_id),
        )
        row = conn.execute("SELECT * FROM bk_event_types WHERE id=?", (eid,)).fetchone()
    return {"event_type": dict(row)}


@router.delete("/api/booking/event-types/{eid}")
def delete_event_type(eid: str, user: dict[str, Any] = Depends(_require_admin)):
    with bdb() as conn:
        row = conn.execute("SELECT name FROM bk_event_types WHERE id=? AND workspace_id=?", (eid, user["workspace_id"])).fetchone()
        if not row:
            raise HTTPException(404, "Event type not found.")
        conn.execute("DELETE FROM bk_event_types WHERE id=? AND workspace_id=?", (eid, user["workspace_id"]))
        _log_activity(conn, user["workspace_id"], user["id"], user["name"], "event_type_deleted", f"Deleted event type '{row['name']}'.")
    return {"ok": True}


# ---------------------------------------------------------------------------
# Availability & Blocked Dates API
# ---------------------------------------------------------------------------
@router.get("/api/booking/availability")
def get_availability(user_id: Optional[str] = Query(None), user: dict[str, Any] = Depends(_get_session_user)):
    target = user_id or user["id"]
    if user["role"] != "admin" and target != user["id"]:
        raise HTTPException(403, "You can only view your own availability.")
    with bdb() as conn:
        st = conn.execute("SELECT id FROM bk_users WHERE id=? AND workspace_id=?", (target, user["workspace_id"])).fetchone()
        if not st:
            raise HTTPException(404, "Staff member not found.")
        rows = [
            dict(r)
            for r in conn.execute(
                "SELECT weekday, enabled, start_time, end_time FROM bk_availability WHERE workspace_id=? AND user_id=? ORDER BY weekday ASC",
                (user["workspace_id"], target),
            ).fetchall()
        ]
    return {"user_id": target, "days": rows}


@router.put("/api/booking/availability")
def save_availability(data: dict, user: dict[str, Any] = Depends(_get_session_user)):
    target = str(data.get("user_id") or user["id"])
    if user["role"] != "admin" and target != user["id"]:
        raise HTTPException(403, "You can only update your own availability.")
    days = data.get("days", [])
    if not isinstance(days, list) or len(days) != 7:
        raise HTTPException(400, "Provide availability rules for all 7 days (weekday 0–6).")

    validated = []
    for item in days:
        wd = int(item.get("weekday", -1))
        if not (0 <= wd <= 6):
            raise HTTPException(400, "Weekday must be between 0 (Mon) and 6 (Sun).")
        enabled = 1 if item.get("enabled") else 0
        s = str(item.get("start_time", "09:00"))
        e = str(item.get("end_time", "17:00"))
        sm, em = _to_minutes(s), _to_minutes(e)
        if enabled and em <= sm:
            raise HTTPException(400, f"End time must be after start time for weekday {wd}.")
        validated.append((wd, enabled, s, e))

    with bdb(immediate=True) as conn:
        if not conn.execute("SELECT 1 FROM bk_users WHERE id=? AND workspace_id=?", (target, user["workspace_id"])).fetchone():
            raise HTTPException(404, "Staff member not found.")
        for wd, enabled, s, e in validated:
            conn.execute(
                """
                INSERT INTO bk_availability(id, workspace_id, user_id, weekday, enabled, start_time, end_time)
                VALUES(?,?,?,?,?,?,?)
                ON CONFLICT(user_id, weekday) DO UPDATE SET enabled=excluded.enabled, start_time=excluded.start_time, end_time=excluded.end_time
                """,
                (uuid.uuid4().hex, user["workspace_id"], target, wd, enabled, s, e),
            )
        _log_activity(conn, user["workspace_id"], user["id"], user["name"], "availability_updated", "Updated weekly working hours.")
    return {"ok": True}


@router.get("/api/booking/blocked-dates")
def list_blocked_dates(user_id: Optional[str] = Query(None), user: dict[str, Any] = Depends(_get_session_user)):
    with bdb() as conn:
        if user["role"] == "admin":
            if user_id:
                rows = conn.execute(
                    "SELECT b.*, u.name AS staff_name FROM bk_blocked_dates b LEFT JOIN bk_users u ON u.id=b.user_id WHERE b.workspace_id=? AND (b.user_id=? OR b.user_id IS NULL) ORDER BY b.date_str ASC",
                    (user["workspace_id"], user_id),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT b.*, u.name AS staff_name FROM bk_blocked_dates b LEFT JOIN bk_users u ON u.id=b.user_id WHERE b.workspace_id=? ORDER BY b.date_str ASC",
                    (user["workspace_id"],),
                ).fetchall()
        else:
            rows = conn.execute(
                "SELECT b.*, u.name AS staff_name FROM bk_blocked_dates b LEFT JOIN bk_users u ON u.id=b.user_id WHERE b.workspace_id=? AND (b.user_id=? OR b.user_id IS NULL) ORDER BY b.date_str ASC",
                (user["workspace_id"], user["id"]),
            ).fetchall()
    return {"blocked_dates": [dict(r) for r in rows]}


@router.post("/api/booking/blocked-dates")
def create_blocked_date(data: dict, user: dict[str, Any] = Depends(_get_session_user)):
    ws_id = user["workspace_id"]
    with bdb(immediate=True) as conn:
        plan = _workspace_plan(conn, ws_id)
        if not plan["blocked_dates"]:
            raise HTTPException(402, "Blocked dates & time off require a Basic or Premium plan.")
        ds = _valid_date(data.get("date_str", ""))
        target = data.get("user_id") or None
        if user["role"] != "admin":
            target = user["id"]
        st = data.get("start_time") or None
        et = data.get("end_time") or None
        if st and et:
            if _to_minutes(et) <= _to_minutes(st):
                raise HTTPException(400, "Block end time must be after start time.")
        else:
            st = None
            et = None
        bid = uuid.uuid4().hex
        conn.execute(
            "INSERT INTO bk_blocked_dates VALUES(?,?,?,?,?,?,?,?)",
            (bid, ws_id, target, ds, st, et, str(data.get("reason", "")).strip()[:200], int(time.time())),
        )
        row = conn.execute(
            "SELECT b.*, u.name AS staff_name FROM bk_blocked_dates b LEFT JOIN bk_users u ON u.id=b.user_id WHERE b.id=?",
            (bid,),
        ).fetchone()
    return {"blocked_date": dict(row)}


@router.delete("/api/booking/blocked-dates/{bid}")
def delete_blocked_date(bid: str, user: dict[str, Any] = Depends(_get_session_user)):
    with bdb() as conn:
        row = conn.execute("SELECT user_id FROM bk_blocked_dates WHERE id=? AND workspace_id=?", (bid, user["workspace_id"])).fetchone()
        if not row:
            raise HTTPException(404, "Blocked date not found.")
        if user["role"] != "admin" and row["user_id"] != user["id"]:
            raise HTTPException(403, "Forbidden.")
        conn.execute("DELETE FROM bk_blocked_dates WHERE id=?", (bid,))
    return {"ok": True}


# ---------------------------------------------------------------------------
# Customers API
# ---------------------------------------------------------------------------
@router.get("/api/booking/customers")
def list_customers(q: Optional[str] = Query(None), user: dict[str, Any] = Depends(_get_session_user)):
    ws_id = user["workspace_id"]
    params: list[Any] = [ws_id]
    where = "WHERE c.workspace_id = ?"
    if q and q.strip():
        like = f"%{q.strip()}%"
        where += " AND (c.name LIKE ? OR c.email LIKE ? OR c.phone LIKE ? OR c.company LIKE ? OR c.tags LIKE ?)"
        params.extend([like, like, like, like, like])
    sql = f"""
        SELECT c.*,
               (SELECT COUNT(*) FROM bk_appointments a WHERE a.customer_id = c.id) AS booking_count,
               (SELECT MAX(a.date_str) FROM bk_appointments a WHERE a.customer_id = c.id) AS last_booking_date
        FROM bk_customers c
        {where}
        ORDER BY c.updated_at DESC, c.name ASC
    """
    with bdb() as conn:
        rows = [dict(r) for r in conn.execute(sql, params).fetchall()]
    return {"customers": rows}


@router.post("/api/booking/customers")
def create_customer(data: dict, user: dict[str, Any] = Depends(_get_session_user)):
    name = str(data.get("name", "")).strip()[:120]
    email = _valid_email(data.get("email", ""))
    if len(name) < 2:
        raise HTTPException(400, "Customer name is required.")
    now = int(time.time())
    cid = uuid.uuid4().hex
    with bdb() as conn:
        conn.execute(
            "INSERT INTO bk_customers VALUES(?,?,?,?,?,?,?,?,?,?)",
            (
                cid, user["workspace_id"], name, email,
                str(data.get("phone", "")).strip()[:40],
                str(data.get("company", "")).strip()[:120],
                str(data.get("notes", "")).strip()[:1000],
                str(data.get("tags", "")).strip()[:200],
                now, now,
            ),
        )
        _log_activity(conn, user["workspace_id"], user["id"], user["name"], "customer_added", f"Added customer {name}.")
        row = conn.execute("SELECT * FROM bk_customers WHERE id=?", (cid,)).fetchone()
    return {"customer": dict(row)}


@router.get("/api/booking/customers/{cid}")
def get_customer_detail(cid: str, user: dict[str, Any] = Depends(_get_session_user)):
    with bdb() as conn:
        cust = conn.execute("SELECT * FROM bk_customers WHERE id=? AND workspace_id=?", (cid, user["workspace_id"])).fetchone()
        if not cust:
            raise HTTPException(404, "Customer not found.")
        history = [
            dict(r)
            for r in conn.execute(
                f"{_appointment_select_sql()} WHERE a.customer_id=? AND a.workspace_id=? ORDER BY a.date_str DESC, a.start_time DESC",
                (cid, user["workspace_id"]),
            ).fetchall()
        ]
    return {"customer": dict(cust), "history": history}


@router.put("/api/booking/customers/{cid}")
def update_customer(cid: str, data: dict, user: dict[str, Any] = Depends(_get_session_user)):
    with bdb() as conn:
        existing = conn.execute("SELECT * FROM bk_customers WHERE id=? AND workspace_id=?", (cid, user["workspace_id"])).fetchone()
        if not existing:
            raise HTTPException(404, "Customer not found.")
        name = str(data.get("name", existing["name"])).strip()[:120]
        email = _valid_email(data.get("email", existing["email"]))
        conn.execute(
            "UPDATE bk_customers SET name=?, email=?, phone=?, company=?, notes=?, tags=?, updated_at=? WHERE id=?",
            (
                name, email,
                str(data.get("phone", existing["phone"])).strip()[:40],
                str(data.get("company", existing["company"])).strip()[:120],
                str(data.get("notes", existing["notes"])).strip()[:1000],
                str(data.get("tags", existing["tags"])).strip()[:200],
                int(time.time()), cid,
            ),
        )
        row = conn.execute("SELECT * FROM bk_customers WHERE id=?", (cid,)).fetchone()
    return {"customer": dict(row)}


@router.delete("/api/booking/customers/{cid}")
def delete_customer(cid: str, user: dict[str, Any] = Depends(_require_admin)):
    with bdb() as conn:
        row = conn.execute("SELECT name FROM bk_customers WHERE id=? AND workspace_id=?", (cid, user["workspace_id"])).fetchone()
        if not row:
            raise HTTPException(404, "Customer not found.")
        conn.execute("DELETE FROM bk_customers WHERE id=?", (cid,))
        _log_activity(conn, user["workspace_id"], user["id"], user["name"], "customer_deleted", f"Deleted customer {row['name']}.")
    return {"ok": True}


# ---------------------------------------------------------------------------
# Staff & Workspace API
# ---------------------------------------------------------------------------
@router.get("/api/booking/staff")
def list_staff(user: dict[str, Any] = Depends(_get_session_user)):
    with bdb() as conn:
        rows = [
            dict(r)
            for r in conn.execute(
                """
                SELECT u.id, u.email, u.name, u.role, u.title, u.slug, u.timezone, u.avatar_color, u.active, u.created_at,
                       (SELECT COUNT(*) FROM bk_appointments a WHERE a.staff_id = u.id AND a.status != 'cancelled') AS booking_count
                FROM bk_users u
                WHERE u.workspace_id=?
                ORDER BY u.role ASC, u.name ASC
                """,
                (user["workspace_id"],),
            ).fetchall()
        ]
        plan = _workspace_plan(conn, user["workspace_id"])
    return {"staff": rows, "limit": plan["max_staff"]}


@router.post("/api/booking/staff")
def add_staff(data: dict, user: dict[str, Any] = Depends(_require_admin)):
    ws_id = user["workspace_id"]
    name = str(data.get("name", "")).strip()[:100]
    email = _valid_email(data.get("email", ""))
    password = str(data.get("password", ""))
    role = str(data.get("role", "staff")).lower()
    if role not in ("admin", "staff"):
        raise HTTPException(400, "Role must be 'admin' or 'staff'.")
    if len(name) < 2:
        raise HTTPException(400, "Staff name is required.")
    if len(password) < 8:
        raise HTTPException(400, "Initial password must be at least 8 characters.")

    with bdb(immediate=True) as conn:
        plan = _workspace_plan(conn, ws_id)
        cnt = conn.execute("SELECT COUNT(*) FROM bk_users WHERE workspace_id=? AND active=1", (ws_id,)).fetchone()[0]
        if cnt >= plan["max_staff"]:
            raise HTTPException(
                402,
                f"Your {plan['name']} plan allows up to {plan['max_staff']} staff member(s). Upgrade to invite more team members.",
            )
        if conn.execute("SELECT 1 FROM bk_users WHERE email=?", (email,)).fetchone():
            raise HTTPException(409, "That email is already registered.")
        uid = uuid.uuid4().hex
        color = AVATAR_COLORS[cnt % len(AVATAR_COLORS)]
        slug = _unique_user_slug(conn, ws_id, name)
        conn.execute(
            "INSERT INTO bk_users VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
            (uid, ws_id, email, _hash_password(password), name, role, str(data.get("title", "Team Member")).strip()[:100], slug, user["workspace_timezone"], color, 1, int(time.time())),
        )
        _default_availability(conn, ws_id, uid)
        _log_activity(conn, ws_id, user["id"], user["name"], "staff_added", f"Added {name} ({role}) to workspace.")
        row = conn.execute("SELECT id, email, name, role, title, slug, timezone, avatar_color, active, created_at FROM bk_users WHERE id=?", (uid,)).fetchone()
    return {"staff": dict(row)}


@router.put("/api/booking/staff/{sid}")
def update_staff(sid: str, data: dict, user: dict[str, Any] = Depends(_require_admin)):
    ws_id = user["workspace_id"]
    with bdb() as conn:
        existing = conn.execute("SELECT * FROM bk_users WHERE id=? AND workspace_id=?", (sid, ws_id)).fetchone()
        if not existing:
            raise HTTPException(404, "Staff member not found.")
        role = str(data.get("role", existing["role"]))
        if role not in ("admin", "staff"):
            raise HTTPException(400, "Invalid role.")
        active = 1 if data.get("active", bool(existing["active"])) else 0
        if sid == user["id"] and (active == 0 or role != "admin"):
            raise HTTPException(400, "You cannot deactivate or demote your own admin account.")
        conn.execute(
            "UPDATE bk_users SET name=?, title=?, role=?, active=? WHERE id=?",
            (str(data.get("name", existing["name"])).strip()[:100], str(data.get("title", existing["title"])).strip()[:100], role, active, sid),
        )
        row = conn.execute("SELECT id, email, name, role, title, slug, timezone, avatar_color, active, created_at FROM bk_users WHERE id=?", (sid,)).fetchone()
    return {"staff": dict(row)}


@router.delete("/api/booking/staff/{sid}")
def delete_staff(sid: str, user: dict[str, Any] = Depends(_require_admin)):
    if sid == user["id"]:
        raise HTTPException(400, "You cannot delete your own account.")
    with bdb() as conn:
        row = conn.execute("SELECT name FROM bk_users WHERE id=? AND workspace_id=?", (sid, user["workspace_id"])).fetchone()
        if not row:
            raise HTTPException(404, "Staff member not found.")
        conn.execute("DELETE FROM bk_users WHERE id=?", (sid,))
        _log_activity(conn, user["workspace_id"], user["id"], user["name"], "staff_deleted", f"Removed {row['name']} from workspace.")
    return {"ok": True}


@router.get("/api/booking/workspace")
def get_workspace(user: dict[str, Any] = Depends(_get_session_user)):
    with bdb() as conn:
        ws = conn.execute("SELECT * FROM bk_workspaces WHERE id=?", (user["workspace_id"],)).fetchone()
    return {"workspace": dict(ws)}


@router.put("/api/booking/workspace")
def update_workspace(data: dict, user: dict[str, Any] = Depends(_require_admin)):
    ws_id = user["workspace_id"]
    with bdb(immediate=True) as conn:
        ws = conn.execute("SELECT * FROM bk_workspaces WHERE id=?", (ws_id,)).fetchone()
        plan = _workspace_plan(conn, ws_id)
        name = str(data.get("name", ws["name"])).strip()[:100]
        if len(name) < 2:
            raise HTTPException(400, "Workspace name is required.")
        new_slug = ws["slug"]
        if "slug" in data and str(data["slug"]).strip() and _slugify(str(data["slug"])) != ws["slug"]:
            if not plan["custom_slug"]:
                raise HTTPException(402, "Custom workspace booking URLs require the Premium plan.")
            candidate = _slugify(str(data["slug"]), "workspace")
            if conn.execute("SELECT 1 FROM bk_workspaces WHERE slug=? AND id!=?", (candidate, ws_id)).fetchone():
                raise HTTPException(409, "That booking URL slug is already taken.")
            new_slug = candidate
        conn.execute(
            "UPDATE bk_workspaces SET name=?, slug=?, timezone=?, description=? WHERE id=?",
            (name, new_slug, str(data.get("timezone", ws["timezone"])).strip()[:60], str(data.get("description", ws["description"])).strip()[:400], ws_id),
        )
        _log_activity(conn, ws_id, user["id"], user["name"], "workspace_updated", "Updated workspace settings.")
        updated = conn.execute("SELECT * FROM bk_workspaces WHERE id=?", (ws_id,)).fetchone()
    return {"workspace": dict(updated)}


@router.get("/api/booking/activity")
def get_activity(user: dict[str, Any] = Depends(_get_session_user)):
    with bdb() as conn:
        plan = _workspace_plan(conn, user["workspace_id"])
        limit = 100 if plan["audit_log"] else 15
        rows = [
            dict(r)
            for r in conn.execute(
                "SELECT id, actor, kind, message, created_at FROM bk_activity WHERE workspace_id=? ORDER BY created_at DESC LIMIT ?",
                (user["workspace_id"], limit),
            ).fetchall()
        ]
    return {"activity": rows, "full_log_enabled": plan["audit_log"]}


# ---------------------------------------------------------------------------
# Subscription API (Free / Basic / Premium — local optional billing)
# ---------------------------------------------------------------------------
@router.get("/api/booking/subscription")
def get_subscription(user: dict[str, Any] = Depends(_get_session_user)):
    ws_id = user["workspace_id"]
    with bdb() as conn:
        ws = conn.execute("SELECT plan, plan_status, billing_cycle, plan_renews_at FROM bk_workspaces WHERE id=?", (ws_id,)).fetchone()
        usage = _usage_counts(conn, ws_id)
        history = [
            dict(r)
            for r in conn.execute(
                "SELECT * FROM bk_subscriptions WHERE workspace_id=? ORDER BY created_at DESC LIMIT 20",
                (ws_id,),
            ).fetchall()
        ]
    return {
        "current": dict(ws),
        "plan_details": PLANS.get(ws["plan"], PLANS["free"]),
        "plans": list(PLANS.values()),
        "usage": usage,
        "history": history,
        "billing_mode": "local_optional",
    }


@router.post("/api/booking/subscription/change")
def change_subscription(data: dict, user: dict[str, Any] = Depends(_require_admin)):
    ws_id = user["workspace_id"]
    target = str(data.get("plan", "")).lower().strip()
    if target not in PLANS:
        raise HTTPException(400, "Invalid plan. Choose 'free', 'basic', or 'premium'.")
    now = int(time.time())
    with bdb(immediate=True) as conn:
        ws = conn.execute("SELECT plan FROM bk_workspaces WHERE id=?", (ws_id,)).fetchone()
        prev = ws["plan"]
        renews_at = (now + 30 * 86400) if target != "free" else None
        conn.execute(
            "UPDATE bk_workspaces SET plan=?, plan_status='active', plan_renews_at=? WHERE id=?",
            (target, renews_at, ws_id),
        )
        action = "upgraded" if PLANS[target]["amount_cents"] > PLANS[prev]["amount_cents"] else ("downgraded" if PLANS[target]["amount_cents"] < PLANS[prev]["amount_cents"] else "renewed")
        note = f"Switched from {PLANS[prev]['name']} to {PLANS[target]['name']} (optional local billing — no external charge)."
        conn.execute(
            "INSERT INTO bk_subscriptions VALUES(?,?,?,?,?,?,?,?)",
            (uuid.uuid4().hex, ws_id, target, prev, action, PLANS[target]["amount_cents"], note, now),
        )
        _log_activity(conn, ws_id, user["id"], user["name"], "subscription_changed", f"{action.title()} plan to {PLANS[target]['name']}.")
    return {"ok": True, "plan": target, "plan_details": PLANS[target], "plan_renews_at": renews_at}


@router.post("/api/booking/subscription/cancel")
def cancel_subscription(user: dict[str, Any] = Depends(_require_admin)):
    ws_id = user["workspace_id"]
    now = int(time.time())
    with bdb(immediate=True) as conn:
        ws = conn.execute("SELECT plan FROM bk_workspaces WHERE id=?", (ws_id,)).fetchone()
        prev = ws["plan"]
        conn.execute("UPDATE bk_workspaces SET plan='free', plan_status='canceled', plan_renews_at=NULL WHERE id=?", (ws_id,))
        conn.execute(
            "INSERT INTO bk_subscriptions VALUES(?,?,?,?,?,?,?,?)",
            (uuid.uuid4().hex, ws_id, "free", prev, "canceled", 0, "Subscription canceled and reverted to Free plan.", now),
        )
        _log_activity(conn, ws_id, user["id"], user["name"], "subscription_canceled", "Canceled paid subscription; reverted to Free plan.")
    return {"ok": True, "plan": "free"}


# ---------------------------------------------------------------------------
# Public Customer Booking API (no auth required)
# ---------------------------------------------------------------------------
@router.get("/api/booking/public/workspace/{slug}")
def public_workspace_info(slug: str):
    with bdb() as conn:
        ws = conn.execute(
            "SELECT id, name, slug, timezone, description, plan FROM bk_workspaces WHERE slug=?",
            (slug,),
        ).fetchone()
        if not ws:
            raise HTTPException(404, "Booking page not found.")
        plan = PLANS.get(ws["plan"], PLANS["free"])
        events = [
            dict(r)
            for r in conn.execute(
                "SELECT id, name, slug, description, duration_min, buffer_min, price_cents, currency, location, color FROM bk_event_types WHERE workspace_id=? AND active=1 ORDER BY created_at ASC",
                (ws["id"],),
            ).fetchall()
        ]
        staff = [
            dict(r)
            for r in conn.execute(
                "SELECT id, name, title, slug, avatar_color FROM bk_users WHERE workspace_id=? AND active=1 ORDER BY role ASC, name ASC",
                (ws["id"],),
            ).fetchall()
        ]
    return {
        "workspace": {"name": ws["name"], "slug": ws["slug"], "timezone": ws["timezone"], "description": ws["description"]},
        "event_types": events,
        "staff": staff,
        "team_selection": plan["team_selection"] and len(staff) > 1,
    }


@router.get("/api/booking/public/slots")
def public_slots(
    workspace_slug: str = Query(...),
    event_type_id: str = Query(...),
    date_str: str = Query(..., alias="date"),
    staff_id: Optional[str] = Query(None),
):
    ds = _valid_date(date_str)
    if ds < date.today().isoformat():
        return {"date": ds, "slots": []}

    with bdb() as conn:
        ws = conn.execute("SELECT id, plan FROM bk_workspaces WHERE slug=?", (workspace_slug,)).fetchone()
        if not ws:
            raise HTTPException(404, "Workspace not found.")
        ev = conn.execute("SELECT * FROM bk_event_types WHERE id=? AND workspace_id=? AND active=1", (event_type_id, ws["id"])).fetchone()
        if not ev:
            raise HTTPException(404, "Event type not found.")

        if staff_id and staff_id != "any":
            target_staff = [r["id"] for r in conn.execute("SELECT id FROM bk_users WHERE id=? AND workspace_id=? AND active=1", (staff_id, ws["id"])).fetchall()]
        else:
            target_staff = [r["id"] for r in conn.execute("SELECT id FROM bk_users WHERE workspace_id=? AND active=1 ORDER BY role ASC, name ASC", (ws["id"],)).fetchall()]

        merged: dict[str, dict[str, Any]] = {}
        now_dt = datetime.now()
        is_today = ds == now_dt.date().isoformat()
        now_min = now_dt.hour * 60 + now_dt.minute + 15  # 15-min lead time today

        for sid in target_staff:
            for sl in _compute_slots(conn, ws["id"], sid, ds, ev["duration_min"], ev["buffer_min"]):
                if is_today and _to_minutes(sl["start"]) < now_min:
                    continue
                if sl["start"] not in merged:
                    merged[sl["start"]] = {"start": sl["start"], "end": sl["end"], "staff_id": sid}
        ordered = [merged[k] for k in sorted(merged.keys())]
    return {"date": ds, "duration_min": ev["duration_min"], "slots": ordered}


@router.post("/api/booking/public/book")
def public_create_booking(data: dict):
    ws_slug = str(data.get("workspace_slug", "")).strip()
    event_type_id = str(data.get("event_type_id", "")).strip()
    staff_id = str(data.get("staff_id", "any")).strip()
    ds = _valid_date(data.get("date_str", ""))
    if ds < date.today().isoformat():
        raise HTTPException(400, "Please choose today or a future date.")
    start_time = str(data.get("start_time", ""))
    start_min = _to_minutes(start_time)

    cname = str(data.get("customer_name", "")).strip()[:120]
    cemail = _valid_email(data.get("customer_email", ""))
    cphone = str(data.get("customer_phone", "")).strip()[:40]
    notes = str(data.get("notes", "")).strip()[:1000]
    if len(cname) < 2:
        raise HTTPException(400, "Please enter your full name.")

    now = int(time.time())
    with bdb(immediate=True) as conn:
        ws = conn.execute("SELECT id, name, slug, plan FROM bk_workspaces WHERE slug=?", (ws_slug,)).fetchone()
        if not ws:
            raise HTTPException(404, "Booking page not found.")
        _assert_booking_limit(conn, ws["id"], ds)
        ev = conn.execute("SELECT * FROM bk_event_types WHERE id=? AND workspace_id=? AND active=1", (event_type_id, ws["id"])).fetchone()
        if not ev:
            raise HTTPException(404, "Event type not available.")

        duration = ev["duration_min"]
        end_min = start_min + duration
        if end_min > 24 * 60:
            raise HTTPException(400, "Invalid time slot.")
        end_time = _from_minutes(end_min)

        candidates = (
            [r["id"] for r in conn.execute("SELECT id FROM bk_users WHERE id=? AND workspace_id=? AND active=1", (staff_id, ws["id"])).fetchall()]
            if staff_id and staff_id != "any"
            else [r["id"] for r in conn.execute("SELECT id FROM bk_users WHERE workspace_id=? AND active=1 ORDER BY role ASC, name ASC", (ws["id"],)).fetchall()]
        )
        chosen_staff = None
        for cid_staff in candidates:
            free_slots = _compute_slots(conn, ws["id"], cid_staff, ds, duration, ev["buffer_min"])
            if any(s["start"] == start_time for s in free_slots) and not _check_conflict(conn, cid_staff, ds, start_min, end_min):
                chosen_staff = cid_staff
                break
        if not chosen_staff:
            raise HTTPException(409, "That time slot was just booked or is unavailable. Please pick another time.")

        existing_cust = conn.execute("SELECT id FROM bk_customers WHERE workspace_id=? AND lower(email)=?", (ws["id"], cemail)).fetchone()
        if existing_cust:
            customer_id = existing_cust["id"]
            conn.execute("UPDATE bk_customers SET name=?, phone=CASE WHEN ?!='' THEN ? ELSE phone END, updated_at=? WHERE id=?", (cname, cphone, cphone, now, customer_id))
        else:
            customer_id = uuid.uuid4().hex
            conn.execute("INSERT INTO bk_customers VALUES(?,?,?,?,?,?,?,?,?,?)", (customer_id, ws["id"], cname, cemail, cphone, "", "", "Online", now, now))

        aid = uuid.uuid4().hex
        code = _make_code()
        token = secrets.token_urlsafe(24)
        conn.execute(
            "INSERT INTO bk_appointments VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (aid, ws["id"], ev["id"], chosen_staff, customer_id, code, token, ds, start_time, end_time, duration, "confirmed", ev["location"], notes, "public", now, now),
        )
        staff_row = conn.execute("SELECT name FROM bk_users WHERE id=?", (chosen_staff,)).fetchone()
        _log_activity(conn, ws["id"], chosen_staff, cname, "booking_created", f"Booked {ev['name']} with {staff_row['name']} on {ds} at {start_time} (online).")
        row = conn.execute(f"{_appointment_select_sql()} WHERE a.id=?", (aid,)).fetchone()

    appt = dict(row)
    return {
        "booking": {
            "code": appt["code"],
            "manage_token": appt["manage_token"],
            "date_str": appt["date_str"],
            "start_time": appt["start_time"],
            "end_time": appt["end_time"],
            "duration_min": appt["duration_min"],
            "status": appt["status"],
            "location": appt["location"],
            "event_name": appt["event_name"],
            "staff_name": appt["staff_name"],
            "customer_name": appt["customer_name"],
            "customer_email": appt["customer_email"],
            "workspace_name": ws["name"],
            "workspace_slug": ws["slug"],
        }
    }


@router.get("/api/booking/public/manage/{token}")
def public_manage_get(token: str):
    with bdb() as conn:
        row = conn.execute(f"{_appointment_select_sql()} WHERE a.manage_token=?", (token,)).fetchone()
        if not row:
            raise HTTPException(404, "Booking link is invalid or expired.")
        ws = conn.execute("SELECT name, slug, timezone FROM bk_workspaces WHERE id=?", (row["workspace_id"],)).fetchone()
    appt = dict(row)
    return {
        "booking": {
            "code": appt["code"],
            "manage_token": appt["manage_token"],
            "event_type_id": appt["event_type_id"],
            "staff_id": appt["staff_id"],
            "date_str": appt["date_str"],
            "start_time": appt["start_time"],
            "end_time": appt["end_time"],
            "duration_min": appt["duration_min"],
            "status": appt["status"],
            "location": appt["location"],
            "notes": appt["notes"],
            "event_name": appt["event_name"],
            "staff_name": appt["staff_name"],
            "customer_name": appt["customer_name"],
            "customer_email": appt["customer_email"],
            "workspace_name": ws["name"],
            "workspace_slug": ws["slug"],
            "timezone": ws["timezone"],
        }
    }


@router.post("/api/booking/public/manage/{token}/reschedule")
def public_manage_reschedule(token: str, data: dict):
    ds = _valid_date(data.get("date_str", ""))
    if ds < date.today().isoformat():
        raise HTTPException(400, "Choose today or a future date.")
    start_time = str(data.get("start_time", ""))
    start_min = _to_minutes(start_time)

    with bdb(immediate=True) as conn:
        existing = conn.execute("SELECT * FROM bk_appointments WHERE manage_token=?", (token,)).fetchone()
        if not existing:
            raise HTTPException(404, "Booking not found.")
        if existing["status"] == "cancelled":
            raise HTTPException(400, "Cancelled bookings cannot be rescheduled. Please make a new booking.")
        ev_buf = 0
        if existing["event_type_id"]:
            ev = conn.execute("SELECT buffer_min FROM bk_event_types WHERE id=?", (existing["event_type_id"],)).fetchone()
            if ev:
                ev_buf = ev["buffer_min"]
        free_slots = _compute_slots(conn, existing["workspace_id"], existing["staff_id"], ds, existing["duration_min"], ev_buf, exclude_appt_id=existing["id"])
        if not any(s["start"] == start_time for s in free_slots):
            raise HTTPException(409, "That time slot is unavailable. Please select an open slot.")
        end_min = start_min + existing["duration_min"]
        conflict = _check_conflict(conn, existing["staff_id"], ds, start_min, end_min, exclude_appt_id=existing["id"])
        if conflict:
            raise HTTPException(409, "That time slot conflicts with another booking.")
        conn.execute(
            "UPDATE bk_appointments SET date_str=?, start_time=?, end_time=?, status='confirmed', updated_at=? WHERE id=?",
            (ds, start_time, _from_minutes(end_min), int(time.time()), existing["id"]),
        )
        cust = conn.execute("SELECT name FROM bk_customers WHERE id=?", (existing["customer_id"],)).fetchone()
        _log_activity(conn, existing["workspace_id"], existing["staff_id"], cust["name"] if cust else "Customer", "booking_rescheduled", f"Rescheduled {existing['code']} to {ds} at {start_time}.")
        row = conn.execute(f"{_appointment_select_sql()} WHERE a.id=?", (existing["id"],)).fetchone()
    return {"ok": True, "booking": dict(row)}


@router.post("/api/booking/public/manage/{token}/cancel")
def public_manage_cancel(token: str):
    with bdb(immediate=True) as conn:
        existing = conn.execute("SELECT * FROM bk_appointments WHERE manage_token=?", (token,)).fetchone()
        if not existing:
            raise HTTPException(404, "Booking not found.")
        conn.execute("UPDATE bk_appointments SET status='cancelled', updated_at=? WHERE id=?", (int(time.time()), existing["id"]))
        cust = conn.execute("SELECT name FROM bk_customers WHERE id=?", (existing["customer_id"],)).fetchone()
        _log_activity(conn, existing["workspace_id"], existing["staff_id"], cust["name"] if cust else "Customer", "booking_cancelled", f"Cancelled booking {existing['code']}.")
    return {"ok": True, "status": "cancelled"}


@router.get("/api/booking/public/manage/{token}/ics")
def public_manage_ics(token: str):
    with bdb() as conn:
        row = conn.execute(f"{_appointment_select_sql()} WHERE a.manage_token=?", (token,)).fetchone()
        if not row:
            raise HTTPException(404, "Booking not found.")
        ws = conn.execute("SELECT name FROM bk_workspaces WHERE id=?", (row["workspace_id"],)).fetchone()
    ics = _build_ics(dict(row), ws["name"] if ws else "Calvora")
    return Response(ics, media_type="text/calendar; charset=utf-8", headers={"Content-Disposition": f'attachment; filename="{row["code"]}.ics"'})
