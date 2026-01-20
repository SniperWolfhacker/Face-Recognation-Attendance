from fastapi import FastAPI, UploadFile, File, HTTPException, Body
from fastapi.middleware.cors import CORSMiddleware
from .database import db, UserInDB, AttendanceRecord, AttendanceCreate
from .models import UserCreate # using relative import
from datetime import datetime, date
import numpy as np
from typing import List
import cv2
import io
import insightface
from insightface.app import FaceAnalysis

# Initialize lightweight face analysis for embedding generation on server side
# Note: In a production system, you might offload this, but here we do it to register.
face_app = None

def get_face_app():
    global face_app
    if face_app is None:
        print("⏳ Loading Face Analysis Models (Lazy Init)...")
        face_app = FaceAnalysis(name='buffalo_l')
        face_app.prepare(ctx_id=0, det_size=(640, 640))
        print("✅ Models Loaded.")
    return face_app

app = FastAPI(title="Face Attendance API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def home():
    return {"message": "Face Attendance System API is Running"}

@app.post("/users/register")
async def register_user(name: str, file: UploadFile = File(...)):
    """
    Register a new user by uploading an image.
    Generates embedding and stores in MongoDB.
    """
    contents = await file.read()
    nparr = np.frombuffer(contents, np.uint8)
    img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
    
    # Lazy Load Here
    analyzer = get_face_app()
    faces = analyzer.get(img)
    
    if len(faces) != 1:
        raise HTTPException(status_code=400, detail="Image must contain exactly one face.")
    
    embedding = faces[0].embedding.tolist()
    
    new_user = {
        "_id": name.lower().replace(" ", "_"), # simple ID generation
        "name": name,
        "role": "user",
        "embedding": embedding,
        "created_at": datetime.now()
    }
    
    try:
        await db.users.insert_one(new_user)
    except Exception:
        raise HTTPException(status_code=400, detail="User already exists")
    
    return {"message": f"User {name} registered successfully", "user_id": new_user["_id"]}

@app.get("/users")
async def get_users():
    users = await db.users.find({}, {"embedding": 0}).to_list(100)
    return users

@app.get("/users/embeddings")
async def get_all_embeddings():
    """Returns id, name, and embedding for all users (for client cache)."""
    users = await db.users.find({}).to_list(1000)
    result = []
    for u in users:
        result.append({
            "user_id": u["_id"],
            "name": u["name"],
            "embedding": u["embedding"]
        })
    return result

@app.delete("/users/{user_id}")
async def delete_user(user_id: str):
    # Delete User
    result = await db.users.delete_one({"_id": user_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Also delete their attendance history? Optional, but cleaner.
    await db.attendance.delete_many({"user_id": user_id})
    
    return {"message": "User and history deleted successfully"}

@app.post("/attendance/mark")
async def mark_attendance(data: AttendanceCreate):
    """
    Marks attendance.
    Checks if already marked for today.
    """
    # Verify user exists
    user = await db.users.find_one({"_id": data.user_id})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    today_str = date.today().isoformat()
    
    # Check duplicate
    existing = await db.attendance.find_one({
        "user_id": data.user_id,
        "date_str": today_str
    })
    
    if existing:
        return {"message": "Attendance already marked for today", "status": "duplicate"}
    
    record = {
        "user_id": data.user_id,
        "name": user["name"],
        "timestamp": datetime.now(),
        "date_str": today_str,
        "status": "present",
        "confidence": data.confidence,
        "liveness_score": data.liveness_score
    }
    
    await db.attendance.insert_one(record)
    return {"message": f"Attendance marked for {user['name']}", "status": "success"}

@app.get("/attendance")
async def get_attendance(date_query: str = None):
    query = {}
    if date_query:
        query["date_str"] = date_query
    
    records = await db.attendance.find(query).to_list(1000)
    # Convert ObjectIds to str if any (standard mongo)
    for r in records:
        if "_id" in r: r["_id"] = str(r["_id"])
    return records
