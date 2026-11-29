"""SQLite persistence for accounts, mentorship links, notifications and attempts.

The database lives next to the app in ``data/dentsim.db``.  Every public
function opens its own short-lived connection so it is safe to call from
Streamlit reruns and background threads.
"""

from __future__ import annotations

import hashlib
import json
import os
import secrets
import sqlite3
from contextlib import closing
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Iterable

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
DB_PATH = DATA_DIR / "dentsim.db"

GATE_PROCEDURES = ("anesthesia", "extraction", "implant")
PROCEDURE_NAMES = {
    "anesthesia": "Anaesthesia injection",
    "extraction": "Tooth removal",
    "implant": "Implant placement",
    "rootcanal": "Root canal treatment",
}

PBKDF2_ROUNDS = 180_000


# ---------------------------------------------------------------------------
# Connection helpers
# ---------------------------------------------------------------------------

def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _connect() -> sqlite3.Connection:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH, timeout=15)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA journal_mode = WAL")
    return conn


def init_db() -> None:
    with closing(_connect()) as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id            INTEGER PRIMARY KEY AUTOINCREMENT,
                role          TEXT NOT NULL CHECK (role IN ('student', 'mentor')),
                student_id    TEXT,
                name          TEXT NOT NULL,
                email         TEXT NOT NULL,
                password_hash TEXT NOT NULL,
                created_at    TEXT NOT NULL
            );

            CREATE UNIQUE INDEX IF NOT EXISTS idx_users_email_role
                ON users(email, role);
            CREATE UNIQUE INDEX IF NOT EXISTS idx_users_student_id
                ON users(student_id) WHERE student_id IS NOT NULL;

            CREATE TABLE IF NOT EXISTS requests (
                id           INTEGER PRIMARY KEY AUTOINCREMENT,
                mentor_id    INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                student_id   INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                status       TEXT NOT NULL DEFAULT 'pending'
                             CHECK (status IN ('pending', 'accepted', 'declined')),
                message      TEXT,
                created_at   TEXT NOT NULL,
                responded_at TEXT
            );
            CREATE UNIQUE INDEX IF NOT EXISTS idx_requests_pending
                ON requests(mentor_id, student_id) WHERE status = 'pending';

            CREATE TABLE IF NOT EXISTS notifications (
                id         INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id    INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                text       TEXT NOT NULL,
                kind       TEXT NOT NULL DEFAULT 'info',
                read       INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS attempts (
                id            INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id       INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                procedure_id  TEXT NOT NULL,
                features      TEXT NOT NULL,
                performance   REAL NOT NULL,
                band          TEXT,
                probabilities TEXT,
                feedback      TEXT,
                steps         TEXT,
                created_at    TEXT NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_attempts_user
                ON attempts(user_id, created_at);
            """
        )
        conn.commit()


# ---------------------------------------------------------------------------
# Password helpers
# ---------------------------------------------------------------------------

def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt.encode("utf-8"), PBKDF2_ROUNDS
    ).hex()
    return f"{salt}${digest}"


def verify_password(password: str, stored: str) -> bool:
    try:
        salt, digest = stored.split("$", 1)
    except ValueError:
        return False
    candidate = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt.encode("utf-8"), PBKDF2_ROUNDS
    ).hex()
    return secrets.compare_digest(candidate, digest)


# ---------------------------------------------------------------------------
# Users
# ---------------------------------------------------------------------------

def _row_to_user(row: sqlite3.Row | None) -> dict[str, Any] | None:
    if row is None:
        return None
    user = dict(row)
    user.pop("password_hash", None)
    return user


def get_user(user_id: int) -> dict[str, Any] | None:
    with closing(_connect()) as conn:
        return _row_to_user(conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone())


def find_user_by_email(email: str, role: str) -> dict[str, Any] | None:
    with closing(_connect()) as conn:
        return _row_to_user(
            conn.execute(
                "SELECT * FROM users WHERE lower(email) = lower(?) AND role = ?",
                (email.strip(), role),
            ).fetchone()
        )


def find_student_by_student_id(student_id: str) -> dict[str, Any] | None:
    value = (student_id or "").strip().upper()
    if not value:
        return None
    with closing(_connect()) as conn:
        return _row_to_user(
            conn.execute(
                "SELECT * FROM users WHERE role = 'student' AND upper(student_id) = ?",
                (value,),
            ).fetchone()
        )


def generate_student_id() -> str:
    """Generate the next unique STU-XXXX student ID."""
    with closing(_connect()) as conn:
        rows = conn.execute(
            "SELECT student_id FROM users WHERE role = 'student' AND student_id LIKE 'STU-%'"
        ).fetchall()
    max_num = 1000
    for row in rows:
        code = (row["student_id"] or "").strip().upper()
        suffix = code.removeprefix("STU-")
        if suffix.isdigit():
            max_num = max(max_num, int(suffix))
    candidate = f"STU-{max_num + 1}"
    while find_student_by_student_id(candidate):
        max_num += 1
        candidate = f"STU-{max_num + 1}"
    return candidate


def create_user(
    *, role: str, name: str, email: str, password: str, student_id: str | None = None
) -> tuple[dict[str, Any] | None, str | None]:
    """Create an account. Returns (user, error)."""
    role = role if role in ("student", "mentor") else "student"
    name = (name or "").strip()
    email = (email or "").strip().lower()
    student_id = (student_id or "").strip().upper() or None

    if not name or not email or not password:
        return None, "Please complete every field."
    if "@" not in email or "." not in email.split("@")[-1]:
        return None, "Enter a valid email address."
    if len(password) < 6:
        return None, "Password must be at least 6 characters."

    if find_user_by_email(email, role):
        return None, "An account with that email already exists for this role."

    if role == "student":
        if not student_id:
            student_id = generate_student_id()
        elif find_student_by_student_id(student_id):
            return None, "That student ID is already registered."

    with closing(_connect()) as conn:
        cur = conn.execute(
            """INSERT INTO users (role, student_id, name, email, password_hash, created_at)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (
                role,
                student_id if role == "student" else None,
                name,
                email,
                hash_password(password),
                _now(),
            ),
        )
        conn.commit()
        user_id = int(cur.lastrowid)

    if role == "student" and student_id:
        notify(
            user_id,
            f"Your Student ID is {student_id}. Share it with your mentor so they can add you.",
            "info",
        )
    return get_user(user_id), None


def authenticate(email: str, password: str, role: str) -> tuple[dict[str, Any] | None, str | None]:
    role = role if role in ("student", "mentor") else "student"
    with closing(_connect()) as conn:
        row = conn.execute(
            "SELECT * FROM users WHERE lower(email) = lower(?) AND role = ?",
            ((email or "").strip(), role),
        ).fetchone()
    if row is None:
        return None, f"No {role} account found with that email."
    if not verify_password(password, row["password_hash"]):
        return None, "Incorrect password."
    return _row_to_user(row), None


# ---------------------------------------------------------------------------
# Notifications
# ---------------------------------------------------------------------------

def notify(user_id: int, text: str, kind: str = "info") -> None:
    with closing(_connect()) as conn:
        conn.execute(
            "INSERT INTO notifications (user_id, text, kind, read, created_at) VALUES (?, ?, ?, 0, ?)",
            (user_id, text, kind, _now()),
        )
        conn.commit()


def notifications_for(user_id: int, limit: int = 25) -> list[dict[str, Any]]:
    with closing(_connect()) as conn:
        rows = conn.execute(
            "SELECT * FROM notifications WHERE user_id = ? ORDER BY id DESC LIMIT ?",
            (user_id, limit),
        ).fetchall()
    return [dict(r) for r in rows]


def unread_notification_count(user_id: int) -> int:
    with closing(_connect()) as conn:
        row = conn.execute(
            "SELECT COUNT(*) AS n FROM notifications WHERE user_id = ? AND read = 0",
            (user_id,),
        ).fetchone()
    return int(row["n"])


def mark_notification_read(notification_id: int) -> None:
    with closing(_connect()) as conn:
        conn.execute("UPDATE notifications SET read = 1 WHERE id = ?", (notification_id,))
        conn.commit()


def mark_all_notifications_read(user_id: int) -> None:
    with closing(_connect()) as conn:
        conn.execute("UPDATE notifications SET read = 1 WHERE user_id = ?", (user_id,))
        conn.commit()


# ---------------------------------------------------------------------------
# Mentorship requests
# ---------------------------------------------------------------------------

def _request_dict(row: sqlite3.Row) -> dict[str, Any]:
    data = dict(row)
    data["mentor_name"] = row["mentor_name"] if "mentor_name" in row.keys() else None
    data["student_name"] = row["student_name"] if "student_name" in row.keys() else None
    data["student_code"] = row["student_code"] if "student_code" in row.keys() else None
    return data


def create_mentor_request(
    mentor_id: int, student_id_text: str, message: str | None = None
) -> tuple[bool, str]:
    student = find_student_by_student_id(student_id_text)
    if student is None:
        return False, f"No student found with ID {student_id_text.strip().upper()}."
    if is_linked(mentor_id, student["id"]):
        return False, "This student is already linked to you."

    mentor = get_user(mentor_id)
    with closing(_connect()) as conn:
        existing = conn.execute(
            "SELECT 1 FROM requests WHERE mentor_id = ? AND student_id = ? AND status = 'pending'",
            (mentor_id, student["id"]),
        ).fetchone()
        if existing:
            return False, "A request is already waiting for this student."
        conn.execute(
            """INSERT INTO requests (mentor_id, student_id, status, message, created_at)
               VALUES (?, ?, 'pending', ?, ?)""",
            (
                mentor_id,
                student["id"],
                (message or "").strip()
                or f"{(mentor or {}).get('name', 'A mentor')} would like to mentor you and review your simulation results.",
                _now(),
            ),
        )
        conn.commit()

    notify(
        student["id"],
        f"New mentor request from {(mentor or {}).get('name', 'a mentor')}. Open the bell to accept.",
        "request",
    )
    return True, f"Request sent to {student['name']} ({student['student_id']})."


def requests_for_student(student_user_id: int, status: str = "pending") -> list[dict[str, Any]]:
    with closing(_connect()) as conn:
        rows = conn.execute(
            """SELECT r.*, m.name AS mentor_name, m.email AS mentor_email
               FROM requests r JOIN users m ON m.id = r.mentor_id
               WHERE r.student_id = ? AND r.status = ?
               ORDER BY r.id DESC""",
            (student_user_id, status),
        ).fetchall()
    return [dict(r) for r in rows]


def requests_sent_by(mentor_id: int, status: str = "pending") -> list[dict[str, Any]]:
    with closing(_connect()) as conn:
        rows = conn.execute(
            """SELECT r.*, s.name AS student_name, s.student_id AS student_code
               FROM requests r JOIN users s ON s.id = r.student_id
               WHERE r.mentor_id = ? AND r.status = ?
               ORDER BY r.id DESC""",
            (mentor_id, status),
        ).fetchall()
    return [dict(r) for r in rows]


def respond_request(request_id: int, accept: bool) -> tuple[bool, str]:
    with closing(_connect()) as conn:
        row = conn.execute("SELECT * FROM requests WHERE id = ?", (request_id,)).fetchone()
        if row is None or row["status"] != "pending":
            return False, "This request is no longer pending."
        conn.execute(
            "UPDATE requests SET status = ?, responded_at = ? WHERE id = ?",
            ("accepted" if accept else "declined", _now(), request_id),
        )
        conn.commit()

    student = get_user(row["student_id"])
    mentor = get_user(row["mentor_id"])
    if accept and student and mentor:
        notify(
            mentor["id"],
            f"{student['name']} accepted your mentorship request. Their results are now visible.",
            "success",
        )
        notify(
            student["id"],
            f"You are now linked with {mentor['name']}. They can view your simulation results.",
            "success",
        )
        return True, f"{student['name']} is now your student."
    if mentor:
        notify(
            mentor["id"],
            f"{(student or {}).get('name', 'The student')} declined your mentorship request.",
            "info",
        )
    return True, "Request declined."


def is_linked(mentor_id: int, student_user_id: int) -> bool:
    with closing(_connect()) as conn:
        row = conn.execute(
            """SELECT 1 FROM requests
               WHERE mentor_id = ? AND student_id = ? AND status = 'accepted'""",
            (mentor_id, student_user_id),
        ).fetchone()
    return row is not None


def linked_students(mentor_id: int) -> list[dict[str, Any]]:
    with closing(_connect()) as conn:
        rows = conn.execute(
            """SELECT s.* FROM users s
               JOIN requests r ON r.student_id = s.id
               WHERE r.mentor_id = ? AND r.status = 'accepted'
               ORDER BY s.name""",
            (mentor_id,),
        ).fetchall()
    return [_row_to_user(r) for r in rows if r is not None]


# ---------------------------------------------------------------------------
# Attempts
# ---------------------------------------------------------------------------

def add_attempt(
    *,
    user_id: int,
    procedure_id: str,
    features: dict[str, Any],
    performance: float,
    band: str,
    probabilities: dict[str, float] | None = None,
    feedback: Iterable[dict[str, Any]] | None = None,
    steps: Iterable[dict[str, Any]] | None = None,
    created_at: str | None = None,
) -> int:
    with closing(_connect()) as conn:
        cur = conn.execute(
            """INSERT INTO attempts
               (user_id, procedure_id, features, performance, band, probabilities, feedback, steps, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                user_id,
                procedure_id,
                json.dumps(features),
                float(performance),
                band,
                json.dumps(probabilities or {}),
                json.dumps(list(feedback or [])),
                json.dumps(list(steps or [])),
                created_at or _now(),
            ),
        )
        conn.commit()
        return int(cur.lastrowid)


def _attempt_dict(row: sqlite3.Row) -> dict[str, Any]:
    data = dict(row)
    for key in ("features", "probabilities", "feedback", "steps"):
        try:
            data[key] = json.loads(data[key]) if data[key] else ({} if key != "steps" else [])
        except (TypeError, ValueError):
            data[key] = {}
    return data


def attempts_for(user_id: int, procedure_id: str | None = None) -> list[dict[str, Any]]:
    sql = "SELECT * FROM attempts WHERE user_id = ?"
    params: list[Any] = [user_id]
    if procedure_id:
        sql += " AND procedure_id = ?"
        params.append(procedure_id)
    sql += " ORDER BY id ASC"
    with closing(_connect()) as conn:
        rows = conn.execute(sql, params).fetchall()
    return [_attempt_dict(r) for r in rows]


def best_performance(user_id: int, procedure_id: str) -> float:
    with closing(_connect()) as conn:
        row = conn.execute(
            "SELECT MAX(performance) AS best FROM attempts WHERE user_id = ? AND procedure_id = ?",
            (user_id, procedure_id),
        ).fetchone()
    return float(row["best"] or 0.0)


def gate_progress(user_id: int) -> list[dict[str, Any]]:
    return [
        {
            "procedure_id": pid,
            "name": PROCEDURE_NAMES[pid],
            "best": best_performance(user_id, pid),
            "passed": best_performance(user_id, pid) >= 90.0,
        }
        for pid in GATE_PROCEDURES
    ]


def is_root_canal_unlocked(user_id: int) -> bool:
    return all(item["passed"] for item in gate_progress(user_id))


# ---------------------------------------------------------------------------
# Demo seed
# ---------------------------------------------------------------------------

def _demo_attempt(
    user_id: int,
    procedure_id: str,
    features: dict[str, Any],
    days_ago: int,
    predictor,
    performance_override: float | None = None,
) -> None:
    result = predictor(features)
    performance = float(performance_override) if performance_override is not None else float(result["performance"])
    band = "Excellent" if performance >= 90 else result["band"]
    add_attempt(
        user_id=user_id,
        procedure_id=procedure_id,
        features=features,
        performance=performance,
        band=band,
        probabilities=result["probabilities"],
        feedback=result["feedback"],
        created_at=(datetime.now(timezone.utc) - timedelta(days=days_ago)).isoformat(timespec="seconds"),
    )


def seed_demo(predictor) -> None:
    """Create the demo student/mentor once. Safe to call on every startup."""
    with closing(_connect()) as conn:
        count = conn.execute("SELECT COUNT(*) AS n FROM users").fetchone()["n"]
    if count:
        return

    aanya, _ = create_user(
        role="student",
        name="Aanya Rao",
        email="student@dentlab.demo",
        password="demo1234",
        student_id="STU-1001",
    )
    rohan, _ = create_user(
        role="student",
        name="Rohan Iyer",
        email="rohan@dentlab.demo",
        password="demo1234",
        student_id="STU-1002",
    )
    mentor, _ = create_user(
        role="mentor",
        name="Dr. Meera Nair",
        email="mentor@dentlab.demo",
        password="demo1234",
    )
    if not (aanya and rohan and mentor):
        return

    with closing(_connect()) as conn:
        conn.execute(
            """INSERT INTO requests (mentor_id, student_id, status, message, created_at, responded_at)
               VALUES (?, ?, 'accepted', ?, ?, ?)""",
            (
                mentor["id"],
                aanya["id"],
                "Dr. Meera Nair is Aanya's assigned clinical mentor.",
                (datetime.now(timezone.utc) - timedelta(days=21)).isoformat(timespec="seconds"),
                (datetime.now(timezone.utc) - timedelta(days=20)).isoformat(timespec="seconds"),
            ),
        )
        conn.commit()

    _demo_attempt(
        aanya["id"],
        "anesthesia",
        {
            "instrument_selection_accuracy_pct": 78,
            "depth_deviation_mm_simulated": 0.92,
            "overdrill_events_simulated": 0,
            "pressure_violation_events_simulated": 3,
            "missed_anaesthesia_check_simulated": 1,
            "bleeding_control_delay_sec_simulated": 2.0,
            "hesitation_count": 4,
            "tool_changes": 8,
            "warning_ack_rate_pct": 55,
            "procedure_time_sec": 196,
            "high_risk_attempt": 1,
        },
        12,
        predictor,
    )
    _demo_attempt(
        aanya["id"],
        "anesthesia",
        {
            "instrument_selection_accuracy_pct": 95,
            "depth_deviation_mm_simulated": 0.38,
            "overdrill_events_simulated": 0,
            "pressure_violation_events_simulated": 0,
            "missed_anaesthesia_check_simulated": 0,
            "bleeding_control_delay_sec_simulated": 1.5,
            "hesitation_count": 2,
            "tool_changes": 5,
            "warning_ack_rate_pct": 96,
            "procedure_time_sec": 128,
            "high_risk_attempt": 0,
        },
        7,
        predictor,
        performance_override=90.0,
    )
    _demo_attempt(
        aanya["id"],
        "extraction",
        {
            "instrument_selection_accuracy_pct": 98,
            "depth_deviation_mm_simulated": 0.21,
            "overdrill_events_simulated": 0,
            "pressure_violation_events_simulated": 0,
            "missed_anaesthesia_check_simulated": 0,
            "bleeding_control_delay_sec_simulated": 2.0,
            "hesitation_count": 1,
            "tool_changes": 3,
            "warning_ack_rate_pct": 100,
            "procedure_time_sec": 121,
            "high_risk_attempt": 0,
        },
        5,
        predictor,
        performance_override=92.0,
    )
    _demo_attempt(
        aanya["id"],
        "implant",
        {
            "instrument_selection_accuracy_pct": 84,
            "depth_deviation_mm_simulated": 0.61,
            "overdrill_events_simulated": 2,
            "pressure_violation_events_simulated": 1,
            "missed_anaesthesia_check_simulated": 0,
            "bleeding_control_delay_sec_simulated": 1.0,
            "hesitation_count": 3,
            "tool_changes": 7,
            "warning_ack_rate_pct": 72,
            "procedure_time_sec": 188,
            "high_risk_attempt": 1,
        },
        2,
        predictor,
        performance_override=91.0,
    )

    notify(
        aanya["id"],
        "Welcome to DentSim Academy. Complete the three gate procedures above 90 to unlock root canal.",
        "info",
    )
    notify(
        mentor["id"],
        "Welcome. Add a student by ID to send a mentorship request.",
        "info",
    )


def ensure_seeded(predictor) -> None:
    init_db()
    seed_demo(predictor)
