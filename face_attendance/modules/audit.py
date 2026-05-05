import logging
from face_attendance.config import LOG_FILE

class AuditLogger:
    """
    Standardizes how we record security events.
    Concept: Centralized Logging for Audit Trails.
    """
    def __init__(self):
        # Configure logging to write to file with a professional format
        logging.basicConfig(
            filename=LOG_FILE,
            level=logging.INFO,
            format='[%(asctime)s] [%(levelname)s] %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        self.logger = logging.getLogger("FaceAttendance")

    def log_registration(self, name, role):
        self.logger.info(f"[REGISTER] {name} registered. Role: {role}")

    def log_recognition_success(self, name, distance):
        self.logger.info(f"[RECOGNIZE] {name} MATCHED. Distance: {distance:.2f}. Status: PRESENT")

    def log_duplicate(self, name, time):
        self.logger.warning(f"[DUPLICATE] {name} attempted again. Already marked at {time}")

    def log_unauthorized(self, distance):
        self.logger.warning(f"[UNKNOWN] Unrecognized face. Distance: {distance:.2f}. Access DENIED")

    def log_sheets_sync(self, status="success"):
        self.logger.info(f"[SHEETS] Sync to Google Sheets: {status}")

# Global instance
audit = AuditLogger()
