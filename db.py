import sqlite3
from datetime import datetime
import os

DB_FILE = "attendance.db"

def init_db():
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()

    c.execute('''CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        surname TEXT NOT NULL,
        group_name TEXT NOT NULL,
        photo_path TEXT NOT NULL,
        registration_date TEXT NOT NULL,
        UNIQUE(name, surname, group_name)
    )''')

    c.execute('''CREATE TABLE IF NOT EXISTS attendance (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        date TEXT NOT NULL,
        timestamp TEXT NOT NULL,
        present BOOLEAN NOT NULL,
        FOREIGN KEY(user_id) REFERENCES users(id)
    )''')

    c.execute('''CREATE TABLE IF NOT EXISTS groups (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL UNIQUE
    )''')

    # Проверка и создание/обновление таблицы schedule
    c.execute('''CREATE TABLE IF NOT EXISTS schedule (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        group_id INTEGER,
        day_of_week TEXT NOT NULL,  
        start_time TEXT NOT NULL,  
        end_time TEXT NOT NULL,    
        FOREIGN KEY(group_id) REFERENCES groups(id)
    )''')
    # Проверка наличия колонки subject и добавление, если её нет
    c.execute('PRAGMA table_info(schedule)')
    columns = [info[1] for info in c.fetchall()]
    if 'subject' not in columns:
        c.execute('ALTER TABLE schedule ADD COLUMN subject TEXT')

    conn.commit()
    conn.close()

def save_user(name, surname, group, photo_path):
    try:
        conn = sqlite3.connect(DB_FILE)
        c = conn.cursor()

        c.execute('SELECT id FROM groups WHERE name = ?', (group,))
        group_id = c.fetchone()
        if not group_id:
            return False

        c.execute('''INSERT INTO users (name, surname, group_name, photo_path, registration_date)
                    VALUES (?, ?, ?, ?, ?)''',
                  (name, surname, group, photo_path, datetime.now().strftime("%Y-%m-%d %H:%M:%S")))

        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False
    except Exception as e:
        print(f"Ошибка при сохранении пользователя: {e}")
        return False
    finally:
        conn.close()

def get_all_users():
    try:
        conn = sqlite3.connect(DB_FILE)
        c = conn.cursor()
        c.execute('SELECT name, surname, group_name, photo_path, registration_date FROM users')
        users = [{'name': row[0], 'surname': row[1], 'group': row[2],
                  'photo_path': row[3], 'registration_date': row[4]} for row in c.fetchall()]
        return users
    except Exception as e:
        print(f"Ошибка при чтении базы данных: {e}")
        return []
    finally:
        conn.close()

def get_groups():
    try:
        conn = sqlite3.connect(DB_FILE)
        c = conn.cursor()
        c.execute('SELECT name FROM groups')
        groups = [row[0] for row in c.fetchall()]
        return groups
    except Exception as e:
        print(f"Ошибка при получении групп: {e}")
        return []
    finally:
        conn.close()

def add_group(name):
    try:
        conn = sqlite3.connect(DB_FILE)
        c = conn.cursor()
        c.execute('INSERT INTO groups (name) VALUES (?)', (name,))
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False
    except Exception as e:
        print(f"Ошибка при добавлении группы: {e}")
        return False
    finally:
        conn.close()

def delete_group(name):
    try:
        conn = sqlite3.connect(DB_FILE)
        c = conn.cursor()
        c.execute('DELETE FROM groups WHERE name = ?', (name,))
        conn.commit()
        return True
    except Exception as e:
        print(f"Ошибка при удалении группы: {e}")
        return False
    finally:
        conn.close()

def add_schedule(group_name, day_of_week, start_time, end_time, subject=""):
    try:
        conn = sqlite3.connect(DB_FILE)
        c = conn.cursor()
        c.execute('SELECT id FROM groups WHERE name = ?', (group_name,))
        group_id = c.fetchone()
        if not group_id:
            return False
        group_id = group_id[0]
        c.execute('''INSERT INTO schedule (group_id, day_of_week, start_time, end_time, subject)
                    VALUES (?, ?, ?, ?, ?)''', (group_id, day_of_week, start_time, end_time, subject))
        conn.commit()
        return True
    except Exception as e:
        print(f"Ошибка при добавлении расписания: {e}")
        return False
    finally:
        conn.close()

def get_schedule_for_date(date):
    try:
        conn = sqlite3.connect(DB_FILE)
        c = conn.cursor()
        day_of_week = date.strftime("%A")
        c.execute('''SELECT g.name, s.day_of_week, s.start_time, s.end_time, s.subject
                    FROM schedule s
                    JOIN groups g ON s.group_id = g.id
                    WHERE s.day_of_week = ?''', (day_of_week,))
        schedule = [{'group': row[0], 'day_of_week': row[1], 'start_time': row[2], 'end_time': row[3], 'subject': row[4]} for row in c.fetchall()]
        return schedule
    except Exception as e:
        print(f"Ошибка при получении расписания: {e}")
        return []
    finally:
        conn.close()

def log_recognition(label):
    try:
        with open("recognition_log.txt", "a", encoding="utf-8") as f:
            f.write(f"{datetime.now().strftime('%H:%M:%S')}: {label}\n")
    except Exception as e:
        print(f"Ошибка при записи лога: {e}")

def log_attendance(name, surname, group):
    try:
        conn = sqlite3.connect(DB_FILE)
        c = conn.cursor()

        c.execute('SELECT id FROM users WHERE name = ? AND surname = ? AND group_name = ?',
                  (name, surname, group))
        user_id = c.fetchone()

        if not user_id:
            return

        user_id = user_id[0]
        today = datetime.now().strftime("%Y-%m-%d")
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        c.execute('SELECT id FROM attendance WHERE user_id = ? AND date = ?',
                  (user_id, today))
        if c.fetchone():
            return

        c.execute('INSERT INTO attendance (user_id, date, timestamp, present) VALUES (?, ?, ?, ?)',
                  (user_id, today, timestamp, True))

        conn.commit()
    except Exception as e:
        print(f"Ошибка при записи посещаемости: {e}")
    finally:
        conn.close()

def get_attendance():
    try:
        conn = sqlite3.connect(DB_FILE)
        c = conn.cursor()
        c.execute('''SELECT u.name, u.surname, u.group_name, a.date, a.timestamp, a.present
                    FROM attendance a
                    JOIN users u ON a.user_id = u.id''')

        attendance = {}
        for row in c.fetchall():
            name, surname, group, date, timestamp, present = row
            student_key = f"{name}_{surname}_{group}"
            if date not in attendance:
                attendance[date] = {}
            attendance[date][student_key] = {
                'name': name,
                'surname': surname,
                'group': group,
                'timestamp': timestamp,
                'present': present
            }
        return attendance
    except Exception as e:
        print(f"Ошибка при чтении посещаемости: {e}")
        return {}
    finally:
        conn.close()

def load_user_image(path):
    try:
        import cv2
        img = cv2.imread(path)
        if img is None:
            print(f"Не удалось загрузить изображение: {path}")
        return img
    except Exception as e:
        print(f"Ошибка при загрузке изображения: {e}")
        return None

# Вызов инициализации базы данных при импорте модуля
init_db()