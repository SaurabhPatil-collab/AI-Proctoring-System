import cv2
import mediapipe as mp


class GazeTracker:

    def __init__(self):

        self.mp_face_mesh = mp.solutions.face_mesh

        self.face_mesh = self.mp_face_mesh.FaceMesh(
            refine_landmarks=True,
            max_num_faces=1
        )

    def process_frame(self, frame):

        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

        results = self.face_mesh.process(rgb)

        h, w, _ = frame.shape

        status = "CENTER"

        if results.multi_face_landmarks:

            face_landmarks = results.multi_face_landmarks[0]

            # Important facial landmarks
            nose = face_landmarks.landmark[1]
            left_face = face_landmarks.landmark[234]
            right_face = face_landmarks.landmark[454]

            # Convert to pixel coordinates
            nx = int(nose.x * w)
            lx = int(left_face.x * w)
            rx = int(right_face.x * w)

            face_width = rx - lx
            nose_ratio = (nx - lx) / face_width

            # Detect head direction
            if nose_ratio < 0.35:
                status = "LEFT"

            elif nose_ratio > 0.65:
                status = "RIGHT"

            else:
                status = "CENTER"

        else:
            status = "NO FACE"

        return status