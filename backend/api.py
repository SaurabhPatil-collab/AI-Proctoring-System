import asyncio
import json
import time
from typing import Any

from fastapi import Depends, FastAPI, WebSocket
from fastapi.responses import HTMLResponse, PlainTextResponse, StreamingResponse
from pydantic import BaseModel

from backend.auth import get_auth_settings, require_auth
from database.storage import export_report_csv
from engine.proctor_service import ProctoringService

app = FastAPI()
service = ProctoringService()


class ActivityEventPayload(BaseModel):
    event_type: str
    details: dict[str, Any] | None = None


@app.on_event("startup")
def startup_event():
    service.start()


@app.on_event("shutdown")
def shutdown_event():
    service.stop()


def generate_frames():
    service.start()

    while True:
        frame = service.get_frame_bytes()

        if not frame:
            time.sleep(0.05)
            continue

        yield (
            b"--frame\r\n"
            b"Content-Type: image/jpeg\r\n\r\n" + frame + b"\r\n"
        )


@app.get("/")
def home():
    auth = get_auth_settings()
    return {
        "message": "AI Proctoring Monitoring API",
        "dashboard": "/dashboard",
        "student_monitor": "/student-monitor",
        "summary": "/summary",
        "report": "/report",
        "export": "/report/export.csv",
        "websocket": "/ws/admin",
        "auth": {
            "type": "basic",
            "username_env": "PROCTOR_ADMIN_USERNAME",
            "password_env": "PROCTOR_ADMIN_PASSWORD",
            "using_default_password": auth["using_default_password"],
        },
    }


@app.websocket("/ws/admin")
async def admin_websocket(websocket: WebSocket):
    await websocket.accept()
    try:
        while True:
            await websocket.send_text(json.dumps(service.get_status()))
            await asyncio.sleep(1)
    except Exception:
        await websocket.close()


@app.get("/video")
def video_feed(_: dict = Depends(require_auth)):
    return StreamingResponse(
        generate_frames(),
        media_type="multipart/x-mixed-replace; boundary=frame",
    )


@app.get("/risk-score")
def risk_score(_: dict = Depends(require_auth)):
    service.start()
    return service.get_status()


@app.get("/violations")
def violations(_: dict = Depends(require_auth)):
    service.start()
    return {"violations": service.get_log_history(limit=50)}


@app.get("/events")
def events(limit: int = 20, session_only: bool = True, _: dict = Depends(require_auth)):
    service.start()
    return {"events": service.get_recent_events(limit=limit, session_only=session_only)}


@app.get("/activity/recent")
def recent_activity(limit: int = 20, session_only: bool = True, _: dict = Depends(require_auth)):
    service.start()
    return {"activity": service.get_recent_activity(limit=limit, session_only=session_only)}


@app.post("/activity/event")
def activity_event(payload: ActivityEventPayload):
    service.start()
    return service.register_browser_event(payload.event_type, details=payload.details)


@app.get("/sessions")
def sessions(limit: int = 10, _: dict = Depends(require_auth)):
    return {"sessions": service.get_recent_sessions(limit=limit), "current_session": service.get_current_session()}


@app.get("/summary")
def summary(session_only: bool = True, _: dict = Depends(require_auth)):
    service.start()
    return service.get_summary(session_only=session_only)


@app.get("/report")
def report(limit: int = 100, session_only: bool = True, _: dict = Depends(require_auth)):
    service.start()
    return service.get_report(limit=limit, session_only=session_only)


@app.get("/report/export.csv", response_class=PlainTextResponse)
def export_report(session_only: bool = True, limit: int = 500, _: dict = Depends(require_auth)):
    session_id = service.get_current_session()["id"] if session_only else None
    csv_data = export_report_csv(session_id=session_id, limit=limit)
    return PlainTextResponse(
        content=csv_data,
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=proctoring-report.csv"},
    )


@app.get("/dashboard", response_class=HTMLResponse)
def dashboard(_: dict = Depends(require_auth)):
    with open("backend/templates/dashboard.html", encoding="utf-8") as file:
        return file.read()


@app.get("/student-monitor", response_class=HTMLResponse)
def student_monitor():
    with open("backend/templates/student_monitor.html", encoding="utf-8") as file:
        return file.read()
