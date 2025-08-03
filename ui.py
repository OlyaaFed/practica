import asyncio
import platform
import cv2
import datetime
import os
import numpy as np
import csv
from PyQt5.QtCore import QTimer, Qt, QTime, QDate, QThread, pyqtSignal, QPropertyAnimation, QEasingCurve
from PyQt5.QtGui import QImage, QPixmap, QFont, QIcon
from PyQt5.QtWidgets import (QWidget, QLabel, QPushButton, QVBoxLayout, QMessageBox,
                             QHBoxLayout, QInputDialog, QComboBox, QCheckBox, QTextEdit,
                             QTableWidget, QTableWidgetItem, QDialog, QVBoxLayout, QDateEdit,
                             QTextBrowser, QLineEdit, QListWidget, QTimeEdit, QFileDialog)
from recognition import recognize_face
from db import save_user, log_recognition, get_all_users, get_attendance, get_groups, add_group, delete_group, \
    add_schedule, get_schedule_for_date
from recognition_helpers import preprocess_face
import winsound
import sys
from PIL import Image, ImageDraw, ImageFont
from docx import Document
from docx.shared import Inches

class AnimatedMessageBox(QMessageBox):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setStyleSheet("""
            QMessageBox {
                background-color: #1a2330;
                color: #00ffcc;
                font-family: 'Segoe UI', sans-serif;
                font-size: 14pt;
            }
            QPushButton {
                background-color: #3366ff;
                color: #00ffcc;
                border-radius: 10px;
                padding: 5px;
            }
            QPushButton:hover {
                background-color: #6699ff;
            }
        """)
        self.animation = QPropertyAnimation(self, b"windowOpacity")
        self.animation.setDuration(1000)
        self.animation.setStartValue(0.0)
        self.animation.setEndValue(1.0)
        self.animation.setEasingCurve(QEasingCurve.InOutQuad)

    def exec_(self):
        self.animation.start()
        super().exec_()

class GroupManagementDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Управление группами")
        self.setGeometry(300, 300, 400, 300)
        self.setStyleSheet("""
            QDialog {
                background: qlineargradient(x1:0, y1:0, x2:1, y1:1, stop:0 #1a2330, stop:1 #2a3a50);
                color: #00ffcc;
                font-family: 'Segoe UI', sans-serif;
                font-size: 14pt;
            }
        """)

        self.group_list = QListWidget()
        self.group_list.setStyleSheet("""
            QListWidget {
                background-color: #2a3a50;
                color: #00ffcc;
                border: 2px solid #00ccff;
                border-radius: 10px;
                font-size: 12pt;
            }
        """)
        self.load_groups()

        self.add_group_input = QLineEdit()
        self.add_group_input.setPlaceholderText("Название группы")
        self.add_group_input.setStyleSheet("""
            QLineEdit {
                font-size: 14pt;
                padding: 5px;
                background-color: #2a3a50;
                color: #00ffcc;
                border: 2px solid #00ccff;
                border-radius: 10px;
            }
        """)

        self.add_group_btn = QPushButton("Добавить")
        self.add_group_btn.setIcon(QIcon("icons/add.png"))
        self.add_group_btn.setStyleSheet("""
            QPushButton {
                font-size: 12pt;
                padding: 5px;
                background-color: #009933;
                color: #00ffcc;
                border-radius: 10px;
                box-shadow: 0 0 5px #009933;
            }
            QPushButton:hover {
                background-color: #00cc66;
                box-shadow: 0 0 10px #00cc66;
            }
        """)
        self.add_group_btn.clicked.connect(self.add_group)

        self.delete_group_btn = QPushButton("Удалить")
        self.delete_group_btn.setIcon(QIcon("icons/delete.png"))
        self.delete_group_btn.setStyleSheet("""
            QPushButton {
                font-size: 12pt;
                padding: 5px;
                background-color: #ff3333;
                color: #00ffcc;
                border-radius: 10px;
                box-shadow: 0 0 5px #ff3333;
            }
            QPushButton:hover {
                background-color: #ff6666;
                box-shadow: 0 0 10px #ff6666;
            }
        """)
        self.delete_group_btn.clicked.connect(self.delete_group)

        layout = QVBoxLayout()
        layout.addWidget(QLabel("Список групп:"))
        layout.addWidget(self.group_list)
        layout.addWidget(self.add_group_input)
        layout.addWidget(self.add_group_btn)
        layout.addWidget(self.delete_group_btn)
        self.setLayout(layout)

    def load_groups(self):
        self.group_list.clear()
        groups = get_groups()
        for group in groups:
            self.group_list.addItem(group)

    def add_group(self):
        name = self.add_group_input.text().strip()
        if not name:
            AnimatedMessageBox.warning(self, "Ошибка", "Введите название группы!")
            return
        if add_group(name):
            self.load_groups()
            self.add_group_input.clear()
            AnimatedMessageBox.information(self, "Успех", f"Группа '{name}' добавлена!")
        else:
            AnimatedMessageBox.warning(self, "Ошибка", f"Группа '{name}' уже существует!")

    def delete_group(self):
        selected = self.group_list.currentItem()
        if not selected:
            AnimatedMessageBox.warning(self, "Ошибка", "Выберите группу для удаления!")
            return
        name = selected.text()
        if delete_group(name):
            self.load_groups()
            AnimatedMessageBox.information(self, "Успех", f"Группа '{name}' удалена!")
        else:
            AnimatedMessageBox.warning(self, "Ошибка", f"Не удалось удалить группу '{name}'!")

class ScheduleManagementDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Управление расписанием")
        self.setGeometry(300, 300, 600, 500)  # Увеличил размер окна для лучшей компоновки
        self.setStyleSheet("""
            QDialog {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #1e2a44, stop:1 #2e405a);
                color: #e0f7fa;
                font-family: 'Arial', sans-serif;
                border: 2px solid #00aaff;
                border-radius: 15px;
            }
            QLabel {
                font-size: 14pt;
                padding: 5px;
                qproperty-alignment: 'AlignCenter';
            }
            QComboBox, QLineEdit, QTimeEdit {
                font-size: 12pt;
                padding: 8px;
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #34495e, stop:1 #465c71);
                color: #e0f7fa;
                border: 2px solid #00aaff;
                border-radius: 10px;
                selection-background-color: #3498db;
            }
            QPushButton {
                font-size: 12pt;
                padding: 10px;
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #2980b9, stop:1 #3498db);
                color: #e0f7fa;
                border: 2px solid #00aaff;
                border-radius: 10px;
                box-shadow: 0 4px 6px rgba(0, 0, 0, 0.2);
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #3498db, stop:1 #2980b9);
                box-shadow: 0 6px 8px rgba(0, 0, 0, 0.3);
            }
            QTableWidget {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #34495e, stop:1 #465c71);
                color: #e0f7fa;
                border: 2px solid #00aaff;
                border-radius: 10px;
                font-size: 12pt;
            }
            QTableWidget::item {
                padding: 5px;
            }
            QHeaderView::section {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #2980b9, stop:1 #3498db);
                color: #e0f7fa;
                border: 1px solid #00aaff;
                font-size: 12pt;
                padding: 5px;
            }
        """)

        # Анимация появления окна
        self.animation = QPropertyAnimation(self, b"windowOpacity")
        self.animation.setDuration(500)
        self.animation.setStartValue(0.0)
        self.animation.setEndValue(1.0)
        self.animation.setEasingCurve(QEasingCurve.OutBack)
        self.animation.start()

        self.group_combo = QComboBox()
        self.group_combo.addItems(get_groups())
        self.day_combo = QComboBox()
        self.day_combo.addItems(["Понедельник", "Вторник", "Среда", "Четверг", "Пятница", "Суббота", "Воскресенье"])
        self.subject_input = QLineEdit()
        self.subject_input.setPlaceholderText("Предмет")
        self.start_time = QTimeEdit()
        self.start_time.setDisplayFormat("HH:mm")
        self.end_time = QTimeEdit()
        self.end_time.setDisplayFormat("HH:mm")

        self.add_schedule_btn = QPushButton("Добавить")
        self.add_schedule_btn.setIcon(QIcon("icons/schedule.png"))
        self.load_schedule_btn = QPushButton("Загрузить файл")
        self.load_schedule_btn.setIcon(QIcon("icons/import.png"))
        self.export_schedule_btn = QPushButton("Экспорт в Word")
        self.export_schedule_btn.setIcon(QIcon("icons/export.png"))

        self.add_schedule_btn.clicked.connect(self.add_schedule)
        self.load_schedule_btn.clicked.connect(self.load_schedule_from_file)
        self.export_schedule_btn.clicked.connect(self.export_schedule_to_word)

        self.schedule_table = QTableWidget()
        self.schedule_table.setColumnCount(5)
        self.schedule_table.setHorizontalHeaderLabels(["Группа", "День", "Предмет", "Начало", "Конец"])
        self.schedule_table.horizontalHeader().setStretchLastSection(True)
        self.load_schedule()

        layout = QVBoxLayout()
        layout.addWidget(QLabel("Управление расписанием", font=QFont("Arial", 16, QFont.Bold)))
        layout.addSpacing(10)

        form_layout = QVBoxLayout()
        form_layout.addWidget(QLabel("Группа:"))
        form_layout.addWidget(self.group_combo)
        form_layout.addWidget(QLabel("День недели:"))
        form_layout.addWidget(self.day_combo)
        form_layout.addWidget(QLabel("Предмет:"))
        form_layout.addWidget(self.subject_input)
        form_layout.addWidget(QLabel("Время начала:"))
        form_layout.addWidget(self.start_time)
        form_layout.addWidget(QLabel("Время окончания:"))
        form_layout.addWidget(self.end_time)
        layout.addLayout(form_layout)

        button_layout = QHBoxLayout()
        button_layout.addWidget(self.add_schedule_btn)
        button_layout.addWidget(self.load_schedule_btn)
        button_layout.addWidget(self.export_schedule_btn)
        layout.addLayout(button_layout)

        layout.addWidget(QLabel("Текущее расписание:", font=QFont("Arial", 14)))
        layout.addWidget(self.schedule_table)
        self.setLayout(layout)

    def load_schedule(self):
        self.schedule_table.setRowCount(0)
        current_date = datetime.datetime.now()
        day_map = {"Monday": "Понедельник", "Tuesday": "Вторник", "Wednesday": "Среда",
                   "Thursday": "Четверг", "Friday": "Пятница", "Saturday": "Суббота",
                   "Sunday": "Воскресенье"}
        current_day_rus = day_map.get(current_date.strftime("%A"), "Воскресенье")
        schedule = get_schedule_for_date(current_date)
        if schedule:
            for row, entry in enumerate(schedule):
                self.schedule_table.insertRow(row)
                self.schedule_table.setItem(row, 0, QTableWidgetItem(entry.get('group', '')))
                self.schedule_table.setItem(row, 1, QTableWidgetItem(entry.get('day_of_week', '')))
                self.schedule_table.setItem(row, 2, QTableWidgetItem(entry.get('subject', '') or ''))
                self.schedule_table.setItem(row, 3, QTableWidgetItem(entry.get('start_time', '')))
                self.schedule_table.setItem(row, 4, QTableWidgetItem(entry.get('end_time', '')))
        else:
            print(f"Расписание на {current_day_rus} пустое")

    def add_schedule(self):
        group = self.group_combo.currentText()
        if not group:
            AnimatedMessageBox.warning(self, "Ошибка", "Выберите группу!")
            return
        day_of_week = self.day_combo.currentText()
        subject = self.subject_input.text().strip()
        start_time = self.start_time.time().toString("HH:mm")
        end_time = self.end_time.time().toString("HH:mm")
        day_map = {"Понедельник": "Monday", "Вторник": "Tuesday", "Среда": "Wednesday",
                   "Четверг": "Thursday", "Пятница": "Friday", "Суббота": "Saturday",
                   "Воскресенье": "Sunday"}
        day_of_week_eng = day_map.get(day_of_week, day_of_week)
        if add_schedule(group, day_of_week_eng, start_time, end_time, subject):
            self.load_schedule()
            AnimatedMessageBox.information(self, "Успех", "Расписание добавлено!")
        else:
            AnimatedMessageBox.warning(self, "Ошибка", "Не удалось добавить расписание!")

    def load_schedule_from_file(self):
        file_path, _ = QFileDialog.getOpenFileName(self, "Выберите файл расписания", "", "CSV Files (*.csv)")
        if not file_path:
            return
        try:
            with open(file_path, 'r', encoding='utf-8') as file:
                reader = csv.DictReader(file)
                required_fields = {'group', 'day_of_week', 'start_time', 'end_time', 'subject'}
                if not all(field in reader.fieldnames for field in required_fields):
                    AnimatedMessageBox.warning(self, "Ошибка", "Файл должен содержать: group, day_of_week, start_time, end_time, subject!")
                    return
                for row in reader:
                    group = row['group'].strip()
                    day_of_week = row['day_of_week'].strip()
                    subject = row['subject'].strip()
                    start_time = row['start_time'].strip()
                    end_time = row['end_time'].strip()
                    if group and day_of_week and start_time and end_time:
                        day_map = {"Понедельник": "Monday", "Вторник": "Tuesday", "Среда": "Wednesday",
                                   "Четверг": "Thursday", "Пятница": "Friday", "Суббота": "Saturday",
                                   "Воскресенье": "Sunday"}
                        day_of_week_eng = day_map.get(day_of_week, day_of_week)
                        if add_schedule(group, day_of_week_eng, start_time, end_time, subject):
                            self.load_schedule()
                AnimatedMessageBox.information(self, "Успех", "Расписание загружено!")
        except Exception as e:
            AnimatedMessageBox.warning(self, "Ошибка", f"Ошибка загрузки: {str(e)}")

    def export_schedule_to_word(self):
        selected_date = datetime.datetime.now().strftime("%Y-%m-%d")
        schedule = get_schedule_for_date(datetime.datetime.now())
        if not schedule:
            AnimatedMessageBox.warning(self, "Ошибка", "Расписание отсутствует!")
            return
        doc = Document()
        doc.add_heading(f"Расписание на {selected_date}", 0)
        doc.add_paragraph(f"Дата формирования: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        table = doc.add_table(rows=1, cols=5)
        table.style = 'Table Grid'
        hdr_cells = table.rows[0].cells
        hdr_cells[0].text = 'Группа'
        hdr_cells[1].text = 'День недели'
        hdr_cells[2].text = 'Предмет'
        hdr_cells[3].text = 'Начало'
        hdr_cells[4].text = 'Конец'
        for entry in schedule:
            row_cells = table.add_row().cells
            row_cells[0].text = entry.get('group', '')
            row_cells[1].text = entry.get('day_of_week', '')
            row_cells[2].text = entry.get('subject', '') or ''
            row_cells[3].text = entry.get('start_time', '')
            row_cells[4].text = entry.get('end_time', '')
        if not os.path.exists("reports"):
            os.makedirs("reports")
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        doc_path = f"reports/schedule_{selected_date}_{timestamp}.docx"
        doc.save(doc_path)
        AnimatedMessageBox.information(self, "Успех", f"Расписание сохранено в {doc_path}")
        try:
            if sys.platform == "win32":
                os.startfile(doc_path)
            else:
                import subprocess
                subprocess.run(["open" if sys.platform == "darwin" else "xdg-open", doc_path])
        except Exception as e:
            AnimatedMessageBox.warning(self, "Ошибка", f"Не удалось открыть: {str(e)}")

class AttendanceDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Журнал посещаемости")
        self.setGeometry(200, 200, 600, 400)
        self.setStyleSheet("""
            QDialog {
                background: qlineargradient(x1:0, y1:0, x2:1, y1:1, stop:0 #1a2330, stop:1 #2a3a50);
                color: #00ffcc;
                font-family: 'Segoe UI', sans-serif;
                font-size: 14pt;
            }
        """)

        self.date_filter = QDateEdit()
        self.date_filter.setCalendarPopup(True)
        self.date_filter.setDisplayFormat("yyyy-MM-dd")
        self.date_filter.setDate(QDate.currentDate())
        self.date_filter.dateChanged.connect(self.load_attendance)
        self.date_filter.setStyleSheet("""
            QDateEdit {
                font-size: 14pt;
                padding: 10px;
                background-color: #2a3a50;
                color: #00ffcc;
                border: 2px solid #00ccff;
                border-radius: 10px;
            }
        """)

        self.group_filter = QComboBox()
        self.group_filter.addItem("Все группы")
        groups = sorted(set(get_groups()))
        self.group_filter.addItems(groups)
        self.group_filter.currentIndexChanged.connect(self.load_attendance)
        self.group_filter.setStyleSheet("""
            QComboBox {
                font-size: 14pt;
                padding: 10px;
                background-color: #2a3a50;
                color: #00ffcc;
                border: 2px solid #00ccff;
                border-radius: 10px;
            }
        """)

        self.schedule_filter = QCheckBox("Фильтр по расписанию")
        self.schedule_filter.setChecked(False)
        self.schedule_filter.stateChanged.connect(self.load_attendance)
        self.schedule_filter.setStyleSheet("""
            QCheckBox {
                font-size: 14pt;
                color: #00ffcc;
            }
        """)

        self.export_btn = QPushButton("Экспорт в Word")
        self.export_btn.setIcon(QIcon("icons/export.png"))
        self.export_btn.setStyleSheet("""
            QPushButton {
                font-size: 14pt;
                padding: 10px;
                background-color: #3366ff;
                color: #00ffcc;
                border-radius: 10px;
                box-shadow: 0 0 10px #3366ff;
            }
            QPushButton:hover {
                background-color: #6699ff;
                box-shadow: 0 0 20px #6699ff;
            }
        """)
        self.export_btn.clicked.connect(self.export_to_word)

        self.stats_btn = QPushButton("Показать статистику")
        self.stats_btn.setIcon(QIcon("icons/stats.png"))
        self.stats_btn.setStyleSheet("""
            QPushButton {
                font-size: 14pt;
                padding: 10px;
                background-color: #3366ff;
                color: #00ffcc;
                border-radius: 10px;
                box-shadow: 0 0 10px #3366ff;
            }
            QPushButton:hover {
                background-color: #6699ff;
                box-shadow: 0 0 20px #6699ff;
            }
        """)
        self.stats_btn.clicked.connect(self.show_statistics)

        self.table = QTableWidget()
        self.table.setColumnCount(4)
        self.table.setHorizontalHeaderLabels(["Имя", "Фамилия", "Группа", "Статус"])
        self.table.setStyleSheet("""
            QTableWidget {
                background-color: #2a3a50;
                color: #00ffcc;
                border: 2px solid #00ccff;
                border-radius: 10px;
                font-size: 12pt;
            }
            QHeaderView::section {
                background-color: #2a3a50;
                color: #00ffcc;
                border: 1px solid #00ccff;
                font-size: 12pt;
            }
        """)

        layout = QVBoxLayout()
        filter_layout = QHBoxLayout()
        filter_layout.addWidget(QLabel("Дата:"))
        filter_layout.addWidget(self.date_filter)
        filter_layout.addWidget(QLabel("Фильтр по группе:"))
        filter_layout.addWidget(self.group_filter)
        filter_layout.addWidget(self.schedule_filter)
        layout.addLayout(filter_layout)
        button_layout = QHBoxLayout()
        button_layout.addWidget(self.export_btn)
        button_layout.addWidget(self.stats_btn)
        layout.addLayout(button_layout)
        layout.addWidget(self.table)
        self.setLayout(layout)

        self.load_attendance()

    def load_attendance(self):
        selected_date = self.date_filter.date().toPyDate()
        selected_date_str = selected_date.strftime("%Y-%m-%d")
        attendance = get_attendance()
        users = get_all_users()
        selected_group = self.group_filter.currentText()
        use_schedule = self.schedule_filter.isChecked()

        if selected_group != "Все группы":
            users = [user for user in users if user["group"] == selected_group]

        if use_schedule:
            schedule = get_schedule_for_date(selected_date)
            allowed_groups = {entry['group'] for entry in schedule}
            users = [user for user in users if user["group"] in allowed_groups]

        self.table.setRowCount(len(users))
        for row, user in enumerate(users):
            name = user["name"]
            surname = user["surname"]
            group = user["group"]
            student_key = f"{name}_{surname}_{group}"

            status = "Отсутствует"
            if selected_date_str in attendance and student_key in attendance[selected_date_str]:
                status = f"Присутствовал ({attendance[selected_date_str][student_key]['timestamp']})"

            self.table.setItem(row, 0, QTableWidgetItem(name))
            self.table.setItem(row, 1, QTableWidgetItem(surname))
            self.table.setItem(row, 2, QTableWidgetItem(group))
            self.table.setItem(row, 3, QTableWidgetItem(status))

        self.table.resizeColumnsToContents()

    def export_to_word(self):
        selected_date = self.date_filter.date().toPyDate()
        selected_date_str = selected_date.strftime("%Y-%m-%d")
        attendance = get_attendance()
        users = get_all_users()
        selected_group = self.group_filter.currentText()
        use_schedule = self.schedule_filter.isChecked()

        if selected_group != "Все группы":
            users = [user for user in users if user["group"] == selected_group]

        if use_schedule:
            schedule = get_schedule_for_date(selected_date)
            allowed_groups = {entry['group'] for entry in schedule}
            users = [user for user in users if user["group"] in allowed_groups]

        doc = Document()
        doc.add_heading(f"Отчёт о посещаемости за {selected_date_str}", 0)
        doc.add_paragraph(f"Дата формирования отчёта: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        doc.add_paragraph("Составлено на основе данных системы распознавания лиц.")

        table = doc.add_table(rows=1, cols=4)
        table.style = 'Table Grid'
        hdr_cells = table.rows[0].cells
        hdr_cells[0].text = 'Имя'
        hdr_cells[1].text = 'Фамилия'
        hdr_cells[2].text = 'Группа'
        hdr_cells[3].text = 'Статус'

        for user in users:
            name = user["name"]
            surname = user["surname"]
            group = user["group"]
            student_key = f"{name}_{surname}_{group}"
            status = "Отсутствует"
            if selected_date_str in attendance and student_key in attendance[selected_date_str]:
                status = f"Присутствовал ({attendance[selected_date_str][student_key]['timestamp']})"
            row_cells = table.add_row().cells
            row_cells[0].text = name
            row_cells[1].text = surname
            row_cells[2].text = group
            row_cells[3].text = status

        if not os.path.exists("reports"):
            os.makedirs("reports")
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        doc_path = f"reports/attendance_{selected_date_str}_{timestamp}.docx"
        doc.save(doc_path)
        AnimatedMessageBox.information(self, "Успех", f"Отчёт сохранён в {doc_path}")

    def show_statistics(self):
        selected_date = self.date_filter.date().toPyDate()
        selected_date_str = selected_date.strftime("%Y-%m-%d")
        attendance = get_attendance()
        users = get_all_users()
        selected_group = self.group_filter.currentText()
        use_schedule = self.schedule_filter.isChecked()

        if selected_group != "Все группы":
            users = [user for user in users if user["group"] == selected_group]

        if use_schedule:
            schedule = get_schedule_for_date(selected_date)
            allowed_groups = {entry['group'] for entry in schedule}
            users = [user for user in users if user["group"] in allowed_groups]

        stats = {}
        for user in users:
            group = user["group"]
            student_key = f"{user['name']}_{user['surname']}_{group}"
            if group not in stats:
                stats[group] = {"total": 0, "present": 0}
            stats[group]["total"] += 1
            if selected_date_str in attendance and student_key in attendance[selected_date_str]:
                stats[group]["present"] += 1

        stats_text = f"Статистика на {selected_date_str}:\n\n"
        for group, data in stats.items():
            percentage = (data["present"] / data["total"] * 100) if data["total"] > 0 else 0
            stats_text += f"Группа {group}:\n"
            stats_text += f"  Присутствовало: {data['present']} из {data['total']}\n"
            stats_text += f"  Процент посещаемости: {percentage:.1f}%\n\n"

        stats_dialog = QDialog(self)
        stats_dialog.setWindowTitle("Статистика посещаемости")
        stats_dialog.setStyleSheet("""
            background: qlineargradient(x1:0, y1:0, x2:1, y1:1, stop:0 #1a2330, stop:1 #2a3a50);
            color: #00ffcc;
            font-family: 'Segoe UI', sans-serif;
            font-size: 14pt;
        """)
        layout = QVBoxLayout()
        text_browser = QTextBrowser()
        text_browser.setText(stats_text)
        text_browser.setStyleSheet("""
            QTextBrowser {
                background-color: #2a3a50;
                color: #00ffcc;
                border: 2px solid #00ccff;
                border-radius: 10px;
                font-size: 12pt;
            }
        """)
        layout.addWidget(text_browser)
        stats_dialog.setLayout(layout)
        stats_dialog.setGeometry(300, 300, 400, 300)
        stats_dialog.exec_()

class FaceRecognitionApp(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Система распознавания лиц v3.4")
        self.setGeometry(100, 100, 1100, 800)
        self.setStyleSheet("""
            QWidget {
                background: qlineargradient(x1:0, y1:0, x2:1, y1:1, stop:0 #1a2330, stop:1 #2a3a50);
                color: #00ffcc;
                font-family: 'Segoe UI', sans-serif;
                font-size: 14pt;
            }
            QLabel {
                text-shadow: 2px 2px 4px rgba(0, 0, 0, 0.5);
            }
        """)

        self.cap = cv2.VideoCapture(0)
        if not self.cap.isOpened():
            print("Ошибка: Камера не открыта", file=sys.stderr)
            AnimatedMessageBox.critical(self, "Ошибка", "Не удалось подключиться к камере.")
            sys.exit(1)

        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
        self.cap.set(cv2.CAP_PROP_FPS, 30)
        self.cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)

        self.video_label = QLabel()
        self.video_label.setFixedSize(800, 600)
        self.video_label.setStyleSheet("background-color: black; border-radius: 10px;")

        self.time_label = QLabel()
        self.time_label.setFont(QFont("Segoe UI", 16, QFont.Bold))
        self.time_label.setStyleSheet("color: #00ffcc;")

        self.status_label = QLabel("Статус: Камера активирована")
        self.status_label.setFont(QFont("Segoe UI", 14))
        self.status_label.setStyleSheet("color: #00ffcc;")

        self.recognized_counter_label = QLabel("Опознано: 0")
        self.recognized_counter_label.setFont(QFont("Segoe UI", 14))
        self.recognized_counter_label.setStyleSheet("color: #ffcc00;")

        self.log_text = QTextEdit()
        self.log_text.setReadOnly(True)
        self.log_text.setFixedHeight(120)
        self.log_text.setStyleSheet("""
            QTextEdit {
                background-color: #2a3a50;
                color: #00ffcc;
                border: 2px solid #00ccff;
                border-radius: 10px;
                font-size: 10pt;
            }
        """)

        self.register_btn = QPushButton("Добавить")
        self.register_btn.setIcon(QIcon("icons/register.png"))
        self.register_btn.setStyleSheet("""
            QPushButton {
                font-size: 12pt;
                padding: 10px;
                background-color: #009933;
                color: #00ffcc;
                border-radius: 10px;
                box-shadow: 0 0 5px #009933;
            }
            QPushButton:hover {
                background-color: #00cc66;
                box-shadow: 0 0 10px #00cc66;
            }
        """)
        self.register_btn.clicked.connect(self.capture_and_register)

        self.camera_mode = QComboBox()
        self.camera_mode.addItems(["Высокое качество", "Высокая производительность"])
        self.camera_mode.setCurrentIndex(1)
        self.camera_mode.currentIndexChanged.connect(self.change_camera_mode)
        self.camera_mode.setStyleSheet("""
            QComboBox {
                font-size: 12pt;
                padding: 5px;
                background-color: #2a3a50;
                color: #00ffcc;
                border: 2px solid #00ccff;
                border-radius: 10px;
            }
        """)

        self.show_fps = QCheckBox("FPS")
        self.show_fps.setChecked(True)
        self.show_fps.setStyleSheet("""
            QCheckBox {
                font-size: 12pt;
                color: #00ffcc;
            }
        """)

        self.record_btn = QPushButton("Запись")
        self.record_btn.setIcon(QIcon("icons/record.png"))
        self.record_btn.setStyleSheet("""
            QPushButton {
                font-size: 12pt;
                padding: 10px;
                background-color: #ff3333;
                color: #00ffcc;
                border-radius: 10px;
                box-shadow: 0 0 5px #ff3333;
            }
            QPushButton:hover {
                background-color: #ff6666;
                box-shadow: 0 0 10px #ff6666;
            }
        """)
        self.record_btn.clicked.connect(self.toggle_recording)

        self.night_mode = QCheckBox("Ночь")
        self.night_mode.setChecked(False)
        self.night_mode.setStyleSheet("""
            QCheckBox {
                font-size: 12pt;
                color: #00ffcc;
            }
        """)

        self.sound_enabled = QCheckBox("Звук")
        self.sound_enabled.setChecked(True)
        self.sound_enabled.setStyleSheet("""
            QCheckBox {
                font-size: 12pt;
                color: #00ffcc;
            }
        """)

        self.attendance_btn = QPushButton("Посещаемость")
        self.attendance_btn.setIcon(QIcon("icons/attendance.png"))
        self.attendance_btn.setStyleSheet("""
            QPushButton {
                font-size: 12pt;
                padding: 10px;
                background-color: #3366ff;
                color: #00ffcc;
                border-radius: 10px;
                box-shadow: 0 0 5px #3366ff;
            }
            QPushButton:hover {
                background-color: #6699ff;
                box-shadow: 0 0 10px #6699ff;
            }
        """)
        self.attendance_btn.clicked.connect(self.show_attendance)

        self.manage_groups_btn = QPushButton("Группы")
        self.manage_groups_btn.setIcon(QIcon("icons/group.png"))
        self.manage_groups_btn.setStyleSheet("""
            QPushButton {
                font-size: 12pt;
                padding: 10px;
                background-color: #ff9900;
                color: #00ffcc;
                border-radius: 10px;
                box-shadow: 0 0 5px #ff9900;
            }
            QPushButton:hover {
                background-color: #ffcc33;
                box-shadow: 0 0 10px #ffcc33;
            }
        """)
        self.manage_groups_btn.clicked.connect(self.show_group_management)

        self.schedule_btn = QPushButton("Расписание")
        self.schedule_btn.setIcon(QIcon("icons/schedule.png"))
        self.schedule_btn.setStyleSheet("""
            QPushButton {
                font-size: 12pt;
                padding: 10px;
                background-color: #3366ff;
                color: #00ffcc;
                border-radius: 10px;
                box-shadow: 0 0 5px #3366ff;
            }
            QPushButton:hover {
                background-color: #6699ff;
                box-shadow: 0 0 10px #6699ff;
            }
        """)
        self.schedule_btn.clicked.connect(self.show_schedule)

        top_layout = QHBoxLayout()
        top_layout.addWidget(self.time_label)
        top_layout.addStretch()
        top_layout.addWidget(self.status_label)
        top_layout.addWidget(self.recognized_counter_label)

        buttons_layout = QHBoxLayout()
        buttons_layout.addWidget(self.register_btn)
        buttons_layout.addWidget(self.camera_mode)
        buttons_layout.addWidget(self.show_fps)
        buttons_layout.addWidget(self.record_btn)
        buttons_layout.addWidget(self.night_mode)
        buttons_layout.addWidget(self.sound_enabled)
        buttons_layout.addWidget(self.attendance_btn)
        buttons_layout.addWidget(self.manage_groups_btn)
        buttons_layout.addWidget(self.schedule_btn)

        main_layout = QVBoxLayout()
        main_layout.addLayout(top_layout)
        main_layout.addWidget(self.video_label)
        main_layout.addWidget(self.log_text)
        main_layout.addLayout(buttons_layout)
        self.setLayout(main_layout)

        self.frame_timer = QTimer(self)
        self.frame_timer.timeout.connect(self.update_frame)
        self.frame_timer.start(20)

        self.clock_timer = QTimer(self)
        self.clock_timer.timeout.connect(self.update_clock)
        self.clock_timer.start(1000)

        self.notify_timer = QTimer(self)
        self.notify_timer.timeout.connect(self.show_periodic_notification)
        self.notify_timer.start(300000)

        self.frame_count = 0
        self.fps = 0
        self.last_fps_time = datetime.datetime.now()
        self.skip_frames = 1
        self.last_recognition_result = []
        self.recognized_count = 0
        self.is_recording = False
        self.video_writer = None
        self.periodic_unique_people = set()
        self.last_notify_time = datetime.datetime.now()
        self.recognition_thread = None
        self.last_recognition_time = {}
        self.unique_people = set()

    def show_attendance(self):
        dialog = AttendanceDialog(self)
        dialog.exec_()

    def show_group_management(self):
        dialog = GroupManagementDialog(self)
        dialog.exec_()

    def show_schedule(self):
        dialog = ScheduleManagementDialog(self)
        dialog.exec_()

    def change_camera_mode(self, index):
        if index == 0:
            self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
            self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
            self.skip_frames = 0
            self.frame_timer.start(30)
        else:
            self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
            self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
            self.skip_frames = 2
            self.frame_timer.start(20)

    def update_clock(self):
        current_time = QTime.currentTime().toString('hh:mm:ss')
        current_date = QDate.currentDate().toString('dd.MM.yyyy')
        self.time_label.setText(f"Дата: {current_date} | Время: {current_time}")

    def enhance_night_vision(self, frame):
        if self.night_mode.isChecked():
            frame = cv2.convertScaleAbs(frame, alpha=1.5, beta=50)
        return frame

    def show_periodic_notification(self):
        unique_in_period = len(self.unique_people) - len(self.periodic_unique_people)
        self.periodic_unique_people = self.unique_people.copy()
        msg = AnimatedMessageBox(self)
        msg.setWindowTitle("Уведомление")
        msg.setText(f"За последние 5 минут опознано уникальных людей: {unique_in_period}\n"
                    f"Всего уникальных людей: {len(self.unique_people)}")
        msg.exec_()
        self.last_notify_time = datetime.datetime.now()

    def update_frame(self):
        try:
            for _ in range(self.skip_frames):
                self.cap.grab()

            ret, frame = self.cap.read()
            if not ret:
                self.status_label.setText("Статус: Ошибка захвата кадра")
                self.status_label.setStyleSheet("color: #ff3333;")
                return

            frame = self.enhance_night_vision(frame)

            self.frame_count += 1
            now = datetime.datetime.now()
            if (now - self.last_fps_time).seconds >= 1:
                self.fps = self.frame_count
                self.frame_count = 0
                self.last_fps_time = now

            if self.frame_count % 10 == 0 and (
                    self.recognition_thread is None or not self.recognition_thread.isRunning()):
                self.recognition_thread = RecognitionThread(frame.copy())
                self.recognition_thread.frame_processed.connect(self.on_recognition_finished)
                self.recognition_thread.start()
            else:
                frame = self.draw_frame_without_recognition(frame)

            if self.show_fps.isChecked():
                cv2.putText(frame, f"FPS: {self.fps}", (10, 30),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)

            current_time = datetime.datetime.now().strftime("%H:%M:%S")
            cv2.putText(frame, current_time, (frame.shape[1] - 150, 30),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)

            if self.is_recording and self.video_writer is not None:
                self.video_writer.write(frame)

            rgb_image = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            h, w, ch = rgb_image.shape
            bytes_per_line = ch * w
            qt_img = QImage(rgb_image.data, w, h, bytes_per_line, QImage.Format_RGB888)

            pixmap = QPixmap.fromImage(qt_img).scaled(
                self.video_label.width(),
                self.video_label.height(),
                Qt.KeepAspectRatio,
                Qt.SmoothTransformation
            )

            self.video_label.setPixmap(pixmap)

        except Exception as e:
            print(f"Ошибка в update_frame: {str(e)}", file=sys.stderr)
            self.log_text.append(f"Ошибка в update_frame: {str(e)}")
            with open("recognition_log.txt", "a", encoding="utf-8") as f:
                f.write(f"{datetime.datetime.now().strftime('%H:%M:%S')}: Ошибка в update_frame: {str(e)}\n")

    def on_recognition_finished(self, frame, results):
        recognized_in_frame = 0
        for _, _, _, _, label in results:
            if "Не опознано" not in label and "Ошибка" not in label:
                if label not in self.unique_people:
                    self.unique_people.add(label)
                    recognized_in_frame += 1

        self.recognized_count = len(self.unique_people)
        self.recognized_counter_label.setText(f"Опознано: {self.recognized_count}")

        labels = [label for _, _, _, _, label in results]
        label_text = ", ".join(labels) if labels else "Лица не обнаружены"
        self.status_label.setText(f"Статус: {label_text}")
        self.status_label.setStyleSheet("color: #00ffcc;")
        self.log_text.append(f"{datetime.datetime.now().strftime('%H:%M:%S')}: {label_text}")
        with open("recognition_log.txt", "a", encoding="utf-8") as f:
            f.write(f"{datetime.datetime.now().strftime('%H:%M:%S')}: {label_text}\n")

        total_users = len(get_all_users())
        if total_users > 0 and recognized_in_frame / total_users < 0.5 and recognized_in_frame > 0:
            self.status_label.setText(f"Статус: Низкая посещаемость! {label_text}")
            self.status_label.setStyleSheet("color: #ff3333;")

        if recognized_in_frame > 0 and self.sound_enabled.isChecked():
            winsound.Beep(1000, 200)

        frame = self.draw_frame_with_dynamic_colors(frame, results)
        self.last_recognition_result = results

        rgb_image = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        h, w, ch = rgb_image.shape
        bytes_per_line = ch * w
        qt_img = QImage(rgb_image.data, w, h, bytes_per_line, QImage.Format_RGB888)
        pixmap = QPixmap.fromImage(qt_img).scaled(
            self.video_label.width(),
            self.video_label.height(),
            Qt.KeepAspectRatio,
            Qt.SmoothTransformation
        )
        self.video_label.setPixmap(pixmap)

    def draw_frame_with_dynamic_colors(self, frame, results):
        try:
            for (x, y, w, h, label) in results:
                if "Не опознано" in label:
                    color = (0, 0, 255)
                elif label in self.unique_people and label in self.periodic_unique_people:
                    color = (255, 0, 0)
                else:
                    color = (0, 255, 0)
                cv2.rectangle(frame, (x, y), (x + w, y + h), color, 2)
                cv2.rectangle(frame, (x, y - 30), (x + w, y), color, -1)
                frame = self.draw_text_with_pil(frame, label, x + 5, y - 25)
        except Exception as e:
            print(f"Ошибка в draw_frame_with_dynamic_colors: {str(e)}", file=sys.stderr)
        return frame

    def draw_frame_without_recognition(self, frame):
        try:
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            face_cascade = cv2.CascadeClassifier("./haarcascade_frontalface_default.xml")
            detected = face_cascade.detectMultiScale(gray, 1.1, 4)
            for (x, y, w, h) in detected:
                cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 0, 255), 2)
                cv2.rectangle(frame, (x, y - 30), (x + w, y), (0, 0, 255), -1)
                label = "Не опознано"
                if self.last_recognition_result:
                    for (rx, ry, rw, rh, rlabel) in self.last_recognition_result:
                        if abs(x - rx) < 10 and abs(y - ry) < 10:
                            label = rlabel
                            color = (255, 0, 0) if rlabel in self.unique_people else (0, 255, 0)
                            cv2.rectangle(frame, (x, y), (x + w, y + h), color, 2)
                            cv2.rectangle(frame, (x, y - 30), (x + w, y), color, -1)
                            break
                frame = self.draw_text_with_pil(frame, label, x + 5, y - 25)
        except Exception as e:
            print(f"Ошибка в draw_frame_without_recognition: {str(e)}", file=sys.stderr)
        return frame

    def draw_text_with_pil(self, frame, text, x, y):
        image = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
        draw = ImageDraw.Draw(image)
        try:
            font = ImageFont.truetype("arial.ttf", 20)
        except:
            font = ImageFont.load_default()
        draw.text((x, y), text, fill=(255, 255, 255), font=font)
        frame = cv2.cvtColor(np.array(image), cv2.COLOR_RGB2BGR)
        return frame

    def toggle_recording(self):
        if not self.is_recording:
            if not os.path.exists("recordings"):
                os.makedirs("recordings")
            timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
            video_path = f"recordings/record_{timestamp}.avi"
            fourcc = cv2.VideoWriter_fourcc(*'XVID')
            self.video_writer = cv2.VideoWriter(video_path, fourcc, 20.0, (int(self.cap.get(3)), int(self.cap.get(4))))
            self.is_recording = True
            self.record_btn.setText("Стоп")
            self.record_btn.setStyleSheet("""
                QPushButton {
                    font-size: 12pt;
                    padding: 10px;
                    background-color: #3333ff;
                    color: #00ffcc;
                    border-radius: 10px;
                    box-shadow: 0 0 5px #3333ff;
                }
                QPushButton:hover {
                    background-color: #6666ff;
                    box-shadow: 0 0 10px #6666ff;
                }
            """)
        else:
            self.is_recording = False
            self.video_writer.release()
            self.video_writer = None
            self.record_btn.setText("Запись")
            self.record_btn.setStyleSheet("""
                QPushButton {
                    font-size: 12pt;
                    padding: 10px;
                    background-color: #ff3333;
                    color: #00ffcc;
                    border-radius: 10px;
                    box-shadow: 0 0 5px #ff3333;
                }
                QPushButton:hover {
                    background-color: #ff6666;
                    box-shadow: 0 0 10px #ff6666;
                }
            """)

    def capture_and_register(self):
        self.status_label.setText("Статус: Сканирование...")
        self.status_label.setStyleSheet("color: #ffcc00;")

        try:
            name, ok1 = QInputDialog.getText(self, "Имя", "Введите имя:")
            if not ok1 or not name.strip():
                return

            surname, ok2 = QInputDialog.getText(self, "Фамилия", "Введите фамилию:")
            if not ok2 or not surname.strip():
                return

            groups = get_groups()
            if not groups:
                AnimatedMessageBox.warning(self, "Ошибка", "Сначала создайте хотя бы одну группу!")
                return

            group_dialog = QInputDialog()
            group_dialog.setWindowTitle("Группа")
            group_dialog.setLabelText("Выберите группу:")
            group_dialog.setComboBoxItems(groups)
            group_dialog.setComboBoxEditable(False)

            if group_dialog.exec_() == QDialog.Accepted:
                group = group_dialog.textValue()
                if not group:
                    return

            ret, frame = self.cap.read()
            if not ret:
                AnimatedMessageBox.warning(self, "Ошибка", "Не удалось получить кадр с камеры")
                return

            face_img = preprocess_face(frame)
            if face_img is None:
                AnimatedMessageBox.warning(self, "Ошибка", "Лицо не обнаружено.")
                return

            if not os.path.exists("faces"):
                os.makedirs("faces")

            photo_path = f"faces/{name}_{surname}_{group}.jpg"
            cv2.imwrite(photo_path, face_img)

            if save_user(name.strip(), surname.strip(), group.strip(), photo_path):
                AnimatedMessageBox.information(self, "Успех", "Пользователь зарегистрирован!")
                self.log_text.append(
                    f"{datetime.datetime.now().strftime('%H:%M:%S')}: Зарегистрирован {name} {surname} ({group})")
                with open("recognition_log.txt", "a", encoding="utf-8") as f:
                    f.write(
                        f"{datetime.datetime.now().strftime('%H:%M:%S')}: Зарегистрирован {name} {surname} ({group})\n")
            else:
                AnimatedMessageBox.warning(self, "Ошибка", "Пользователь уже существует или группа не найдена!")

        except Exception as e:
            print(f"Ошибка в capture_and_register: {str(e)}", file=sys.stderr)
            AnimatedMessageBox.critical(self, "Ошибка", f"Произошла ошибка: {str(e)}")
            with open("recognition_log.txt", "a", encoding="utf-8") as f:
                f.write(f"{datetime.datetime.now().strftime('%H:%M:%S')}: Ошибка в capture_and_register: {str(e)}\n")
        finally:
            self.status_label.setText("Статус: Камера активирована")
            self.status_label.setStyleSheet("color: #00ffcc;")

    def closeEvent(self, event):
        if self.is_recording and self.video_writer is not None:
            self.video_writer.release()
        self.cap.release()
        event.accept()

class RecognitionThread(QThread):
    frame_processed = pyqtSignal(np.ndarray, list)

    def __init__(self, frame, parent=None):
        super().__init__(parent)
        self.frame = frame

    def run(self):
        try:
            frame, results = recognize_face(self.frame)
            self.frame_processed.emit(frame, results)
        except Exception as e:
            print(f"Ошибка в потоке распознавания: {str(e)}", file=sys.stderr)
            self.frame_processed.emit(self.frame, [])

