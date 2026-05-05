from fastapi import FastAPI, Request, Form
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.responses import JSONResponse
from pydantic import BaseModel
import os
import cv2
from datetime import datetime

# Import our custom modules
from face_attendance.config import PHOTOS_DIR, BASE_DIR, TOTAL_REGISTRATION_PHOTOS
from face_attendance.database.db import db
from face_attendance.modules.face_engine import engine
from face_attendance.modules.attendance import attendance
from face_attendance.modules.sheets import sheets
from face_attendance.modules.audit import audit
from face_attendance.modules.ai_engine import ai_engine
from face_attendance.modules.object_engine import object_engine

app = FastAPI(title="Face Attendance System")

# Temporary storage for registration encodings (In-memory)
# key: student_name, value: list of encodings
registration_cache = {}

# Setup Templates and Static files
app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))

# --- Models for Request Body ---
class RecognitionRequest(BaseModel):
    image: str

class RegistrationRequest(BaseModel):
    image: str
    name: str
    role: str
    student_class: str
    photo_index: int

# --- Page Routes ---

@app.get("/")
async def index(request: Request):
    """Serves the main webcam scanner page."""
    return templates.TemplateResponse("index.html", {"request": request})

@app.get("/register")
async def register_page(request: Request):
    """Serves the admin registration page."""
    return templates.TemplateResponse("register.html", {"request": request})

@app.get("/dashboard")
async def dashboard_page(request: Request):
    """Serves the attendance dashboard page."""
    return templates.TemplateResponse("dashboard.html", {"request": request})

@app.get("/ai-scanner")
async def ai_scanner_page(request: Request):
    """Serves the new AI-powered scanner page."""
    return templates.TemplateResponse("ai_scanner.html", {"request": request})

@app.get("/object-detection")
async def object_detection_page(request: Request):
    """Serves the object detection scanner page."""
    return templates.TemplateResponse("object_detection.html", {"request": request})

# --- API Endpoints ---

@app.post("/api/recognize")
async def recognize(data: RecognitionRequest):
    """
    Receives base64 image, recognizes face, and marks attendance.
    """
    # 1. Decode image
    frame = engine.base64_to_cv2(data.image)
    
    # 2. Get encoding
    encoding = engine.get_encoding(frame)
    
    if encoding is None:
        return JSONResponse(content={"status": "no_face"}, status_code=200)

    # 3. Compare with known faces
    user_id, confidence = engine.recognize_face(encoding)
    
    if user_id is None:
        audit.log_unauthorized(confidence)
        return JSONResponse(content={"status": "unauthorized"}, status_code=200)

    # 4. Process attendance logic
    result = attendance.process_recognition(user_id, confidence)
    
    # 5. Sync to Sheets (if success)
    if result["status"] == "success":
        sheets.sync_attendance(
            result["name"], result["role"], result["class"], 
            result["date"], result["time"], confidence, "Present"
        )
        
    return JSONResponse(content=result)

@app.post("/api/ai-identify")
async def ai_identify(data: RecognitionRequest):
    """
    Uses Anthropic Vision (or simulation) to identify employee from uploaded photo.
    """
    # 1. Get all employees for the roster
    users = db.get_all_users()
    # Format for AI
    roster = []
    for u in users:
        # id, name
        user_id, name = u
        # In a real app, we'd fetch more details from a profiles table
        roster.append({
            "id": f"EMP{user_id:03d}", 
            "name": name, 
            "department": "Engineering" # Default for demo
        })
    
    # 2. Add the 3 specific demo entries if they aren't in the list
    demo_entries = [
        {"id": "101", "name": "Alice Johnson", "department": "Engineering"},
        {"id": "102", "name": "Bob Smith", "department": "Marketing"},
        {"id": "103", "name": "Charlie Brown", "department": "Design"}
    ]
    
    # Combine (avoiding duplicates by name for this demo)
    existing_names = [r["name"] for r in roster]
    for demo in demo_entries:
        if demo["name"] not in existing_names:
            roster.append(demo)

    result = ai_engine.identify_employee(data.image, roster)
    
    return JSONResponse(content=result)

@app.post("/api/detect-objects")
async def detect_objects(data: RecognitionRequest):
    """
    Receives base64 image, detects objects, and returns annotated image + data.
    """
    # 1. Decode image
    frame = object_engine.base64_to_cv2(data.image)
    
    # 2. Perform Detection
    detections, annotated_frame = object_engine.detect_objects(frame)
    
    # 3. Encode back to base64 for the browser to display
    _, buffer = cv2.imencode('.jpg', annotated_frame)
    img_base64 = base64.b64encode(buffer).decode('utf-8')
    
    return JSONResponse(content={
        "status": "success",
        "detections": detections,
        "image": f"data:image/jpeg;base64,{img_base64}"
    })

@app.post("/api/register-face")
async def register_face(data: RegistrationRequest):
    """
    Captures one of the 10 photos, averages them on the 10th, and saves.
    """
    # 1. Process image
    frame = engine.base64_to_cv2(data.image)
    encoding = engine.get_encoding(frame)
    
    if encoding is None:
        return JSONResponse(content={"status": "error", "message": "No face detected"}, status_code=400)

    # 2. Initialize cache for this student if it's the first photo
    if data.name not in registration_cache:
        registration_cache[data.name] = []
    
    # Add current encoding to the list
    registration_cache[data.name].append(encoding)
    current_count = len(registration_cache[data.name])

    # 3. On the FIRST photo: Create the user in SQLite
    if current_count == 1:
        safe_name = data.name.lower().replace(" ", "_")
        photo_path = f"/static/photos/{safe_name}.jpg"
        # Save the first image as the placeholder
        cv2.imwrite(str(PHOTOS_DIR / f"{safe_name}.jpg"), frame)
        
        # Add to DB
        user_id = db.add_user(data.name, data.role, data.student_class, photo_path)
        # Store the ID in the cache so we can use it on the 10th photo
        registration_cache[f"{data.name}_id"] = user_id

    # 4. If we haven't reached 10 photos yet, just acknowledge
    if current_count < TOTAL_REGISTRATION_PHOTOS:
        return {
            "status": "captured",
            "photos_taken": current_count,
            "photos_remaining": TOTAL_REGISTRATION_PHOTOS - current_count
        }

    # 5. On the 10th photo: Average everything and save master profile
    all_encodings = registration_cache[data.name]
    user_id = registration_cache.get(f"{data.name}_id")
    
    if user_id:
        # Generate Master Profile and save to Pickle
        engine.save_new_face(user_id, all_encodings)
        audit.log_registration(data.name, data.role)

    # Clear cache
    del registration_cache[data.name]
    if f"{data.name}_id" in registration_cache:
        del registration_cache[f"{data.name}_id"]
    
@app.get("/api/attendance")
async def get_attendance_data():
    """
    Returns today's attendance summary for the dashboard.
    """
    records = db.get_daily_summary()
    data = []
    
    for i, rec in enumerate(records):
        name, clock_in, date, attempts, role, student_class = rec
        is_late = clock_in > "09:00:00"
        status = "Late" if is_late else "Present"
        
        data.append({
            "index": i + 1,
            "name": name,
            "time": clock_in,
            "date": date,
            "attempts": attempts,
            "status": status,
            "role": role,
            "class": student_class
        })
    
    return JSONResponse(content=data)

@app.get("/api/employees")
async def get_employees():
    """
    Returns the list of all registered employees for the AI Scanner.
    """
    # In db.py, get_all_users returns (id, name)
    users = db.get_all_users()
    data = []
    for u in users:
        # For demo purposes, we assign departments
        # In production, this would be a column in the users table
        user_id, name = u
        depts = ["Engineering", "Marketing", "Design", "HR", "Sales"]
        dept = depts[user_id % len(depts)]
        
        data.append({
            "id": f"EMP{user_id:03d}",
            "name": name,
            "department": dept,
            "role": "Employee" # Default
        })
    return JSONResponse(content=data)

@app.on_event("startup")
async def startup_event():
    """
    Seed demo data if database is empty.
    """
    users = db.get_all_users()
    if not users:
        print("Seeding demo employees...")
        db.add_user("Alice Johnson", "Employee", "Engineering", "/static/photos/alice.jpg")
        db.add_user("Bob Smith", "Employee", "Marketing", "/static/photos/bob.jpg")
        db.add_user("Charlie Brown", "Employee", "Design", "/static/photos/charlie.jpg")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
