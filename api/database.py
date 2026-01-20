from motor.motor_asyncio import AsyncIOMotorClient
from pydantic import BaseModel, Field
from datetime import datetime, date
from typing import Optional, List
import os

# Database Config
MONGO_URL = os.getenv("MONGO_URL", "mongodb://localhost:27017")
client = AsyncIOMotorClient(MONGO_URL)
db = client.face_attendance_db

# Pydantic Models

class UserBase(BaseModel):
    name: str
    role: str = "student" # student, employee, etc.

class UserCreate(UserBase):
    pass

class UserInDB(UserBase):
    id: str = Field(..., alias="_id")
    embedding: List[float] # 512-dim vector
    created_at: datetime
    
    class Config:
        populate_by_name = True

class AttendanceRecord(BaseModel):
    user_id: str
    name: str # Denormalized for query speed
    timestamp: datetime
    date_str: str # YYYY-MM-DD for grouping
    status: str = "present"
    confidence: float
    liveness_score: float

class AttendanceCreate(BaseModel):
    user_id: str
    confidence: float
    liveness_score: float

