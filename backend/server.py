from fastapi import FastAPI, APIRouter, HTTPException, Depends, status, BackgroundTasks
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.responses import StreamingResponse
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, EmailStr
from typing import List, Optional
import uuid
from datetime import datetime, timedelta
from enum import Enum
import jwt
from passlib.context import CryptContext
import asyncio
from apscheduler.schedulers.asyncio import AsyncIOScheduler
import pandas as pd
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter, A4
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, PageBreak
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from io import BytesIO
import xlsxwriter
import json


ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Create the main app without a prefix
app = FastAPI(title="Enterprise Risk Management System", version="2.0.0")

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")

# Security
security = HTTPBearer()
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
SECRET_KEY = os.environ.get("JWT_SECRET_KEY", "your-secret-key-here-change-in-production")

# Email Configuration
ENABLE_EMAIL = os.environ.get("ENABLE_EMAIL_NOTIFICATIONS", "true").lower() == "true"
SENDGRID_API_KEY = os.environ.get("SENDGRID_API_KEY")
SENDER_EMAIL = os.environ.get("SENDER_EMAIL", "noreply@yourcompany.com")

# Azure AD Configuration
ENABLE_AZURE_AD = os.environ.get("ENABLE_AZURE_AD", "false").lower() == "true"
AZURE_TENANT_ID = os.environ.get("AZURE_TENANT_ID")
AZURE_CLIENT_ID = os.environ.get("AZURE_CLIENT_ID")

# Initialize scheduler for email notifications
scheduler = AsyncIOScheduler()

# Enums
class RiskCategory(str, Enum):
    FINANCIAL = "financial"
    OPERATIONAL = "operational"
    MARKET = "market"
    COMPLIANCE_REPUTATIONAL = "compliance_reputational"
    STRATEGIC = "strategic"
    EXTERNAL = "external"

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

class NotificationType(str, Enum):
    RISK_CREATED = "risk_created"
    RISK_UPDATED = "risk_updated"
    ACTION_DUE = "action_due"
    ACTION_OVERDUE = "action_overdue"
    ACTION_COMPLETED = "action_completed"
    WEEKLY_SUMMARY = "weekly_summary"

# Email Service Class
class EmailService:
    def __init__(self):
        self.enabled = ENABLE_EMAIL
        self.sender_email = SENDER_EMAIL
        
    async def send_email(self, to_email: str, subject: str, html_content: str, text_content: str = None):
        """Mock email sending - replace with real SendGrid implementation"""
        if not self.enabled:
            logging.info(f"Email notifications disabled. Would send: {subject} to {to_email}")
            return True
            
        # Mock implementation - in production, use SendGrid
        logging.info(f"📧 MOCK EMAIL SENT:")
        logging.info(f"   To: {to_email}")
        logging.info(f"   Subject: {subject}")
        logging.info(f"   Content: {html_content[:100]}...")
        
        # Simulate email delivery delay
        await asyncio.sleep(0.1)
        return True
    
    async def send_risk_notification(self, risk: dict, notification_type: str, recipient_email: str):
        """Send risk-related notification"""
        templates = {
            "risk_created": {
                "subject": f"🚨 New Risk Created: {risk['title']}",
                "html": f"""
                <h2>New Risk Alert</h2>
                <p>A new risk has been created and assigned to you:</p>
                <ul>
                    <li><strong>Title:</strong> {risk['title']}</li>
                    <li><strong>Category:</strong> {risk['category'].title()}</li>
                    <li><strong>Risk Score:</strong> {risk['inherent_score']} ({self.get_risk_level(risk['inherent_score'])})</li>
                    <li><strong>Description:</strong> {risk['description']}</li>
                </ul>
                <p>Please review and take appropriate action.</p>
                <hr>
                <p><em>Enterprise Risk Management System</em></p>
                """
            },
            "risk_updated": {
                "subject": f"📝 Risk Updated: {risk['title']}",
                "html": f"""
                <h2>Risk Update Notification</h2>
                <p>A risk assigned to you has been updated:</p>
                <ul>
                    <li><strong>Title:</strong> {risk['title']}</li>
                    <li><strong>Category:</strong> {risk['category'].title()}</li>
                    <li><strong>Risk Score:</strong> {risk['inherent_score']} ({self.get_risk_level(risk['inherent_score'])})</li>
                    <li><strong>Status:</strong> {risk.get('status', 'active').title()}</li>
                </ul>
                <p>Please review the changes and update your mitigation strategies accordingly.</p>
                <hr>
                <p><em>Enterprise Risk Management System</em></p>
                """
            }
        }
        
        template = templates.get(notification_type)
        if template:
            await self.send_email(recipient_email, template["subject"], template["html"])
    
    async def send_action_notification(self, action: dict, risk: dict, notification_type: str, recipient_email: str):
        """Send action-related notification"""
        due_date = datetime.fromisoformat(action['due_date'].replace('Z', '+00:00')) if isinstance(action['due_date'], str) else action['due_date']
        
        templates = {
            "action_due": {
                "subject": f"⏰ Action Due Soon: {action['title']}",
                "html": f"""
                <h2>Action Due Reminder</h2>
                <p>An action assigned to you is due soon:</p>
                <ul>
                    <li><strong>Action:</strong> {action['title']}</li>
                    <li><strong>Related Risk:</strong> {risk['title']}</li>
                    <li><strong>Due Date:</strong> {due_date.strftime('%Y-%m-%d')}</li>
                    <li><strong>Progress:</strong> {action['progress_percentage']}%</li>
                    <li><strong>Status:</strong> {action['status'].replace('_', ' ').title()}</li>
                </ul>
                <p>Please complete this action to mitigate the associated risk.</p>
                <hr>
                <p><em>Enterprise Risk Management System</em></p>
                """
            },
            "action_overdue": {
                "subject": f"🚨 Action Overdue: {action['title']}",
                "html": f"""
                <h2>Overdue Action Alert</h2>
                <p style="color: red;"><strong>An action assigned to you is overdue:</strong></p>
                <ul>
                    <li><strong>Action:</strong> {action['title']}</li>
                    <li><strong>Related Risk:</strong> {risk['title']}</li>
                    <li><strong>Due Date:</strong> {due_date.strftime('%Y-%m-%d')} (OVERDUE)</li>
                    <li><strong>Progress:</strong> {action['progress_percentage']}%</li>
                </ul>
                <p>Immediate attention required to complete this action.</p>
                <hr>
                <p><em>Enterprise Risk Management System</em></p>
                """
            },
            "action_completed": {
                "subject": f"✅ Action Completed: {action['title']}",
                "html": f"""
                <h2>Action Completion Notification</h2>
                <p>An action for your risk has been completed:</p>
                <ul>
                    <li><strong>Action:</strong> {action['title']}</li>
                    <li><strong>Related Risk:</strong> {risk['title']}</li>
                    <li><strong>Completed By:</strong> {action['owner_name']}</li>
                    <li><strong>Completion Date:</strong> {datetime.utcnow().strftime('%Y-%m-%d')}</li>
                </ul>
                <p>Please review the risk mitigation status and update residual risk scores if necessary.</p>
                <hr>
                <p><em>Enterprise Risk Management System</em></p>
                """
            }
        }
        
        template = templates.get(notification_type)
        if template:
            await self.send_email(recipient_email, template["subject"], template["html"])
    
    def get_risk_level(self, score: int) -> str:
        if score >= 15:
            return "HIGH"
        elif score >= 9:
            return "MEDIUM"
        else:
            return "LOW"

# Initialize email service
email_service = EmailService()

# Azure AD Service Class
class AzureADService:
    def __init__(self):
        self.enabled = ENABLE_AZURE_AD
        self.tenant_id = AZURE_TENANT_ID
        self.client_id = AZURE_CLIENT_ID
    
    async def validate_azure_token(self, token: str) -> dict:
        """Mock Azure AD token validation - replace with real MSAL implementation"""
        if not self.enabled:
            raise HTTPException(status_code=401, detail="Azure AD authentication disabled")
        
        # Mock user data - in production, validate with Microsoft Graph
        mock_user = {
            "sub": "azure-user-123",
            "email": "john.doe@company.com",
            "name": "John Doe",
            "roles": ["risk_owner"],
            "groups": ["Risk-Managers", "Engineering-Team"]
        }
        logging.info(f"🔐 MOCK AZURE AD: Validated user {mock_user['email']}")
        return mock_user
    
    async def sync_users_from_azure(self):
        """Mock user synchronization from Azure AD"""
        if not self.enabled:
            logging.info("Azure AD sync disabled")
            return
            
        # Mock sync operation
        logging.info("🔄 MOCK AZURE AD SYNC: Syncing users from Azure AD...")
        mock_users = [
            {"azure_id": "user1", "email": "admin@company.com", "name": "Admin User", "roles": ["admin"]},
            {"azure_id": "user2", "email": "manager@company.com", "name": "Risk Manager", "roles": ["risk_owner"]},
            {"azure_id": "user3", "email": "reviewer@company.com", "name": "Risk Reviewer", "roles": ["reviewer"]}
        ]
        
        for user in mock_users:
            await db.azure_users.update_one(
                {"azure_id": user["azure_id"]},
                {"$set": {**user, "last_sync": datetime.utcnow()}},
                upsert=True
            )
        
        logging.info(f"🔄 MOCK AZURE AD SYNC: Synced {len(mock_users)} users")

# Initialize Azure AD service
azure_service = AzureADService()

# Models
class User(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    email: str
    full_name: str
    role: UserRole
    is_active: bool = True
    azure_id: Optional[str] = None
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
    owner_email: str  # Added for notifications
    likelihood: float = Field(ge=0.1, le=100.0)  # Percentage (0.1% to 100%)
    impact: float = Field(ge=0.0)  # Business value (customizable by category)
    impact_unit: str = Field(default="score")  # Unit for impact measurement
    inherent_score: float = Field(default=0.0)  # likelihood * impact_normalized
    residual_likelihood: Optional[float] = Field(default=None, ge=0.1, le=100.0)  # Percentage
    residual_impact: Optional[float] = Field(default=None, ge=0.0)
    residual_score: Optional[float] = Field(default=None)
    status: RiskStatus = RiskStatus.ACTIVE
    tags: List[str] = []
    # New fields for enhanced risk management
    strategic_goals: Optional[str] = Field(default=None)  # Customizable strategic goals
    control_description: Optional[str] = Field(default=None)  # Description of controls in place
    opportunity_description: Optional[str] = Field(default=None)  # Description of related opportunities
    opportunity_impact: Optional[float] = Field(default=None, ge=0.0)  # Potential positive impact
    opportunity_likelihood: Optional[float] = Field(default=None, ge=0.1, le=100.0)  # Percentage for opportunity
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

class RiskCreate(BaseModel):
    title: str
    description: str
    category: RiskCategory
    owner_id: str
    owner_name: str
    owner_email: str
    likelihood: float = Field(ge=0.1, le=100.0)  # Percentage (0.1% to 100%)
    impact: float = Field(ge=0.0)  # Business value
    impact_unit: str = Field(default="score")  # Unit for impact
    residual_likelihood: Optional[float] = Field(default=None, ge=0.1, le=100.0)  # Percentage
    residual_impact: Optional[float] = Field(default=None, ge=0.0)
    tags: List[str] = []
    # New fields for enhanced risk management
    strategic_goals: Optional[str] = Field(default=None)
    control_description: Optional[str] = Field(default=None)
    opportunity_description: Optional[str] = Field(default=None)
    opportunity_impact: Optional[float] = Field(default=None, ge=0.0)
    opportunity_likelihood: Optional[float] = Field(default=None, ge=0.1, le=100.0)

class RiskUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    category: Optional[RiskCategory] = None
    likelihood: Optional[float] = Field(default=None, ge=0.1, le=100.0)  # Percentage
    impact: Optional[float] = Field(default=None, ge=0.0)  # Business value
    impact_unit: Optional[str] = None
    residual_likelihood: Optional[float] = Field(default=None, ge=0.1, le=100.0)  # Percentage
    residual_impact: Optional[float] = Field(default=None, ge=0.0)
    status: Optional[RiskStatus] = None
    tags: Optional[List[str]] = None
    # New fields for enhanced risk management
    strategic_goals: Optional[str] = None
    control_description: Optional[str] = None
    opportunity_description: Optional[str] = None
    opportunity_impact: Optional[float] = Field(default=None, ge=0.0)
    opportunity_likelihood: Optional[float] = Field(default=None, ge=0.1, le=100.0)

class Action(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    risk_id: str
    title: str
    description: str
    owner_id: str
    owner_name: str
    owner_email: str  # Added for notifications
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
    owner_email: str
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

class NotificationSettings(BaseModel):
    email_notifications: bool = True
    risk_alerts: bool = True
    action_reminders: bool = True
    weekly_summary: bool = True

class EmailTestRequest(BaseModel):
    recipient_email: EmailStr
    notification_type: NotificationType = NotificationType.RISK_CREATED

# Helper functions
def calculate_risk_score(likelihood: float, impact: float, impact_unit: str = "score") -> float:
    """Calculate risk score as impact * (likelihood/100) - likelihood as percentage converted to decimal"""
    return impact * (likelihood / 100)

def get_risk_level(score: float) -> str:
    """Determine risk level based on normalized score (0-25 scale)"""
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

# Background task functions
async def send_daily_reminders():
    """Send daily reminders for actions due soon"""
    logging.info("📅 Running daily reminder job...")
    
    # Find actions due in next 3 days
    three_days_from_now = datetime.utcnow() + timedelta(days=3)
    actions = await db.actions.find({
        "due_date": {"$lte": three_days_from_now},
        "status": {"$ne": ActionStatus.COMPLETED.value}
    }).to_list(100)
    
    for action in actions:
        # Get related risk and risk owner
        risk = await db.risks.find_one({"id": action["risk_id"]})
        if risk and action.get("owner_email"):
            due_date = action["due_date"] if isinstance(action["due_date"], datetime) else datetime.fromisoformat(action["due_date"].replace('Z', '+00:00'))
            
            if due_date < datetime.utcnow():
                # Overdue
                await email_service.send_action_notification(action, risk, "action_overdue", action["owner_email"])
            else:
                # Due soon
                await email_service.send_action_notification(action, risk, "action_due", action["owner_email"])

async def sync_azure_users():
    """Sync users from Azure AD"""
    await azure_service.sync_users_from_azure()

# Authentication routes
@api_router.post("/auth/register", response_model=User)
async def register_user(user_data: UserCreate, background_tasks: BackgroundTasks):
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

@api_router.post("/auth/azure-login")
async def azure_login(azure_token: str):
    """Login with Azure AD token"""
    try:
        azure_user = await azure_service.validate_azure_token(azure_token)
        
        # Find or create user from Azure data
        user = await db.users.find_one({"email": azure_user["email"]})
        if not user:
            user_data = {
                "id": str(uuid.uuid4()),
                "email": azure_user["email"],
                "full_name": azure_user["name"],
                "role": azure_user["roles"][0] if azure_user["roles"] else "read_only",
                "azure_id": azure_user["sub"],
                "is_active": True,
                "created_at": datetime.utcnow()
            }
            await db.users.insert_one(user_data)
            user = user_data
        
        access_token = create_access_token(data={"sub": user["email"], "user_id": user["id"]})
        return {"access_token": access_token, "token_type": "bearer", "user": User(**user)}
    
    except Exception as e:
        raise HTTPException(status_code=401, detail=f"Azure AD authentication failed: {str(e)}")

# Risk management routes
@api_router.post("/risks", response_model=Risk)
async def create_risk(risk_data: RiskCreate, background_tasks: BackgroundTasks, current_user: dict = Depends(verify_token)):
    risk_dict = risk_data.dict()
    
    # Calculate inherent risk score
    risk_dict["inherent_score"] = calculate_risk_score(risk_data.likelihood, risk_data.impact, risk_data.impact_unit)
    
    # Calculate residual risk score if provided
    if risk_data.residual_likelihood and risk_data.residual_impact:
        risk_dict["residual_score"] = calculate_risk_score(risk_data.residual_likelihood, risk_data.residual_impact, risk_data.impact_unit)
    
    risk_obj = Risk(**risk_dict)
    await db.risks.insert_one(risk_obj.dict())
    
    # Send notification to risk owner
    if risk_data.owner_email:
        background_tasks.add_task(
            email_service.send_risk_notification,
            risk_obj.dict(),
            "risk_created",
            risk_data.owner_email
        )
    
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

@api_router.get("/risks-with-appetite-status")
async def get_risks_with_appetite_status(
    category: Optional[RiskCategory] = None,
    status: Optional[RiskStatus] = None,
    owner_id: Optional[str] = None,
    current_user: dict = Depends(verify_token)
):
    """Get all risks with their risk appetite status"""
    query = {}
    if category:
        query["category"] = category
    if status:
        query["status"] = status
    if owner_id:
        query["owner_id"] = owner_id
    
    risks = await db.risks.find(query).sort("created_at", -1).to_list(1000)
    
    # Add appetite status to each risk
    risks_with_status = []
    for risk in risks:
        risk_obj = Risk(**risk)
        
        # Calculate inherent appetite status
        inherent_appetite_status = calculate_risk_appetite_status(
            risk_obj.inherent_score, 
            risk_obj.category
        )
        
        # Calculate residual appetite status if residual score exists
        residual_appetite_status = None
        if risk_obj.residual_score:
            residual_appetite_status = calculate_risk_appetite_status(
                risk_obj.residual_score,
                risk_obj.category
            )
        
        # Prepare response with appetite status
        risk_data = risk_obj.dict()
        risk_data["inherent_appetite_status"] = inherent_appetite_status
        risk_data["residual_appetite_status"] = residual_appetite_status
        
        risks_with_status.append(risk_data)
    
    return {"risks": risks_with_status}

@api_router.get("/risks/{risk_id}", response_model=Risk)
async def get_risk(risk_id: str, current_user: dict = Depends(verify_token)):
    risk = await db.risks.find_one({"id": risk_id})
    if not risk:
        raise HTTPException(status_code=404, detail="Risk not found")
    return Risk(**risk)

@api_router.put("/risks/{risk_id}", response_model=Risk)
async def update_risk(risk_id: str, risk_update: RiskUpdate, background_tasks: BackgroundTasks, current_user: dict = Depends(verify_token)):
    risk = await db.risks.find_one({"id": risk_id})
    if not risk:
        raise HTTPException(status_code=404, detail="Risk not found")
    
    update_data = {k: v for k, v in risk_update.dict().items() if v is not None}
    update_data["updated_at"] = datetime.utcnow()
    
    # Recalculate scores if likelihood or impact changed
    if "likelihood" in update_data or "impact" in update_data or "impact_unit" in update_data:
        likelihood = update_data.get("likelihood", risk["likelihood"])
        impact = update_data.get("impact", risk["impact"])
        impact_unit = update_data.get("impact_unit", risk.get("impact_unit", "score"))
        update_data["inherent_score"] = calculate_risk_score(float(likelihood), float(impact), impact_unit)
    
    if "residual_likelihood" in update_data or "residual_impact" in update_data:
        residual_likelihood = update_data.get("residual_likelihood", risk.get("residual_likelihood"))
        residual_impact = update_data.get("residual_impact", risk.get("residual_impact"))
        impact_unit = update_data.get("impact_unit", risk.get("impact_unit", "score"))
        if residual_likelihood and residual_impact:
            update_data["residual_score"] = calculate_risk_score(float(residual_likelihood), float(residual_impact), impact_unit)
    
    await db.risks.update_one({"id": risk_id}, {"$set": update_data})
    updated_risk = await db.risks.find_one({"id": risk_id})
    
    # Send notification to risk owner
    if updated_risk.get("owner_email"):
        background_tasks.add_task(
            email_service.send_risk_notification,
            updated_risk,
            "risk_updated",
            updated_risk["owner_email"]
        )
    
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
async def update_action(action_id: str, action_update: ActionUpdate, background_tasks: BackgroundTasks, current_user: dict = Depends(verify_token)):
    action = await db.actions.find_one({"id": action_id})
    if not action:
        raise HTTPException(status_code=404, detail="Action not found")
    
    update_data = {k: v for k, v in action_update.dict().items() if v is not None}
    update_data["updated_at"] = datetime.utcnow()
    
    # Check if action was completed
    if update_data.get("status") == ActionStatus.COMPLETED.value and action["status"] != ActionStatus.COMPLETED.value:
        # Get related risk and send completion notification
        risk = await db.risks.find_one({"id": action["risk_id"]})
        if risk and risk.get("owner_email"):
            background_tasks.add_task(
                email_service.send_action_notification,
                {**action, **update_data},
                risk,
                "action_completed",
                risk["owner_email"]
            )
    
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

# Notification routes
@api_router.post("/notifications/test-email")
async def test_email_notification(request: EmailTestRequest, background_tasks: BackgroundTasks, current_user: dict = Depends(verify_token)):
    """Test email notification functionality"""
    
    # Create mock data based on notification type
    if request.notification_type == NotificationType.RISK_CREATED:
        mock_risk = {
            "title": "Test Risk - Data Security Breach",
            "category": "technology",
            "inherent_score": 20,
            "description": "This is a test risk for email notification functionality."
        }
        background_tasks.add_task(
            email_service.send_risk_notification,
            mock_risk,
            "risk_created",
            request.recipient_email
        )
    elif request.notification_type == NotificationType.ACTION_DUE:
        mock_action = {
            "title": "Test Action - Implement Security Controls",
            "due_date": datetime.utcnow() + timedelta(days=2),
            "progress_percentage": 25,
            "status": "in_progress"
        }
        mock_risk = {
            "title": "Test Risk - Data Security Breach"
        }
        background_tasks.add_task(
            email_service.send_action_notification,
            mock_action,
            mock_risk,
            "action_due",
            request.recipient_email
        )
    
    return {"message": f"Test {request.notification_type} email queued for {request.recipient_email}"}

@api_router.get("/notifications/settings")
async def get_notification_settings(current_user: dict = Depends(verify_token)):
    """Get user notification settings"""
    user_id = current_user["user_id"]
    settings = await db.notification_settings.find_one({"user_id": user_id})
    
    if not settings:
        default_settings = NotificationSettings()
        settings_dict = default_settings.dict()
        settings_dict["user_id"] = user_id
        await db.notification_settings.insert_one(settings_dict)
        return default_settings
    
    return NotificationSettings(**settings)

@api_router.put("/notifications/settings")
async def update_notification_settings(settings: NotificationSettings, current_user: dict = Depends(verify_token)):
    """Update user notification settings"""
    user_id = current_user["user_id"]
    settings_dict = settings.dict()
    settings_dict["user_id"] = user_id
    settings_dict["updated_at"] = datetime.utcnow()
    
    await db.notification_settings.update_one(
        {"user_id": user_id},
        {"$set": settings_dict},
        upsert=True
    )
    
    return {"message": "Notification settings updated successfully"}

# Azure AD routes
@api_router.get("/azure/users")
async def get_azure_users(current_user: dict = Depends(verify_token)):
    """Get synchronized Azure AD users"""
    if not ENABLE_AZURE_AD:
        raise HTTPException(status_code=400, detail="Azure AD integration not enabled")
    
    users = await db.azure_users.find().to_list(100)
    return {"users": users, "last_sync": datetime.utcnow()}

@api_router.post("/azure/sync")
async def trigger_azure_sync(background_tasks: BackgroundTasks, current_user: dict = Depends(verify_token)):
    """Manually trigger Azure AD user sync"""
    if not ENABLE_AZURE_AD:
        raise HTTPException(status_code=400, detail="Azure AD integration not enabled")
    
    background_tasks.add_task(sync_azure_users)
    return {"message": "Azure AD sync triggered"}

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
                         isinstance(a["due_date"], datetime) and a["due_date"] < current_time and 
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
        # Inherent risk data
        inherent_data = {
            "id": risk["id"],
            "title": risk["title"],
            "likelihood": risk["likelihood"],
            "impact": risk["impact"],
            "score": risk["inherent_score"],
            "level": get_risk_level(risk["inherent_score"]),
            "category": risk["category"],
            "type": "inherent"
        }
        heatmap_data.append(inherent_data)
        
        # Residual risk data (if available)
        if risk.get("residual_likelihood") and risk.get("residual_impact") and risk.get("residual_score"):
            residual_data = {
                "id": risk["id"] + "_residual",
                "original_id": risk["id"],
                "title": risk["title"] + " (Residual)",
                "likelihood": risk["residual_likelihood"],
                "impact": risk["residual_impact"],
                "score": risk["residual_score"],
                "level": get_risk_level(risk["residual_score"]),
                "category": risk["category"],
                "type": "residual"
            }
            heatmap_data.append(residual_data)
    
    return {"risks": heatmap_data}

# System status route
@api_router.get("/system/status")
async def get_system_status():
    """Get system status and configuration"""
    return {
        "status": "operational",
        "features": {
            "email_notifications": ENABLE_EMAIL,
            "azure_ad_integration": ENABLE_AZURE_AD
        },
        "version": "2.0.0",
        "timestamp": datetime.utcnow()
    }

# Risk Appetite and Category Configuration routes
@api_router.get("/categories/impact-units")
async def get_category_impact_units(current_user: dict = Depends(verify_token)):
    """Get impact units and example values for each risk category"""
    category_config = {
        "financial": {
            "primary_units": [
                {"unit": "%", "label": "Percentage (%)", "example": "15.5", "description": "Return on Equity, Cost ratios"},
                {"unit": "amount", "label": "Dollar Amount ($)", "example": "500000", "description": "Revenue loss, Cost impact"},
                {"unit": "basis points", "label": "Basis Points", "example": "75", "description": "Cost of Risk, Margin impact"}
            ],
            "default_unit": "%"
        },
        "operational": {
            "primary_units": [
                {"unit": "%", "label": "Percentage (%)", "example": "99.5", "description": "System uptime, Process efficiency"},
                {"unit": "days", "label": "Days", "example": "3.5", "description": "Downtime, Recovery time"},
                {"unit": "count", "label": "Count", "example": "12", "description": "Error count, Incident count"}
            ],
            "default_unit": "%"
        },
        "market": {
            "primary_units": [
                {"unit": "%", "label": "Market Share (%)", "example": "22.5", "description": "Market position, Revenue volatility"},
                {"unit": "amount", "label": "Revenue Impact ($)", "example": "750000", "description": "Market loss, Competitive impact"},
                {"unit": "days", "label": "Time to Market (Days)", "example": "45", "description": "Delay impact, Response time"}
            ],
            "default_unit": "%"
        },
        "compliance_reputational": {
            "primary_units": [
                {"unit": "count", "label": "Violation Count", "example": "2", "description": "Regulatory violations, Compliance breaches"},
                {"unit": "per 1000", "label": "Per 1000 Customers", "example": "4.5", "description": "Customer complaints, Incidents"},
                {"unit": "score", "label": "Reputation Score", "example": "78", "description": "Brand score, Trust index"}
            ],
            "default_unit": "count"
        },
        "strategic": {
            "primary_units": [
                {"unit": "%", "label": "Success Rate (%)", "example": "75", "description": "Initiative success, Goal achievement"},
                {"unit": "% of revenue", "label": "% of Revenue", "example": "12", "description": "Investment impact, Resource allocation"},
                {"unit": "score", "label": "Strategic Score", "example": "4.2", "description": "Objective progress, KPI impact"}
            ],
            "default_unit": "%"
        },
        "external": {
            "primary_units": [
                {"unit": "days per year", "label": "Days per Year", "example": "4", "description": "Supply chain disruption, Environmental impact"},
                {"unit": "score", "label": "ESG Score", "example": "78", "description": "Environmental score, Social impact"},
                {"unit": "%", "label": "Percentage (%)", "example": "15.5", "description": "External dependency, Exposure level"}
            ],
            "default_unit": "days per year"
        }
    }
    
    return {"category_impact_units": category_config}

@api_router.get("/risk-appetite/kri-thresholds")
async def get_kri_thresholds(current_user: dict = Depends(verify_token)):
    """Get KRI thresholds for risk appetite assessment"""
    # This would typically come from a database, but for now we'll use the same structure as frontend
    kri_thresholds = {
        "financial": {
            "statement": "We have a moderate appetite for financial risks that support strategic growth while maintaining financial stability and regulatory capital requirements.",
            "score_thresholds": {"low": 9, "medium": 15, "high": 25},
            "kris": [
                {"id": 1, "name": "Return on Equity (ROE)", "target": 15, "unit": "%", "threshold_green": 15, "threshold_amber": 10, "threshold_red": 5},
                {"id": 2, "name": "Cost of Risk", "target": 50, "unit": "basis points", "threshold_green": 50, "threshold_amber": 75, "threshold_red": 100}
            ]
        },
        "operational": {
            "statement": "We maintain a low appetite for operational risks that could impact service delivery, data security, or regulatory compliance.",
            "score_thresholds": {"low": 6, "medium": 10, "high": 16},
            "kris": [
                {"id": 1, "name": "System Uptime", "target": 99.9, "unit": "%", "threshold_green": 99.5, "threshold_amber": 99.0, "threshold_red": 98.0},
                {"id": 2, "name": "Process Error Rate", "target": 0.1, "unit": "%", "threshold_green": 0.1, "threshold_amber": 0.2, "threshold_red": 0.5}
            ]
        },
        "market": {
            "statement": "We accept moderate market risk exposure in line with our diversification strategy and market position.",
            "score_thresholds": {"low": 8, "medium": 14, "high": 22},
            "kris": [
                {"id": 1, "name": "Market Share", "target": 25, "unit": "%", "threshold_green": 25, "threshold_amber": 20, "threshold_red": 15},
                {"id": 2, "name": "Revenue Volatility", "target": 10, "unit": "%", "threshold_green": 10, "threshold_amber": 15, "threshold_red": 20}
            ]
        },
        "compliance_reputational": {
            "statement": "We have zero tolerance for compliance violations and maintain strict controls to protect our reputation and regulatory standing.",
            "score_thresholds": {"low": 5, "medium": 8, "high": 12},
            "kris": [
                {"id": 1, "name": "Compliance Violations", "target": 0, "unit": "count", "threshold_green": 0, "threshold_amber": 1, "threshold_red": 3},
                {"id": 2, "name": "Customer Complaints", "target": 2, "unit": "per 1000", "threshold_green": 2, "threshold_amber": 5, "threshold_red": 10}
            ]
        },
        "strategic": {
            "statement": "We accept measured strategic risks that align with our long-term objectives and enhance competitive positioning.",
            "score_thresholds": {"low": 7, "medium": 12, "high": 18},
            "kris": [
                {"id": 1, "name": "Strategic Initiative Success Rate", "target": 80, "unit": "%", "threshold_green": 80, "threshold_amber": 65, "threshold_red": 50},
                {"id": 2, "name": "Innovation Investment", "target": 15, "unit": "% of revenue", "threshold_green": 15, "threshold_amber": 10, "threshold_red": 5}
            ]
        },
        "external": {
            "statement": "We monitor and manage external risks while maintaining resilience against factors beyond our direct control.",
            "score_thresholds": {"low": 6, "medium": 11, "high": 17},
            "kris": [
                {"id": 1, "name": "Supply Chain Disruption", "target": 2, "unit": "days per year", "threshold_green": 2, "threshold_amber": 5, "threshold_red": 10},
                {"id": 2, "name": "ESG Rating", "target": 85, "unit": "score", "threshold_green": 85, "threshold_amber": 70, "threshold_red": 50}
            ]
        }
    }
    
    return {"kri_thresholds": kri_thresholds}

def calculate_risk_appetite_status(risk_score: float, risk_category: str) -> dict:
    """Calculate risk appetite status based on risk score and category thresholds"""
    # Define score thresholds for each category
    thresholds = {
        "financial": {"low": 9, "medium": 15, "high": 25},
        "operational": {"low": 6, "medium": 10, "high": 16},
        "market": {"low": 8, "medium": 14, "high": 22},
        "compliance_reputational": {"low": 5, "medium": 8, "high": 12},
        "strategic": {"low": 7, "medium": 12, "high": 18},
        "external": {"low": 6, "medium": 11, "high": 17}
    }
    
    category_thresholds = thresholds.get(risk_category, {"low": 8, "medium": 15, "high": 25})
    
    if risk_score <= category_thresholds["low"]:
        return {
            "status": "on_target",
            "label": "On Target",
            "color": "green",
            "description": "Risk level is within acceptable target range"
        }
    elif risk_score <= category_thresholds["medium"]:
        return {
            "status": "within_tolerance", 
            "label": "Within Tolerance",
            "color": "amber",
            "description": "Risk level is within tolerance but requires monitoring"
        }
    elif risk_score <= category_thresholds["high"]:
        return {
            "status": "out_of_tolerance",
            "label": "Out of Tolerance", 
            "color": "red",
            "description": "Risk level exceeds tolerance and requires immediate action"
        }
    else:
        return {
            "status": "critical",
            "label": "Critical",
            "color": "red",
            "description": "Risk level is critically high and requires urgent intervention"
        }

# Test route
@api_router.get("/")
async def root():
    return {"message": "Enterprise Risk Management API v2.0", "features": ["Email Notifications", "Azure AD Integration", "KRI-Linked Impact Units"]}

# Reporting endpoints
@api_router.get("/reports/pdf")
async def generate_pdf_report(
    category: Optional[RiskCategory] = None,
    status: Optional[RiskStatus] = None,
    current_user: dict = Depends(verify_token)
):
    """Generate PDF report of risks"""
    try:
        # Get risks with appetite status
        query = {}
        if category:
            query["category"] = category
        if status:
            query["status"] = status
        
        risks = await db.risks.find(query).sort("created_at", -1).to_list(1000)
        
        # Add appetite status to each risk
        risks_with_status = []
        for risk in risks:
            risk_obj = Risk(**risk)
            inherent_appetite_status = calculate_risk_appetite_status(
                risk_obj.inherent_score, 
                risk_obj.category
            )
            residual_appetite_status = None
            if risk_obj.residual_score:
                residual_appetite_status = calculate_risk_appetite_status(
                    risk_obj.residual_score,
                    risk_obj.category
                )
            
            risk_data = risk_obj.dict()
            risk_data["inherent_appetite_status"] = inherent_appetite_status
            risk_data["residual_appetite_status"] = residual_appetite_status
            risks_with_status.append(risk_data)
        
        # Generate PDF
        buffer = BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=72, leftMargin=72, 
                               topMargin=72, bottomMargin=18)
        
        # Container for the 'Flowable' objects
        elements = []
        
        # Define styles
        styles = getSampleStyleSheet()
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=18,
            spaceAfter=30,
            alignment=TA_CENTER
        )
        
        # Add title
        title = Paragraph("Risk Register Report", title_style)
        elements.append(title)
        elements.append(Spacer(1, 20))
        
        # Add metadata
        metadata = [
            f"Generated on: {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')} UTC",
            f"Total Risks: {len(risks_with_status)}",
            f"Generated by: {current_user.get('full_name', 'System')}"
        ]
        
        for meta in metadata:
            elements.append(Paragraph(meta, styles['Normal']))
        elements.append(Spacer(1, 20))
        
        # Create table data
        data = [['Risk Title', 'Category', 'Owner', 'Inherent Score', 'Appetite Status', 'Risk Level', 'Status']]
        
        for risk in risks_with_status:
            appetite_status = risk.get('inherent_appetite_status', {}).get('label', 'N/A')
            risk_level = get_risk_level(risk['inherent_score'])
            
            row = [
                risk['title'][:40] + ('...' if len(risk['title']) > 40 else ''),
                risk['category'].replace('_', ' ').title(),
                risk['owner_name'],
                f"{risk['inherent_score']:.1f}",
                appetite_status,
                risk_level,
                risk['status'].replace('_', ' ').title()
            ]
            data.append(row)
        
        # Create table
        table = Table(data, repeatRows=1)
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 8),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('FONTSIZE', (0, 1), (-1, -1), 7),
            ('GRID', (0, 0), (-1, -1), 1, colors.black)
        ]))
        
        elements.append(table)
        
        # Build PDF
        doc.build(elements)
        buffer.seek(0)
        
        # Return PDF file
        return StreamingResponse(
            BytesIO(buffer.read()),
            media_type="application/pdf",
            headers={"Content-Disposition": "attachment; filename=risk_register_report.pdf"}
        )
        
    except Exception as e:
        logger.error(f"Error generating PDF report: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error generating PDF report: {str(e)}")

@api_router.get("/reports/excel")
async def generate_excel_report(
    category: Optional[RiskCategory] = None,
    status: Optional[RiskStatus] = None,
    current_user: dict = Depends(verify_token)
):
    """Generate Excel report of risks"""
    try:
        # Get risks with appetite status
        query = {}
        if category:
            query["category"] = category
        if status:
            query["status"] = status
        
        risks = await db.risks.find(query).sort("created_at", -1).to_list(1000)
        
        # Add appetite status to each risk
        risks_with_status = []
        for risk in risks:
            risk_obj = Risk(**risk)
            inherent_appetite_status = calculate_risk_appetite_status(
                risk_obj.inherent_score, 
                risk_obj.category
            )
            residual_appetite_status = None
            if risk_obj.residual_score:
                residual_appetite_status = calculate_risk_appetite_status(
                    risk_obj.residual_score,
                    risk_obj.category
                )
            
            risk_data = risk_obj.dict()
            risk_data["inherent_appetite_status"] = inherent_appetite_status
            risk_data["residual_appetite_status"] = residual_appetite_status
            risks_with_status.append(risk_data)
        
        # Create Excel file in memory
        buffer = BytesIO()
        workbook = xlsxwriter.Workbook(buffer, {'in_memory': True})
        
        # Create worksheets
        summary_ws = workbook.add_worksheet('Summary')
        risks_ws = workbook.add_worksheet('Risk Details')
        
        # Define formats
        header_format = workbook.add_format({
            'bold': True,
            'bg_color': '#366092',
            'font_color': 'white',
            'border': 1
        })
        
        cell_format = workbook.add_format({'border': 1})
        
        green_format = workbook.add_format({'bg_color': '#90EE90', 'border': 1})
        amber_format = workbook.add_format({'bg_color': '#FFFF00', 'border': 1})
        red_format = workbook.add_format({'bg_color': '#FFB6C1', 'border': 1})
        
        # Summary sheet
        summary_ws.write('A1', 'Risk Register Summary', header_format)
        summary_ws.write('A3', f'Generated on: {datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")} UTC', cell_format)
        summary_ws.write('A4', f'Total Risks: {len(risks_with_status)}', cell_format)
        summary_ws.write('A5', f'Generated by: {current_user.get("full_name", "System")}', cell_format)
        
        # Risk details sheet headers
        headers = [
            'Risk ID', 'Title', 'Description', 'Category', 'Owner Name', 'Owner Email',
            'Likelihood (%)', 'Impact', 'Impact Unit', 'Inherent Score', 'Inherent Risk Level',
            'Residual Likelihood (%)', 'Residual Impact', 'Residual Score', 'Residual Risk Level',
            'Appetite Status', 'Risk Status', 'Strategic Goals', 'Control Description',
            'Opportunity Description', 'Opportunity Impact', 'Opportunity Likelihood (%)',
            'Tags', 'Created At', 'Updated At'
        ]
        
        # Write headers
        for col, header in enumerate(headers):
            risks_ws.write(0, col, header, header_format)
        
        # Write risk data
        for row, risk in enumerate(risks_with_status, 1):
            appetite_status = risk.get('inherent_appetite_status', {})
            residual_appetite_status = risk.get('residual_appetite_status', {})
            
            # Determine cell format based on appetite status
            appetite_color = appetite_status.get('color', 'white')
            if appetite_color == 'green':
                status_format = green_format
            elif appetite_color == 'amber':
                status_format = amber_format
            else:
                status_format = red_format
            
            row_data = [
                risk.get('id', ''),
                risk.get('title', ''),
                risk.get('description', ''),
                risk.get('category', '').replace('_', ' ').title(),
                risk.get('owner_name', ''),
                risk.get('owner_email', ''),
                risk.get('likelihood', 0),
                risk.get('impact', 0),
                risk.get('impact_unit', ''),
                risk.get('inherent_score', 0),
                get_risk_level(risk.get('inherent_score', 0)),
                risk.get('residual_likelihood', ''),
                risk.get('residual_impact', ''),
                risk.get('residual_score', ''),
                get_risk_level(risk.get('residual_score', 0)) if risk.get('residual_score') else '',
                appetite_status.get('label', 'N/A'),
                risk.get('status', '').replace('_', ' ').title(),
                risk.get('strategic_goals', ''),
                risk.get('control_description', ''),
                risk.get('opportunity_description', ''),
                risk.get('opportunity_impact', ''),
                risk.get('opportunity_likelihood', ''),
                ', '.join(risk.get('tags', [])),
                risk.get('created_at', ''),
                risk.get('updated_at', '')
            ]
            
            for col, value in enumerate(row_data):
                if col == 15:  # Appetite Status column
                    risks_ws.write(row, col, value, status_format)
                else:
                    risks_ws.write(row, col, value, cell_format)
        
        # Auto-adjust column widths
        for col in range(len(headers)):
            risks_ws.set_column(col, col, 15)
        
        # Close workbook
        workbook.close()
        buffer.seek(0)
        
        # Return Excel file
        return StreamingResponse(
            BytesIO(buffer.read()),
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": "attachment; filename=risk_register_report.xlsx"}
        )
        
    except Exception as e:
        logger.error(f"Error generating Excel report: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error generating Excel report: {str(e)}")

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

# Reporting endpoints
@api_router.get("/reports/pdf")
async def generate_pdf_report(
    category: Optional[RiskCategory] = None,
    status: Optional[RiskStatus] = None,
    current_user: dict = Depends(verify_token)
):
    """Generate PDF report of risks"""
    try:
        # Get risks with appetite status
        query = {}
        if category:
            query["category"] = category
        if status:
            query["status"] = status
        
        risks = await db.risks.find(query).sort("created_at", -1).to_list(1000)
        
        # Add appetite status to each risk
        risks_with_status = []
        for risk in risks:
            risk_obj = Risk(**risk)
            inherent_appetite_status = calculate_risk_appetite_status(
                risk_obj.inherent_score, 
                risk_obj.category
            )
            residual_appetite_status = None
            if risk_obj.residual_score:
                residual_appetite_status = calculate_risk_appetite_status(
                    risk_obj.residual_score,
                    risk_obj.category
                )
            
            risk_data = risk_obj.dict()
            risk_data["inherent_appetite_status"] = inherent_appetite_status
            risk_data["residual_appetite_status"] = residual_appetite_status
            risks_with_status.append(risk_data)
        
        # Generate PDF
        buffer = BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=72, leftMargin=72, 
                               topMargin=72, bottomMargin=18)
        
        # Container for the 'Flowable' objects
        elements = []
        
        # Define styles
        styles = getSampleStyleSheet()
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=18,
            spaceAfter=30,
            alignment=TA_CENTER
        )
        
        # Add title
        title = Paragraph("Risk Register Report", title_style)
        elements.append(title)
        elements.append(Spacer(1, 20))
        
        # Add metadata
        metadata = [
            f"Generated on: {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')} UTC",
            f"Total Risks: {len(risks_with_status)}",
            f"Generated by: {current_user.get('full_name', 'System')}"
        ]
        
        for meta in metadata:
            elements.append(Paragraph(meta, styles['Normal']))
        elements.append(Spacer(1, 20))
        
        # Create table data
        data = [['Risk Title', 'Category', 'Owner', 'Inherent Score', 'Appetite Status', 'Risk Level', 'Status']]
        
        for risk in risks_with_status:
            appetite_status = risk.get('inherent_appetite_status', {}).get('label', 'N/A')
            risk_level = get_risk_level(risk['inherent_score'])
            
            row = [
                risk['title'][:40] + ('...' if len(risk['title']) > 40 else ''),
                risk['category'].replace('_', ' ').title(),
                risk['owner_name'],
                f"{risk['inherent_score']:.1f}",
                appetite_status,
                risk_level,
                risk['status'].replace('_', ' ').title()
            ]
            data.append(row)
        
        # Create table
        table = Table(data, repeatRows=1)
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 8),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('FONTSIZE', (0, 1), (-1, -1), 7),
            ('GRID', (0, 0), (-1, -1), 1, colors.black)
        ]))
        
        elements.append(table)
        
        # Build PDF
        doc.build(elements)
        buffer.seek(0)
        
        # Return PDF file
        return StreamingResponse(
            BytesIO(buffer.read()),
            media_type="application/pdf",
            headers={"Content-Disposition": "attachment; filename=risk_register_report.pdf"}
        )
        
    except Exception as e:
        logger.error(f"Error generating PDF report: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error generating PDF report: {str(e)}")

@api_router.get("/reports/excel")
async def generate_excel_report(
    category: Optional[RiskCategory] = None,
    status: Optional[RiskStatus] = None,
    current_user: dict = Depends(verify_token)
):
    """Generate Excel report of risks"""
    try:
        # Get risks with appetite status
        query = {}
        if category:
            query["category"] = category
        if status:
            query["status"] = status
        
        risks = await db.risks.find(query).sort("created_at", -1).to_list(1000)
        
        # Add appetite status to each risk
        risks_with_status = []
        for risk in risks:
            risk_obj = Risk(**risk)
            inherent_appetite_status = calculate_risk_appetite_status(
                risk_obj.inherent_score, 
                risk_obj.category
            )
            residual_appetite_status = None
            if risk_obj.residual_score:
                residual_appetite_status = calculate_risk_appetite_status(
                    risk_obj.residual_score,
                    risk_obj.category
                )
            
            risk_data = risk_obj.dict()
            risk_data["inherent_appetite_status"] = inherent_appetite_status
            risk_data["residual_appetite_status"] = residual_appetite_status
            risks_with_status.append(risk_data)
        
        # Create Excel file in memory
        buffer = BytesIO()
        workbook = xlsxwriter.Workbook(buffer, {'in_memory': True})
        
        # Create worksheets
        summary_ws = workbook.add_worksheet('Summary')
        risks_ws = workbook.add_worksheet('Risk Details')
        
        # Define formats
        header_format = workbook.add_format({
            'bold': True,
            'bg_color': '#366092',
            'font_color': 'white',
            'border': 1
        })
        
        cell_format = workbook.add_format({'border': 1})
        
        green_format = workbook.add_format({'bg_color': '#90EE90', 'border': 1})
        amber_format = workbook.add_format({'bg_color': '#FFFF00', 'border': 1})
        red_format = workbook.add_format({'bg_color': '#FFB6C1', 'border': 1})
        
        # Summary sheet
        summary_ws.write('A1', 'Risk Register Summary', header_format)
        summary_ws.write('A3', f'Generated on: {datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")} UTC', cell_format)
        summary_ws.write('A4', f'Total Risks: {len(risks_with_status)}', cell_format)
        summary_ws.write('A5', f'Generated by: {current_user.get("full_name", "System")}', cell_format)
        
        # Risk details sheet headers
        headers = [
            'Risk ID', 'Title', 'Description', 'Category', 'Owner Name', 'Owner Email',
            'Likelihood (%)', 'Impact', 'Impact Unit', 'Inherent Score', 'Inherent Risk Level',
            'Residual Likelihood (%)', 'Residual Impact', 'Residual Score', 'Residual Risk Level',
            'Appetite Status', 'Risk Status', 'Strategic Goals', 'Control Description',
            'Opportunity Description', 'Opportunity Impact', 'Opportunity Likelihood (%)',
            'Tags', 'Created At', 'Updated At'
        ]
        
        # Write headers
        for col, header in enumerate(headers):
            risks_ws.write(0, col, header, header_format)
        
        # Write risk data
        for row, risk in enumerate(risks_with_status, 1):
            appetite_status = risk.get('inherent_appetite_status', {})
            residual_appetite_status = risk.get('residual_appetite_status', {})
            
            # Determine cell format based on appetite status
            appetite_color = appetite_status.get('color', 'white')
            if appetite_color == 'green':
                status_format = green_format
            elif appetite_color == 'amber':
                status_format = amber_format
            else:
                status_format = red_format
            
            row_data = [
                risk.get('id', ''),
                risk.get('title', ''),
                risk.get('description', ''),
                risk.get('category', '').replace('_', ' ').title(),
                risk.get('owner_name', ''),
                risk.get('owner_email', ''),
                risk.get('likelihood', 0),
                risk.get('impact', 0),
                risk.get('impact_unit', ''),
                risk.get('inherent_score', 0),
                get_risk_level(risk.get('inherent_score', 0)),
                risk.get('residual_likelihood', ''),
                risk.get('residual_impact', ''),
                risk.get('residual_score', ''),
                get_risk_level(risk.get('residual_score', 0)) if risk.get('residual_score') else '',
                appetite_status.get('label', 'N/A'),
                risk.get('status', '').replace('_', ' ').title(),
                risk.get('strategic_goals', ''),
                risk.get('control_description', ''),
                risk.get('opportunity_description', ''),
                risk.get('opportunity_impact', ''),
                risk.get('opportunity_likelihood', ''),
                ', '.join(risk.get('tags', [])),
                risk.get('created_at', ''),
                risk.get('updated_at', '')
            ]
            
            for col, value in enumerate(row_data):
                if col == 15:  # Appetite Status column
                    risks_ws.write(row, col, value, status_format)
                else:
                    risks_ws.write(row, col, value, cell_format)
        
        # Auto-adjust column widths
        for col in range(len(headers)):
            risks_ws.set_column(col, col, 15)
        
        # Close workbook
        workbook.close()
        buffer.seek(0)
        
        # Return Excel file
        return StreamingResponse(
            BytesIO(buffer.read()),
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": "attachment; filename=risk_register_report.xlsx"}
        )
        
    except Exception as e:
        logger.error(f"Error generating Excel report: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error generating Excel report: {str(e)}")

# Startup and shutdown events
@app.on_event("startup")
async def startup_event():
    logger.info("🚀 Starting ERM System v2.0")
    logger.info(f"📧 Email notifications: {'✅ Enabled' if ENABLE_EMAIL else '❌ Disabled'}")
    logger.info(f"🔐 Azure AD integration: {'✅ Enabled' if ENABLE_AZURE_AD else '❌ Disabled'}")
    
    # Start scheduler for background tasks
    scheduler.add_job(send_daily_reminders, "cron", hour=9, minute=0)  # Daily at 9 AM
    scheduler.add_job(sync_azure_users, "cron", hour=2, minute=0)      # Daily at 2 AM
    scheduler.start()
    
    logger.info("📅 Background tasks scheduled")

@app.on_event("shutdown")
async def shutdown_event():
    scheduler.shutdown()
    client.close()
    logger.info("🛑 ERM System shutdown complete")