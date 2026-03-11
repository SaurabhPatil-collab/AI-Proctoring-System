import threading
import time
from collections import deque

import cv2

from database.evidence import save_evidence
from database.logger import get_recent_violations, log_violation
from database.storage import (
    create_session,
    end_session,
    get_recent_activity,
    get_recent_events,
    get_recent_sessions,
    get_report,
    get_session,
    get_summary,
    init_db,
    record_activity_event,
)
from detection.gaze_tracking import GazeTracker
from detection.object_detection import ObjectDetector
from engine.risk_engine import RiskEngine


class ProctoringService:

    def __init__(
        self,
        camera_index=0,
        frame_size=(640, 480),
        violation_cooldown=5,
        history_limit=20,
        session_label=None,
    ):
        self.camera_index = camera_index
        self.frame_size = frame_size
        self.violation_cooldown = violation_cooldown

        init_db()

        self.gaze_tracker = GazeTracker()
        self.object_detector = ObjectDetector()
        self.risk_engine = RiskEngine()

        self.camera = None
        self.worker = None
        self.running = False
        self.session = create_session(session_label)

        self.lock = threading.Lock()
        self.latest_frame = None
        self.latest_recorded_violation = None
        self.browser_event_counts = {"TAB SWITCH": 0}
        self.latest_status = {
            "gaze": "STARTING",
            "risk_score": 0,
            "risk_level": "SAFE",
            "last_violation": None,
            "recent_violations": [],
            "recent_activity": [],
            "summary": get_summary(session_id=self.session["id"]),
            "session": self.session,
        }
        self.last_violation_times = {}
        self.recent_violations = deque(maxlen=history_limit)

    def start(self):
        with self.lock:
            if self.running:
                return

            self.camera = cv2.VideoCapture(self.camera_index)
            self.camera.set(cv2.CAP_PROP_FRAME_WIDTH, self.frame_size[0])
            self.camera.set(cv2.CAP_PROP_FRAME_HEIGHT, self.frame_size[1])

            if not self.camera.isOpened():
                raise RuntimeError("Could not open camera.")

            self.running = True
            self.worker = threading.Thread(target=self._run_loop, daemon=True)
            self.worker.start()

    def stop(self):
        worker = None
        camera = None
        should_end_session = False

        with self.lock:
            if not self.running:
                return

            self.running = False
            worker = self.worker
            camera = self.camera
            self.worker = None
            self.camera = None
            should_end_session = True

        if worker is not None:
            worker.join(timeout=2)

        if camera is not None:
            camera.release()

        if should_end_session and self.session:
            end_session(self.session["id"])
            self.session = get_session(self.session["id"])

    def _run_loop(self):
        while True:
            with self.lock:
                if not self.running:
                    break
                camera = self.camera

            success, frame = camera.read()

            if not success:
                time.sleep(0.1)
                continue

            frame = cv2.flip(frame, 1)
            frame = cv2.resize(frame, self.frame_size)

            processed_frame = self._process_frame(frame)
            success, buffer = cv2.imencode(".jpg", processed_frame)

            if not success:
                continue

            with self.lock:
                self.latest_frame = buffer.tobytes()

            time.sleep(0.03)

    def _process_frame(self, frame):
        gaze_status = self.gaze_tracker.process_frame(frame)
        frame, object_violations = self.object_detector.detect(frame)

        violations = []
        if gaze_status in ["LOOKING LEFT", "LOOKING RIGHT", "NO FACE"]:
            violations.append(gaze_status)

        violations.extend(object_violations)

        last_violation = self.latest_recorded_violation
        recorded_any = False
        for violation in violations:
            if self._record_violation(frame, violation):
                last_violation = violation
                recorded_any = True

        if not recorded_any and not violations:
            self.risk_engine.cool_down()

        risk_score = self.risk_engine.get_score()
        risk_level = self.risk_engine.get_level()

        self._draw_overlay(frame, gaze_status, risk_score, risk_level, last_violation)
        self._refresh_status(gaze_status=gaze_status, last_violation=last_violation)

        return frame

    def _refresh_status(self, gaze_status=None, last_violation=None):
        with self.lock:
            current_gaze = gaze_status if gaze_status is not None else self.latest_status.get("gaze", "STARTING")
            current_last = last_violation if last_violation is not None else self.latest_recorded_violation
            self.latest_status = {
                "gaze": current_gaze,
                "risk_score": self.risk_engine.get_score(),
                "risk_level": self.risk_engine.get_level(),
                "last_violation": current_last,
                "recent_violations": list(self.recent_violations),
                "recent_activity": get_recent_activity(limit=20, session_id=self.session["id"]),
                "summary": get_summary(session_id=self.session["id"]),
                "session": self.session,
            }

    def _record_violation(self, frame, violation, source="live"):
        now = time.time()
        previous = self.last_violation_times.get(violation, 0)

        if now - previous < self.violation_cooldown:
            return False

        self.last_violation_times[violation] = now
        self.latest_recorded_violation = violation
        self.risk_engine.update_score(violation)
        risk_score = self.risk_engine.get_score()
        risk_level = self.risk_engine.get_level()
        evidence_path = save_evidence(frame, violation) if frame is not None else None
        log_violation(
            violation,
            risk_score=risk_score,
            risk_level=risk_level,
            evidence_path=evidence_path,
            source=source,
            session_id=self.session["id"],
        )

        event = {
            "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
            "session_id": self.session["id"],
            "violation": violation,
            "risk_score": risk_score,
            "risk_level": risk_level,
            "evidence_path": evidence_path,
            "source": source,
        }
        self.recent_violations.appendleft(event)
        self._refresh_status(last_violation=violation)
        return True

    def register_browser_event(self, event_type, details=None):
        details = details or {}
        record = record_activity_event(self.session["id"], event_type, details=details, source="browser")

        violation_map = {
            "TAB_HIDDEN": "TAB SWITCH",
            "WINDOW_BLUR": "WINDOW BLUR",
            "IDLE": "IDLE ACTIVITY",
        }
        violation = violation_map.get(event_type)

        if violation == "TAB SWITCH":
            self.browser_event_counts["TAB SWITCH"] += 1
            if self.browser_event_counts["TAB SWITCH"] >= 3:
                violation = "MULTIPLE TAB SWITCHES"

        if violation:
            self._record_violation(frame=None, violation=violation, source="browser")
        else:
            self._refresh_status()

        return record

    def _draw_overlay(self, frame, gaze_status, risk_score, risk_level, last_violation):
        cv2.putText(frame, f"SESSION: {self.session['id']}", (20, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 0), 1)
        cv2.putText(frame, f"GAZE: {gaze_status}", (20, 55), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
        cv2.putText(frame, f"RISK SCORE: {risk_score}", (20, 95), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 2)
        cv2.putText(frame, f"STATUS: {risk_level}", (20, 135), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 2)

        if last_violation:
            cv2.putText(
                frame,
                f"LAST EVENT: {last_violation}",
                (20, 175),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (0, 200, 255),
                2,
            )

    def get_frame_bytes(self):
        with self.lock:
            return self.latest_frame

    def get_status(self):
        with self.lock:
            status = dict(self.latest_status)

        status["recent_violations"] = list(status["recent_violations"])
        status["recent_activity"] = list(status["recent_activity"])
        return status

    def get_log_history(self, limit=50):
        return get_recent_violations(limit=limit)

    def get_recent_events(self, limit=20, session_only=True):
        session_id = self.session["id"] if session_only else None
        return get_recent_events(limit=limit, session_id=session_id)

    def get_recent_activity(self, limit=20, session_only=True):
        session_id = self.session["id"] if session_only else None
        return get_recent_activity(limit=limit, session_id=session_id)

    def get_summary(self, session_only=True):
        session_id = self.session["id"] if session_only else None
        return get_summary(session_id=session_id)

    def get_report(self, limit=100, session_only=True):
        session_id = self.session["id"] if session_only else None
        return get_report(limit=limit, session_id=session_id)

    def get_current_session(self):
        return self.session

    def get_recent_sessions(self, limit=10):
        return get_recent_sessions(limit=limit)
