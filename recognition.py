from deepface import DeepFace
import cv2
import numpy as np
from db import get_all_users, load_user_image, log_recognition, log_attendance
from recognition_helpers import preprocess_face
from PIL import Image, ImageDraw, ImageFont

def recognize_face(frame):

    try:
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        face_cascade = cv2.CascadeClassifier("./haarcascade_frontalface_default.xml")
        faces = face_cascade.detectMultiScale(gray, 1.1, 4)

        if len(faces) == 0:
            log_recognition("Не опознано: лицо не обнаружено")
            return frame, []

        results = []
        for (x, y, w, h) in faces:
            face_img = frame[y:y + h, x:x + w]
            face_img = preprocess_face(face_img)
            if face_img is None:
                log_recognition("Не опознано: лицо не обработано")
                results.append((x, y, w, h, "Не опознано"))
                continue

            face_img_small = cv2.resize(face_img, (80, 80))
            best_match = None
            best_score = float('inf')

            users = get_all_users()
            if not users:
                log_recognition("Не опознано: база пользователей пуста")
                results.append((x, y, w, h, "Не опознано"))
                continue

            for user in users:
                stored_img = load_user_image(user["photo_path"])
                if stored_img is None:
                    continue

                try:
                    stored_img_small = cv2.resize(stored_img, (80, 80))
                    result = DeepFace.verify(
                        face_img_small,
                        stored_img_small,
                        model_name="Facenet",
                        enforce_detection=False,
                        detector_backend="skip",
                        distance_metric="cosine"
                    )

                    if result["verified"] and result["distance"] < 0.3:
                        if result["distance"] < best_score:
                            best_score = result["distance"]
                            best_match = user
                except Exception as e:
                    print(f"Ошибка при сравнении с {user['name']}: {e}")
                    continue

            if best_match:
                label = f"{best_match['name']} {best_match['surname']} ({best_match['group']})"
                log_recognition(label)
                log_attendance(best_match['name'], best_match['surname'], best_match['group'])
                results.append((x, y, w, h, label))
            else:
                log_recognition("Не опознано")
                results.append((x, y, w, h, "Не опознано"))

        frame = draw_rectangles(frame, results)
        return frame, results

    except Exception as e:
        print(f"Ошибка в recognize_face: {str(e)}")
        log_recognition(f"Ошибка распознавания: {str(e)}")
        return frame, []

def draw_rectangles(frame, results):
    try:
        for (x, y, w, h, label) in results:
            cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 255, 0), 2)
            cv2.rectangle(frame, (x, y - 30), (x + w, y), (0, 255, 0), -1)
            frame = draw_text_with_pil(frame, label, x + 5, y - 25)
        return frame
    except Exception as e:
        print(f"Ошибка в draw_rectangles: {str(e)}")
        return frame

def draw_text_with_pil(frame, text, x, y):
    image = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
    draw = ImageDraw.Draw(image)
    try:
        font = ImageFont.truetype("arial.ttf", 20)
    except:
        font = ImageFont.load_default()
    draw.text((x, y), text, fill=(255, 255, 255), font=font)
    frame = cv2.cvtColor(np.array(image), cv2.COLOR_RGB2BGR)
    return frame