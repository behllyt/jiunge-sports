"""
Jiunge - persistent storage for community sports clubs, events, and subscriptions.
Africa's Talking Women in Tech Hackathon - Sports, Music & Entertainment - Nairobi, July 2026
"""

import sqlite3
import uuid
from datetime import datetime
from contextlib import contextmanager

DB_PATH = "jiunge.db"


@contextmanager
def get_conn():
    conn = sqlite3.connect(DB_PATH, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL;")
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db():
    with get_conn() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS clubs (
                club_id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                category TEXT NOT NULL,
                area TEXT NOT NULL,
                meeting_day TEXT NOT NULL,
                meeting_time TEXT NOT NULL,
                description TEXT NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS events (
                event_id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                date TEXT NOT NULL,
                venue TEXT NOT NULL,
                organizer TEXT NOT NULL,
                description TEXT NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS subscriptions (
                subscription_id TEXT PRIMARY KEY,
                phone_number TEXT NOT NULL,
                club_id TEXT NOT NULL,
                subscribed_at TEXT NOT NULL,
                UNIQUE(phone_number, club_id)
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS rsvps (
                rsvp_id TEXT PRIMARY KEY,
                phone_number TEXT NOT NULL,
                event_id TEXT NOT NULL,
                rsvped_at TEXT NOT NULL,
                UNIQUE(phone_number, event_id)
            )
        """)


# --- Clubs ---

def seed_club(name, category, area, meeting_day, meeting_time, description):
    club_id = str(uuid.uuid4())[:8].upper()
    with get_conn() as conn:
        conn.execute("""
            INSERT INTO clubs (club_id, name, category, area, meeting_day, meeting_time, description)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (club_id, name, category, area, meeting_day, meeting_time, description))
    return club_id


def get_categories():
    with get_conn() as conn:
        rows = conn.execute("SELECT DISTINCT category FROM clubs ORDER BY category").fetchall()
        return [r["category"] for r in rows]


def get_clubs_by_category(category):
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM clubs WHERE category = ? ORDER BY name", (category,)
        ).fetchall()
        return [dict(r) for r in rows]


def get_club(club_id):
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM clubs WHERE club_id = ?", (club_id,)).fetchone()
        return dict(row) if row else None


def all_clubs():
    with get_conn() as conn:
        rows = conn.execute("SELECT * FROM clubs ORDER BY category, name").fetchall()
        return [dict(r) for r in rows]


# --- Events ---

def seed_event(name, date, venue, organizer, description):
    event_id = str(uuid.uuid4())[:8].upper()
    with get_conn() as conn:
        conn.execute("""
            INSERT INTO events (event_id, name, date, venue, organizer, description)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (event_id, name, date, venue, organizer, description))
    return event_id


def all_events():
    with get_conn() as conn:
        rows = conn.execute("SELECT * FROM events ORDER BY date").fetchall()
        return [dict(r) for r in rows]


def get_event(event_id):
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM events WHERE event_id = ?", (event_id,)).fetchone()
        return dict(row) if row else None


# --- Subscriptions ---

def subscribe(phone_number, club_id):
    sub_id = str(uuid.uuid4())[:8].upper()
    with get_conn() as conn:
        try:
            conn.execute("""
                INSERT INTO subscriptions (subscription_id, phone_number, club_id, subscribed_at)
                VALUES (?, ?, ?, ?)
            """, (sub_id, phone_number, club_id, datetime.now().isoformat()))
            return sub_id
        except sqlite3.IntegrityError:
            return None  # already subscribed


def get_subscriptions(phone_number):
    with get_conn() as conn:
        rows = conn.execute("""
            SELECT s.subscription_id, s.subscribed_at, c.*
            FROM subscriptions s
            JOIN clubs c ON s.club_id = c.club_id
            WHERE s.phone_number = ?
            ORDER BY s.subscribed_at DESC
        """, (phone_number,)).fetchall()
        return [dict(r) for r in rows]


def all_subscriptions():
    with get_conn() as conn:
        rows = conn.execute("""
            SELECT s.*, c.name as club_name FROM subscriptions s
            JOIN clubs c ON s.club_id = c.club_id
            ORDER BY s.subscribed_at DESC
        """).fetchall()
        return [dict(r) for r in rows]


# --- RSVPs ---

def rsvp(phone_number, event_id):
    rsvp_id = str(uuid.uuid4())[:8].upper()
    with get_conn() as conn:
        try:
            conn.execute("""
                INSERT INTO rsvps (rsvp_id, phone_number, event_id, rsvped_at)
                VALUES (?, ?, ?, ?)
            """, (rsvp_id, phone_number, event_id, datetime.now().isoformat()))
            return rsvp_id
        except sqlite3.IntegrityError:
            return None  # already RSVPed


def all_rsvps():
    with get_conn() as conn:
        rows = conn.execute("""
            SELECT r.*, e.name as event_name FROM rsvps r
            JOIN events e ON r.event_id = e.event_id
            ORDER BY r.rsvped_at DESC
        """).fetchall()
        return [dict(r) for r in rows]
