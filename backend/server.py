from fastapi import FastAPI, APIRouter, HTTPException, Depends, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field
from typing import List, Optional
import uuid
from datetime import datetime
from enum import Enum
import jwt
from passlib.context import CryptContext


ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Create the main app without a prefix
app = FastAPI(title="Enterprise Risk Management System", version="1.0.0")

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")

# Security
security = HTTPBearer()
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
SECRET_KEY = os.environ.get("JWT_SECRET_KEY", "your-secret-key-here-change-in-production")

# Enums
class RiskCategory(str, Enum):
    STRATEGIC = "strategic"
    OPERATIONAL = "operational"
    FINANCIAL = "financial"
    COMPLIANCE = "compliance"
    TECHNOLOGY = "technology"
    REPUTATION = "reputation"

class RiskStatus(str, Enum):
    ACTIVE = "active"
    MITIGATED = "mitigated"
    CLOSED = "closed"
    MONITORING = "monitoring"

class UserRole(str, Enum):
    ADMIN = "admin"
    RISK_OWNER = "risk_owner"
    REVIEWER = "reviewer"
    READ_ONLY = "read_only"

class ActionStatus(str, Enum):
    NOT_STARTED = "not_started"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    OVERDUE = "overdue"

# Models
class User(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    email: str
    full_name: str
    role: UserRole
    is_active: bool = True
    created_at: datetime = Field(default_factory=datetime.utcnow)

class UserCreate(BaseModel):
    email: str
    password: str
    full_name: str
    role: UserRole = UserRole.READ_ONLY

class UserLogin(BaseModel):
    email: str
    password: str

class Risk(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    title: str
    description: str
    category: RiskCategory
    owner_id: str
    owner_name: str
    likelihood: int = Field(ge=1, le=5)  # 1-5 scale
    impact: int = Field(ge=1, le=5)      # 1-5 scale
    inherent_score: int = Field(default=0)  # likelihood * impact
    residual_likelihood: Optional[int] = Field(default=None, ge=1, le=5)
    residual_impact: Optional[int] = Field(default=None, ge=1, le=5)
    residual_score: Optional[int] = Field(default=None)
    status: RiskStatus = RiskStatus.ACTIVE
    tags: List[str] = []
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

class RiskCreate(BaseModel):
    title: str
    description: str
    category: RiskCategory
    owner_id: str
    owner_name: str
    likelihood: int = Field(ge=1, le=5)
    impact: int = Field(ge=1, le=5)
    residual_likelihood: Optional[int] = Field(default=None, ge=1, le=5)
    residual_impact: Optional[int] = Field(default=None, ge=1, le=5)
    tags: List[str] = []

class RiskUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    category: Optional[RiskCategory] = None
    likelihood: Optional[int] = Field(default=None, ge=1, le=5)
    impact: Optional[int] = Field(default=None, ge=1, le=5)
    residual_likelihood: Optional[int] = Field(default=None, ge=1, le=5)
    residual_impact: Optional[int] = Field(default=None, ge=1, le=5)
    status: Optional[RiskStatus] = None
    tags: Optional[List[str]] = None

class Action(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    risk_id: str
    title: str
    description: str
    owner_id: str
    owner_name: str
    due_date: datetime
    status: ActionStatus = ActionStatus.NOT_STARTED
    progress_percentage: int = Field(default=0, ge=0, le=100)
    comments: List[str] = []
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

class ActionCreate(BaseModel):
    risk_id: str
    title: str
    description: str
    owner_id: str
    owner_name: str
    due_date: datetime

class ActionUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    due_date: Optional[datetime] = None
    status: Optional[ActionStatus] = None
    progress_percentage: Optional[int] = Field(default=None, ge=0, le=100)
    
class CommentAdd(BaseModel):
    comment: str

class DashboardStats(BaseModel):
    total_risks: int
    high_risks: int
    medium_risks: int
    low_risks: int
    risks_by_category: dict
    risks_by_status: dict
    overdue_actions: int
    total_actions: int

# Helper functions
def calculate_risk_score(likelihood: int, impact: int) -> int:
    return likelihood * impact

def get_risk_level(score: int) -> str:
    if score >= 15:
        return "high"
    elif score >= 9:
        return "medium"
    else:
        return "low"

def hash_password(password: str) -> str:
    return pwd_context.hash(password)

def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)

def create_access_token(data: dict):
    to_encode = data.copy()
    return jwt.encode(to_encode, SECRET_KEY, algorithm="HS256")

def verify_token(credentials: HTTPAuthorizationCredentials = Depends(security)):
    try:
        payload = jwt.decode(credentials.credentials, SECRET_KEY, algorithms=["HS256"])
        return payload
    except jwt.PyJWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )

# Authentication routes
@api_router.post("/auth/register", response_model=User)
async def register_user(user_data: UserCreate):
    # Check if user already exists
    existing_user = await db.users.find_one({"email": user_data.email})
    if existing_user:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    # Hash password and create user
    user_dict = user_data.dict()
    hashed_password = hash_password(user_data.password)
    user_dict["password"] = hashed_password
    user_obj = User(**user_dict)
    
    # Store user with password in database
    user_dict_with_password = user_obj.dict()
    user_dict_with_password["password"] = hashed_password
    await db.users.insert_one(user_dict_with_password)
    return user_obj

@api_router.post("/auth/login")
async def login_user(login_data: UserLogin):
    user = await db.users.find_one({"email": login_data.email})
    if not user or not verify_password(login_data.password, user["password"]):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    access_token = create_access_token(data={"sub": user["email"], "user_id": user["id"]})
    return {"access_token": access_token, "token_type": "bearer", "user": User(**user)}

# Risk management routes
@api_router.post("/risks", response_model=Risk)
async def create_risk(risk_data: RiskCreate, current_user: dict = Depends(verify_token)):
    risk_dict = risk_data.dict()
    
    # Calculate inherent risk score
    risk_dict["inherent_score"] = calculate_risk_score(risk_data.likelihood, risk_data.impact)
    
    # Calculate residual risk score if provided
    if risk_data.residual_likelihood and risk_data.residual_impact:
        risk_dict["residual_score"] = calculate_risk_score(risk_data.residual_likelihood, risk_data.residual_impact)
    
    risk_obj = Risk(**risk_dict)
    await db.risks.insert_one(risk_obj.dict())
    return risk_obj

@api_router.get("/risks", response_model=List[Risk])
async def get_risks(
    category: Optional[RiskCategory] = None,
    status: Optional[RiskStatus] = None,
    owner_id: Optional[str] = None,
    current_user: dict = Depends(verify_token)
):
    query = {}
    if category:
        query["category"] = category
    if status:
        query["status"] = status
    if owner_id:
        query["owner_id"] = owner_id
    
    risks = await db.risks.find(query).sort("created_at", -1).to_list(1000)
    return [Risk(**risk) for risk in risks]

@api_router.get("/risks/{risk_id}", response_model=Risk)
async def get_risk(risk_id: str, current_user: dict = Depends(verify_token)):
    risk = await db.risks.find_one({"id": risk_id})
    if not risk:
        raise HTTPException(status_code=404, detail="Risk not found")
    return Risk(**risk)

@api_router.put("/risks/{risk_id}", response_model=Risk)
async def update_risk(risk_id: str, risk_update: RiskUpdate, current_user: dict = Depends(verify_token)):
    risk = await db.risks.find_one({"id": risk_id})
    if not risk:
        raise HTTPException(status_code=404, detail="Risk not found")
    
    update_data = {k: v for k, v in risk_update.dict().items() if v is not None}
    update_data["updated_at"] = datetime.utcnow()
    
    # Recalculate scores if likelihood or impact changed
    if "likelihood" in update_data or "impact" in update_data:
        likelihood = update_data.get("likelihood", risk["likelihood"])
        impact = update_data.get("impact", risk["impact"])
        update_data["inherent_score"] = calculate_risk_score(likelihood, impact)
    
    if "residual_likelihood" in update_data or "residual_impact" in update_data:
        residual_likelihood = update_data.get("residual_likelihood", risk.get("residual_likelihood"))
        residual_impact = update_data.get("residual_impact", risk.get("residual_impact"))
        if residual_likelihood and residual_impact:
            update_data["residual_score"] = calculate_risk_score(residual_likelihood, residual_impact)
    
    await db.risks.update_one({"id": risk_id}, {"$set": update_data})
    updated_risk = await db.risks.find_one({"id": risk_id})
    return Risk(**updated_risk)

@api_router.delete("/risks/{risk_id}")
async def delete_risk(risk_id: str, current_user: dict = Depends(verify_token)):
    result = await db.risks.delete_one({"id": risk_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Risk not found")
    
    # Also delete associated actions
    await db.actions.delete_many({"risk_id": risk_id})
    return {"message": "Risk and associated actions deleted successfully"}

# Action management routes
@api_router.post("/actions", response_model=Action)
async def create_action(action_data: ActionCreate, current_user: dict = Depends(verify_token)):
    # Verify risk exists
    risk = await db.risks.find_one({"id": action_data.risk_id})
    if not risk:
        raise HTTPException(status_code=404, detail="Risk not found")
    
    action_obj = Action(**action_data.dict())
    await db.actions.insert_one(action_obj.dict())
    return action_obj

@api_router.get("/actions", response_model=List[Action])
async def get_actions(risk_id: Optional[str] = None, current_user: dict = Depends(verify_token)):
    query = {}
    if risk_id:
        query["risk_id"] = risk_id
    
    actions = await db.actions.find(query).sort("created_at", -1).to_list(1000)
    return [Action(**action) for action in actions]

@api_router.put("/actions/{action_id}", response_model=Action)
async def update_action(action_id: str, action_update: ActionUpdate, current_user: dict = Depends(verify_token)):
    action = await db.actions.find_one({"id": action_id})
    if not action:
        raise HTTPException(status_code=404, detail="Action not found")
    
    update_data = {k: v for k, v in action_update.dict().items() if v is not None}
    update_data["updated_at"] = datetime.utcnow()
    
    await db.actions.update_one({"id": action_id}, {"$set": update_data})
    updated_action = await db.actions.find_one({"id": action_id})
    return Action(**updated_action)

@api_router.post("/actions/{action_id}/comments")
async def add_comment(action_id: str, comment_data: CommentAdd, current_user: dict = Depends(verify_token)):
    action = await db.actions.find_one({"id": action_id})
    if not action:
        raise HTTPException(status_code=404, detail="Action not found")
    
    comment = f"{datetime.utcnow().strftime('%Y-%m-%d %H:%M')} - {comment_data.comment}"
    await db.actions.update_one(
        {"id": action_id}, 
        {"$push": {"comments": comment}, "$set": {"updated_at": datetime.utcnow()}}
    )
    return {"message": "Comment added successfully"}

# Dashboard routes
@api_router.get("/dashboard/stats", response_model=DashboardStats)
async def get_dashboard_stats(current_user: dict = Depends(verify_token)):
    # Get all risks
    risks = await db.risks.find().to_list(1000)
    actions = await db.actions.find().to_list(1000)
    
    total_risks = len(risks)
    high_risks = sum(1 for r in risks if get_risk_level(r.get("inherent_score", 0)) == "high")
    medium_risks = sum(1 for r in risks if get_risk_level(r.get("inherent_score", 0)) == "medium")
    low_risks = sum(1 for r in risks if get_risk_level(r.get("inherent_score", 0)) == "low")
    
    # Risks by category
    risks_by_category = {}
    for category in RiskCategory:
        risks_by_category[category.value] = sum(1 for r in risks if r.get("category") == category.value)
    
    # Risks by status
    risks_by_status = {}
    for status in RiskStatus:
        risks_by_status[status.value] = sum(1 for r in risks if r.get("status") == status.value)
    
    # Overdue actions
    current_time = datetime.utcnow()
    overdue_actions = sum(1 for a in actions if 
                         datetime.fromisoformat(a["due_date"].replace("Z", "+00:00")) < current_time and 
                         a.get("status") != ActionStatus.COMPLETED.value)
    
    return DashboardStats(
        total_risks=total_risks,
        high_risks=high_risks,
        medium_risks=medium_risks,
        low_risks=low_risks,
        risks_by_category=risks_by_category,
        risks_by_status=risks_by_status,
        overdue_actions=overdue_actions,
        total_actions=len(actions)
    )

@api_router.get("/dashboard/heatmap")
async def get_heatmap_data(current_user: dict = Depends(verify_token)):
    risks = await db.risks.find().to_list(1000)
    
    heatmap_data = []
    for risk in risks:
        heatmap_data.append({
            "id": risk["id"],
            "title": risk["title"],
            "likelihood": risk["likelihood"],
            "impact": risk["impact"],
            "score": risk["inherent_score"],
            "level": get_risk_level(risk["inherent_score"]),
            "category": risk["category"]
        })
    
    return {"risks": heatmap_data}

# Test route
@api_router.get("/")
async def root():
    return {"message": "Enterprise Risk Management API"}

# Include the router in the main app
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()