
import cv2
import numpy as np


def preprocess_face(frame):

    try:
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        face_cascade = cv2.CascadeClassifier("./haarcascade_frontalface_default.xml")
        faces = face_cascade.detectMultiScale(
            gray,
            scaleFactor=1.1,
            minNeighbors=5,
            minSize=(100, 100)
        )

        if len(faces) == 0:
            return None

        x, y, w, h = faces[0]
        face = frame[y:y + h, x:x + w]


        face = cv2.cvtColor(face, cv2.COLOR_BGR2GRAY)
        face = cv2.equalizeHist(face)
        face = cv2.cvtColor(face, cv2.COLOR_GRAY2BGR)

        return face
    except Exception as e:
        print(f"Ошибка в preprocess_face: {e}")
        return None