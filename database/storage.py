import csv
import io
import json
import os
import sqlite3
import uuid
from contextlib import closing
from datetime import datetime


DB_PATH = os.path.join("database", "proctoring.db")
LEVEL_ORDER = ["SAFE", "WARNING", "FLAGGED", "TERMINATE"]


def get_connection():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def _table_columns(connection, table_name):
    rows = connection.execute(f"PRAGMA table_info({table_name})").fetchall()
    return {row[1] for row in rows}


def init_db():
    with closing(get_connection()) as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS sessions (
                id TEXT PRIMARY KEY,
                label TEXT NOT NULL,
                started_at TEXT NOT NULL,
                ended_at TEXT,
                status TEXT NOT NULL DEFAULT 'ACTIVE'
            )
            """
        )
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS violations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT,
                timestamp TEXT NOT NULL,
                violation TEXT NOT NULL,
                risk_score INTEGER NOT NULL,
                risk_level TEXT NOT NULL,
                evidence_path TEXT,
                source TEXT DEFAULT 'live',
                FOREIGN KEY(session_id) REFERENCES sessions(id)
            )
            """
        )
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS activity_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT,
                timestamp TEXT NOT NULL,
                event_type TEXT NOT NULL,
                details TEXT,
                source TEXT DEFAULT 'browser',
                FOREIGN KEY(session_id) REFERENCES sessions(id)
            )
            """
        )

        columns = _table_columns(connection, "violations")
        if "session_id" not in columns:
            connection.execute("ALTER TABLE violations ADD COLUMN session_id TEXT")

        connection.commit()


def create_session(label=None):
    init_db()
    session_id = uuid.uuid4().hex[:12]
    started_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    label = label or f"Interview Session {started_at}"

    with closing(get_connection()) as connection:
        connection.execute(
            "INSERT INTO sessions (id, label, started_at, status) VALUES (?, ?, ?, 'ACTIVE')",
            (session_id, label, started_at),
        )
        connection.commit()

    return {"id": session_id, "label": label, "started_at": started_at, "status": "ACTIVE"}


def end_session(session_id):
    init_db()
    ended_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    with closing(get_connection()) as connection:
        connection.execute(
            "UPDATE sessions SET ended_at = ?, status = 'COMPLETED' WHERE id = ?",
            (ended_at, session_id),
        )
        connection.commit()


def get_session(session_id):
    init_db()

    with closing(get_connection()) as connection:
        row = connection.execute(
            "SELECT id, label, started_at, ended_at, status FROM sessions WHERE id = ?",
            (session_id,),
        ).fetchone()

    return dict(row) if row else None


def get_recent_sessions(limit=10):
    init_db()

    with closing(get_connection()) as connection:
        rows = connection.execute(
            "SELECT id, label, started_at, ended_at, status FROM sessions ORDER BY started_at DESC LIMIT ?",
            (limit,),
        ).fetchall()

    return [dict(row) for row in rows]


def record_violation_event(
    timestamp,
    violation,
    risk_score,
    risk_level,
    evidence_path=None,
    source="live",
    session_id=None,
):
    init_db()

    with closing(get_connection()) as connection:
        connection.execute(
            """
            INSERT INTO violations (session_id, timestamp, violation, risk_score, risk_level, evidence_path, source)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (session_id, timestamp, violation, risk_score, risk_level, evidence_path, source),
        )
        connection.commit()


def record_activity_event(session_id, event_type, details=None, source="browser"):
    init_db()
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    payload = json.dumps(details or {})

    with closing(get_connection()) as connection:
        connection.execute(
            """
            INSERT INTO activity_events (session_id, timestamp, event_type, details, source)
            VALUES (?, ?, ?, ?, ?)
            """,
            (session_id, timestamp, event_type, payload, source),
        )
        connection.commit()

    return {
        "session_id": session_id,
        "timestamp": timestamp,
        "event_type": event_type,
        "details": details or {},
        "source": source,
    }


def get_recent_events(limit=20, session_id=None):
    init_db()

    query = """
        SELECT id, session_id, timestamp, violation, risk_score, risk_level, evidence_path, source
        FROM violations
    """
    params = []

    if session_id:
        query += " WHERE session_id = ?"
        params.append(session_id)

    query += " ORDER BY id DESC LIMIT ?"
    params.append(limit)

    with closing(get_connection()) as connection:
        rows = connection.execute(query, tuple(params)).fetchall()

    return [dict(row) for row in rows]


def get_recent_activity(limit=20, session_id=None):
    init_db()

    query = "SELECT id, session_id, timestamp, event_type, details, source FROM activity_events"
    params = []

    if session_id:
        query += " WHERE session_id = ?"
        params.append(session_id)

    query += " ORDER BY id DESC LIMIT ?"
    params.append(limit)

    with closing(get_connection()) as connection:
        rows = connection.execute(query, tuple(params)).fetchall()

    items = []
    for row in rows:
        item = dict(row)
        item["details"] = json.loads(item["details"] or "{}")
        items.append(item)
    return items


def get_summary(session_id=None):
    init_db()

    where_clause = ""
    params = []
    if session_id:
        where_clause = " WHERE session_id = ?"
        params.append(session_id)

    with closing(get_connection()) as connection:
        rows = connection.execute(
            f"SELECT violation, COUNT(*) AS total FROM violations{where_clause} GROUP BY violation ORDER BY total DESC",
            tuple(params),
        ).fetchall()
        total_events = connection.execute(
            f"SELECT COUNT(*) FROM violations{where_clause}",
            tuple(params),
        ).fetchone()[0]
        latest = connection.execute(
            f"SELECT risk_score, risk_level, timestamp FROM violations{where_clause} ORDER BY id DESC LIMIT 1",
            tuple(params),
        ).fetchone()
        levels = connection.execute(
            f"SELECT risk_level FROM violations{where_clause}",
            tuple(params),
        ).fetchall()
        activity_count = connection.execute(
            f"SELECT COUNT(*) FROM activity_events{where_clause}",
            tuple(params),
        ).fetchone()[0]

    counts = {row["violation"]: row["total"] for row in rows}
    highest_risk_level = "SAFE"

    if levels:
        highest_risk_level = max(
            (row["risk_level"] for row in levels),
            key=lambda level: LEVEL_ORDER.index(level) if level in LEVEL_ORDER else 0,
        )

    return {
        "total_events": total_events,
        "activity_events": activity_count,
        "counts": counts,
        "latest_risk_score": latest["risk_score"] if latest else 0,
        "latest_risk_level": latest["risk_level"] if latest else "SAFE",
        "highest_risk_level": highest_risk_level,
        "last_event_at": latest["timestamp"] if latest else None,
    }


def get_report(limit=100, session_id=None):
    events = get_recent_events(limit=limit, session_id=session_id)
    summary = get_summary(session_id=session_id)
    activity = get_recent_activity(limit=limit, session_id=session_id)
    session = get_session(session_id) if session_id else None

    average_risk = 0
    if events:
        average_risk = round(sum(event["risk_score"] for event in events) / len(events), 2)

    dominant_violation = None
    if summary["counts"]:
        dominant_violation = max(summary["counts"], key=summary["counts"].get)

    return {
        "session": session,
        "summary": summary,
        "average_risk_score": average_risk,
        "dominant_violation": dominant_violation,
        "recent_events": events,
        "recent_activity": activity,
    }


def export_report_csv(session_id=None, limit=500):
    report = get_report(limit=limit, session_id=session_id)
    output = io.StringIO()
    writer = csv.writer(output)

    session = report.get("session") or {}
    summary = report.get("summary") or {}

    writer.writerow(["Session ID", session.get("id", "all")])
    writer.writerow(["Session Label", session.get("label", "All Sessions")])
    writer.writerow(["Started At", session.get("started_at", "-")])
    writer.writerow(["Ended At", session.get("ended_at", "-")])
    writer.writerow(["Status", session.get("status", "MULTI")])
    writer.writerow([])
    writer.writerow(["Total Events", summary.get("total_events", 0)])
    writer.writerow(["Browser Activity Events", summary.get("activity_events", 0)])
    writer.writerow(["Highest Risk Level", summary.get("highest_risk_level", "SAFE")])
    writer.writerow(["Latest Risk Level", summary.get("latest_risk_level", "SAFE")])
    writer.writerow(["Average Risk Score", report.get("average_risk_score", 0)])
    writer.writerow(["Dominant Violation", report.get("dominant_violation", "")])
    writer.writerow([])
    writer.writerow([
        "Event ID",
        "Session ID",
        "Timestamp",
        "Violation",
        "Risk Score",
        "Risk Level",
        "Evidence Path",
        "Source",
    ])

    for event in report.get("recent_events", []):
        writer.writerow([
            event.get("id"),
            event.get("session_id"),
            event.get("timestamp"),
            event.get("violation"),
            event.get("risk_score"),
            event.get("risk_level"),
            event.get("evidence_path"),
            event.get("source"),
        ])

    writer.writerow([])
    writer.writerow(["Activity ID", "Session ID", "Timestamp", "Event Type", "Details", "Source"])
    for item in report.get("recent_activity", []):
        writer.writerow([
            item.get("id"),
            item.get("session_id"),
            item.get("timestamp"),
            item.get("event_type"),
            json.dumps(item.get("details", {})),
            item.get("source"),
        ])

    return output.getvalue()
