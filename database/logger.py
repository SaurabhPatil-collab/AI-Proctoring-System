import datetime
import os

from database.storage import init_db, record_violation_event


LOG_FILE = "logs/violations.log"


init_db()


def _ensure_log_dir():
    os.makedirs(os.path.dirname(LOG_FILE), exist_ok=True)


def log_violation(
    message,
    risk_score=None,
    risk_level=None,
    evidence_path=None,
    source="live",
    session_id=None,
):
    time = datetime.datetime.now()
    timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
    _ensure_log_dir()

    with open(LOG_FILE, "a", encoding="utf-8") as file:
        file.write(f"{timestamp} : {message}\n")

    if risk_score is not None and risk_level is not None:
        record_violation_event(
            timestamp=timestamp,
            violation=message,
            risk_score=risk_score,
            risk_level=risk_level,
            evidence_path=evidence_path,
            source=source,
            session_id=session_id,
        )


def get_recent_violations(limit=50):
    _ensure_log_dir()

    if not os.path.exists(LOG_FILE):
        return []

    with open(LOG_FILE, encoding="utf-8") as file:
        lines = [line.strip() for line in file.readlines() if line.strip()]

    return lines[-limit:][::-1]
