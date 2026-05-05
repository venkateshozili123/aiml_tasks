import gspread
from google.oauth2.service_account import Credentials
from face_attendance.config import SHEET_ID, CREDENTIALS_JSON
from face_attendance.modules.audit import audit

class SheetsManager:
    """
    Handles cloud synchronization with Google Sheets.
    Works fully offline if credentials.json is missing.
    """
    def __init__(self):
        self.client = None
        self.sheet = None
        self.authenticate()

    def authenticate(self):
        try:
            if not CREDENTIALS_JSON.exists():
                return # Stay offline silently

            scopes = ["https://www.googleapis.com/auth/spreadsheets", "https://www.googleapis.com/auth/drive"]
            creds = Credentials.from_service_account_file(str(CREDENTIALS_JSON), scopes=scopes)
            self.client = gspread.authorize(creds)
            
            if SHEET_ID and SHEET_ID != "your_google_sheet_id_here":
                self.sheet = self.client.open_by_key(SHEET_ID).sheet1
        except Exception:
            pass # Fail silently, SQLite is the primary DB

    def sync_attendance(self, name, role, student_class, date, time, confidence, status):
        if not self.sheet:
            return False
            
        try:
            row = [name, role, student_class, date, time, f"{confidence:.4f}", status]
            self.sheet.append_row(row)
            return True
        except Exception:
            return False

sheets = SheetsManager()
