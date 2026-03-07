import cv2

from detection.gaze_tracking import GazeTracker
from engine.risk_engine import RiskEngine


def main():

    cap = cv2.VideoCapture(0)

    gaze = GazeTracker()
    risk = RiskEngine()

    while True:

        ret, frame = cap.read()

        if not ret:
            break

        frame = cv2.flip(frame,1)

        # Detect gaze
        gaze_status = gaze.process_frame(frame)

        # Update risk score
        risk.update_score(gaze_status)

        score = risk.get_score()
        level = risk.get_level()

        # Display gaze
        cv2.putText(frame,
                    f"GAZE: {gaze_status}",
                    (20,40),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.9,(0,255,0),2)

        # Display risk score
        cv2.putText(frame,
                    f"RISK SCORE: {score}",
                    (20,80),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.9,(0,0,255),2)

        # Display risk level
        cv2.putText(frame,
                    f"STATUS: {level}",
                    (20,120),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.9,(0,0,255),2)

        cv2.imshow("AI Proctoring System", frame)

        if cv2.waitKey(1) & 0xFF == 27:
            break

    cap.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()