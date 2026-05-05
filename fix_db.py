import sqlite3
import os
from pathlib import Path

# Path to your database
db_path = Path("face_attendance/database/attendance.db")

if db_path.exists():
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # Add the attempts column if it doesn't exist
        cursor.execute("ALTER TABLE attendance ADD COLUMN attempts INTEGER DEFAULT 1")
        conn.commit()
        print("Success: Database updated with 'attempts' column.")
        
    except sqlite3.OperationalError as e:
        if "duplicate column name" in str(e).lower():
            print("Info: Column already exists.")
        else:
            print(f"Error: {e}")
    finally:
        conn.close()
else:
    print("Info: Database file not found yet. It will be created correctly on first run.")
