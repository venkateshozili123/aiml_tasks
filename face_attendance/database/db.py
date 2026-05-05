import sqlite3
from datetime import datetime
from face_attendance.config import DB_PATH

class DatabaseManager:
    """
    Handles all SQLite operations: creating tables, adding users, 
    and logging attendance.
    """
    def __init__(self):
        # connect() creates the file if it doesn't exist
        self.conn = sqlite3.connect(DB_PATH, check_same_thread=False)
        self.create_tables()

    def create_tables(self):
        """
        Defines the structure of our system. 
        SQL Concept: Schema design.
        """
        cursor = self.conn.cursor()
        
        # Table 1: Student/Staff Information
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                role TEXT NOT NULL,
                class TEXT,
                photo_path TEXT,
                registered_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        # Table 2: Attendance Logs
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS attendance (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                date DATE NOT NULL,
                time TIME NOT NULL,
                confidence REAL,
                status TEXT,
                attempts INTEGER DEFAULT 1,
                FOREIGN KEY (user_id) REFERENCES users(id)
            )
        ''')
        self.conn.commit()

    def add_user(self, name, role, student_class, photo_path):
        """
        Registers a new student into the database.
        """
        cursor = self.conn.cursor()
        cursor.execute(
            "INSERT INTO users (name, role, class, photo_path) VALUES (?, ?, ?, ?)",
            (name, role, student_class, photo_path)
        )
        self.conn.commit()
        return cursor.lastrowid

    def get_user_by_id(self, user_id):
        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM users WHERE id = ?", (user_id,))
        return cursor.fetchone()

    def get_all_users(self):
        cursor = self.conn.cursor()
        cursor.execute("SELECT id, name FROM users")
        return cursor.fetchall()

    def mark_attendance(self, user_id, confidence, status="present"):
        """
        Records a successful recognition.
        Duplicate Check: We handle this in the attendance module later,
        but the query here is the raw insertion.
        """
        now = datetime.now()
        date_str = now.strftime("%Y-%m-%d")
        time_str = now.strftime("%H:%M:%S")

        cursor = self.conn.cursor()
        cursor.execute(
            "INSERT INTO attendance (user_id, date, time, confidence, status) VALUES (?, ?, ?, ?, ?)",
            (user_id, date_str, time_str, confidence, status)
        )
        self.conn.commit()
        return True

    def check_already_marked(self, user_id):
        """
        DB Query to see if student already marked today.
        """
        date_today = datetime.now().strftime("%Y-%m-%d")
        cursor = self.conn.cursor()
        cursor.execute(
            "SELECT id, time, attempts FROM attendance WHERE user_id = ? AND date = ?",
            (user_id, date_today)
        )
        return cursor.fetchone()

    def increment_attempts(self, attendance_id):
        """
        Increments the scan count for a student already marked present.
        """
        cursor = self.conn.cursor()
        cursor.execute(
            "UPDATE attendance SET attempts = attempts + 1 WHERE id = ?",
            (attendance_id,)
        )
        self.conn.commit()

    def get_daily_summary(self):
        """
        Fetches all attendance for today with student names.
        """
        date_today = datetime.now().strftime("%Y-%m-%d")
        cursor = self.conn.cursor()
        cursor.execute('''
            SELECT u.name, a.time, a.date, a.attempts, u.role, u.class
            FROM attendance a
            JOIN users u ON a.user_id = u.id
            WHERE a.date = ?
            ORDER BY a.time ASC
        ''', (date_today,))
        return cursor.fetchall()

# Global instance for easy import across the project
db = DatabaseManager()
