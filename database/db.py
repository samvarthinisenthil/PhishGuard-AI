import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path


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

def save_training_event(
    campaign_id,
    event_type,
    timestamp=None
):
    """
    Store a local training event.
    """

    if timestamp is None:

        timestamp = datetime.now(
            timezone.utc
        ).isoformat()

    connection = get_connection()

    try:

        connection.execute(
            """
            INSERT INTO training_events (
                campaign_id,
                event,
                timestamp
            )
            VALUES (?, ?, ?)
            """,
            (
                campaign_id,
                event_type,
                timestamp,
            )
        )

        connection.commit()

    finally:

        connection.close()


def get_training_events(
    campaign_id=None
):
    """
    Return training events.

    If campaign_id is supplied,
    only events for that campaign
    are returned.
    """

    connection = get_connection()

    try:

        if campaign_id:

            rows = connection.execute(
                """
                SELECT
                    id,
                    campaign_id,
                    event,
                    timestamp
                FROM training_events
                WHERE campaign_id = ?
                ORDER BY id ASC
                """,
                (campaign_id,)
            ).fetchall()

        else:

            rows = connection.execute(
                """
                SELECT
                    id,
                    campaign_id,
                    event,
                    timestamp
                FROM training_events
                ORDER BY id ASC
                """
            ).fetchall()

        return [
            {
                "id": row["id"],
                "campaign_id":
                    row["campaign_id"],
                "event":
                    row["event"],
                "timestamp":
                    row["timestamp"],
            }
            for row in rows
        ]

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
