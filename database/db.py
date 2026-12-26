import json
import re
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from ai.results import ALLOWED_EVENTS


# =========================================================
# PHASE 14 — SQLITE DATABASE
# =========================================================

BASE_DIR = Path(__file__).resolve().parent.parent

DATABASE_PATH = (
    BASE_DIR / "data" / "phishguard.db"
)


# =========================================================
# CONNECTION
# =========================================================

def get_connection():
    """
    Create and return a SQLite database connection.
    """

    DATABASE_PATH.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    connection = sqlite3.connect(
        DATABASE_PATH
    )

    connection.row_factory = sqlite3.Row

    return connection


# =========================================================
# DATABASE INITIALIZATION
# =========================================================

def initialize_database():
    """
    Create the Phase 14 and Phase 15 database tables.
    """

    connection = get_connection()

    try:

        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS campaigns (
                campaign_id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                purpose TEXT,
                status TEXT,
                scenario_json TEXT NOT NULL,
                targeting_json TEXT NOT NULL,
                sender_name TEXT,
                created_at TEXT NOT NULL
            )
            """
        )

        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS training_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                campaign_id TEXT NOT NULL,
                event TEXT NOT NULL,
                timestamp TEXT NOT NULL
            )
            """
        )

        connection.execute(
            "CREATE INDEX IF NOT EXISTS training_events_campaign_idx "
            "ON training_events(campaign_id, id)"
        )

        # -------------------------------------------------
        # PHASE 15 — USERS
        # -------------------------------------------------

        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )

        connection.commit()

    finally:

        connection.close()


# =========================================================
# CAMPAIGNS
# =========================================================

def save_campaign(campaign):
    """
    Save a campaign to SQLite.
    """

    if not isinstance(campaign, dict):
        raise ValueError(
            "Campaign must be a dictionary"
        )

    connection = get_connection()

    try:

        connection.execute(
            """
            INSERT OR REPLACE INTO campaigns (
                campaign_id,
                name,
                purpose,
                status,
                scenario_json,
                targeting_json,
                sender_name,
                created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                campaign["campaign_id"],
                campaign.get("name", ""),
                campaign.get(
                    "purpose",
                    "Security awareness training"
                ),
                campaign.get("status", "draft"),
                json.dumps(
                    campaign.get("scenario", {})
                ),
                json.dumps(
                    campaign.get("targeting", {})
                ),
                campaign.get(
                    "sender_name",
                    "Security Awareness Team"
                ),
                datetime.now(
                    timezone.utc
                ).isoformat(),
            )
        )

        connection.commit()

    finally:

        connection.close()


def get_campaign(campaign_id):
    """
    Return one campaign from SQLite.
    """

    connection = get_connection()

    try:

        row = connection.execute(
            """
            SELECT *
            FROM campaigns
            WHERE campaign_id = ?
            """,
            (campaign_id,)
        ).fetchone()

        if row is None:
            return None

        return {
            "campaign_id": row["campaign_id"],
            "name": row["name"],
            "purpose": row["purpose"],
            "status": row["status"],
            "sender_name": row["sender_name"],
            "scenario": json.loads(
                row["scenario_json"]
            ),
            "targeting": json.loads(
                row["targeting_json"]
            ),
        }

    finally:

        connection.close()


def get_campaigns():
    """
    Return all campaigns from SQLite.
    """

    connection = get_connection()

    try:

        rows = connection.execute(
            """
            SELECT *
            FROM campaigns
            ORDER BY created_at DESC
            """
        ).fetchall()

        campaigns = []

        for row in rows:

            campaigns.append({
                "campaign_id":
                    row["campaign_id"],

                "name":
                    row["name"],

                "purpose":
                    row["purpose"],

                "status":
                    row["status"],

                "sender_name":
                    row["sender_name"],

                "scenario":
                    json.loads(
                        row["scenario_json"]
                    ),

                "targeting":
                    json.loads(
                        row["targeting_json"]
                    ),
            })

        return campaigns

    finally:

        connection.close()


# =========================================================
# TRAINING EVENTS
# =========================================================

RECENT_EVENT_LIMIT = 100


def _validate_campaign_id(campaign_id):
    # Restrict identifiers to short, token-shaped local campaign IDs.
    if not isinstance(campaign_id, str) or not re.fullmatch(
        r"[A-Za-z0-9_-]{1,128}", campaign_id
    ):
        raise ValueError("Invalid campaign ID")


def save_training_event(campaign_id, event_type, timestamp=None):
    """Record one allowlisted local event and return it only after commit."""
    _validate_campaign_id(campaign_id)
    if not isinstance(event_type, str) or event_type not in ALLOWED_EVENTS:
        raise ValueError("Invalid event type")

    if timestamp is None:
        timestamp = datetime.now(timezone.utc).isoformat()

    connection = get_connection()
    try:
        cursor = connection.execute(
            """
            INSERT INTO training_events (campaign_id, event, timestamp)
            VALUES (?, ?, ?)
            """,
            (campaign_id, event_type, timestamp),
        )
        event = {
            "id": cursor.lastrowid,
            "campaign_id": campaign_id,
            "event": event_type,
            "timestamp": timestamp,
        }
        connection.commit()
        return event
    finally:
        connection.close()


def get_training_events(campaign_id=None):
    """Legacy full-history reader; web views use the bounded snapshot below."""
    connection = get_connection()
    try:
        if campaign_id is not None:
            _validate_campaign_id(campaign_id)
            rows = connection.execute(
                "SELECT id, campaign_id, event, timestamp FROM training_events "
                "WHERE campaign_id = ? ORDER BY id ASC",
                (campaign_id,),
            ).fetchall()
        else:
            rows = connection.execute(
                "SELECT id, campaign_id, event, timestamp FROM training_events "
                "ORDER BY id ASC"
            ).fetchall()
        return [dict(row) for row in rows]
    finally:
        connection.close()


def get_training_snapshot(campaign_id=None):
    """Read exact totals and bounded recent events from one SQLite snapshot.

    When campaign_id is supplied, both queries use that same filter.
    Unknown event types in older databases are excluded. The returned events
    are in insertion order for compatibility with the dashboard's recent list.
    """
    if campaign_id is not None:
        _validate_campaign_id(campaign_id)

    allowed_events = tuple(sorted(ALLOWED_EVENTS))
    filters = "event IN (" + ", ".join("?" for _ in allowed_events) + ")"
    parameters = allowed_events
    if campaign_id is not None:
        filters += " AND campaign_id = ?"
        parameters += (campaign_id,)

    connection = get_connection()
    try:
        # A read transaction ensures counts and recent rows are from the same
        # committed state even when another connection records new events.
        connection.execute("BEGIN")
        counts = connection.execute(
            f"SELECT event, COUNT(*) AS count FROM training_events "
            f"WHERE {filters} GROUP BY event",
            parameters,
        ).fetchall()
        rows = connection.execute(
            f"SELECT id, campaign_id, event, timestamp FROM training_events "
            f"WHERE {filters} ORDER BY id DESC LIMIT ?",
            parameters + (RECENT_EVENT_LIMIT,),
        ).fetchall()
        metrics = dict.fromkeys(allowed_events, 0)
        for row in counts:
            metrics[row["event"]] = row["count"]

        total = sum(metrics.values())
        return {
            "metrics": metrics,
            "events": [dict(row) for row in reversed(rows)],
            "event_count": total,
            "events_limit": RECENT_EVENT_LIMIT,
            "events_truncated": total > len(rows),
        }
    finally:
        connection.close()


# =========================================================

# PHASE 15 — USER AUTHENTICATION

# =========================================================

import hashlib
import os

import hashlib
import os


def hash_password(password):
    if not password:
        raise ValueError("Password cannot be empty")

    salt = os.urandom(16)

    password_hash = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        100000
    )

    return salt.hex() + ":" + password_hash.hex()


def verify_password(password, stored_hash):
    try:
        salt_hex, hash_hex = stored_hash.split(":")

        salt = bytes.fromhex(salt_hex)
        expected_hash = bytes.fromhex(hash_hex)

        actual_hash = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            salt,
            100000
        )

        return actual_hash == expected_hash

    except (ValueError, TypeError):
        return False


def create_user(username, password):
    if not username or not username.strip():
        raise ValueError("Username cannot be empty")

    if not password:
        raise ValueError("Password cannot be empty")

    password_hash = hash_password(password)

    connection = get_connection()

    try:
        connection.execute(
            """
            INSERT INTO users (
                username,
                password_hash,
                created_at
            )
            VALUES (?, ?, ?)
            """,
            (
                username.strip(),
                password_hash,
                datetime.now(timezone.utc).isoformat()
            )
        )

        connection.commit()

    except sqlite3.IntegrityError:
        raise ValueError("Username already exists")

    finally:
        connection.close()


def get_user(username):
    connection = get_connection()

    try:
        row = connection.execute(
            """
            SELECT *
            FROM users
            WHERE username = ?
            """,
            (username.strip(),)
        ).fetchone()

        if row is None:
            return None

        return dict(row)

    finally:
        connection.close()


def authenticate_user(username, password):
    user = get_user(username)

    if user is None:
        return None

    if verify_password(
        password,
        user["password_hash"]
    ):
        return user

    return None
