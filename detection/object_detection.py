import cv2
import time
import os
import sys
from ultralytics import YOLO

# Fix import path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database.logger import log_violation

# Load YOLO model
model = YOLO("yolov8n.pt")

cap = cv2.VideoCapture(0)

last_log_time = 0
log_interval = 3

while True:

    ret, frame = cap.read()

    if not ret:
        break

    frame = cv2.flip(frame,1)

    results = model(frame)

    status = "SAFE"

    for r in results:

        boxes = r.boxes

        for box in boxes:

            cls = int(box.cls[0])

            label = model.names[cls]

            if label in ["cell phone","laptop","book"]:

                status = f"{label.upper()} DETECTED"

                current_time = time.time()

                if current_time - last_log_time > log_interval:

                    log_violation(status)

                    last_log_time = current_time

            if label == "person":

                status = "PERSON DETECTED"

            x1,y1,x2,y2 = map(int,box.xyxy[0])

            cv2.rectangle(frame,(x1,y1),(x2,y2),(0,255,0),2)

            cv2.putText(frame,label,(x1,y1-10),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        0.8,(0,255,0),2)

    if status == "SAFE":
        color = (0,255,0)
    else:
        color = (0,0,255)

    cv2.putText(frame,
                f"STATUS: {status}",
                (20,50),
                cv2.FONT_HERSHEY_SIMPLEX,
                1,
                color,
                2)

    cv2.imshow("AI Proctoring - Object Detection",frame)

    if cv2.waitKey(1) & 0xFF == 27:
        break

cap.release()
cv2.destroyAllWindows()