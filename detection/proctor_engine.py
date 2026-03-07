import cv2
import time

from detection.gaze_tracking import GazeTracker
from database.logger import log_violation


class ProctorEngine:

    def __init__(self):

        self.gaze_tracker = GazeTracker()

        self.last_log_time = 0
        self.log_interval = 3

    def run(self):

        cap = cv2.VideoCapture(0)

        while True:

            ret, frame = cap.read()

            if not ret:
                break

            frame = cv2.flip(frame,1)

            gaze_status = self.gaze_tracker.detect_gaze(frame)

            self.handle_violation(gaze_status)

            self.display_status(frame, gaze_status)

            cv2.imshow("AI Proctoring System", frame)

            if cv2.waitKey(1) & 0xFF == 27:
                break

        cap.release()
        cv2.destroyAllWindows()

    def handle_violation(self, status):

        current_time = time.time()

        if status in ["LEFT", "RIGHT", "NO_FACE"]:

            if current_time - self.last_log_time > self.log_interval:

                log_violation(f"Gaze violation: {status}")

                self.last_log_time = current_time

    def display_status(self, frame, status):

        if status == "CENTER":
            color = (0,255,0)
        else:
            color = (0,0,255)

        cv2.putText(frame,
                    f"GAZE: {status}",
                    (20,50),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    1,
                    color,
                    2)