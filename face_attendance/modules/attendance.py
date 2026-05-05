from face_attendance.database.db import db
from face_attendance.modules.audit import audit
from datetime import datetime

class AttendanceManager:
    """
    Orchestrates the process of checking and marking attendance.
    """
    
    def process_recognition(self, user_id, confidence):
        """
        Main logic for handling a recognized face.
        """
        # 1. Fetch user details from DB
        user = db.get_user_by_id(user_id)
        if not user:
            return {"status": "unauthorized"}
        
        user_id_int, name, role, student_class, photo_path, _ = user

        # 2. Check if already marked today
        already = db.check_already_marked(user_id_int)
        if already:
            att_id, marked_time, attempts = already
            db.increment_attempts(att_id) # Log the attempt!
            audit.log_duplicate(name, marked_time)
            return {
                "status": "duplicate",
                "name": name,
                "marked_at": marked_time,
                "attempts": attempts + 1
            }

        # 3. Mark in Local SQLite
        db.mark_attendance(user_id_int, confidence)
        
        # 4. Log to audit file
        audit.log_recognition_success(name, confidence)

        # 5. Return success data for UI
        now = datetime.now()
        return {
            "status": "success",
            "name": name,
            "role": role,
            "class": student_class,
            "time": now.strftime("%I:%M:%S %p"),
            "date": now.strftime("%d %B %Y"),
            "photo": photo_path,
            "door": "OPEN"
        }

# Global instance
attendance = AttendanceManager()
