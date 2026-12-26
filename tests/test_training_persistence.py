"""Local awareness metrics: no delivery, real participant data, or network calls."""

import importlib
import re
import secrets
import sqlite3

import pytest

from ai.results import ALLOWED_EVENTS
from database import db


@pytest.fixture
def lab(monkeypatch, tmp_path):
    monkeypatch.setattr(db, "DATABASE_PATH", tmp_path / "lab.db")
    monkeypatch.setenv("FLASK_SECRET_KEY", secrets.token_hex(32))
    module = importlib.import_module("web.app")
    module = importlib.reload(module)
    module.app.config.update(TESTING=True)
    password = secrets.token_urlsafe(24)
    db.create_user("local-test", password)
    return module, password


def sign_in(module, password):
    client = module.app.test_client()
    page = client.get("/login").get_data(as_text=True)
    token = re.search(r'name="csrf_token" value="([^"]+)"', page).group(1)
    response = client.post(
        "/login",
        data={"username": "local-test", "password": password, "csrf_token": token},
    )
    assert response.status_code == 302
    assert client.get("/").status_code == 200
    csrf = client.get("/api/csrf-token").get_json()["csrf_token"]
    return client, csrf


def record(client, csrf, event_type, campaign_id=None):
    query = {} if campaign_id is None else {"campaign_id": campaign_id}
    return client.post(
        f"/api/event/{event_type}",
        query_string=query,
        headers={"X-CSRFToken": csrf},
    )


def empty_metrics():
    return dict.fromkeys(ALLOWED_EVENTS, 0)


def test_empty_dashboard_and_campaign_return_zero_counts(lab):
    module, password = lab
    client, _ = sign_in(module, password)
    for path in ("/api/dashboard", "/api/campaign/demo-empty/results"):
        payload = client.get(path).get_json()
        assert payload["metrics"] == empty_metrics()
        assert payload["events"] == []
        assert payload["event_count"] == 0
        assert payload["events_truncated"] is False
        assert payload["awareness"]["risk_level"] == "Unknown"


def test_restart_persists_committed_metrics_and_demo_id(lab):
    module, password = lab
    client, csrf = sign_in(module, password)
    delivered = record(client, csrf, "delivered")
    assert delivered.status_code == 200
    assert delivered.get_json()["event"]["campaign_id"] == "local-dashboard-demo"
    assert record(client, csrf, "reported").status_code == 200
    before = client.get("/api/dashboard").get_json()

    # Discard the Flask application and its process-local state.
    restarted = importlib.reload(module)
    client, _ = sign_in(restarted, password)
    after = client.get("/api/dashboard").get_json()
    assert after == before
    assert after["metrics"]["delivered"] == 1
    assert after["metrics"]["reported"] == 1
    assert after["awareness"]["score"] == 70
    assert after["events"][0] == delivered.get_json()["event"]


def test_results_are_campaign_scoped(lab):
    module, password = lab
    client, csrf = sign_in(module, password)
    for event, campaign in [
        ("delivered", "local-a"), ("reported", "local-a"),
        ("delivered", "local-b"), ("training_completed", "local-b"),
    ]:
        assert record(client, csrf, event, campaign).status_code == 200
    overall = client.get("/api/dashboard").get_json()
    a = client.get("/api/campaign/local-a/results").get_json()
    b = client.get("/api/campaign/local-b/results").get_json()
    assert a["metrics"]["reported"] == 1
    assert a["metrics"]["training_completed"] == 0
    assert b["metrics"]["reported"] == 0
    assert b["metrics"]["training_completed"] == 1
    assert all(event["campaign_id"] == "local-a" for event in a["events"])
    assert all(event["campaign_id"] == "local-b" for event in b["events"])
    assert overall["event_count"] == a["event_count"] + b["event_count"] == 4
    for name in ALLOWED_EVENTS:
        assert overall["metrics"][name] == a["metrics"][name] + b["metrics"][name]


def test_failed_insert_is_never_counted_or_acknowledged(lab):
    module, password = lab
    client, csrf = sign_in(module, password)
    assert record(client, csrf, "delivered", "local-a").status_code == 200
    before = client.get("/api/dashboard").get_json()
    connection = db.get_connection()
    try:
        connection.execute(
            "CREATE TRIGGER lab_failed_write BEFORE INSERT ON training_events "
            "BEGIN SELECT RAISE(ABORT, 'synthetic DB failure'); END;"
        )
        connection.commit()
    finally:
        connection.close()
    response = record(client, csrf, "reported", "local-a")
    assert response.status_code == 503
    assert response.get_json()["status"] == "error"
    assert "synthetic DB failure" not in response.get_data(as_text=True)
    assert client.get("/api/dashboard").get_json() == before
    campaign = client.get("/api/campaign/local-a/results").get_json()
    assert campaign["metrics"]["reported"] == 0
    assert len(db.get_training_events()) == 1


def test_failed_commit_rolls_back_uncommitted_insert(lab, monkeypatch):
    module, password = lab
    client, csrf = sign_in(module, password)
    assert record(client, csrf, "delivered", "local-a").status_code == 200
    before = client.get("/api/dashboard").get_json()

    class FailedCommitConnection(sqlite3.Connection):
        def commit(self):
            raise sqlite3.OperationalError("synthetic commit failure")

    def connect():
        connection = sqlite3.connect(
            db.DATABASE_PATH, factory=FailedCommitConnection
        )
        connection.row_factory = sqlite3.Row
        return connection

    with monkeypatch.context() as patch:
        patch.setattr(db, "get_connection", connect)
        response = record(client, csrf, "reported", "local-a")
        assert response.status_code == 503

    assert client.get("/api/dashboard").get_json() == before
    assert len(db.get_training_events("local-a")) == 1


def test_invalid_events_and_ids_never_enter_storage(lab):
    module, password = lab
    client, csrf = sign_in(module, password)
    assert record(client, csrf, "unknown-event", "local-a").status_code == 400
    for invalid_id in ("", "invalid id", "x" * 129):
        assert record(client, csrf, "reported", invalid_id).status_code == 400
    assert client.get("/api/campaign/invalid%20id/results").status_code == 400
    with pytest.raises(ValueError):
        db.get_training_snapshot("")
    assert db.get_training_events() == []


def test_bounded_recent_events_do_not_truncate_totals(lab):
    module, password = lab
    client, _ = sign_in(module, password)
    connection = db.get_connection()
    try:
        connection.executemany(
            "INSERT INTO training_events (campaign_id, event, timestamp) VALUES (?, ?, ?)",
            [("local-a", "reported", "2026-01-01T00:00:00+00:00")] * 105,
        )
        # A legacy unknown event must not be surfaced in analytics.
        connection.execute(
            "INSERT INTO training_events (campaign_id, event, timestamp) "
            "VALUES ('local-a', 'legacy_unknown', '2026-01-01T00:00:00+00:00')"
        )
        connection.commit()
    finally:
        connection.close()
    for url in ("/api/dashboard", "/api/campaign/local-a/results"):
        payload = client.get(url).get_json()
        assert payload["metrics"]["reported"] == payload["event_count"] == 105
        assert len(payload["events"]) == payload["events_limit"] == 100
        assert payload["events_truncated"] is True
        assert [event["id"] for event in payload["events"]] == list(range(6, 106))


def test_concurrent_commit_cannot_split_snapshot(lab, monkeypatch):
    db.save_training_event("local-a", "delivered")
    original_connect = db.get_connection
    connection = original_connect()
    try:
        assert connection.execute("PRAGMA journal_mode=WAL").fetchone()[0] == "wal"
    finally:
        connection.close()
    committed = []

    def connect_with_concurrent_write():
        reader = original_connect()

        def on_query(sql):
            if "ORDER BY id DESC LIMIT" in sql and not committed:
                writer = original_connect()
                try:
                    writer.execute(
                        "INSERT INTO training_events (campaign_id, event, timestamp) "
                        "VALUES ('local-a', 'reported', '2026-01-01T00:00:00+00:00')"
                    )
                    writer.commit()
                    committed.append(True)
                finally:
                    writer.close()

        reader.set_trace_callback(on_query)
        return reader

    monkeypatch.setattr(db, "get_connection", connect_with_concurrent_write)
    snapshot = db.get_training_snapshot("local-a")
    assert committed == [True]
    assert snapshot["event_count"] == len(snapshot["events"]) == 1
    assert snapshot["metrics"]["reported"] == 0
    monkeypatch.setattr(db, "get_connection", original_connect)
    next_snapshot = db.get_training_snapshot("local-a")
    assert next_snapshot["event_count"] == len(next_snapshot["events"]) == 2
    assert next_snapshot["metrics"]["reported"] == 1


def test_authenticated_and_csrf_protected(lab):
    module, password = lab
    anonymous = module.app.test_client()
    assert anonymous.get("/api/dashboard").status_code == 401
    assert anonymous.get("/api/campaign/local-a/results").status_code == 401
    client, _ = sign_in(module, password)
    assert client.post("/api/event/reported").status_code == 400
    assert db.get_training_snapshot()["event_count"] == 0


def test_read_failure_returns_generic_503(lab, monkeypatch):
    module, password = lab
    client, _ = sign_in(module, password)

    def fail():
        raise sqlite3.OperationalError("synthetic private storage failure")

    monkeypatch.setattr(db, "get_connection", fail)
    for path in ("/api/dashboard", "/api/campaign/local-a/results"):
        response = client.get(path)
        assert response.status_code == 503
        assert response.get_json()["status"] == "error"
        assert "synthetic private storage failure" not in response.get_data(as_text=True)
