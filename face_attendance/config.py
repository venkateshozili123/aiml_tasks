import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# BASE DIRECTORY
BASE_DIR = Path(__file__).resolve().parent

# ML SETTINGS
# 128-D vector distance threshold. 
# Lower is stricter (less false positives).
# Higher is looser (more false positives).
FACE_RECOGNITION_THRESHOLD = 0.5  

# REGISTRATION SETTINGS
TOTAL_REGISTRATION_PHOTOS = 10

# PATHS
ENCODINGS_PATH = BASE_DIR / "encodings.pkl"
DB_PATH = BASE_DIR / "database" / "attendance.db"
PHOTOS_DIR = BASE_DIR / "static" / "photos"
LOG_FILE = BASE_DIR / "logs" / "audit.log"

# GOOGLE SHEETS
SHEET_ID = os.getenv("SHEET_ID")
CREDENTIALS_JSON = BASE_DIR / "credentials.json"

# Create necessary directories
PHOTOS_DIR.mkdir(parents=True, exist_ok=True)
(BASE_DIR / "logs").mkdir(parents=True, exist_ok=True)
(BASE_DIR / "database").mkdir(parents=True, exist_ok=True)
