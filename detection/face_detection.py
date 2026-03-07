import cv2
import os
import sys
import time

# Fix import path so Python can find the database folder
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database.logger import log_violation

# Load face detection model
face_cascade = cv2.CascadeClassifier(
    cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
)

# Start webcam
cap = cv2.VideoCapture(0)

# Logging control
last_log_time = 0
log_interval = 3   # seconds

while True:

    ret, frame = cap.read()

    if not ret:
        print("Camera not working")
        break

    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

    faces = face_cascade.detectMultiScale(gray, 1.3, 5)

    status = "SAFE"

    # No face detected
    if len(faces) == 0:

        status = "NO FACE"

        current_time = time.time()

        if current_time - last_log_time > log_interval:
            log_violation("No face detected")
            last_log_time = current_time

    # Multiple faces detected
    elif len(faces) > 1:

        status = "MULTIPLE FACES"

        current_time = time.time()

        if current_time - last_log_time > log_interval:
            log_violation("Multiple faces detected")
            last_log_time = current_time

    # Draw rectangle on faces
    for (x, y, w, h) in faces:
        cv2.rectangle(frame, (x, y), (x+w, y+h), (255, 0, 0), 2)

    # Show status on screen
    if status == "SAFE":
        color = (0,255,0)
    else:
        color = (0,0,255)

    cv2.putText(frame, f"STATUS: {status}",
                (20,50),
                cv2.FONT_HERSHEY_SIMPLEX,
                1,
                color,
                2)

    cv2.imshow("AI Proctoring - Face Detection", frame)

    # Press ESC to exit
    if cv2.waitKey(1) & 0xFF == 27:
        break

cap.release()
cv2.destroyAllWindows()