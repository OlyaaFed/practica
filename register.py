import cv2
from PyQt5.QtWidgets import QFileDialog, QInputDialog, QMessageBox, QDialog, QComboBox
from PyQt5.QtMultimedia import QSound
from db import save_user, get_groups
from recognition_helpers import preprocess_face
import os


def register_user(cap):
    try:
        name, ok1 = QInputDialog.getText(None, "Имя", "Введите имя:")
        if not ok1 or not name.strip():
            return

        surname, ok2 = QInputDialog.getText(None, "Фамилия", "Введите фамилию:")
        if not ok2 or not surname.strip():
            return

        groups = get_groups()
        if not groups:
            QMessageBox.warning(None, "Ошибка", "Группы")
            return

        dialog = QInputDialog()
        dialog.setWindowTitle("Группа")
        dialog.setLabelText("Выберите группу:")
        dialog.setComboBoxItems(groups)
        dialog.setComboBoxEditable(False)

        if dialog.exec_() == QDialog.Accepted:
            group = dialog.textValue()
            if not group:
                return

        choice = QMessageBox.question(None, "", "Вы хотите сделать фото с камеры?",
                                      QMessageBox.Yes | QMessageBox.No)
        if choice == QMessageBox.Yes:
            ret, frame = cap.read()
            if not ret:
                QMessageBox.warning(None, "Ошибка", "Не удалось получить изображение с камеры.")
                return

            face_img = preprocess_face(frame)
            if face_img is None:
                QMessageBox.warning(None, "Ошибка", "Лицо не обнаружено.")
                return

            if not os.path.exists("faces"):
                os.makedirs("faces")
            photo_path = f"faces/{name}_{surname}_{group}.jpg"
            cv2.imwrite(photo_path, face_img)
        else:
            file_path, _ = QFileDialog.getOpenFileName(None, "Выберите фото")
            if not file_path:
                return
            photo_path = file_path

        if save_user(name.strip(), surname.strip(), group.strip(), photo_path):
            if os.path.exists("success.wav"):
                QSound.play("success.wav")
            QMessageBox.information(None, "Успех", "Пользователь успешно зарегистрирован!")
        else:
            QMessageBox.warning(None, "Ошибка", "Пользователь уже существует или группа не найдена!")

    except Exception as e:
        QMessageBox.critical(None, "Ошибка", f"Ошибка при регистрации:\n{str(e)}")