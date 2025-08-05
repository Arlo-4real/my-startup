import os
import uuid
from datetime import datetime, timedelta
from typing import Optional, List
from fastapi import FastAPI, HTTPException, Depends, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from pymongo import MongoClient
import bcrypt
import jwt
from bson import ObjectId

# Initialize FastAPI app
app = FastAPI(title="Jumush-ker API", version="1.0.0")

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# MongoDB connection
MONGO_URL = os.environ.get('MONGO_URL', 'mongodb://localhost:27017')
client = MongoClient(MONGO_URL)
db = client['jumushker']

# Collections
users_collection = db['users']
jobs_collection = db['jobs']
bids_collection = db['bids']
reviews_collection = db['reviews']

# JWT settings
JWT_SECRET = "jumushker-secret-key-2025"
JWT_ALGORITHM = "HS256"

# Pydantic models
class UserCreate(BaseModel):
    email: str
    password: str
    phone: str
    user_type: str  # "poster" or "doer"
    name: str
    location: Optional[str] = None

class UserProfile(BaseModel):
    bio: Optional[str] = None
    skills: Optional[List[str]] = []
    hourly_rate: Optional[float] = None
    portfolio_images: Optional[List[str]] = []

class JobCreate(BaseModel):
    title: str
    description: str
    category: str
    location: str
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    budget: float
    budget_type: str  # "fixed" or "negotiable"
    deadline: Optional[str] = None
    urgent: Optional[bool] = False

class BidCreate(BaseModel):
    job_id: str
    amount: float
    message: str
    delivery_time: str

class ReviewCreate(BaseModel):
    job_id: str
    reviewed_user_id: str
    rating: int
    comment: str

# Utility functions
def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

def verify_password(password: str, hashed: str) -> bool:
    return bcrypt.checkpw(password.encode('utf-8'), hashed.encode('utf-8'))

def create_access_token(data: dict):
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(hours=24)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, JWT_SECRET, algorithm=JWT_ALGORITHM)

def get_current_user(token: str):
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        user_id = payload.get("sub")
        if user_id is None:
            raise HTTPException(status_code=401, detail="Invalid token")
        return user_id
    except jwt.PyJWTError:
        raise HTTPException(status_code=401, detail="Invalid token")

# API Routes

@app.get("/api/health")
async def health_check():
    return {"status": "healthy", "timestamp": datetime.utcnow()}

# Authentication endpoints
@app.post("/api/auth/register")
async def register(user_data: UserCreate):
    # Check if user already exists
    existing_user = users_collection.find_one({"email": user_data.email})
    if existing_user:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    # Create new user
    user_id = str(uuid.uuid4())
    hashed_password = hash_password(user_data.password)
    
    new_user = {
        "id": user_id,
        "email": user_data.email,
        "password": hashed_password,
        "phone": user_data.phone,
        "user_type": user_data.user_type,
        "name": user_data.name,
        "location": user_data.location,
        "created_at": datetime.utcnow(),
        "verified": False,
        "profile": {
            "bio": "",
            "skills": [],
            "hourly_rate": 0,
            "portfolio_images": [],
            "rating": 0,
            "reviews_count": 0
        }
    }
    
    users_collection.insert_one(new_user)
    
    # Create access token
    access_token = create_access_token(data={"sub": user_id})
    
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": {
            "id": user_id,
            "email": user_data.email,
            "name": user_data.name,
            "user_type": user_data.user_type
        }
    }

@app.post("/api/auth/login")
async def login(email: str, password: str):
    user = users_collection.find_one({"email": email})
    if not user or not verify_password(password, user["password"]):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    access_token = create_access_token(data={"sub": user["id"]})
    
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": {
            "id": user["id"],
            "email": user["email"],
            "name": user["name"],
            "user_type": user["user_type"]
        }
    }

# User profile endpoints
@app.get("/api/users/profile")
async def get_profile(token: str):
    user_id = get_current_user(token)
    user = users_collection.find_one({"id": user_id})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    return {
        "id": user["id"],
        "name": user["name"],
        "email": user["email"],
        "phone": user["phone"],
        "user_type": user["user_type"],
        "location": user.get("location"),
        "profile": user.get("profile", {}),
        "created_at": user["created_at"]
    }

@app.put("/api/users/profile")
async def update_profile(profile_data: UserProfile, token: str):
    user_id = get_current_user(token)
    
    update_data = {
        "profile.bio": profile_data.bio,
        "profile.skills": profile_data.skills,
        "profile.hourly_rate": profile_data.hourly_rate,
        "profile.portfolio_images": profile_data.portfolio_images
    }
    
    users_collection.update_one(
        {"id": user_id},
        {"$set": update_data}
    )
    
    return {"message": "Profile updated successfully"}

# Job endpoints
@app.post("/api/jobs")
async def create_job(job_data: JobCreate, token: str):
    user_id = get_current_user(token)
    user = users_collection.find_one({"id": user_id})
    
    if user["user_type"] != "poster":
        raise HTTPException(status_code=403, detail="Only job posters can create jobs")
    
    job_id = str(uuid.uuid4())
    new_job = {
        "id": job_id,
        "title": job_data.title,
        "description": job_data.description,
        "category": job_data.category,
        "location": job_data.location,
        "latitude": job_data.latitude,
        "longitude": job_data.longitude,
        "budget": job_data.budget,
        "budget_type": job_data.budget_type,
        "deadline": job_data.deadline,
        "urgent": job_data.urgent,
        "poster_id": user_id,
        "poster_name": user["name"],
        "status": "open",
        "created_at": datetime.utcnow(),
        "bids_count": 0
    }
    
    jobs_collection.insert_one(new_job)
    
    return {"message": "Job created successfully", "job_id": job_id}

@app.get("/api/jobs")
async def get_jobs(category: Optional[str] = None, location: Optional[str] = None, limit: int = 20):
    query = {"status": "open"}
    
    if category:
        query["category"] = category
    if location:
        query["location"] = {"$regex": location, "$options": "i"}
    
    jobs = list(jobs_collection.find(query).sort("created_at", -1).limit(limit))
    
    # Convert ObjectId to string and format dates
    for job in jobs:
        job.pop("_id", None)
        if isinstance(job.get("created_at"), datetime):
            job["created_at"] = job["created_at"].isoformat()
    
    return {"jobs": jobs}

@app.get("/api/jobs/{job_id}")
async def get_job_details(job_id: str):
    job = jobs_collection.find_one({"id": job_id})
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    
    job.pop("_id", None)
    if isinstance(job.get("created_at"), datetime):
        job["created_at"] = job["created_at"].isoformat()
    
    # Get bids for this job
    bids = list(bids_collection.find({"job_id": job_id}).sort("created_at", -1))
    for bid in bids:
        bid.pop("_id", None)
        if isinstance(bid.get("created_at"), datetime):
            bid["created_at"] = bid["created_at"].isoformat()
    
    job["bids"] = bids
    return job

# Bidding endpoints
@app.post("/api/bids")
async def create_bid(bid_data: BidCreate, token: str):
    user_id = get_current_user(token)
    user = users_collection.find_one({"id": user_id})
    
    if user["user_type"] != "doer":
        raise HTTPException(status_code=403, detail="Only job doers can place bids")
    
    # Check if job exists and is open
    job = jobs_collection.find_one({"id": bid_data.job_id, "status": "open"})
    if not job:
        raise HTTPException(status_code=404, detail="Job not found or not open")
    
    # Check if user already bid on this job
    existing_bid = bids_collection.find_one({"job_id": bid_data.job_id, "bidder_id": user_id})
    if existing_bid:
        raise HTTPException(status_code=400, detail="You have already bid on this job")
    
    bid_id = str(uuid.uuid4())
    new_bid = {
        "id": bid_id,
        "job_id": bid_data.job_id,
        "bidder_id": user_id,
        "bidder_name": user["name"],
        "amount": bid_data.amount,
        "message": bid_data.message,
        "delivery_time": bid_data.delivery_time,
        "status": "pending",
        "created_at": datetime.utcnow()
    }
    
    bids_collection.insert_one(new_bid)
    
    # Update job bids count
    jobs_collection.update_one(
        {"id": bid_data.job_id},
        {"$inc": {"bids_count": 1}}
    )
    
    return {"message": "Bid placed successfully", "bid_id": bid_id}

@app.get("/api/users/{user_id}/bids")
async def get_user_bids(user_id: str, token: str):
    current_user_id = get_current_user(token)
    if current_user_id != user_id:
        raise HTTPException(status_code=403, detail="Access denied")
    
    bids = list(bids_collection.find({"bidder_id": user_id}).sort("created_at", -1))
    
    for bid in bids:
        bid.pop("_id", None)
        if isinstance(bid.get("created_at"), datetime):
            bid["created_at"] = bid["created_at"].isoformat()
        
        # Get job details
        job = jobs_collection.find_one({"id": bid["job_id"]})
        if job:
            bid["job_title"] = job["title"]
            bid["job_budget"] = job["budget"]
    
    return {"bids": bids}

# Categories and constants
@app.get("/api/categories")
async def get_categories():
    categories = [
        {"id": "home", "name": "Home Services", "icon": "🏠"},
        {"id": "it", "name": "IT & Web", "icon": "💻"},
        {"id": "design", "name": "Design & Creative", "icon": "🎨"},
        {"id": "writing", "name": "Writing & Translation", "icon": "✍️"},
        {"id": "marketing", "name": "Marketing & SMM", "icon": "📱"},
        {"id": "photo", "name": "Photography", "icon": "📸"},
        {"id": "transport", "name": "Transportation", "icon": "🚗"},
        {"id": "beauty", "name": "Beauty & Wellness", "icon": "💄"},
        {"id": "education", "name": "Education & Tutoring", "icon": "📚"},
        {"id": "other", "name": "Other Services", "icon": "⚙️"}
    ]
    return {"categories": categories}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)