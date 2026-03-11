import cv2
import datetime
import os


EVIDENCE_DIR = "evidence"


def _safe_name(value):
    return value.replace("/", "_").replace("\\", "_").replace(" ", "_")


def save_evidence(frame, violation):

    os.makedirs(EVIDENCE_DIR, exist_ok=True)

    time = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = os.path.join(EVIDENCE_DIR, f"{_safe_name(violation)}_{time}.png")

    cv2.imwrite(filename, frame)
    return filename
