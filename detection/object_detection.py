from ultralytics import YOLO
import cv2


class ObjectDetector:

    def __init__(self):

        self.model = YOLO("models/yolov8n.pt")

    def detect(self, frame):

        results = self.model(frame)

        person_count = 0
        phone_detected = False

        for r in results:

            boxes = r.boxes

            for box in boxes:

                cls = int(box.cls[0])
                label = self.model.names[cls]

                x1, y1, x2, y2 = map(int, box.xyxy[0])

                cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
                cv2.putText(
                    frame,
                    label,
                    (x1, y1 - 10),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.6,
                    (0, 255, 0),
                    2,
                )

                if label == "person":
                    person_count += 1

                if label == "cell phone":
                    phone_detected = True

        violations = []

        if person_count > 1:
            violations.append("MULTIPLE PERSON DETECTED")

        if phone_detected:
            violations.append("PHONE DETECTED")

        return frame, violations
