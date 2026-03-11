import cv2
import numpy as np

from engine.proctor_service import ProctoringService


def main():
    service = ProctoringService()

    try:
        service.start()

        while True:
            frame_bytes = service.get_frame_bytes()

            if not frame_bytes:
                cv2.waitKey(30)
                continue

            frame = cv2.imdecode(np.frombuffer(frame_bytes, dtype="uint8"), cv2.IMREAD_COLOR)

            if frame is None:
                continue

            cv2.imshow("AI Proctoring System", frame)

            if cv2.waitKey(1) & 0xFF == 27:
                break
    finally:
        service.stop()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
