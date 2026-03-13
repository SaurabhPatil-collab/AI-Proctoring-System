# AI Proctoring System

Real-time multimodal proctoring system for interview and assessment monitoring using webcam analytics, browser activity tracking, risk escalation, FastAPI APIs, WebSockets, SQL storage, Docker, and AWS-ready deployment patterns.

## What It Covers

- Face and gaze monitoring with MediaPipe
- Object detection with YOLOv8
- Detection of phone usage, multiple persons, and no-face scenarios
- Suspicious head and eye movement heuristics
- Browser activity monitoring for tab switch, focus loss, and idle activity
- Unified risk scoring with escalation levels: `SAFE -> WARNING -> FLAGGED -> TERMINATE`
- SQL-backed violation and activity logs with session history
- Admin dashboard with live stream, live risk updates, and CSV report export
- Student monitoring page for browser-based activity signals
- WebSocket endpoint for live admin updates
- Docker containerization for backend deployment
- AWS deployment guidance for EC2 / ECS style hosting

## Tech Stack

- Python
- OpenCV
- MediaPipe
- YOLOv8
- FastAPI
- WebSockets
- SQLite (SQL-backed logging)
- Docker
- AWS-ready deployment pattern

## Project Structure

- `backend/` - API and web pages
- `backend/api.py` - FastAPI routes
- `backend/auth.py` - admin login
- `backend/templates/dashboard.html` - admin dashboard
- `backend/templates/student_monitor.html` - student activity page

- `database/` - data and logs
- `database/evidence.py` - save screenshots
- `database/logger.py` - text logger
- `database/storage.py` - SQLite storage
- `database/__init__.py` - package setup

- `detection/` - detection logic
- `detection/camera_test.py` - camera testing
- `detection/face_detection.py` - face helpers
- `detection/gaze_tracking.py` - gaze tracking
- `detection/object_detection.py` - phone/person detection
- `detection/proctor_engine.py` - legacy engine
- `detection/__init__.py` - package setup

- `engine/` - core runtime
- `engine/proctor_service.py` - live monitoring
- `engine/risk_engine.py` - risk scoring

- `models/` - model files
- `models/yolov8n.pt` - YOLO weights

- `main.py` - desktop runner
- `README.md` - project guide
- `requirements.txt` - dependencies list
- `Dockerfile` - Docker setup
- `.dockerignore` - Docker ignore
- `.gitignore` - Git ignore

## Main Endpoints

- `/dashboard` - Admin monitoring dashboard
- `/student-monitor` - Student-side browser activity tracking page
- `/video` - Live camera stream
- `/risk-score` - Current risk state
- `/events` - Vision violation events
- `/activity/recent` - Browser activity events
- `/report` - Session report
- `/report/export.csv` - CSV export
- `/ws/admin` - Live WebSocket updates for admin monitoring

## Local Run

Open the project folder in VS Code and use the terminal.

Create and activate a virtual environment, then install dependencies:

```powershell
python -m venv .venv
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Set admin credentials:

```powershell
$env:PROCTOR_ADMIN_USERNAME="admin"
$env:PROCTOR_ADMIN_PASSWORD="strong-password"
```

Run the backend:

```powershell
python -m uvicorn backend.api:app --reload
```

Open:

- Admin dashboard: [http://127.0.0.1:8000/dashboard](http://127.0.0.1:8000/dashboard)
- Student monitor: [http://127.0.0.1:8000/student-monitor](http://127.0.0.1:8000/student-monitor)

## How To Run Modules

Run the web module:

```powershell
python -m uvicorn backend.api:app --reload
```

Use this mode for:

- Admin dashboard
- Student monitor page
- API endpoints
- WebSocket monitoring

Run the desktop module:

```powershell
python main.py
```

Use this mode for:

- Local desktop camera window
- Direct OpenCV monitoring

Important:

- `backend.api` runs the web backend
- `/dashboard` opens the admin view
- `/student-monitor` opens the browser activity page
- `main.py` runs the desktop camera version

## Docker Run

Build the image:

```bash
docker build -t ai-proctoring-system .
```

Run the container:

```bash
docker run -p 8000:8000 -e PROCTOR_ADMIN_USERNAME=admin -e PROCTOR_ADMIN_PASSWORD=strong-password ai-proctoring-system
```

Note: container webcam access depends on host OS and Docker runtime configuration. For production, a student-side browser capture flow is usually preferable to direct container webcam access.

## AWS Deployment Notes

Recommended approach:

1. Deploy FastAPI backend in Docker on EC2 or ECS.
2. Put Nginx or an AWS load balancer in front of the app.
3. Store admin credentials in AWS Systems Manager Parameter Store or Secrets Manager.
4. Move SQLite to RDS PostgreSQL/MySQL for multi-user production deployment.
5. Store evidence images on S3 instead of the local filesystem.
6. Use CloudWatch for logs and alarms.
7. Use HTTPS for all student/admin traffic.

## Current Limitations

- Gaze and head behavior are heuristic-based, not a full behavioral ML model.
- Browser activity monitoring is implemented through the provided student monitoring page, not a complete exam platform.
- SQLite is suitable for prototype/demo use; a managed SQL database is better for AWS production.
- The admin WebSocket is currently used for live monitoring updates and is intended for trusted internal use.
