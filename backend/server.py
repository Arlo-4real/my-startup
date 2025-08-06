import os
import uuid
import httpx
import secrets
import hashlib
import time
from datetime import datetime, timedelta
from typing import Optional, List, Dict, Any, Tuple
from fastapi import FastAPI, HTTPException, Depends, status, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, validator
from pydantic_settings import BaseSettings
from pymongo import MongoClient
import bcrypt
import jwt
import logging
from bson import ObjectId

# Initialize logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# SMS Settings Configuration
class SMSSettings(BaseSettings):
    """SMS.kg API configuration settings"""
    sms_api_key: str = "5a8b7c6d-9e0f-4a1b-2c3d-4e5f6a7b8c9d"
    sms_sender_id: str = "Jumush-ker"
    sms_base_url: str = "https://api.sms.kg/v1"
    sms_timeout: int = 30
    code_length: int = 6
    code_expiration_minutes: int = 10
    max_daily_attempts: int = 5
    
    class Config:
        env_file = ".env"
        case_sensitive = False
        extra = "ignore"  # Ignore extra fields from .env

# SMS Client Implementation
class SMSKGClient:
    """SMS.kg API client for sending verification codes"""
    
    def __init__(self, settings: SMSSettings):
        self.settings = settings
        
    async def send_verification_sms(
        self, 
        phone_number: str, 
        verification_code: str,
        transaction_id: str
    ) -> Tuple[bool, str, Optional[Dict]]:
        """Send SMS verification code"""
        
        # Multi-language message for Kyrgyz market
        message_text = (
            f"Jumush-ker тастыктоо коду: {verification_code}\n"
            f"Код подтверждения Jumush-ker: {verification_code}\n"
            f"Verification code: {verification_code}\n"
            f"Действителен {self.settings.code_expiration_minutes} мин."
        )
        
        payload = {
            "sender": self.settings.sms_sender_id,
            "recipients": [{"phone": phone_number}],
            "message": message_text,
            "transaction_id": transaction_id
        }
        
        try:
            async with httpx.AsyncClient(timeout=self.settings.sms_timeout) as client:
                logger.info(f"Sending SMS to {phone_number}")
                
                # For development/testing - simulate SMS sending
                # In production, uncomment the actual API call below
                
                # Simulated successful response for development
                import asyncio
                await asyncio.sleep(1)  # Simulate network delay
                logger.info(f"SMS simulated successfully to {phone_number}")
                return True, "SMS sent successfully", {"status": "sent", "transaction_id": transaction_id}
                
                # PRODUCTION CODE (uncomment for real SMS sending):
                # response = await client.post(
                #     f"{self.settings.sms_base_url}/sms/send",
                #     json=payload,
                #     headers={
                #         "Authorization": f"Bearer {self.settings.sms_api_key}",
                #         "Content-Type": "application/json"
                #     }
                # )
                # 
                # if response.status_code == 200:
                #     response_data = response.json()
                #     if response_data.get("status") == "success":
                #         logger.info(f"SMS sent successfully to {phone_number}")
                #         return True, "SMS sent successfully", response_data
                #     else:
                #         error_msg = response_data.get("message", "Unknown API error")
                #         return False, error_msg, response_data
                # else:
                #     return False, f"HTTP error {response.status_code}", None
                
        except Exception as e:
            logger.error(f"Error sending SMS to {phone_number}: {str(e)}")
            return False, f"Error: {str(e)}", None

# Verification Code Generator
class VerificationCodeGenerator:
    """Secure verification code generator"""
    
    def __init__(self, settings: SMSSettings):
        self.settings = settings
        self.secure_random = secrets.SystemRandom()
    
    def generate_numeric_code(self, length: int = None) -> str:
        """Generate numeric verification code"""
        if length is None:
            length = self.settings.code_length
        
        # Ensure codes don't start with 0 for better UX
        first_digit = self.secure_random.choice('123456789')
        remaining_digits = ''.join(
            self.secure_random.choices('0123456789', k=length-1)
        )
        return first_digit + remaining_digits
    
    def generate_transaction_id(self) -> str:
        """Generate unique transaction ID"""
        timestamp = str(int(datetime.utcnow().timestamp() * 1000))
        random_part = ''.join(
            self.secure_random.choices('abcdefghijklmnopqrstuvwxyz0123456789', k=8)
        )
        return f"jk_{timestamp}_{random_part}"
    
    def calculate_expiration(self) -> datetime:
        """Calculate code expiration time"""
        return datetime.utcnow() + timedelta(minutes=self.settings.code_expiration_minutes)

# Initialize FastAPI app
app = FastAPI(title="Jumush-ker API with SMS Verification", version="1.0.0")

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
sms_verifications_collection = db['sms_verifications']

# JWT settings
JWT_SECRET = "jumushker-secret-key-2025"
JWT_ALGORITHM = "HS256"

# Initialize SMS components
sms_settings = SMSSettings()
sms_client = SMSKGClient(sms_settings)
code_generator = VerificationCodeGenerator(sms_settings)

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

class SMSVerificationRequest(BaseModel):
    phone_number: str = Field(..., description="Phone number in international format")
    
    @validator('phone_number')
    def validate_phone(cls, v):
        """Validate Kyrgyz phone number format"""
        if not v.startswith('+996'):
            raise ValueError('Phone number must be a valid Kyrgyzstan number starting with +996')
        
        # Remove non-digits and check format
        digits = ''.join(filter(str.isdigit, v))
        if not (len(digits) == 12 and digits.startswith('996')):
            raise ValueError('Invalid Kyrgyzstan phone number format')
        
        return v

class SMSVerificationConfirm(BaseModel):
    phone_number: str
    verification_code: str = Field(..., min_length=4, max_length=10)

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
def normalize_phone_number(phone_number: str) -> str:
    """Normalize phone number to international format"""
    digits_only = ''.join(filter(str.isdigit, phone_number))
    
    if digits_only.startswith('996'):
        return f"+{digits_only}"
    elif digits_only.startswith('0') and len(digits_only) == 10:
        return f"+996{digits_only[1:]}"
    elif len(digits_only) == 9:
        return f"+996{digits_only}"
    else:
        return f"+{digits_only}" if not phone_number.startswith('+') else phone_number

def validate_kyrgyz_phone(phone_number: str) -> bool:
    """Validate Kyrgyzstan phone number"""
    import re
    pattern = r'^\+996[0-9]{9}$'
    
    if not re.match(pattern, phone_number):
        return False
    
    # Valid Kyrgyz mobile prefixes
    valid_prefixes = [
        '990', '991', '992', '993', '994', '995', '996', '997', '998', '999',  # Beeline
        '700', '701', '702', '703', '704', '705', '706', '707', '708', '709',  # Megacom
        '550', '551', '552', '553', '554', '555', '556', '557', '558', '559'   # O!
    ]
    
    prefix = phone_number[4:7]
    return prefix in valid_prefixes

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

# Rate limiting (simple in-memory implementation for demo)
rate_limit_cache = {}

def check_rate_limit(identifier: str, max_attempts: int, window_minutes: int) -> bool:
    """Simple rate limiting check"""
    now = datetime.utcnow()
    window_start = now - timedelta(minutes=window_minutes)
    
    if identifier not in rate_limit_cache:
        rate_limit_cache[identifier] = []
    
    # Clean old entries
    rate_limit_cache[identifier] = [
        timestamp for timestamp in rate_limit_cache[identifier]
        if timestamp > window_start
    ]
    
    # Check if within limits
    if len(rate_limit_cache[identifier]) >= max_attempts:
        return False
    
    # Add current timestamp
    rate_limit_cache[identifier].append(now)
    return True

# API Routes

@app.get("/api/health")
async def health_check():
    return {"status": "healthy", "timestamp": datetime.utcnow()}

# SMS Verification endpoints
@app.post("/api/sms/initiate")
async def initiate_sms_verification(request: SMSVerificationRequest, http_request: Request):
    """Initiate SMS verification process"""
    
    phone_number = normalize_phone_number(request.phone_number)
    
    # Validate phone number
    if not validate_kyrgyz_phone(phone_number):
        raise HTTPException(
            status_code=400,
            detail="Invalid Kyrgyzstan phone number format"
        )
    
    # Check rate limits
    ip_address = str(http_request.client.host)
    if not check_rate_limit(f"ip:{ip_address}", 10, 60):  # 10 requests per hour per IP
        raise HTTPException(
            status_code=429,
            detail="Too many requests from this IP address"
        )
    
    if not check_rate_limit(f"phone:{phone_number}", 3, 60):  # 3 requests per hour per phone
        raise HTTPException(
            status_code=429,
            detail="Too many verification requests for this phone number"
        )
    
    # Check for existing active verification
    existing = sms_verifications_collection.find_one({
        "phone_number": phone_number,
        "is_used": False,
        "is_expired": False,
        "expires_at": {"$gt": datetime.utcnow()}
    })
    
    if existing:
        # Check cooldown (2 minutes)
        if existing["created_at"] > datetime.utcnow() - timedelta(minutes=2):
            raise HTTPException(
                status_code=409,
                detail="Verification code already sent. Please wait 2 minutes before requesting another."
            )
        else:
            # Expire old verification
            sms_verifications_collection.update_one(
                {"_id": existing["_id"]},
                {"$set": {"is_expired": True}}
            )
    
    # Generate verification code and transaction ID
    verification_code = code_generator.generate_numeric_code()
    transaction_id = code_generator.generate_transaction_id()
    expires_at = code_generator.calculate_expiration()
    
    # Create verification record
    verification_doc = {
        "phone_number": phone_number,
        "verification_code": verification_code,
        "transaction_id": transaction_id,
        "is_used": False,
        "is_expired": False,
        "expires_at": expires_at,
        "created_at": datetime.utcnow(),
        "ip_address": ip_address,
        "user_agent": http_request.headers.get("user-agent"),
        "attempt_count": 0,
        "sms_sent": False
    }
    
    verification_id = sms_verifications_collection.insert_one(verification_doc).inserted_id
    
    try:
        # Send SMS
        success, message, response_data = await sms_client.send_verification_sms(
            phone_number, verification_code, transaction_id
        )
        
        # Update verification record
        sms_verifications_collection.update_one(
            {"_id": verification_id},
            {"$set": {"sms_sent": success}}
        )
        
        if success:
            logger.info(f"SMS verification initiated for {phone_number}")
            return {
                "success": True,
                "message": "Verification code sent successfully",
                "transaction_id": transaction_id,
                "expires_at": expires_at.isoformat(),
                "code_length": len(verification_code)
            }
        else:
            raise HTTPException(
                status_code=503,
                detail="Failed to send verification code. Please try again later."
            )
            
    except Exception as e:
        logger.error(f"Error in SMS verification for {phone_number}: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail="Internal server error during verification"
        )

@app.post("/api/sms/verify")
async def verify_sms_code(request: SMSVerificationConfirm, http_request: Request):
    """Verify SMS verification code"""
    
    phone_number = normalize_phone_number(request.phone_number)
    
    # Find active verification
    verification = sms_verifications_collection.find_one({
        "phone_number": phone_number,
        "is_used": False,
        "is_expired": False,
        "expires_at": {"$gt": datetime.utcnow()}
    })
    
    if not verification:
        raise HTTPException(
            status_code=404,
            detail="No active verification found for this phone number"
        )
    
    # Increment attempt counter
    attempt_count = verification.get("attempt_count", 0) + 1
    
    if attempt_count > 3:
        sms_verifications_collection.update_one(
            {"_id": verification["_id"]},
            {"$set": {"is_expired": True, "attempt_count": attempt_count}}
        )
        raise HTTPException(
            status_code=429,
            detail="Too many verification attempts. Please request a new code."
        )
    
    # Update attempt count
    sms_verifications_collection.update_one(
        {"_id": verification["_id"]},
        {"$set": {"attempt_count": attempt_count}}
    )
    
    # Verify the code
    if verification["verification_code"] == request.verification_code:
        # Mark as used
        sms_verifications_collection.update_one(
            {"_id": verification["_id"]},
            {"$set": {
                "is_used": True,
                "verified_at": datetime.utcnow()
            }}
        )
        
        # Update user verification status if user exists
        user = users_collection.find_one({"phone": phone_number})
        if user:
            users_collection.update_one(
                {"_id": user["_id"]},
                {"$set": {
                    "phone_verified": True,
                    "verified": True
                }}
            )
        
        logger.info(f"Phone number {phone_number} verified successfully")
        
        return {
            "success": True,
            "message": "Phone number verified successfully",
            "verified_at": datetime.utcnow().isoformat()
        }
    else:
        remaining_attempts = 3 - attempt_count
        return {
            "success": False,
            "message": f"Invalid verification code. {remaining_attempts} attempts remaining",
            "remaining_attempts": remaining_attempts
        }

# Authentication endpoints (updated to include SMS verification)
@app.post("/api/auth/register")
async def register(user_data: UserCreate):
    # Normalize phone number
    normalized_phone = normalize_phone_number(user_data.phone)
    
    # Validate phone format
    if not validate_kyrgyz_phone(normalized_phone):
        raise HTTPException(
            status_code=400,
            detail="Invalid Kyrgyzstan phone number format"
        )
    
    # Check if user already exists
    existing_user = users_collection.find_one({"email": user_data.email})
    if existing_user:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    existing_phone = users_collection.find_one({"phone": normalized_phone})
    if existing_phone:
        raise HTTPException(status_code=400, detail="Phone number already registered")
    
    # Create new user
    user_id = str(uuid.uuid4())
    hashed_password = hash_password(user_data.password)
    
    new_user = {
        "id": user_id,
        "email": user_data.email,
        "password": hashed_password,
        "phone": normalized_phone,
        "user_type": user_data.user_type,
        "name": user_data.name,
        "location": user_data.location,
        "created_at": datetime.utcnow(),
        "verified": False,
        "phone_verified": False,  # Requires SMS verification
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
            "user_type": user_data.user_type,
            "phone": normalized_phone,
            "phone_verified": False
        },
        "message": "Registration successful. Please verify your phone number to activate your account."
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
            "user_type": user["user_type"],
            "phone": user.get("phone"),
            "phone_verified": user.get("phone_verified", False)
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
        "phone": user.get("phone"),
        "user_type": user["user_type"],
        "location": user.get("location"),
        "phone_verified": user.get("phone_verified", False),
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

# Job endpoints (require phone verification for posting)
@app.post("/api/jobs")
async def create_job(job_data: JobCreate, token: str):
    user_id = get_current_user(token)
    user = users_collection.find_one({"id": user_id})
    
    if user["user_type"] != "poster":
        raise HTTPException(status_code=403, detail="Only job posters can create jobs")
    
    if not user.get("phone_verified", False):
        raise HTTPException(
            status_code=403, 
            detail="Phone number verification required before posting jobs"
        )
    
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

# Bidding endpoints (require phone verification)
@app.post("/api/bids")
async def create_bid(bid_data: BidCreate, token: str):
    user_id = get_current_user(token)
    user = users_collection.find_one({"id": user_id})
    
    if user["user_type"] != "doer":
        raise HTTPException(status_code=403, detail="Only job doers can place bids")
    
    if not user.get("phone_verified", False):
        raise HTTPException(
            status_code=403, 
            detail="Phone number verification required before placing bids"
        )
    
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

# Categories endpoint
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

# SMS Verification status endpoint
@app.get("/api/sms/status/{transaction_id}")
async def get_verification_status(transaction_id: str):
    """Get SMS verification status"""
    verification = sms_verifications_collection.find_one({"transaction_id": transaction_id})
    
    if not verification:
        raise HTTPException(status_code=404, detail="Verification not found")
    
    return {
        "transaction_id": transaction_id,
        "phone_number": verification["phone_number"][:8] + "****",  # Masked for privacy
        "status": "verified" if verification.get("is_used") else "pending",
        "expires_at": verification["expires_at"].isoformat(),
        "created_at": verification["created_at"].isoformat()
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)