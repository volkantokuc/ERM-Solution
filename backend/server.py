from fastapi import FastAPI, APIRouter, HTTPException, Depends, status, BackgroundTasks
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.responses import StreamingResponse
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
from bson import ObjectId
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, EmailStr
from typing import List, Optional, Union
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
# LDAPS imports
from ldap3 import Server, Connection, ALL, Tls, SIMPLE, MODIFY_REPLACE
import ssl
# SSL Certificate imports
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.serialization import pkcs12
import base64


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

# LDAPS Configuration
ENABLE_LDAPS = os.environ.get("ENABLE_LDAPS", "false").lower() == "true"
LDAPS_SERVER = os.environ.get("LDAPS_SERVER", "")
LDAPS_PORT = int(os.environ.get("LDAPS_PORT", "636"))
LDAPS_DOMAIN = os.environ.get("LDAPS_DOMAIN", "")
LDAPS_SERVICE_ACCOUNT = os.environ.get("LDAPS_SERVICE_ACCOUNT", "")
LDAPS_SERVICE_PASSWORD = os.environ.get("LDAPS_SERVICE_PASSWORD", "")
LDAPS_BASE_DN = os.environ.get("LDAPS_BASE_DN", "")
LDAPS_USER_DN = os.environ.get("LDAPS_USER_DN", "")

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
    REVIEWING = "reviewing"
    MITIGATED = "mitigated"
    CLOSED = "closed"

class KRICategory(str, Enum):
    FINANCIAL = "financial"
    OPERATIONAL = "operational"
    COMPLIANCE = "compliance"
    STRATEGIC = "strategic"
    REPUTATION = "reputation"
    CUSTOMER = "customer"
    EMPLOYEE = "employee"
    TECHNOLOGY = "technology"
    SUPPLIER = "supplier"
    ENVIRONMENTAL = "environmental"

class KRIType(str, Enum):
    # Financial KRIs
    REVENUE_IMPACT = "revenue_impact"
    COST_INCREASE = "cost_increase"
    BUDGET_VARIANCE = "budget_variance"
    CASH_FLOW_IMPACT = "cash_flow_impact"
    PROFITABILITY_IMPACT = "profitability_impact"
    
    # Operational KRIs
    PROCESS_EFFICIENCY = "process_efficiency"
    DOWNTIME_HOURS = "downtime_hours"
    ERROR_RATE = "error_rate"
    QUALITY_METRICS = "quality_metrics"
    PRODUCTIVITY_LOSS = "productivity_loss"
    
    # Compliance KRIs
    REGULATORY_BREACHES = "regulatory_breaches"
    AUDIT_FINDINGS = "audit_findings"
    POLICY_VIOLATIONS = "policy_violations"
    LEGAL_ISSUES = "legal_issues"
    
    # Strategic KRIs
    MARKET_SHARE = "market_share"
    COMPETITIVE_POSITION = "competitive_position"
    STRATEGIC_OBJECTIVES = "strategic_objectives"
    INNOVATION_IMPACT = "innovation_impact"
    
    # Customer KRIs
    CUSTOMER_SATISFACTION = "customer_satisfaction"
    CUSTOMER_RETENTION = "customer_retention"
    SERVICE_QUALITY = "service_quality"
    
    # Technology KRIs
    SYSTEM_AVAILABILITY = "system_availability"
    SECURITY_INCIDENTS = "security_incidents"
    DATA_QUALITY = "data_quality"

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

# LDAPS Service Class
class LDAPSService:
    def __init__(self):
        self.enabled = ENABLE_LDAPS
        self.server = LDAPS_SERVER
        self.port = LDAPS_PORT
        self.domain = LDAPS_DOMAIN
        self.service_account = LDAPS_SERVICE_ACCOUNT
        self.service_password = LDAPS_SERVICE_PASSWORD
        self.base_dn = LDAPS_BASE_DN
        self.user_dn = LDAPS_USER_DN
        
    async def get_config(self) -> dict:
        """Get current LDAPS configuration from database"""
        config = await db.ldaps_config.find_one({}) or {}
        
        # Return default config if none exists
        return {
            "enabled": config.get("enabled", self.enabled),
            "server": config.get("server", self.server),
            "port": config.get("port", self.port),
            "domain": config.get("domain", self.domain),
            "service_account": config.get("service_account", self.service_account),
            "service_password": config.get("service_password", self.service_password),
            "base_dn": config.get("base_dn", self.base_dn),
            "user_dn": config.get("user_dn", self.user_dn),
            "groups_dn": config.get("groups_dn", ""),
            "authorized_groups": config.get("authorized_groups", []),
            "use_ssl": config.get("use_ssl", True),
            "validate_certificate": config.get("validate_certificate", False),
            "connection_timeout": config.get("connection_timeout", 10),
            "search_timeout": config.get("search_timeout", 30),
            "created_at": config.get("created_at"),
            "updated_at": config.get("updated_at")
        }
    
    async def update_config(self, config_data: dict) -> dict:
        """Update LDAPS configuration in database"""
        config_data["updated_at"] = datetime.utcnow()
        
        # If no config exists, create one
        existing_config = await db.ldaps_config.find_one({})
        if not existing_config:
            config_data["created_at"] = datetime.utcnow()
            await db.ldaps_config.insert_one(config_data)
        else:
            await db.ldaps_config.update_one({}, {"$set": config_data})
        
        return await self.get_config()
    
    async def test_connection(self, config: dict = None) -> dict:
        """Test LDAPS connection with current or provided config"""
        try:
            if not config:
                config = await self.get_config()
            
            if not config.get("enabled"):
                return {"success": False, "message": "LDAPS authentication is disabled"}
            
            # Validate required fields
            required_fields = ["server", "domain", "service_account", "service_password", "base_dn"]
            missing_fields = [field for field in required_fields if not config.get(field)]
            if missing_fields:
                return {"success": False, "message": f"Missing required fields: {', '.join(missing_fields)}"}
            
            # Setup TLS configuration
            tls_config = Tls(
                validate=ssl.CERT_REQUIRED if config.get("validate_certificate") else ssl.CERT_NONE,
                version=ssl.PROTOCOL_TLSv1_2,
                ca_certs_file=None
            )
            
            # Create server connection
            server_url = f"ldaps://{config['server']}:{config.get('port', 636)}"
            server = Server(server_url, use_ssl=True, tls=tls_config, get_info=ALL, connect_timeout=config.get("connection_timeout", 10))
            
            # Test service account connection
            service_dn = f"{config['service_account']}@{config['domain']}"
            conn = Connection(
                server, 
                user=service_dn, 
                password=config["service_password"],
                authentication=SIMPLE,
                auto_bind=True,
                raise_exceptions=True
            )
            
            if conn.bound:
                conn.unbind()
                return {"success": True, "message": "LDAPS connection successful"}
            else:
                return {"success": False, "message": "Failed to bind to LDAPS server"}
                
        except Exception as e:
            logging.error(f"LDAPS connection test failed: {str(e)}")
            return {"success": False, "message": f"Connection failed: {str(e)}"}
    
    async def authenticate_user(self, username: str, password: str) -> dict:
        """Authenticate user against LDAPS"""
        try:
            config = await self.get_config()
            
            if not config.get("enabled"):
                return {"success": False, "message": "LDAPS authentication is disabled"}
            
            # Setup TLS configuration
            tls_config = Tls(
                validate=ssl.CERT_REQUIRED if config.get("validate_certificate") else ssl.CERT_NONE,
                version=ssl.PROTOCOL_TLSv1_2
            )
            
            # Create server connection
            server_url = f"ldaps://{config['server']}:{config.get('port', 636)}"
            server = Server(server_url, use_ssl=True, tls=tls_config, get_info=ALL)
            
            # Try to authenticate user
            user_dn = f"{username}@{config['domain']}"
            conn = Connection(server, user=user_dn, password=password, authentication=SIMPLE)
            
            if conn.bind():
                # Get user information
                search_base = config.get("user_dn") or config["base_dn"]
                search_filter = f"(&(objectClass=person)(sAMAccountName={username}))"
                
                conn.search(
                    search_base=search_base,
                    search_filter=search_filter,
                    attributes=['displayName', 'mail', 'department', 'title', 'memberOf'],
                    timeout=config.get("search_timeout", 30)
                )
                
                user_data = {
                    "username": username,
                    "email": "",
                    "full_name": "",
                    "department": "",
                    "title": "",
                    "groups": []
                }
                
                if conn.entries:
                    entry = conn.entries[0]
                    user_data["email"] = str(entry.mail) if hasattr(entry, 'mail') and entry.mail else f"{username}@{config['domain']}"
                    user_data["full_name"] = str(entry.displayName) if hasattr(entry, 'displayName') and entry.displayName else username
                    user_data["department"] = str(entry.department) if hasattr(entry, 'department') and entry.department else ""
                    user_data["title"] = str(entry.title) if hasattr(entry, 'title') and entry.title else ""
                    user_data["groups"] = [str(group).split(',')[0].replace('CN=', '') for group in entry.memberOf] if hasattr(entry, 'memberOf') and entry.memberOf else []
                
                conn.unbind()
                return {"success": True, "user": user_data}
            else:
                return {"success": False, "message": "Invalid credentials"}
                
        except Exception as e:
            logging.error(f"LDAPS authentication failed: {str(e)}")
            return {"success": False, "message": f"Authentication failed: {str(e)}"}
    
    async def search_users(self, search_term: str = "", limit: int = 50) -> dict:
        """Search for users in LDAPS directory"""
        try:
            config = await self.get_config()
            
            if not config.get("enabled"):
                return {"success": False, "message": "LDAPS authentication is disabled"}
            
            # Setup TLS and server connection
            tls_config = Tls(
                validate=ssl.CERT_REQUIRED if config.get("validate_certificate") else ssl.CERT_NONE,
                version=ssl.PROTOCOL_TLSv1_2
            )
            
            server_url = f"ldaps://{config['server']}:{config.get('port', 636)}"
            server = Server(server_url, use_ssl=True, tls=tls_config, get_info=ALL)
            
            # Connect with service account
            service_dn = f"{config['service_account']}@{config['domain']}"
            conn = Connection(server, user=service_dn, password=config["service_password"], authentication=SIMPLE)
            
            if conn.bind():
                search_base = config.get("user_dn") or config["base_dn"]
                
                if search_term:
                    search_filter = f"(&(objectClass=person)(|(displayName=*{search_term}*)(sAMAccountName=*{search_term}*)(mail=*{search_term}*)))"
                else:
                    search_filter = "(objectClass=person)"
                
                conn.search(
                    search_base=search_base,
                    search_filter=search_filter,
                    attributes=['sAMAccountName', 'displayName', 'mail', 'department', 'title'],
                    size_limit=limit,
                    timeout=config.get("search_timeout", 30)
                )
                
                users = []
                for entry in conn.entries:
                    users.append({
                        "username": str(entry.sAMAccountName) if hasattr(entry, 'sAMAccountName') else "",
                        "email": str(entry.mail) if hasattr(entry, 'mail') and entry.mail else "",
                        "full_name": str(entry.displayName) if hasattr(entry, 'displayName') and entry.displayName else "",
                        "department": str(entry.department) if hasattr(entry, 'department') and entry.department else "",
                        "title": str(entry.title) if hasattr(entry, 'title') and entry.title else ""
                    })
                
                conn.unbind()
                return {"success": True, "users": users, "count": len(users)}
            else:
                return {"success": False, "message": "Failed to connect with service account"}
                
        except Exception as e:
            logging.error(f"LDAPS user search failed: {str(e)}")
            return {"success": False, "message": f"User search failed: {str(e)}"}

    async def search_groups(self, search_term: str = "", limit: int = 50) -> dict:
        """Search for groups in LDAPS directory"""
        try:
            config = await self.get_config()
            
            if not config.get("enabled"):
                return {"success": False, "message": "LDAPS authentication is disabled"}
            
            # Setup TLS and server connection
            tls_config = Tls(
                validate=ssl.CERT_REQUIRED if config.get("validate_certificate") else ssl.CERT_NONE,
                version=ssl.PROTOCOL_TLSv1_2
            )
            
            server_url = f"ldaps://{config['server']}:{config.get('port', 636)}"
            server = Server(server_url, use_ssl=True, tls=tls_config, get_info=ALL)
            
            # Connect with service account
            service_dn = f"{config['service_account']}@{config['domain']}"
            conn = Connection(server, user=service_dn, password=config["service_password"], authentication=SIMPLE)
            
            if conn.bind():
                search_base = config.get("groups_dn") or config["base_dn"]
                
                if search_term:
                    search_filter = f"(&(objectClass=group)(|(name=*{search_term}*)(cn=*{search_term}*)))"
                else:
                    search_filter = "(objectClass=group)"
                
                conn.search(
                    search_base=search_base,
                    search_filter=search_filter,
                    attributes=['name', 'cn', 'description', 'member'],
                    size_limit=limit,
                    timeout=config.get("search_timeout", 30)
                )
                
                groups = []
                for entry in conn.entries:
                    member_count = len(entry.member) if hasattr(entry, 'member') and entry.member else 0
                    groups.append({
                        "name": str(entry.name) if hasattr(entry, 'name') and entry.name else str(entry.cn),
                        "cn": str(entry.cn) if hasattr(entry, 'cn') and entry.cn else "",
                        "description": str(entry.description) if hasattr(entry, 'description') and entry.description else "",
                        "member_count": member_count
                    })
                
                conn.unbind()
                return {"success": True, "groups": groups, "count": len(groups)}
            else:
                return {"success": False, "message": "Failed to connect with service account"}
                
        except Exception as e:
            logging.error(f"LDAPS group search failed: {str(e)}")
            return {"success": False, "message": f"Group search failed: {str(e)}"}
    
    async def get_group_members(self, group_name: str) -> dict:
        """Get members of a specific AD group"""
        try:
            config = await self.get_config()
            
            if not config.get("enabled"):
                return {"success": False, "message": "LDAPS authentication is disabled"}
            
            # Setup TLS and server connection
            tls_config = Tls(
                validate=ssl.CERT_REQUIRED if config.get("validate_certificate") else ssl.CERT_NONE,
                version=ssl.PROTOCOL_TLSv1_2
            )
            
            server_url = f"ldaps://{config['server']}:{config.get('port', 636)}"
            server = Server(server_url, use_ssl=True, tls=tls_config, get_info=ALL)
            
            # Connect with service account
            service_dn = f"{config['service_account']}@{config['domain']}"
            conn = Connection(server, user=service_dn, password=config["service_password"], authentication=SIMPLE)
            
            if conn.bind():
                # First find the group
                search_base = config.get("groups_dn") or config["base_dn"]
                group_filter = f"(&(objectClass=group)(|(name={group_name})(cn={group_name})))"
                
                conn.search(
                    search_base=search_base,
                    search_filter=group_filter,
                    attributes=['member'],
                    timeout=config.get("search_timeout", 30)
                )
                
                if not conn.entries:
                    return {"success": False, "message": f"Group '{group_name}' not found"}
                
                group_entry = conn.entries[0]
                members = []
                
                if hasattr(group_entry, 'member') and group_entry.member:
                    # Get user details for each member
                    user_search_base = config.get("user_dn") or config["base_dn"]
                    
                    for member_dn in group_entry.member:
                        # Extract username from DN
                        member_filter = f"(distinguishedName={member_dn})"
                        
                        conn.search(
                            search_base=user_search_base,
                            search_filter=member_filter,
                            attributes=['sAMAccountName', 'displayName', 'mail', 'department', 'title', 'userAccountControl'],
                            timeout=config.get("search_timeout", 30)
                        )
                        
                        if conn.entries:
                            user_entry = conn.entries[0]
                            # Check if account is enabled (userAccountControl & 2 == 0 means enabled)
                            is_enabled = True
                            if hasattr(user_entry, 'userAccountControl') and user_entry.userAccountControl:
                                uac = int(user_entry.userAccountControl[0])
                                is_enabled = (uac & 2) == 0
                            
                            if is_enabled:  # Only include enabled accounts
                                members.append({
                                    "username": str(user_entry.sAMAccountName) if hasattr(user_entry, 'sAMAccountName') and user_entry.sAMAccountName else "",
                                    "email": str(user_entry.mail) if hasattr(user_entry, 'mail') and user_entry.mail else "",
                                    "full_name": str(user_entry.displayName) if hasattr(user_entry, 'displayName') and user_entry.displayName else "",
                                    "department": str(user_entry.department) if hasattr(user_entry, 'department') and user_entry.department else "",
                                    "title": str(user_entry.title) if hasattr(user_entry, 'title') and user_entry.title else "",
                                    "dn": str(member_dn)
                                })
                
                conn.unbind()
                return {"success": True, "members": members, "count": len(members), "group_name": group_name}
            else:
                return {"success": False, "message": "Failed to connect with service account"}
                
        except Exception as e:
            logging.error(f"LDAPS group member search failed: {str(e)}")
            return {"success": False, "message": f"Group member search failed: {str(e)}"}
    
    async def import_users_from_group(self, group_name: str, role_assignment: str) -> dict:
        """Import users from AD group and assign them roles"""
        try:
            # Get group members
            members_result = await self.get_group_members(group_name)
            
            if not members_result["success"]:
                return members_result
            
            imported_users = []
            updated_users = []
            errors = []
            
            for member in members_result["members"]:
                try:
                    # Check if user already exists
                    existing_user = await db.users.find_one({"email": member["email"]}) if member["email"] else None
                    
                    if not existing_user and member["username"]:
                        # Try to find by username if email not available
                        existing_user = await db.users.find_one({"ldaps_username": member["username"]})
                    
                    if existing_user:
                        # Update existing user
                        update_data = {
                            "full_name": member["full_name"] or existing_user.get("full_name", ""),
                            "role": role_assignment,
                            "department": member["department"] or existing_user.get("department", ""),
                            "title": member["title"] or existing_user.get("title", ""),
                            "ldaps_username": member["username"],
                            "ad_group": group_name,
                            "is_active": True,
                            "updated_at": datetime.utcnow()
                        }
                        
                        await db.users.update_one({"id": existing_user["id"]}, {"$set": update_data})
                        updated_users.append({**member, "role": role_assignment, "action": "updated"})
                        
                    else:
                        # Create new user
                        if not member["email"] and not member["username"]:
                            errors.append(f"Skipped user - no email or username available")
                            continue
                            
                        new_user = {
                            "id": str(uuid.uuid4()),
                            "email": member["email"] or f"{member['username']}@{(await self.get_config())['domain']}",
                            "full_name": member["full_name"] or member["username"],
                            "role": role_assignment,
                            "department": member["department"],
                            "title": member["title"],
                            "ldaps_username": member["username"],
                            "ad_group": group_name,
                            "is_active": True,
                            "imported_from_ad": True,
                            "created_at": datetime.utcnow(),
                            "updated_at": datetime.utcnow()
                        }
                        
                        await db.users.insert_one(new_user)
                        imported_users.append({**member, "role": role_assignment, "action": "imported"})
                        
                except Exception as user_error:
                    errors.append(f"Failed to process user {member.get('username', 'unknown')}: {str(user_error)}")
            
            return {
                "success": True,
                "imported": len(imported_users),
                "updated": len(updated_users),
                "errors": len(errors),
                "imported_users": imported_users,
                "updated_users": updated_users,
                "error_details": errors
            }
            
        except Exception as e:
            logging.error(f"LDAPS user import failed: {str(e)}")
            return {"success": False, "message": f"User import failed: {str(e)}"}

# Initialize LDAPS service
ldaps_service = LDAPSService()

# SMTP Service Class
class SMTPService:
    def __init__(self):
        self.default_config = {
            "enabled": False,
            "server": "",
            "port": 587,
            "username": "",
            "password": "",
            "from_email": "",
            "from_name": "ERM System",
            "use_tls": True,
            "use_ssl": False,
            "timeout": 30
        }
    
    async def get_config(self) -> dict:
        """Get current SMTP configuration from database"""
        config = await db.smtp_config.find_one({}) or {}
        
        # Return default config merged with stored config
        result = {**self.default_config}
        result.update({k: v for k, v in config.items() if k != '_id'})
        
        return result
    
    async def update_config(self, config_data: dict) -> dict:
        """Update SMTP configuration in database"""
        config_data["updated_at"] = datetime.utcnow()
        
        # If no config exists, create one
        existing_config = await db.smtp_config.find_one({})
        if not existing_config:
            config_data["created_at"] = datetime.utcnow()
            await db.smtp_config.insert_one(config_data)
        else:
            await db.smtp_config.update_one({}, {"$set": config_data})
        
        return await self.get_config()
    
    async def test_connection(self, config: dict = None) -> dict:
        """Test SMTP server connection"""
        try:
            if not config:
                config = await self.get_config()
            
            if not config.get("enabled"):
                return {"success": False, "message": "SMTP is disabled"}
            
            # Validate required fields
            required_fields = ["server", "port", "from_email"]
            missing_fields = [field for field in required_fields if not config.get(field)]
            if missing_fields:
                return {"success": False, "message": f"Missing required fields: {', '.join(missing_fields)}"}
            
            import smtplib
            from email.mime.text import MIMEText
            from email.mime.multipart import MIMEMultipart
            
            # Create SMTP connection
            if config.get("use_ssl"):
                server = smtplib.SMTP_SSL(config["server"], config["port"], timeout=config.get("timeout", 30))
            else:
                server = smtplib.SMTP(config["server"], config["port"], timeout=config.get("timeout", 30))
                if config.get("use_tls"):
                    server.starttls()
            
            # Authenticate if credentials provided
            if config.get("username") and config.get("password"):
                server.login(config["username"], config["password"])
            
            server.quit()
            return {"success": True, "message": "SMTP connection successful"}
            
        except Exception as e:
            logging.error(f"SMTP connection test failed: {str(e)}")
            return {"success": False, "message": f"Connection failed: {str(e)}"}
    
    async def send_test_email(self, recipient_email: str, subject: str = "SMTP Test", message: str = "Test email", config: dict = None) -> dict:
        """Send test email via SMTP"""
        try:
            if not config:
                config = await self.get_config()
            
            if not config.get("enabled"):
                return {"success": False, "message": "SMTP is disabled"}
            
            # Validate configuration
            required_fields = ["server", "port", "from_email"]
            missing_fields = [field for field in required_fields if not config.get(field)]
            if missing_fields:
                return {"success": False, "message": f"Missing required fields: {', '.join(missing_fields)}"}
            
            import smtplib
            from email.mime.text import MIMEText
            from email.mime.multipart import MIMEMultipart
            
            # Create message
            msg = MIMEMultipart()
            msg['From'] = f"{config.get('from_name', 'ERM System')} <{config['from_email']}>"
            msg['To'] = recipient_email
            msg['Subject'] = subject
            
            # Add body
            body = MIMEText(message, 'plain')
            msg.attach(body)
            
            # Create SMTP connection and send
            if config.get("use_ssl"):
                server = smtplib.SMTP_SSL(config["server"], config["port"], timeout=config.get("timeout", 30))
            else:
                server = smtplib.SMTP(config["server"], config["port"], timeout=config.get("timeout", 30))
                if config.get("use_tls"):
                    server.starttls()
            
            # Authenticate if credentials provided
            if config.get("username") and config.get("password"):
                server.login(config["username"], config["password"])
            
            # Send email
            server.sendmail(config["from_email"], recipient_email, msg.as_string())
            server.quit()
            
            return {"success": True, "message": f"Test email sent successfully to {recipient_email}"}
            
        except Exception as e:
            logging.error(f"SMTP test email failed: {str(e)}")
            return {"success": False, "message": f"Failed to send email: {str(e)}"}
    
    async def send_notification_email(self, recipient_email: str, subject: str, message: str, config: dict = None) -> dict:
        """Send notification email via SMTP (for system notifications)"""
        try:
            if not config:
                config = await self.get_config()
            
            if not config.get("enabled"):
                return {"success": False, "message": "SMTP is disabled"}
            
            return await self.send_test_email(recipient_email, subject, message, config)
            
        except Exception as e:
            logging.error(f"SMTP notification email failed: {str(e)}")
            return {"success": False, "message": f"Failed to send notification: {str(e)}"}

# Initialize SMTP service
smtp_service = SMTPService()

# SSL Certificate Service Class
class SSLCertificateService:
    def __init__(self):
        self.nginx_config_path = "/etc/nginx/sites-available/ermsystem"
        self.cert_storage_path = "/app/ssl_certificates/"
        
    async def parse_certificate(self, file_content: str, cert_type: str, password: str = None) -> dict:
        """Parse certificate file and extract information"""
        try:
            file_data = base64.b64decode(file_content)
            
            if cert_type.lower() == "pfx":
                # Parse PFX file
                password_bytes = password.encode() if password else None
                private_key, certificate, additional_certificates = pkcs12.load_key_and_certificates(
                    file_data, password_bytes
                )
                
                cert_pem = certificate.public_bytes(serialization.Encoding.PEM)
                key_pem = private_key.private_bytes(
                    encoding=serialization.Encoding.PEM,
                    format=serialization.PrivateFormat.PKCS8,
                    encryption_algorithm=serialization.NoEncryption()
                ) if private_key else None
                
            elif cert_type.lower() == "cer":
                # Parse CER file
                certificate = x509.load_pem_x509_certificate(file_data)
                cert_pem = file_data
                key_pem = None
                
            else:
                return {"success": False, "message": "Unsupported certificate format"}
            
            # Extract certificate information
            subject = certificate.subject.rfc4514_string()
            issuer = certificate.issuer.rfc4514_string()
            valid_from = certificate.not_valid_before
            valid_until = certificate.not_valid_after
            
            # Extract domain names from certificate
            domains = []
            try:
                # Get Subject Alternative Names
                san_extension = certificate.extensions.get_extension_for_oid(x509.oid.ExtensionOID.SUBJECT_ALTERNATIVE_NAME)
                domains = [name.value for name in san_extension.value]
            except x509.ExtensionNotFound:
                # Fallback to CN from subject
                for attribute in certificate.subject:
                    if attribute.oid == x509.NameOID.COMMON_NAME:
                        domains.append(attribute.value)
            
            return {
                "success": True,
                "certificate_pem": base64.b64encode(cert_pem).decode(),
                "private_key_pem": base64.b64encode(key_pem).decode() if key_pem else None,
                "subject": subject,
                "issuer": issuer,
                "valid_from": valid_from,
                "valid_until": valid_until,
                "domains": domains,
                "password_protected": password is not None
            }
            
        except Exception as e:
            logging.error(f"Certificate parsing failed: {str(e)}")
            return {"success": False, "message": f"Failed to parse certificate: {str(e)}"}
    
    async def upload_certificate(self, upload_data: dict, user_id: str) -> dict:
        """Upload and store SSL certificate"""
        try:
            # Parse the certificate first
            parse_result = await self.parse_certificate(
                upload_data["certificate_file"],
                upload_data["certificate_type"],
                upload_data.get("password")
            )
            
            if not parse_result["success"]:
                return parse_result
            
            # Create certificate record
            certificate_data = {
                "id": str(uuid.uuid4()),
                "name": upload_data["name"],
                "certificate_type": upload_data["certificate_type"],
                "certificate_data": parse_result["certificate_pem"],
                "private_key_data": parse_result["private_key_pem"],
                "password_protected": parse_result["password_protected"],
                "domains": parse_result["domains"],
                "issuer": parse_result["issuer"],
                "subject": parse_result["subject"],
                "valid_from": parse_result["valid_from"],
                "valid_until": parse_result["valid_until"],
                "is_active": False,
                "uploaded_at": datetime.utcnow(),
                "uploaded_by": user_id
            }
            
            # Store in database
            await db.ssl_certificates.insert_one(certificate_data)
            
            return {
                "success": True,
                "message": "Certificate uploaded successfully",
                "certificate": certificate_data
            }
            
        except Exception as e:
            logging.error(f"Certificate upload failed: {str(e)}")
            return {"success": False, "message": f"Upload failed: {str(e)}"}
    
    async def get_certificates(self) -> dict:
        """Get all uploaded certificates"""
        try:
            certificates = await db.ssl_certificates.find({}).sort("uploaded_at", -1).to_list(100)
            
            # Calculate days until expiry for each certificate
            for cert in certificates:
                if cert.get("valid_until"):
                    days_until_expiry = (cert["valid_until"] - datetime.utcnow()).days
                    cert["days_until_expiry"] = days_until_expiry
                    cert["is_expired"] = days_until_expiry < 0
                    cert["expires_soon"] = 0 <= days_until_expiry <= 30
            
            return {"success": True, "certificates": certificates}
            
        except Exception as e:
            logging.error(f"Failed to retrieve certificates: {str(e)}")
            return {"success": False, "message": f"Failed to retrieve certificates: {str(e)}"}
    
    async def activate_certificate(self, certificate_id: str) -> dict:
        """Activate a certificate and generate nginx configuration"""
        try:
            # Get certificate
            certificate = await db.ssl_certificates.find_one({"id": certificate_id})
            if not certificate:
                return {"success": False, "message": "Certificate not found"}
            
            # Deactivate all other certificates
            await db.ssl_certificates.update_many({}, {"$set": {"is_active": False}})
            
            # Activate selected certificate
            await db.ssl_certificates.update_one(
                {"id": certificate_id},
                {"$set": {"is_active": True}}
            )
            
            # Generate nginx configuration
            nginx_config = await self.generate_nginx_config(certificate)
            
            return {
                "success": True,
                "message": "Certificate activated successfully",
                "nginx_config": nginx_config
            }
            
        except Exception as e:
            logging.error(f"Certificate activation failed: {str(e)}")
            return {"success": False, "message": f"Activation failed: {str(e)}"}
    
    async def generate_nginx_config(self, certificate: dict) -> str:
        """Generate nginx configuration for SSL certificate"""
        try:
            domains = " ".join(certificate["domains"]) if certificate["domains"] else "localhost"
            
            nginx_config = f"""
# ERM System SSL Configuration - Generated on {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')}
# Certificate: {certificate["name"]}
# Valid until: {certificate["valid_until"].strftime('%Y-%m-%d')}

# HTTP to HTTPS redirect
server {{
    listen 80;
    server_name {domains};
    return 301 https://$server_name$request_uri;
}}

# HTTPS server configuration
server {{
    listen 443 ssl http2;
    server_name {domains};
    
    # SSL Certificate configuration
    ssl_certificate /app/ssl_certificates/{certificate["id"]}.crt;
    ssl_certificate_key /app/ssl_certificates/{certificate["id"]}.key;
    
    # SSL Security settings
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_ciphers ECDHE-RSA-AES128-GCM-SHA256:ECDHE-RSA-AES256-GCM-SHA384:ECDHE-RSA-AES128-SHA256:ECDHE-RSA-AES256-SHA384;
    ssl_prefer_server_ciphers on;
    ssl_session_cache shared:SSL:10m;
    ssl_session_timeout 10m;
    
    # Security headers
    add_header Strict-Transport-Security "max-age=31536000; includeSubDomains" always;
    add_header X-Frame-Options DENY always;
    add_header X-Content-Type-Options nosniff always;
    add_header X-XSS-Protection "1; mode=block" always;
    
    # Proxy to FastAPI backend
    location /api/ {{
        proxy_pass http://backend:8001;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_set_header X-Forwarded-Host $host;
        proxy_set_header X-Forwarded-Port $server_port;
    }}
    
    # Serve React frontend
    location / {{
        proxy_pass http://frontend:3000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }}
}}
"""
            return nginx_config
            
        except Exception as e:
            logging.error(f"Nginx config generation failed: {str(e)}")
            return ""
    
    async def deploy_certificate(self, certificate_id: str) -> dict:
        """Deploy certificate files and restart nginx"""
        try:
            # Get certificate
            certificate = await db.ssl_certificates.find_one({"id": certificate_id})
            if not certificate:
                return {"success": False, "message": "Certificate not found"}
            
            # Ensure certificate storage directory exists
            os.makedirs(self.cert_storage_path, exist_ok=True)
            
            # Write certificate files
            cert_path = f"{self.cert_storage_path}{certificate_id}.crt"
            key_path = f"{self.cert_storage_path}{certificate_id}.key"
            
            # Write certificate
            cert_data = base64.b64decode(certificate["certificate_data"])
            with open(cert_path, 'wb') as f:
                f.write(cert_data)
            
            # Write private key if available
            if certificate.get("private_key_data"):
                key_data = base64.b64decode(certificate["private_key_data"])
                with open(key_path, 'wb') as f:
                    f.write(key_data)
                
                # Set appropriate permissions
                os.chmod(key_path, 0o600)
                os.chmod(cert_path, 0o644)
            
            # Generate and write nginx configuration
            nginx_config = await self.generate_nginx_config(certificate)
            with open(self.nginx_config_path, 'w') as f:
                f.write(nginx_config)
            
            # Update deployment status
            await db.ssl_certificates.update_one(
                {"id": certificate_id},
                {"$set": {"last_deployed": datetime.utcnow()}}
            )
            
            return {
                "success": True,
                "message": "Certificate deployed successfully. Please restart nginx to apply changes.",
                "nginx_config_path": self.nginx_config_path,
                "certificate_path": cert_path,
                "key_path": key_path if certificate.get("private_key_data") else None
            }
            
        except Exception as e:
            logging.error(f"Certificate deployment failed: {str(e)}")
            return {"success": False, "message": f"Deployment failed: {str(e)}"}
    
    async def delete_certificate(self, certificate_id: str) -> dict:
        """Delete SSL certificate"""
        try:
            certificate = await db.ssl_certificates.find_one({"id": certificate_id})
            if not certificate:
                return {"success": False, "message": "Certificate not found"}
            
            if certificate.get("is_active"):
                return {"success": False, "message": "Cannot delete active certificate. Please activate another certificate first."}
            
            # Delete from database
            await db.ssl_certificates.delete_one({"id": certificate_id})
            
            # Clean up certificate files
            cert_path = f"{self.cert_storage_path}{certificate_id}.crt"
            key_path = f"{self.cert_storage_path}{certificate_id}.key"
            
            for file_path in [cert_path, key_path]:
                try:
                    if os.path.exists(file_path):
                        os.remove(file_path)
                except Exception as e:
                    logging.warning(f"Failed to delete file {file_path}: {str(e)}")
            
            return {"success": True, "message": "Certificate deleted successfully"}
            
        except Exception as e:
            logging.error(f"Certificate deletion failed: {str(e)}")
            return {"success": False, "message": f"Deletion failed: {str(e)}"}

# Initialize SSL Certificate service
ssl_service = SSLCertificateService()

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
    role: UserRole = UserRole.RISK_OWNER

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
    related_department: Optional[str] = Field(default=None)
    # KRI Integration - Link to Risk Appetite KRI
    kri_id: Optional[str] = Field(default=None)  # Links to Risk Appetite KRI
    # KRI Integration Fields
    kri_category: Optional[KRICategory] = Field(default=None)
    kri_type: Optional[KRIType] = Field(default=None)
    kri_threshold_value: Optional[float] = Field(default=None)
    kri_current_value: Optional[float] = Field(default=None)
    kri_unit: Optional[str] = Field(default=None)
    kri_target_frequency: Optional[str] = Field(default=None)
    kri_description: Optional[str] = Field(default=None)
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
    related_department: Optional[str] = Field(default=None)
    # KRI Integration - Link to Risk Appetite KRI
    kri_id: Optional[str] = Field(default=None)  # Links to Risk Appetite KRI
    kri_current_value: Optional[float] = Field(default=None)  # Current KRI value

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
    related_department: Optional[str] = None
    # KRI Integration - Link to Risk Appetite KRI
    kri_id: Optional[str] = None  # Links to Risk Appetite KRI
    # KRI Integration Fields
    kri_category: Optional[KRICategory] = None
    kri_type: Optional[KRIType] = None
    kri_threshold_value: Optional[float] = None
    kri_current_value: Optional[float] = None
    kri_unit: Optional[str] = None
    kri_target_frequency: Optional[str] = None
    kri_description: Optional[str] = None

class RiskVersion(BaseModel):
    """Model for storing risk version history"""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    risk_id: str  # Reference to parent risk
    version_number: int  # Auto-incremented version number
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    updated_by: str  # User ID who made the update
    updated_by_name: str  # User name for display
    
    # Snapshot of all risk fields at this version
    title: str
    description: str
    category: RiskCategory
    owner_id: str
    owner_name: str
    owner_email: str
    likelihood: float
    impact: float
    impact_unit: str
    inherent_score: float
    residual_likelihood: Optional[float] = None
    residual_impact: Optional[float] = None
    residual_score: Optional[float] = None
    status: RiskStatus
    tags: List[str] = []
    strategic_goals: Optional[str] = None
    control_description: Optional[str] = None
    opportunity_description: Optional[str] = None
    opportunity_impact: Optional[float] = None
    opportunity_likelihood: Optional[float] = None
    related_department: Optional[str] = None
    kri_id: Optional[str] = None
    kri_category: Optional[KRICategory] = None
    kri_type: Optional[KRIType] = None
    kri_threshold_value: Optional[float] = None
    kri_current_value: Optional[float] = None
    kri_unit: Optional[str] = None
    kri_target_frequency: Optional[str] = None
    kri_description: Optional[str] = None
    
    # Original timestamps from the risk when this version was created
    original_created_at: datetime
    original_updated_at: datetime

class RiskVersionAudit(BaseModel):
    """Model for auditing risk version operations"""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    risk_id: str
    user_id: str
    user_name: str
    action: str  # "viewed_history", "compared_versions", "rolled_back"
    details: Optional[dict] = None  # Additional action details
    timestamp: datetime = Field(default_factory=datetime.utcnow)

class RiskVersionCompare(BaseModel):
    """Model for version comparison request"""
    risk_id: str
    version1: int
    version2: Union[int, str]  # Support both int (for historical versions) and "current" string

class RiskVersionRollback(BaseModel):
    """Model for version rollback request"""
    risk_id: str
    target_version: int
    reason: Optional[str] = None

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
    aggregate_risk_score: float
    aggregate_by_currency: dict

class NotificationSettings(BaseModel):
    email_notifications: bool = True
    risk_alerts: bool = True
    action_reminders: bool = True
    weekly_summary: bool = True

class EmailTestRequest(BaseModel):
    recipient_email: EmailStr
    notification_type: NotificationType = NotificationType.RISK_CREATED

# LDAPS Configuration Models
class LDAPSConfig(BaseModel):
    enabled: bool = False
    server: str = ""
    port: int = 636
    domain: str = ""
    service_account: str = ""
    service_password: str = ""
    base_dn: str = ""
    user_dn: str = ""
    groups_dn: str = ""  # New field for groups organizational unit
    authorized_groups: List[str] = []  # List of authorized AD groups
    use_ssl: bool = True
    validate_certificate: bool = False
    connection_timeout: int = 10
    search_timeout: int = 30
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

class LDAPSConfigUpdate(BaseModel):
    enabled: Optional[bool] = None
    server: Optional[str] = None
    port: Optional[int] = Field(default=None, ge=1, le=65535)
    domain: Optional[str] = None
    service_account: Optional[str] = None
    service_password: Optional[str] = None
    base_dn: Optional[str] = None
    user_dn: Optional[str] = None
    groups_dn: Optional[str] = None  # New field
    authorized_groups: Optional[List[str]] = None  # New field
    use_ssl: Optional[bool] = None
    validate_certificate: Optional[bool] = None
    connection_timeout: Optional[int] = Field(default=None, ge=5, le=60)
    search_timeout: Optional[int] = Field(default=None, ge=10, le=120)

class LDAPSTestRequest(BaseModel):
    username: str
    password: str

class ADGroupImportRequest(BaseModel):
    group_name: str
    role_mapping: dict  # Maps group names to roles

class ADUserImportRequest(BaseModel):
    users: List[dict]  # List of users with role assignments

# SMTP Configuration Models
class SMTPConfig(BaseModel):
    enabled: bool = False
    server: str = ""
    port: int = 587
    username: str = ""
    password: str = ""
    from_email: str = ""
    from_name: str = ""
    use_tls: bool = True
    use_ssl: bool = False
    timeout: int = 30
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

class SMTPConfigUpdate(BaseModel):
    enabled: Optional[bool] = None
    server: Optional[str] = None
    port: Optional[int] = Field(default=None, ge=1, le=65535)
    username: Optional[str] = None
    password: Optional[str] = None
    from_email: Optional[EmailStr] = None
    from_name: Optional[str] = None
    use_tls: Optional[bool] = None
    use_ssl: Optional[bool] = None
    timeout: Optional[int] = Field(default=None, ge=5, le=120)

class SMTPTestRequest(BaseModel):
    recipient_email: EmailStr
    subject: Optional[str] = "SMTP Test Email"
    message: Optional[str] = "This is a test email from your ERM system SMTP configuration."

# SSL Certificate Models
class SSLCertificate(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str
    certificate_type: str  # "pfx" or "cer"
    certificate_data: str  # Base64 encoded certificate
    private_key_data: Optional[str] = None  # Base64 encoded private key (for PFX)
    password_protected: bool = False
    domains: List[str] = []  # Domains covered by certificate
    issuer: str = ""
    subject: str = ""
    valid_from: datetime
    valid_until: datetime
    is_active: bool = False
    uploaded_at: datetime = Field(default_factory=datetime.utcnow)
    uploaded_by: str = ""

class SSLCertificateUpload(BaseModel):
    name: str
    certificate_file: str  # Base64 encoded file content
    certificate_type: str = Field(..., pattern="^(pfx|cer)$")
    password: Optional[str] = None  # For PFX files

class SSLConfigurationStatus(BaseModel):
    ssl_enabled: bool = False
    certificate_id: Optional[str] = None
    certificate_name: Optional[str] = None
    certificate_domains: List[str] = []
    certificate_expires: Optional[datetime] = None
    days_until_expiry: Optional[int] = None
    nginx_config_generated: bool = False
    last_deployed: Optional[datetime] = None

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
    
    access_token = create_access_token(data={"sub": user["email"], "user_id": str(user["_id"]), "role": user["role"]})
    return {"access_token": access_token, "token_type": "bearer", "user": User(**user)}

@api_router.get("/auth/me")
async def get_current_user(current_user: dict = Depends(verify_token)):
    """Get current user information from token"""
    try:
        # Get user from database using the user_id from token
        user = await db.users.find_one({"_id": ObjectId(current_user["user_id"])})
        if not user:
            raise HTTPException(status_code=404, detail="User not found")
        
        return {
            "id": str(user["_id"]),
            "email": user["email"],
            "full_name": user["full_name"],
            "role": user["role"]
        }
    except Exception as e:
        logging.error(f"Error fetching current user: {e}")
        raise HTTPException(status_code=500, detail="Failed to fetch user information")

# LDAPS Authentication endpoints
@api_router.post("/auth/ldaps-login")
async def ldaps_login(login_data: UserLogin):
    """Login with LDAPS credentials"""
    try:
        auth_result = await ldaps_service.authenticate_user(login_data.email, login_data.password)
        
        if not auth_result["success"]:
            raise HTTPException(status_code=401, detail=auth_result["message"])
        
        user_data = auth_result["user"]
        
        # Find or create user in database
        user = await db.users.find_one({"email": user_data["email"]})
        if not user:
            # Create new user from LDAPS data
            new_user = {
                "id": str(uuid.uuid4()),
                "email": user_data["email"],
                "full_name": user_data["full_name"],
                "role": UserRole.RISK_OWNER.value,  # Default role
                "is_active": True,
                "ldaps_username": user_data["username"],
                "department": user_data.get("department", ""),
                "title": user_data.get("title", ""),
                "created_at": datetime.utcnow()
            }
            await db.users.insert_one(new_user)
            user = new_user
        else:
            # Update user information from LDAPS
            update_data = {
                "full_name": user_data["full_name"],
                "department": user_data.get("department", ""),
                "title": user_data.get("title", ""),
                "ldaps_username": user_data["username"],
                "updated_at": datetime.utcnow()
            }
            await db.users.update_one({"id": user["id"]}, {"$set": update_data})
            user.update(update_data)
        
        # Create JWT token
        access_token = create_access_token(data={
            "sub": user["email"], 
            "user_id": str(user.get("_id", user["id"])), 
            "role": user["role"]
        })
        
        return {"access_token": access_token, "token_type": "bearer", "user": User(**user)}
    
    except HTTPException:
        raise
    except Exception as e:
        logging.error(f"LDAPS login error: {str(e)}")
        raise HTTPException(status_code=500, detail=f"LDAPS authentication failed: {str(e)}")

# LDAPS Configuration endpoints
@api_router.get("/ldaps/config")
async def get_ldaps_config(current_user: dict = Depends(verify_token)):
    """Get LDAPS configuration (admin only)"""
    if current_user.get("role") != UserRole.ADMIN.value:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    config = await ldaps_service.get_config()
    # Don't return sensitive password in response
    response_config = config.copy()
    if "service_password" in response_config:
        response_config["service_password"] = "***" if response_config["service_password"] else ""
    return response_config

@api_router.put("/ldaps/config")
async def update_ldaps_config(config_update: LDAPSConfigUpdate, current_user: dict = Depends(verify_token)):
    """Update LDAPS configuration (admin only)"""
    if current_user.get("role") != UserRole.ADMIN.value:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    update_data = {k: v for k, v in config_update.dict().items() if v is not None}
    
    if not update_data:
        raise HTTPException(status_code=400, detail="No valid fields provided for update")
    
    try:
        updated_config = await ldaps_service.update_config(update_data)
        
        # Don't return sensitive password in response
        response_config = updated_config.copy()
        if "service_password" in response_config:
            response_config["service_password"] = "***" if response_config["service_password"] else ""
        
        return {"message": "LDAPS configuration updated successfully", "config": response_config}
    except Exception as e:
        logging.error(f"Failed to update LDAPS config: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to update configuration: {str(e)}")

@api_router.post("/ldaps/test-connection")
async def test_ldaps_connection(current_user: dict = Depends(verify_token)):
    """Test LDAPS connection (admin only)"""
    if current_user.get("role") != UserRole.ADMIN.value:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    try:
        result = await ldaps_service.test_connection()
        return result
    except Exception as e:
        logging.error(f"LDAPS connection test failed: {str(e)}")
        return {"success": False, "message": f"Connection test failed: {str(e)}"}

@api_router.post("/ldaps/test-auth")
async def test_ldaps_auth(test_request: LDAPSTestRequest, current_user: dict = Depends(verify_token)):
    """Test LDAPS authentication with user credentials (admin only)"""
    if current_user.get("role") != UserRole.ADMIN.value:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    try:
        result = await ldaps_service.authenticate_user(test_request.username, test_request.password)
        return result
    except Exception as e:
        logging.error(f"LDAPS auth test failed: {str(e)}")
        return {"success": False, "message": f"Authentication test failed: {str(e)}"}

@api_router.get("/ldaps/search-users")
async def search_ldaps_users(search: str = "", limit: int = 50, current_user: dict = Depends(verify_token)):
    """Search users in LDAPS directory (admin only)"""
    if current_user.get("role") != UserRole.ADMIN.value:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    try:
        result = await ldaps_service.search_users(search, limit)
        return result
    except Exception as e:
        logging.error(f"LDAPS user search failed: {str(e)}")
        return {"success": False, "message": f"User search failed: {str(e)}"}

@api_router.get("/ldaps/status")
async def get_ldaps_status(current_user: dict = Depends(verify_token)):
    """Get LDAPS service status"""
    if current_user.get("role") != UserRole.ADMIN.value:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    config = await ldaps_service.get_config()
    
    return {
        "enabled": config.get("enabled", False),
        "configured": bool(config.get("server") and config.get("domain") and config.get("service_account")),
        "server": config.get("server", "Not configured"),
        "domain": config.get("domain", "Not configured"),
        "port": config.get("port", 636),
        "groups_configured": bool(config.get("groups_dn") or config.get("base_dn")),
        "authorized_groups": config.get("authorized_groups", []),
        "last_updated": config.get("updated_at")
    }

@api_router.get("/ldaps/groups")
async def search_ldaps_groups(search: str = "", limit: int = 50, current_user: dict = Depends(verify_token)):
    """Search groups in LDAPS directory (admin only)"""
    if current_user.get("role") != UserRole.ADMIN.value:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    try:
        result = await ldaps_service.search_groups(search, limit)
        return result
    except Exception as e:
        logging.error(f"LDAPS group search failed: {str(e)}")
        return {"success": False, "message": f"Group search failed: {str(e)}"}

@api_router.get("/ldaps/groups/{group_name}/members")
async def get_group_members(group_name: str, current_user: dict = Depends(verify_token)):
    """Get members of a specific AD group (admin only)"""
    if current_user.get("role") != UserRole.ADMIN.value:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    try:
        result = await ldaps_service.get_group_members(group_name)
        return result
    except Exception as e:
        logging.error(f"LDAPS group member search failed: {str(e)}")
        return {"success": False, "message": f"Group member search failed: {str(e)}"}

@api_router.post("/ldaps/import-group")
async def import_group_users(group_name: str, role: str, current_user: dict = Depends(verify_token)):
    """Import users from AD group with role assignment (admin only)"""
    if current_user.get("role") != UserRole.ADMIN.value:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    # Validate role
    valid_roles = [role.value for role in UserRole]
    if role not in valid_roles:
        raise HTTPException(status_code=400, detail=f"Invalid role. Must be one of: {', '.join(valid_roles)}")
    
    try:
        result = await ldaps_service.import_users_from_group(group_name, role)
        return result
    except Exception as e:
        logging.error(f"LDAPS group import failed: {str(e)}")
        return {"success": False, "message": f"Group import failed: {str(e)}"}

@api_router.get("/ldaps/imported-users")
async def get_imported_users(current_user: dict = Depends(verify_token)):
    """Get list of users imported from AD (admin only)"""
    if current_user.get("role") != UserRole.ADMIN.value:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    try:
        users = await db.users.find({
            "$or": [
                {"imported_from_ad": True},
                {"ad_group": {"$exists": True}}
            ]
        }).sort("created_at", -1).to_list(1000)
        
        imported_users = []
        for user in users:
            imported_users.append({
                "id": user.get("id"),
                "email": user.get("email"),
                "full_name": user.get("full_name"),
                "role": user.get("role"),
                "department": user.get("department"),
                "title": user.get("title"),
                "ldaps_username": user.get("ldaps_username"),
                "ad_group": user.get("ad_group"),
                "is_active": user.get("is_active", True),
                "created_at": user.get("created_at"),
                "updated_at": user.get("updated_at")
            })
        
        return {"success": True, "users": imported_users, "count": len(imported_users)}
    except Exception as e:
        logging.error(f"Failed to fetch imported users: {str(e)}")
        return {"success": False, "message": f"Failed to fetch users: {str(e)}"}

@api_router.put("/ldaps/users/{user_id}/role")
async def update_user_role(user_id: str, role: str, current_user: dict = Depends(verify_token)):
    """Update role of imported user (admin only)"""
    if current_user.get("role") != UserRole.ADMIN.value:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    # Validate role
    valid_roles = [role.value for role in UserRole]
    if role not in valid_roles:
        raise HTTPException(status_code=400, detail=f"Invalid role. Must be one of: {', '.join(valid_roles)}")
    
    try:
        result = await db.users.update_one(
            {"id": user_id},
            {"$set": {"role": role, "updated_at": datetime.utcnow()}}
        )
        
        if result.modified_count == 0:
            raise HTTPException(status_code=404, detail="User not found")
        
        return {"success": True, "message": "User role updated successfully"}
    except HTTPException:
        raise
    except Exception as e:
        logging.error(f"Failed to update user role: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to update user role: {str(e)}")

@api_router.delete("/ldaps/users/{user_id}")
async def delete_imported_user(user_id: str, current_user: dict = Depends(verify_token)):
    """Delete imported user (admin only)"""
    if current_user.get("role") != UserRole.ADMIN.value:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    try:
        result = await db.users.delete_one({"id": user_id})
        
        if result.deleted_count == 0:
            raise HTTPException(status_code=404, detail="User not found")
        
        return {"success": True, "message": "User deleted successfully"}
    except HTTPException:
        raise
    except Exception as e:
        logging.error(f"Failed to delete user: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to delete user: {str(e)}")

# SMTP Configuration endpoints
@api_router.get("/smtp/config")
async def get_smtp_config(current_user: dict = Depends(verify_token)):
    """Get SMTP configuration (admin only)"""
    if current_user.get("role") != UserRole.ADMIN.value:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    config = await smtp_service.get_config()
    # Don't return sensitive password in response
    response_config = config.copy()
    if "password" in response_config and response_config["password"]:
        response_config["password"] = "***"
    return response_config

@api_router.put("/smtp/config")
async def update_smtp_config(config_update: SMTPConfigUpdate, current_user: dict = Depends(verify_token)):
    """Update SMTP configuration (admin only)"""
    if current_user.get("role") != UserRole.ADMIN.value:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    update_data = {k: v for k, v in config_update.dict().items() if v is not None}
    
    if not update_data:
        raise HTTPException(status_code=400, detail="No valid fields provided for update")
    
    try:
        updated_config = await smtp_service.update_config(update_data)
        
        # Don't return sensitive password in response
        response_config = updated_config.copy()
        if "password" in response_config and response_config["password"]:
            response_config["password"] = "***"
        
        return {"message": "SMTP configuration updated successfully", "config": response_config}
    except Exception as e:
        logging.error(f"Failed to update SMTP config: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to update configuration: {str(e)}")

@api_router.post("/smtp/test-connection")
async def test_smtp_connection(current_user: dict = Depends(verify_token)):
    """Test SMTP connection (admin only)"""
    if current_user.get("role") != UserRole.ADMIN.value:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    try:
        result = await smtp_service.test_connection()
        return result
    except Exception as e:
        logging.error(f"SMTP connection test failed: {str(e)}")
        return {"success": False, "message": f"Connection test failed: {str(e)}"}

@api_router.post("/smtp/test-email")
async def send_smtp_test_email(test_request: SMTPTestRequest, current_user: dict = Depends(verify_token)):
    """Send test email via SMTP (admin only)"""
    if current_user.get("role") != UserRole.ADMIN.value:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    try:
        result = await smtp_service.send_test_email(
            test_request.recipient_email,
            test_request.subject,
            test_request.message
        )
        return result
    except Exception as e:
        logging.error(f"SMTP test email failed: {str(e)}")
        return {"success": False, "message": f"Test email failed: {str(e)}"}

@api_router.get("/smtp/status")
async def get_smtp_status(current_user: dict = Depends(verify_token)):
    """Get SMTP service status"""
    if current_user.get("role") != UserRole.ADMIN.value:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    config = await smtp_service.get_config()
    
    return {
        "enabled": config.get("enabled", False),
        "configured": bool(config.get("server") and config.get("from_email")),
        "server": config.get("server", "Not configured"),
        "port": config.get("port", 587),
        "from_email": config.get("from_email", "Not configured"),
        "from_name": config.get("from_name", "ERM System"),
        "use_tls": config.get("use_tls", True),
        "use_ssl": config.get("use_ssl", False),
        "last_updated": config.get("updated_at")
    }

# SSL Certificate Management endpoints
@api_router.post("/ssl/upload-certificate")
async def upload_ssl_certificate(upload_data: SSLCertificateUpload, current_user: dict = Depends(verify_token)):
    """Upload SSL certificate (admin only)"""
    if current_user.get("role") != UserRole.ADMIN.value:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    try:
        result = await ssl_service.upload_certificate(upload_data.dict(), current_user["user_id"])
        if result["success"]:
            return result
        else:
            raise HTTPException(status_code=400, detail=result["message"])
    except HTTPException:
        raise
    except Exception as e:
        logging.error(f"SSL certificate upload failed: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Certificate upload failed: {str(e)}")

@api_router.get("/ssl/certificates")
async def get_ssl_certificates(current_user: dict = Depends(verify_token)):
    """Get all SSL certificates (admin only)"""
    if current_user.get("role") != UserRole.ADMIN.value:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    try:
        result = await ssl_service.get_certificates()
        if result["success"]:
            return result
        else:
            raise HTTPException(status_code=500, detail=result["message"])
    except Exception as e:
        logging.error(f"Failed to retrieve SSL certificates: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to retrieve certificates: {str(e)}")

@api_router.post("/ssl/activate/{certificate_id}")
async def activate_ssl_certificate(certificate_id: str, current_user: dict = Depends(verify_token)):
    """Activate SSL certificate (admin only)"""
    if current_user.get("role") != UserRole.ADMIN.value:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    try:
        result = await ssl_service.activate_certificate(certificate_id)
        if result["success"]:
            return result
        else:
            raise HTTPException(status_code=400, detail=result["message"])
    except Exception as e:
        logging.error(f"SSL certificate activation failed: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Certificate activation failed: {str(e)}")

@api_router.post("/ssl/deploy/{certificate_id}")
async def deploy_ssl_certificate(certificate_id: str, current_user: dict = Depends(verify_token)):
    """Deploy SSL certificate to nginx (admin only)"""
    if current_user.get("role") != UserRole.ADMIN.value:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    try:
        result = await ssl_service.deploy_certificate(certificate_id)
        if result["success"]:
            return result
        else:
            raise HTTPException(status_code=400, detail=result["message"])
    except Exception as e:
        logging.error(f"SSL certificate deployment failed: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Certificate deployment failed: {str(e)}")

@api_router.delete("/ssl/certificates/{certificate_id}")
async def delete_ssl_certificate(certificate_id: str, current_user: dict = Depends(verify_token)):
    """Delete SSL certificate (admin only)"""
    if current_user.get("role") != UserRole.ADMIN.value:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    try:
        result = await ssl_service.delete_certificate(certificate_id)
        if result["success"]:
            return result
        else:
            raise HTTPException(status_code=400, detail=result["message"])
    except Exception as e:
        logging.error(f"SSL certificate deletion failed: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Certificate deletion failed: {str(e)}")

@api_router.get("/ssl/status")
async def get_ssl_status(current_user: dict = Depends(verify_token)):
    """Get SSL configuration status"""
    if current_user.get("role") != UserRole.ADMIN.value:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    try:
        # Get active certificate
        active_cert = await db.ssl_certificates.find_one({"is_active": True})
        
        if not active_cert:
            return {
                "ssl_enabled": False,
                "certificate_id": None,
                "certificate_name": None,
                "certificate_domains": [],
                "certificate_expires": None,
                "days_until_expiry": None,
                "nginx_config_generated": False,
                "last_deployed": None
            }
        
        days_until_expiry = (active_cert["valid_until"] - datetime.utcnow()).days if active_cert.get("valid_until") else None
        
        return {
            "ssl_enabled": True,
            "certificate_id": active_cert["id"],
            "certificate_name": active_cert["name"],
            "certificate_domains": active_cert.get("domains", []),
            "certificate_expires": active_cert.get("valid_until"),
            "days_until_expiry": days_until_expiry,
            "nginx_config_generated": True,
            "last_deployed": active_cert.get("last_deployed")
        }
        
    except Exception as e:
        logging.error(f"Failed to get SSL status: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to get SSL status: {str(e)}")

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

# Helper function to create a version snapshot
async def create_risk_version(existing_risk: dict, updated_by: str, updated_by_name: str):
    """Create a version snapshot of the current risk state"""
    try:
        # Get the next version number for this risk
        latest_version = await db.risk_versions.find_one(
            {"risk_id": existing_risk["id"]},
            sort=[("version_number", -1)]
        )
        next_version = (latest_version["version_number"] + 1) if latest_version else 1
        
        # Create version snapshot
        version_data = {
            "id": str(uuid.uuid4()),
            "risk_id": existing_risk["id"],
            "version_number": next_version,
            "updated_by": updated_by,
            "updated_by_name": updated_by_name,
            "updated_at": datetime.utcnow(),
            
            # Snapshot of all risk fields
            "title": existing_risk.get("title"),
            "description": existing_risk.get("description"),
            "category": existing_risk.get("category"),
            "owner_id": existing_risk.get("owner_id"),
            "owner_name": existing_risk.get("owner_name"),
            "owner_email": existing_risk.get("owner_email"),
            "likelihood": existing_risk.get("likelihood"),
            "impact": existing_risk.get("impact"),
            "impact_unit": existing_risk.get("impact_unit", "score"),
            "inherent_score": existing_risk.get("inherent_score", 0.0),
            "residual_likelihood": existing_risk.get("residual_likelihood"),
            "residual_impact": existing_risk.get("residual_impact"),
            "residual_score": existing_risk.get("residual_score"),
            "status": existing_risk.get("status"),
            "tags": existing_risk.get("tags", []),
            "strategic_goals": existing_risk.get("strategic_goals"),
            "control_description": existing_risk.get("control_description"),
            "opportunity_description": existing_risk.get("opportunity_description"),
            "opportunity_impact": existing_risk.get("opportunity_impact"),
            "opportunity_likelihood": existing_risk.get("opportunity_likelihood"),
            "related_department": existing_risk.get("related_department"),
            "kri_id": existing_risk.get("kri_id"),
            "kri_category": existing_risk.get("kri_category"),
            "kri_type": existing_risk.get("kri_type"),
            "kri_threshold_value": existing_risk.get("kri_threshold_value"),
            "kri_current_value": existing_risk.get("kri_current_value"),
            "kri_unit": existing_risk.get("kri_unit"),
            "kri_target_frequency": existing_risk.get("kri_target_frequency"),
            "kri_description": existing_risk.get("kri_description"),
            
            # Original timestamps
            "original_created_at": existing_risk.get("created_at"),
            "original_updated_at": existing_risk.get("updated_at")
        }
        
        # Insert version into database
        await db.risk_versions.insert_one(version_data)
        return next_version
        
    except Exception as e:
        logging.error(f"Error creating risk version: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error creating version: {str(e)}")

@api_router.put("/risks/{risk_id}", response_model=Risk)
async def update_risk(
    risk_id: str, 
    risk_update: RiskUpdate, 
    background_tasks: BackgroundTasks, 
    current_user: dict = Depends(verify_token)
):
    """Update an existing risk with version history"""
    try:
        # Check if risk exists
        existing_risk = await db.risks.find_one({"id": risk_id})
        if not existing_risk:
            raise HTTPException(status_code=404, detail="Risk not found")
        
        # Create version snapshot before updating (skip if no actual changes)
        update_data = {k: v for k, v in risk_update.dict().items() if v is not None}
        if update_data:  # Only create version if there are actual changes
            await create_risk_version(
                existing_risk, 
                current_user.get("id", "unknown"), 
                current_user.get("full_name", "Unknown User")
            )
        
        # Recalculate scores if likelihood or impact changed
        if "likelihood" in update_data or "impact" in update_data or "impact_unit" in update_data:
            likelihood = update_data.get("likelihood", existing_risk.get("likelihood"))
            impact = update_data.get("impact", existing_risk.get("impact"))
            impact_unit = update_data.get("impact_unit", existing_risk.get("impact_unit"))
            update_data["inherent_score"] = calculate_risk_score(likelihood, impact, impact_unit)
        
        # Recalculate residual score if residual likelihood or impact changed
        if "residual_likelihood" in update_data or "residual_impact" in update_data:
            residual_likelihood = update_data.get("residual_likelihood", existing_risk.get("residual_likelihood"))
            residual_impact = update_data.get("residual_impact", existing_risk.get("residual_impact"))
            impact_unit = update_data.get("impact_unit", existing_risk.get("impact_unit"))
            
            if residual_likelihood and residual_impact:
                update_data["residual_score"] = calculate_risk_score(residual_likelihood, residual_impact, impact_unit)
            else:
                update_data["residual_score"] = None
        
        # Update the timestamp
        update_data["updated_at"] = datetime.utcnow()
        
        # Update the risk in database
        result = await db.risks.update_one(
            {"id": risk_id},
            {"$set": update_data}
        )
        
        if result.matched_count == 0:
            raise HTTPException(status_code=404, detail="Risk not found")
        
        # Get the updated risk
        updated_risk_doc = await db.risks.find_one({"id": risk_id})
        updated_risk_doc["_id"] = str(updated_risk_doc["_id"])
        updated_risk = Risk(**updated_risk_doc)
        
        # Send notification to risk owner if owner_email exists
        owner_email = updated_risk_doc.get("owner_email")
        if owner_email:
            background_tasks.add_task(
                email_service.send_risk_notification,
                updated_risk.dict(),
                "risk_updated",
                owner_email
            )
        
        return updated_risk
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error updating risk: {str(e)}")

@api_router.delete("/risks/{risk_id}")
async def delete_risk(risk_id: str, current_user: dict = Depends(verify_token)):
    """Delete a risk"""
    try:
        result = await db.risks.delete_one({"id": risk_id})
        
        if result.deleted_count == 0:
            raise HTTPException(status_code=404, detail="Risk not found")
        
        return {"message": "Risk deleted successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error deleting risk: {str(e)}")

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

# Risk Version Management Endpoints
@api_router.get("/risks/{risk_id}/versions")
async def get_risk_versions(risk_id: str, current_user: dict = Depends(verify_token)):
    """Get version history for a specific risk"""
    try:
        # Check if risk exists
        risk = await db.risks.find_one({"id": risk_id})
        if not risk:
            raise HTTPException(status_code=404, detail="Risk not found")
        
        # Get all versions for this risk
        versions_cursor = db.risk_versions.find({"risk_id": risk_id}).sort("version_number", -1)
        versions = []
        
        async for version_doc in versions_cursor:
            version_doc.pop("_id", None)  # Remove MongoDB _id
            versions.append(version_doc)
        
        # Log audit trail
        audit_data = {
            "id": str(uuid.uuid4()),
            "risk_id": risk_id,
            "user_id": current_user.get("id", "unknown"),
            "user_name": current_user.get("full_name", "Unknown User"),
            "action": "viewed_history",
            "details": {"versions_count": len(versions)},
            "timestamp": datetime.utcnow()
        }
        await db.risk_version_audits.insert_one(audit_data)
        
        return {
            "risk_id": risk_id,
            "risk_title": risk.get("title", "Unknown"),
            "versions": versions,
            "total_versions": len(versions)
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching risk versions: {str(e)}")

@api_router.post("/risks/{risk_id}/versions/compare")
async def compare_risk_versions(
    risk_id: str, 
    compare_request: RiskVersionCompare, 
    current_user: dict = Depends(verify_token)
):
    """Compare two versions of a risk"""
    try:
        # Validate risk exists
        risk = await db.risks.find_one({"id": risk_id})
        if not risk:
            raise HTTPException(status_code=404, detail="Risk not found")
        
        if compare_request.risk_id != risk_id:
            raise HTTPException(status_code=400, detail="Risk ID mismatch")
        
        # Get version1 (always a historical version)
        version1 = await db.risk_versions.find_one({
            "risk_id": risk_id, 
            "version_number": compare_request.version1
        })
        if not version1:
            raise HTTPException(status_code=404, detail=f"Version {compare_request.version1} not found")
        
        # Handle version2 - can be another version or "current"
        if compare_request.version2 == "current" or compare_request.version2 is None:
            # Compare with current risk state
            version2 = dict(risk)  # Use current risk as version2
            version2["version_number"] = "current"
            version2["updated_by_name"] = "Current State"
        else:
            # Compare with another historical version
            version2 = await db.risk_versions.find_one({
                "risk_id": risk_id, 
                "version_number": compare_request.version2
            })
            if not version2:
                raise HTTPException(status_code=404, detail=f"Version {compare_request.version2} not found")
        
        # Remove MongoDB _id fields
        version1.pop("_id", None)
        if "_id" in version2:
            version2.pop("_id", None)
        
        # Calculate differences
        differences = []
        comparable_fields = [
            "title", "description", "category", "owner_name", "owner_email",
            "likelihood", "impact", "impact_unit", "inherent_score",
            "residual_likelihood", "residual_impact", "residual_score",
            "status", "tags", "strategic_goals", "control_description",
            "opportunity_description", "opportunity_impact", "opportunity_likelihood",
            "related_department", "kri_id", "kri_current_value"
        ]
        
        for field in comparable_fields:
            val1 = version1.get(field)
            val2 = version2.get(field)
            
            if val1 != val2:
                differences.append({
                    "field": field,
                    "version1_value": val1,
                    "version2_value": val2,
                    "field_type": type(val1).__name__ if val1 is not None else "NoneType"
                })
        
        # Log audit trail
        audit_data = {
            "id": str(uuid.uuid4()),
            "risk_id": risk_id,
            "user_id": current_user.get("id", "unknown"),
            "user_name": current_user.get("full_name", "Unknown User"),
            "action": "compared_versions",
            "details": {
                "version1": compare_request.version1,
                "version2": compare_request.version2,
                "differences_count": len(differences)
            },
            "timestamp": datetime.utcnow()
        }
        await db.risk_version_audits.insert_one(audit_data)
        
        return {
            "risk_id": risk_id,
            "risk_title": risk.get("title", "Unknown"),
            "version1": version1,
            "version2": version2,
            "differences": differences,
            "differences_count": len(differences)
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error comparing risk versions: {str(e)}")

@api_router.post("/risks/{risk_id}/versions/rollback")
async def rollback_risk_version(
    risk_id: str, 
    rollback_request: RiskVersionRollback, 
    current_user: dict = Depends(verify_token)
):
    """Rollback risk to a previous version"""
    try:
        # Check if risk exists
        current_risk = await db.risks.find_one({"id": risk_id})
        if not current_risk:
            raise HTTPException(status_code=404, detail="Risk not found")
        
        if rollback_request.risk_id != risk_id:
            raise HTTPException(status_code=400, detail="Risk ID mismatch")
        
        # Get target version
        target_version = await db.risk_versions.find_one({
            "risk_id": risk_id, 
            "version_number": rollback_request.target_version
        })
        
        if not target_version:
            raise HTTPException(status_code=404, detail=f"Version {rollback_request.target_version} not found")
        
        # Create version of current state before rollback
        await create_risk_version(
            current_risk, 
            current_user.get("id", "unknown"), 
            f"{current_user.get('full_name', 'Unknown User')} (before rollback)"
        )
        
        # Prepare rollback data (exclude version-specific fields)
        rollback_data = {
            "title": target_version.get("title"),
            "description": target_version.get("description"),
            "category": target_version.get("category"),
            "owner_id": target_version.get("owner_id"),
            "owner_name": target_version.get("owner_name"),
            "owner_email": target_version.get("owner_email"),
            "likelihood": target_version.get("likelihood"),
            "impact": target_version.get("impact"),
            "impact_unit": target_version.get("impact_unit"),
            "inherent_score": target_version.get("inherent_score"),
            "residual_likelihood": target_version.get("residual_likelihood"),
            "residual_impact": target_version.get("residual_impact"),
            "residual_score": target_version.get("residual_score"),
            "status": target_version.get("status"),
            "tags": target_version.get("tags", []),
            "strategic_goals": target_version.get("strategic_goals"),
            "control_description": target_version.get("control_description"),
            "opportunity_description": target_version.get("opportunity_description"),
            "opportunity_impact": target_version.get("opportunity_impact"),
            "opportunity_likelihood": target_version.get("opportunity_likelihood"),
            "related_department": target_version.get("related_department"),
            "kri_id": target_version.get("kri_id"),
            "kri_category": target_version.get("kri_category"),
            "kri_type": target_version.get("kri_type"),
            "kri_threshold_value": target_version.get("kri_threshold_value"),
            "kri_current_value": target_version.get("kri_current_value"),
            "kri_unit": target_version.get("kri_unit"),
            "kri_target_frequency": target_version.get("kri_target_frequency"),
            "kri_description": target_version.get("kri_description"),
            "updated_at": datetime.utcnow()
        }
        
        # Update the risk
        result = await db.risks.update_one(
            {"id": risk_id},
            {"$set": rollback_data}
        )
        
        if result.matched_count == 0:
            raise HTTPException(status_code=404, detail="Risk not found during rollback")
        
        # Get updated risk
        updated_risk = await db.risks.find_one({"id": risk_id})
        
        # Log audit trail
        audit_data = {
            "id": str(uuid.uuid4()),
            "risk_id": risk_id,
            "user_id": current_user.get("id", "unknown"),
            "user_name": current_user.get("full_name", "Unknown User"),
            "action": "rolled_back",
            "details": {
                "target_version": rollback_request.target_version,
                "reason": rollback_request.reason or "No reason provided"
            },
            "timestamp": datetime.utcnow()
        }
        await db.risk_version_audits.insert_one(audit_data)
        
        return {
            "message": f"Risk successfully rolled back to version {rollback_request.target_version}",
            "risk_id": risk_id,
            "rolled_back_to_version": rollback_request.target_version,
            "reason": rollback_request.reason,
            "updated_risk": Risk(**updated_risk)
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error rolling back risk version: {str(e)}")

@api_router.get("/risks/{risk_id}/versions/audit")
async def get_risk_version_audit(risk_id: str, current_user: dict = Depends(verify_token)):
    """Get audit trail for risk version operations"""
    try:
        # Check if risk exists
        risk = await db.risks.find_one({"id": risk_id})
        if not risk:
            raise HTTPException(status_code=404, detail="Risk not found")
        
        # Get audit records
        audit_cursor = db.risk_version_audits.find({"risk_id": risk_id}).sort("timestamp", -1)
        audit_records = []
        
        async for audit_doc in audit_cursor:
            audit_doc.pop("_id", None)  # Remove MongoDB _id
            audit_records.append(audit_doc)
        
        return {
            "risk_id": risk_id,
            "risk_title": risk.get("title", "Unknown"),
            "audit_records": audit_records,
            "total_operations": len(audit_records)
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching version audit: {str(e)}")

# Add the rest of the routes here...
# For brevity, I'll include the key LDAPS routes and a few others
# The full file would include all the remaining routes from the original

# Risk Appetite Models with 6-Level Classification
class KRIThreshold(BaseModel):
    threshold_green: float
    threshold_amber: float
    threshold_red: float

class KRI(BaseModel):
    id: str
    name: str
    target: Optional[float] = None
    current: Optional[float] = None
    unit: str = "%"
    logic: str = "ascending"  # "ascending" or "descending"
    reference: float = 0
    in_tolerance: float = 0  
    out_of_tolerance: float = 0
    threshold_green: float = 0  # Keep for backward compatibility
    threshold_amber: float = 0
    threshold_red: float = 0

class RiskAppetiteCategory(BaseModel):
    statement: str = ""
    score_thresholds: dict = {"low": 0, "medium": 0, "high": 0}
    kris: List[KRI] = []

class RiskAppetiteThresholds(BaseModel):
    kri_thresholds: dict

class RiskClassification(BaseModel):
    level: str  # "very_low", "low", "medium", "high", "very_high", "critical"
    label: str  # "Very Low", "Low", "Medium", "High", "Very High", "Critical"
    color_rgb: str  # RGB color values
    description: str

# Risk Classification Engine
def calculate_risk_classification(risk_value: float, kri: KRI) -> RiskClassification:
    """
    Calculate 6-level risk classification based on KRI thresholds and logic
    
    Args:
        risk_value: The calculated risk value to classify
        kri: KRI configuration with reference, in_tolerance, out_of_tolerance values and logic
    
    Returns:
        RiskClassification with level, label, color, and description
    """
    
    reference = kri.reference
    in_tolerance = kri.in_tolerance
    out_of_tolerance = kri.out_of_tolerance
    logic = kri.logic
    
    # Calculate median values for 6-level classification
    if logic == "ascending":
        # Higher values = More Risk
        median_ref_tolerance = (reference + in_tolerance) / 2
        median_tolerance_critical = (in_tolerance + out_of_tolerance) / 2
        
        if risk_value <= reference:
            return RiskClassification(
                level="very_low",
                label="Very Low",
                color_rgb="rgb(34, 197, 94)",  # Green
                description=f"Risk value ({risk_value}) is at or below reference level ({reference})"
            )
        elif risk_value < median_ref_tolerance:
            return RiskClassification(
                level="low", 
                label="Low",
                color_rgb="rgb(250, 180, 20)",  # Yellow
                description=f"Risk value ({risk_value}) is between reference ({reference}) and median ({median_ref_tolerance})"
            )
        elif risk_value <= in_tolerance:
            return RiskClassification(
                level="medium",
                label="Medium", 
                color_rgb="rgb(255, 100, 0)",  # Orange
                description=f"Risk value ({risk_value}) is between median ({median_ref_tolerance}) and in-tolerance ({in_tolerance})"
            )
        elif risk_value < median_tolerance_critical:
            return RiskClassification(
                level="high",
                label="High",
                color_rgb="rgb(170, 30, 0)",  # Red
                description=f"Risk value ({risk_value}) is between in-tolerance ({in_tolerance}) and median ({median_tolerance_critical})"
            )
        elif risk_value < out_of_tolerance:
            return RiskClassification(
                level="very_high",
                label="Very High", 
                color_rgb="rgb(100, 0, 0)",  # Dark Red
                description=f"Risk value ({risk_value}) is between median ({median_tolerance_critical}) and out-of-tolerance ({out_of_tolerance})"
            )
        else:
            return RiskClassification(
                level="critical",
                label="Critical",
                color_rgb="rgb(0, 0, 0)",  # Black
                description=f"Risk value ({risk_value}) is at or above critical level ({out_of_tolerance})"
            )
    
    else:  # descending logic
        # Lower values = More Risk
        median_ref_tolerance = (reference + in_tolerance) / 2
        median_tolerance_critical = (in_tolerance + out_of_tolerance) / 2
        
        if risk_value >= reference:
            return RiskClassification(
                level="very_low",
                label="Very Low",
                color_rgb="rgb(34, 197, 94)",  # Green
                description=f"Risk value ({risk_value}) is at or above reference level ({reference})"
            )
        elif risk_value > median_ref_tolerance:
            return RiskClassification(
                level="low",
                label="Low", 
                color_rgb="rgb(250, 180, 20)",  # Yellow
                description=f"Risk value ({risk_value}) is between median ({median_ref_tolerance}) and reference ({reference})"
            )
        elif risk_value >= in_tolerance:
            return RiskClassification(
                level="medium",
                label="Medium",
                color_rgb="rgb(255, 100, 0)",  # Orange  
                description=f"Risk value ({risk_value}) is between in-tolerance ({in_tolerance}) and median ({median_ref_tolerance})"
            )
        elif risk_value > median_tolerance_critical:
            return RiskClassification(
                level="high", 
                label="High",
                color_rgb="rgb(170, 30, 0)",  # Red
                description=f"Risk value ({risk_value}) is between median ({median_tolerance_critical}) and in-tolerance ({in_tolerance})"
            )
        elif risk_value > out_of_tolerance:
            return RiskClassification(
                level="very_high",
                label="Very High",
                color_rgb="rgb(100, 0, 0)",  # Dark Red
                description=f"Risk value ({risk_value}) is between out-of-tolerance ({out_of_tolerance}) and median ({median_tolerance_critical})"
            )
        else:
            return RiskClassification(
                level="critical",
                label="Critical", 
                color_rgb="rgb(0, 0, 0)",  # Black
                description=f"Risk value ({risk_value}) is at or below critical level ({out_of_tolerance})"
            )

# Enhanced Risk Classification for Risk Scores
def calculate_score_based_classification(risk_score: float, category: str, appetites: dict) -> RiskClassification:
    """
    Calculate risk classification based on risk scores and appetite thresholds
    
    Args:
        risk_score: The calculated risk score (inherent or residual)
        category: Risk category (financial, operational, etc.)
        appetites: Risk appetite configuration
        
    Returns:
        RiskClassification with 6-level classification
    """
    
    if category not in appetites or "score_thresholds" not in appetites[category]:
        # Default classification if no specific appetite defined
        if risk_score <= 5:
            level, label, color = "very_low", "Very Low", "rgb(34, 197, 94)"
        elif risk_score <= 10:
            level, label, color = "low", "Low", "rgb(250, 180, 20)"
        elif risk_score <= 15:
            level, label, color = "medium", "Medium", "rgb(255, 100, 0)"
        elif risk_score <= 20:
            level, label, color = "high", "High", "rgb(170, 30, 0)"
        elif risk_score <= 25:
            level, label, color = "very_high", "Very High", "rgb(100, 0, 0)"
        else:
            level, label, color = "critical", "Critical", "rgb(0, 0, 0)"
            
        return RiskClassification(
            level=level,
            label=label, 
            color_rgb=color,
            description=f"Risk score ({risk_score}) classified using default thresholds"
        )
    
    # Use category-specific appetite thresholds
    thresholds = appetites[category]["score_thresholds"] 
    low_threshold = thresholds.get("low", 8)
    medium_threshold = thresholds.get("medium", 15) 
    high_threshold = thresholds.get("high", 25)
    
    # Calculate 6-level classification based on appetite thresholds
    median_low_medium = (low_threshold + medium_threshold) / 2
    median_medium_high = (medium_threshold + high_threshold) / 2
    critical_threshold = high_threshold * 1.2  # 20% above high threshold
    
    if risk_score <= low_threshold:
        return RiskClassification(
            level="very_low",
            label="Very Low",
            color_rgb="rgb(34, 197, 94)",
            description=f"Risk score ({risk_score}) is within low appetite threshold ({low_threshold})"
        )
    elif risk_score <= median_low_medium:
        return RiskClassification(
            level="low",
            label="Low", 
            color_rgb="rgb(250, 180, 20)",
            description=f"Risk score ({risk_score}) is between low ({low_threshold}) and median ({median_low_medium})"
        )
    elif risk_score <= medium_threshold:
        return RiskClassification(
            level="medium",
            label="Medium",
            color_rgb="rgb(255, 100, 0)",
            description=f"Risk score ({risk_score}) is between median ({median_low_medium}) and medium threshold ({medium_threshold})"
        )
    elif risk_score <= median_medium_high:
        return RiskClassification(
            level="high",
            label="High", 
            color_rgb="rgb(170, 30, 0)",
            description=f"Risk score ({risk_score}) is between medium ({medium_threshold}) and median ({median_medium_high})"
        )
    elif risk_score <= high_threshold:
        return RiskClassification(
            level="very_high",
            label="Very High",
            color_rgb="rgb(100, 0, 0)",
            description=f"Risk score ({risk_score}) is between median ({median_medium_high}) and high threshold ({high_threshold})"
        )
    else:
        return RiskClassification(
            level="critical", 
            label="Critical",
            color_rgb="rgb(0, 0, 0)",
            description=f"Risk score ({risk_score}) exceeds high threshold ({high_threshold})"
        )

# Risk Appetite Endpoints
@api_router.get("/risk-appetite/kri-thresholds")
async def get_kri_thresholds(current_user: dict = Depends(verify_token)):
    """Get risk appetite KRI thresholds for all categories with new 6-level structure"""
    try:
        # First try to fetch from database
        stored_config = await db.risk_appetite.find_one({})
        
        if stored_config and "kri_thresholds" in stored_config:
            # Return stored configuration
            stored_config.pop("_id", None)  # Remove MongoDB _id
            return stored_config
        else:
            # Return default configuration if none exists in database
            default_thresholds = {
                "financial": {
                    "statement": "We have a moderate appetite for financial risks that support strategic growth while maintaining financial stability and regulatory capital requirements.",
                    "score_thresholds": {"low": 8, "medium": 15, "high": 25},
                    "kris": [
                        {
                            "id": "fin_001",
                            "name": "EBITDA",
                            "unit": "TL",
                            "logic": "ascending",
                            "reference": 100000,
                            "in_tolerance": 200000, 
                            "out_of_tolerance": 300000,
                            "description": "Earnings before interest, taxes, depreciation, and amortization"
                        },
                        {
                            "id": "fin_002",
                            "name": "Return on Equity (ROE)",
                            "unit": "%",
                            "logic": "descending",
                            "reference": 15,
                            "in_tolerance": 12,
                            "out_of_tolerance": 8,
                            "description": "Return on equity ratio"
                        }
                    ]
                },
                "operational": {
                    "statement": "We maintain low tolerance for operational risks that could significantly impact business continuity and service delivery.",
                    "score_thresholds": {"low": 6, "medium": 12, "high": 20},
                    "kris": [
                        {
                            "id": "op_001",
                            "name": "System Uptime",
                            "unit": "%",
                            "logic": "descending",
                            "reference": 99.9,
                            "in_tolerance": 99.5,
                            "out_of_tolerance": 98.0,
                            "description": "System availability percentage"
                        },
                        {
                            "id": "op_002",
                            "name": "Process Error Rate",
                            "unit": "%",
                            "logic": "ascending",
                            "reference": 0.1,
                            "in_tolerance": 0.5,
                            "out_of_tolerance": 1.0,
                            "description": "Process error rate percentage"
                        }
                    ]
                },
                "market": {
                    "statement": "We accept moderate market risk exposure in line with our diversification strategy and market position.",
                    "score_thresholds": {"low": 8, "medium": 14, "high": 22},
                    "kris": [
                        {
                            "id": "mkt_001",
                            "name": "Market Share",
                            "unit": "%",
                            "logic": "descending",
                            "reference": 15,
                            "in_tolerance": 13,
                            "out_of_tolerance": 11,
                            "description": "Company market share percentage"
                        },
                        {
                            "id": "mkt_002",
                            "name": "Revenue Volatility",
                            "unit": "%", 
                            "logic": "ascending",
                            "reference": 10,
                            "in_tolerance": 15,
                            "out_of_tolerance": 20,
                            "description": "Revenue volatility percentage"
                        }
                    ]
                },
                "compliance_reputational": {
                    "statement": "We have zero tolerance for compliance breaches and maintain strict controls to protect our reputation and regulatory standing.",
                    "score_thresholds": {"low": 4, "medium": 8, "high": 12},
                    "kris": [
                        {
                            "id": "comp_001",
                            "name": "Regulatory Violations",
                            "unit": "count",
                            "logic": "ascending",
                            "reference": 0,
                            "in_tolerance": 1,
                            "out_of_tolerance": 2,
                            "description": "Number of regulatory violations"
                        },
                        {
                            "id": "comp_002",
                            "name": "Reputation Score",
                            "unit": "score",
                            "logic": "descending",
                            "reference": 85,
                            "in_tolerance": 75,
                            "out_of_tolerance": 65,
                            "description": "Corporate reputation score"
                        }
                    ]
                },
                "strategic": {
                    "statement": "We accept strategic risks that align with our long-term objectives and provide sustainable competitive advantage.",
                    "score_thresholds": {"low": 8, "medium": 12, "high": 20},
                    "kris": [
                        {
                            "id": "str_001",
                            "name": "Strategic Initiative Success Rate",
                            "unit": "%",
                            "logic": "descending",
                            "reference": 80,
                            "in_tolerance": 70,
                            "out_of_tolerance": 60,
                            "description": "Success rate of strategic initiatives"
                        },
                        {
                            "id": "str_002",
                            "name": "Innovation Investment",
                            "unit": "% of revenue",
                            "logic": "descending",
                            "reference": 15,
                            "in_tolerance": 10,
                            "out_of_tolerance": 5,
                            "description": "Innovation investment as percentage of revenue"
                        }
                    ]
                },
                "external": {
                    "statement": "We actively monitor and prepare for external risks while maintaining operational resilience against factors beyond our direct control.",
                    "score_thresholds": {"low": 7, "medium": 13, "high": 21},
                    "kris": [
                        {
                            "id": "ext_001",
                            "name": "Supply Chain Disruption",
                            "unit": "days",
                            "logic": "ascending",
                            "reference": 1,
                            "in_tolerance": 3,
                            "out_of_tolerance": 7,
                            "description": "Days of supply chain disruption per year"
                        },
                        {
                            "id": "ext_002",
                            "name": "ESG Score",
                            "unit": "score",
                            "logic": "descending",
                            "reference": 85,
                            "in_tolerance": 75,
                            "out_of_tolerance": 65,
                            "description": "Environmental, Social, Governance score"
                        }
                    ]
                }
            }
            
            return {"kri_thresholds": default_thresholds}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching KRI thresholds: {str(e)}")

@api_router.put("/risk-appetite/kri-thresholds")
async def update_kri_thresholds(
    thresholds: dict,
    current_user: dict = Depends(verify_token)
):
    """Update risk appetite KRI thresholds"""
    try:
        # Save to database - replace the existing document or create new one
        result = await db.risk_appetite.replace_one(
            {},  # Find any existing document (assuming single config document)
            {"kri_thresholds": thresholds},
            upsert=True  # Create if doesn't exist
        )
        
        return {
            "message": "Risk appetite thresholds updated successfully", 
            "updated_categories": list(thresholds.keys()),
            "upserted_id": str(result.upserted_id) if result.upserted_id else None,
            "modified_count": result.modified_count
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error updating KRI thresholds: {str(e)}")

# Risk Category Management Endpoints (Admin Only)
@api_router.post("/risk-appetite/categories")
async def create_risk_category(
    category_data: dict,
    current_user: dict = Depends(verify_token)
):
    """Create a new risk category (Admin only)"""
    try:
        # Check if user is admin
        if current_user.get("role") != "admin":
            raise HTTPException(status_code=403, detail="Admin access required")
        
        # Validate required fields
        required_fields = ["key", "name", "description", "statement", "score_thresholds"]
        for field in required_fields:
            if field not in category_data:
                raise HTTPException(status_code=400, detail=f"Missing required field: {field}")
        
        category_key = category_data["key"]
        
        # Validate category key format (alphanumeric + underscore only)
        import re
        if not re.match(r'^[a-z_]+$', category_key):
            raise HTTPException(status_code=400, detail="Category key must contain only lowercase letters and underscores")
        
        # Get current risk appetite configuration
        stored_config = await db.risk_appetite.find_one({})
        
        if stored_config and "kri_thresholds" in stored_config:
            current_thresholds = stored_config["kri_thresholds"]
        else:
            # Start with default configuration
            response = await get_kri_thresholds(current_user)
            current_thresholds = response["kri_thresholds"]
        
        # Check if category already exists
        if category_key in current_thresholds:
            raise HTTPException(status_code=409, detail=f"Category '{category_key}' already exists")
        
        # Create new category structure
        new_category = {
            "statement": category_data["statement"],
            "score_thresholds": category_data["score_thresholds"],
            "kris": category_data.get("kris", [])  # Optional KRIs array
        }
        
        # Validate score_thresholds structure
        score_thresholds = category_data["score_thresholds"]
        if not all(key in score_thresholds for key in ["low", "medium", "high"]):
            raise HTTPException(status_code=400, detail="score_thresholds must contain low, medium, and high values")
        
        # Add new category to current thresholds
        current_thresholds[category_key] = new_category
        
        # Save updated configuration
        result = await db.risk_appetite.replace_one(
            {},
            {"kri_thresholds": current_thresholds},
            upsert=True
        )
        
        return {
            "message": f"Risk category '{category_key}' created successfully",
            "category_key": category_key,
            "category": new_category
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error creating risk category: {str(e)}")

@api_router.delete("/risk-appetite/categories/{category_key}")
async def delete_risk_category(
    category_key: str,
    current_user: dict = Depends(verify_token)
):
    """Delete a risk category (Admin only)"""
    try:
        # Check if user is admin
        if current_user.get("role") != "admin":
            raise HTTPException(status_code=403, detail="Admin access required")
        
        # Prevent deletion of core categories
        core_categories = ["financial", "operational", "market", "compliance_reputational", "strategic", "external"]
        if category_key in core_categories:
            raise HTTPException(status_code=400, detail=f"Cannot delete core category '{category_key}'")
        
        # Check if any risks exist with this category
        existing_risks = await db.risks.count_documents({"category": category_key})
        if existing_risks > 0:
            raise HTTPException(
                status_code=409, 
                detail=f"Cannot delete category '{category_key}': {existing_risks} risks are assigned to this category. Please reassign or delete these risks first."
            )
        
        # Get current risk appetite configuration
        stored_config = await db.risk_appetite.find_one({})
        
        if not stored_config or "kri_thresholds" not in stored_config:
            raise HTTPException(status_code=404, detail="Risk appetite configuration not found")
        
        current_thresholds = stored_config["kri_thresholds"]
        
        # Check if category exists
        if category_key not in current_thresholds:
            raise HTTPException(status_code=404, detail=f"Category '{category_key}' not found")
        
        # Remove category from thresholds
        removed_category = current_thresholds.pop(category_key)
        
        # Save updated configuration
        result = await db.risk_appetite.replace_one(
            {},
            {"kri_thresholds": current_thresholds},
            upsert=True
        )
        
        return {
            "message": f"Risk category '{category_key}' deleted successfully",
            "deleted_category": {
                "key": category_key,
                "data": removed_category
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error deleting risk category: {str(e)}")

@api_router.get("/risk-appetite/categories/usage")
async def get_category_usage(current_user: dict = Depends(verify_token)):
    """Get usage statistics for all risk categories"""
    try:
        # Check if user is admin
        if current_user.get("role") != "admin":
            raise HTTPException(status_code=403, detail="Admin access required")
        
        # Get all categories from risk appetite configuration
        stored_config = await db.risk_appetite.find_one({})
        
        if stored_config and "kri_thresholds" in stored_config:
            categories = list(stored_config["kri_thresholds"].keys())
        else:
            # Use default categories
            response = await get_kri_thresholds(current_user)
            categories = list(response["kri_thresholds"].keys())
        
        # Get risk counts for each category
        usage_stats = {}
        for category in categories:
            risk_count = await db.risks.count_documents({"category": category})
            usage_stats[category] = {
                "risk_count": risk_count,
                "can_delete": category not in ["financial", "operational", "market", "compliance_reputational", "strategic", "external"] and risk_count == 0
            }
        
        return {
            "categories": usage_stats,
            "total_categories": len(categories)
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching category usage: {str(e)}")

# Action Management Endpoints
@api_router.get("/actions")
async def get_actions(current_user: dict = Depends(verify_token)):
    """Get all actions"""
    try:
        actions_cursor = db.actions.find()
        actions = []
        
        async for action_doc in actions_cursor:
            action_doc.pop("_id", None)  # Remove MongoDB _id
            actions.append(action_doc)
        
        return actions
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching actions: {str(e)}")

@api_router.post("/actions")
async def create_action(action_data: ActionCreate, current_user: dict = Depends(verify_token)):
    """Create a new action"""
    try:
        action = Action(**action_data.dict())
        action_dict = action.dict()
        
        # Insert into database
        result = await db.actions.insert_one(action_dict)
        
        # Return created action
        action_dict.pop("_id", None)
        return action_dict
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error creating action: {str(e)}")

@api_router.put("/actions/{action_id}")
async def update_action(
    action_id: str, 
    action_data: ActionUpdate, 
    current_user: dict = Depends(verify_token)
):
    """Update an existing action"""
    try:
        # Update fields that are provided
        update_data = {k: v for k, v in action_data.dict().items() if v is not None}
        update_data["updated_at"] = datetime.utcnow()
        
        result = await db.actions.update_one(
            {"id": action_id},
            {"$set": update_data}
        )
        
        if result.matched_count == 0:
            raise HTTPException(status_code=404, detail="Action not found")
            
        # Return updated action
        updated_action = await db.actions.find_one({"id": action_id})
        if updated_action:
            updated_action.pop("_id", None)
            return updated_action
        else:
            raise HTTPException(status_code=404, detail="Action not found after update")
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error updating action: {str(e)}")

@api_router.delete("/actions/{action_id}")
async def delete_action(action_id: str, current_user: dict = Depends(verify_token)):
    """Delete an action"""
    try:
        result = await db.actions.delete_one({"id": action_id})
        
        if result.deleted_count == 0:
            raise HTTPException(status_code=404, detail="Action not found")
            
        return {"message": "Action deleted successfully"}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error deleting action: {str(e)}")

@api_router.post("/actions/{action_id}/comments")
async def add_action_comment(
    action_id: str, 
    comment_data: CommentAdd, 
    current_user: dict = Depends(verify_token)
):
    """Add a comment to an action"""
    try:
        # Find the action
        action = await db.actions.find_one({"id": action_id})
        if not action:
            raise HTTPException(status_code=404, detail="Action not found")
            
        # Add comment with timestamp
        timestamp = datetime.utcnow().isoformat()
        comment_with_timestamp = f"[{timestamp}] {current_user.get('email', 'Unknown')}: {comment_data.comment}"
        
        result = await db.actions.update_one(
            {"id": action_id},
            {
                "$push": {"comments": comment_with_timestamp},
                "$set": {"updated_at": datetime.utcnow()}
            }
        )
        
        if result.matched_count == 0:
            raise HTTPException(status_code=404, detail="Action not found")
            
        return {"message": "Comment added successfully"}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error adding comment: {str(e)}")

@api_router.get("/risks-with-appetite-status")
async def get_risks_with_appetite_status(current_user: dict = Depends(verify_token)):
    """Get all risks with their 6-level appetite status calculated"""
    try:
        # Get risk appetite thresholds
        appetites_response = await get_kri_thresholds(current_user)
        appetites = appetites_response["kri_thresholds"]
        
        # Get all risks
        risks_cursor = db.risks.find()
        risks = []
        
        async for risk_doc in risks_cursor:
            # Remove MongoDB _id but keep the document's own id field
            risk_doc.pop("_id", None)
            
            # Get KRI data if risk has a KRI assigned
            kri_data = None
            if risk_doc.get("kri_id"):
                # Fetch KRI data from risk appetite configuration
                kri_id = risk_doc["kri_id"]
                category = risk_doc.get("category", "financial")
                
                # Search for KRI in appetites configuration - fixed structure
                if category in appetites:
                    category_data = appetites[category]
                    if 'kris' in category_data:
                        for kri in category_data['kris']:
                            if kri.get('id') == kri_id:
                                kri_data = kri
                                break
            
            # Calculate 6-level appetite status for inherent score
            inherent_score = risk_doc.get("inherent_score", 0)
            category = risk_doc.get("category", "financial")
            
            # Use KRI-based calculation if available, otherwise use score-based
            if kri_data and risk_doc.get("kri_current_value") is not None:
                # Use KRI current value for classification when available
                kri_current_value = risk_doc.get("kri_current_value")
                kri_config = KRI(**kri_data)
                kri_classification = calculate_risk_classification(kri_current_value, kri_config)
                risk_doc["inherent_appetite_status"] = {
                    "level": kri_classification.level,
                    "label": kri_classification.label,
                    "color_rgb": kri_classification.color_rgb,
                    "description": kri_classification.description,
                    "kri_based": True
                }
            elif kri_data:
                # Fallback to risk score-based KRI calculation
                inherent_classification_dict = calculate_kri_based_risk_status(inherent_score, kri_data)
                if inherent_classification_dict:
                    risk_doc["inherent_appetite_status"] = inherent_classification_dict
                else:
                    # Fallback to score-based if KRI calculation fails
                    inherent_classification = calculate_score_based_classification(
                        inherent_score, category, appetites
                    )
                    risk_doc["inherent_appetite_status"] = {
                        "level": inherent_classification.level,
                        "label": inherent_classification.label,
                        "color_rgb": inherent_classification.color_rgb,
                        "description": inherent_classification.description,
                        "kri_based": False
                    }
            else:
                inherent_classification = calculate_score_based_classification(
                    inherent_score, category, appetites
                )
                risk_doc["inherent_appetite_status"] = {
                    "level": inherent_classification.level,
                    "label": inherent_classification.label,
                    "color_rgb": inherent_classification.color_rgb,
                    "description": inherent_classification.description,
                    "kri_based": False
                }
            
            # Calculate 6-level appetite status for residual score if exists
            residual_score = risk_doc.get("residual_score")
            if residual_score is not None:
                # Use KRI-based calculation for residual score as well
                if kri_data and risk_doc.get("kri_current_value") is not None:
                    # Use KRI current value for residual classification when available
                    kri_current_value = risk_doc.get("kri_current_value")
                    kri_config = KRI(**kri_data)
                    kri_classification = calculate_risk_classification(kri_current_value, kri_config)
                    risk_doc["residual_appetite_status"] = {
                        "level": kri_classification.level,
                        "label": kri_classification.label,
                        "color_rgb": kri_classification.color_rgb,
                        "description": kri_classification.description,
                        "kri_based": True
                    }
                elif kri_data:
                    # Fallback to residual score-based KRI calculation
                    residual_classification_dict = calculate_kri_based_risk_status(residual_score, kri_data)
                    if residual_classification_dict:
                        risk_doc["residual_appetite_status"] = residual_classification_dict
                    else:
                        # Fallback to score-based
                        residual_classification = calculate_score_based_classification(
                            residual_score, category, appetites
                        )
                        risk_doc["residual_appetite_status"] = {
                            "level": residual_classification.level,
                            "label": residual_classification.label,
                            "color_rgb": residual_classification.color_rgb,
                            "description": residual_classification.description,
                            "kri_based": False
                        }
                else:
                    residual_classification = calculate_score_based_classification(
                        residual_score, category, appetites
                    )
                    risk_doc["residual_appetite_status"] = {
                        "level": residual_classification.level,
                        "label": residual_classification.label,
                        "color_rgb": residual_classification.color_rgb,
                        "description": residual_classification.description,
                        "kri_based": False
                    }
            else:
                risk_doc["residual_appetite_status"] = None
                
            # Priority appetite status for frontend use (residual takes priority if available)
            risk_doc["priority_appetite_status"] = risk_doc["residual_appetite_status"] or risk_doc["inherent_appetite_status"]
            
            # Add KRI-specific classification if KRI is associated with the risk
            kri_id = risk_doc.get("kri_id")
            kri_current_value = risk_doc.get("kri_current_value")
            
            if kri_id and kri_current_value is not None:
                # Find the KRI configuration from appetites
                kri_config = None
                for cat_key, cat_data in appetites.items():
                    for kri in cat_data.get("kris", []):
                        if kri["id"] == kri_id:
                            kri_config = KRI(**kri)
                            break
                    if kri_config:
                        break
                
                if kri_config:
                    kri_classification = calculate_risk_classification(kri_current_value, kri_config)
                    risk_doc["kri_appetite_status"] = {
                        "level": kri_classification.level,
                        "label": kri_classification.label,
                        "color_rgb": kri_classification.color_rgb,
                        "description": kri_classification.description,
                        "kri_name": kri_config.name,
                        "kri_logic": kri_config.logic,
                        "current_value": kri_current_value,
                        "reference": kri_config.reference,
                        "in_tolerance": kri_config.in_tolerance,
                        "out_of_tolerance": kri_config.out_of_tolerance
                    }
                else:
                    risk_doc["kri_appetite_status"] = None
            else:
                risk_doc["kri_appetite_status"] = None
            
            risks.append(risk_doc)
        
        return {"risks": risks}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching risks with appetite status: {str(e)}")

# Export/Reporting Endpoints
@api_router.get("/reports/pdf")
async def export_risks_pdf(
    category: Optional[str] = None,
    status: Optional[str] = None,
    current_user: dict = Depends(verify_token)
):
    """Export risks to PDF format"""
    try:
        # Build query based on filters
        query = {}
        if category:
            query["category"] = category
        if status:
            query["status"] = status
        
        # Get risks from database
        risks_cursor = db.risks.find(query).sort("created_at", -1)
        risks = []
        
        async for risk_doc in risks_cursor:
            risk_doc.pop("_id", None)
            risks.append(risk_doc)
        
        # Create PDF report
        buffer = BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=A4)
        elements = []
        
        # Title
        styles = getSampleStyleSheet()
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=20,
            textColor=colors.darkblue,
            alignment=TA_CENTER,
            spaceAfter=30
        )
        
        title = Paragraph("Risk Register Report", title_style)
        elements.append(title)
        
        # Filters applied
        if category or status:
            filter_text = "Filters Applied: "
            if category:
                filter_text += f"Category: {category} "
            if status:
                filter_text += f"Status: {status}"
            
            filter_para = Paragraph(filter_text, styles['Normal'])
            elements.append(filter_para)
            elements.append(Spacer(1, 12))
        
        # Summary
        summary_text = f"Total Risks: {len(risks)} | Generated: {datetime.utcnow().strftime('%Y-%m-%d %H:%M UTC')}"
        summary_para = Paragraph(summary_text, styles['Normal'])
        elements.append(summary_para)
        elements.append(Spacer(1, 20))
        
        if not risks:
            no_data = Paragraph("No risks found matching the specified criteria.", styles['Normal'])
            elements.append(no_data)
        else:
            # Create table data
            headers = [
                'Title', 'Category', 'Owner', 'Likelihood', 'Impact', 
                'Inherent Score', 'Residual Score', 'Status'
            ]
            
            table_data = [headers]
            
            for risk in risks:
                row = [
                    risk.get('title', '')[:30] + ('...' if len(risk.get('title', '')) > 30 else ''),
                    risk.get('category', '').replace('_', ' ').title(),
                    risk.get('owner_name', '')[:20] + ('...' if len(risk.get('owner_name', '')) > 20 else ''),
                    f"{risk.get('likelihood', 0):.1f}%",
                    f"{risk.get('impact', 0):.2f}",
                    f"{risk.get('inherent_score', 0):.2f}",
                    f"{risk.get('residual_score') or 'N/A'}",
                    risk.get('status', '').title()
                ]
                table_data.append(row)
            
            # Create table
            table = Table(table_data, repeatRows=1)
            table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.darkblue),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 10),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
                ('FONTSIZE', (0, 1), (-1, -1), 8),
                ('GRID', (0, 0), (-1, -1), 1, colors.black),
                ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ]))
            
            elements.append(table)
        
        # Build PDF
        doc.build(elements)
        buffer.seek(0)
        
        return StreamingResponse(
            BytesIO(buffer.read()),
            media_type="application/pdf",
            headers={"Content-Disposition": "attachment; filename=risk_register_report.pdf"}
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error generating PDF report: {str(e)}")

@api_router.get("/reports/excel")
async def export_risks_excel(
    category: Optional[str] = None,
    status: Optional[str] = None,
    current_user: dict = Depends(verify_token)
):
    """Export risks to Excel format"""
    try:
        # Build query based on filters
        query = {}
        if category:
            query["category"] = category
        if status:
            query["status"] = status
        
        # Get risks from database
        risks_cursor = db.risks.find(query).sort("created_at", -1)
        risks = []
        
        async for risk_doc in risks_cursor:
            risk_doc.pop("_id", None)
            # Format data for Excel
            formatted_risk = {
                'Title': risk_doc.get('title', ''),
                'Description': risk_doc.get('description', ''),
                'Category': risk_doc.get('category', '').replace('_', ' ').title(),
                'Owner Name': risk_doc.get('owner_name', ''),
                'Owner Email': risk_doc.get('owner_email', ''),
                'Likelihood (%)': risk_doc.get('likelihood', 0),
                'Impact': risk_doc.get('impact', 0),
                'Impact Unit': risk_doc.get('impact_unit', ''),
                'Inherent Score': risk_doc.get('inherent_score', 0),
                'Residual Likelihood (%)': risk_doc.get('residual_likelihood') or 'N/A',
                'Residual Impact': risk_doc.get('residual_impact') or 'N/A',
                'Residual Score': risk_doc.get('residual_score') or 'N/A',
                'Status': risk_doc.get('status', '').title(),
                'Strategic Goals': risk_doc.get('strategic_goals', ''),
                'Control Description': risk_doc.get('control_description', ''),
                'Related Department': risk_doc.get('related_department', ''),
                'KRI ID': risk_doc.get('kri_id', ''),
                'KRI Current Value': risk_doc.get('kri_current_value') or 'N/A',
                'Tags': ', '.join(risk_doc.get('tags', [])),
                'Created At': risk_doc.get('created_at', ''),
                'Updated At': risk_doc.get('updated_at', '')
            }
            risks.append(formatted_risk)
        
        # Create Excel file
        buffer = BytesIO()
        
        if risks:
            # Convert to DataFrame
            df = pd.DataFrame(risks)
            
            # Create Excel writer
            with pd.ExcelWriter(buffer, engine='xlsxwriter') as writer:
                # Write data
                df.to_excel(writer, sheet_name='Risk Register', index=False)
                
                # Get workbook and worksheet for formatting
                workbook = writer.book
                worksheet = writer.sheets['Risk Register']
                
                # Add header format
                header_format = workbook.add_format({
                    'bold': True,
                    'text_wrap': True,
                    'valign': 'top',
                    'fg_color': '#D7E4BC',
                    'border': 1
                })
                
                # Apply header format
                for col_num, value in enumerate(df.columns.values):
                    worksheet.write(0, col_num, value, header_format)
                
                # Auto-adjust column widths
                for i, col in enumerate(df.columns):
                    max_length = max(
                        df[col].astype(str).map(len).max(),
                        len(col)
                    )
                    worksheet.set_column(i, i, min(max_length + 2, 50))
        else:
            # Create empty file with message
            df = pd.DataFrame({'Message': ['No risks found matching the specified criteria.']})
            with pd.ExcelWriter(buffer, engine='xlsxwriter') as writer:
                df.to_excel(writer, sheet_name='Risk Register', index=False)
        
        buffer.seek(0)
        
        return StreamingResponse(
            BytesIO(buffer.read()),
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": "attachment; filename=risk_register_report.xlsx"}
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error generating Excel report: {str(e)}")

# New endpoint for testing 6-level classification
@api_router.post("/risk-appetite/test-classification")
async def test_risk_classification(
    test_data: dict,
    current_user: dict = Depends(verify_token)
):
    """Test the 6-level risk classification system"""
    try:
        risk_value = test_data.get("risk_value")
        kri_config = test_data.get("kri_config")
        
        if risk_value is None or not kri_config:
            raise HTTPException(status_code=400, detail="Missing risk_value or kri_config")
        
        kri = KRI(**kri_config)
        classification = calculate_risk_classification(risk_value, kri)
        
        # Calculate median values for reference
        if kri.logic == "ascending":
            median_ref_tolerance = (kri.reference + kri.in_tolerance) / 2
            median_tolerance_critical = (kri.in_tolerance + kri.out_of_tolerance) / 2
        else:
            median_ref_tolerance = (kri.reference + kri.in_tolerance) / 2
            median_tolerance_critical = (kri.in_tolerance + kri.out_of_tolerance) / 2
        
        return {
            "classification": {
                "level": classification.level,
                "label": classification.label,
                "color_rgb": classification.color_rgb,
                "description": classification.description
            },
            "kri_config": {
                "name": kri.name,
                "logic": kri.logic,
                "reference": kri.reference,
                "in_tolerance": kri.in_tolerance,
                "out_of_tolerance": kri.out_of_tolerance,
                "median_ref_tolerance": median_ref_tolerance,
                "median_tolerance_critical": median_tolerance_critical
            },
            "test_input": {
                "risk_value": risk_value
            }
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error testing classification: {str(e)}")

# Dashboard Endpoints
@api_router.get("/dashboard/stats")
async def get_dashboard_stats(current_user: dict = Depends(verify_token)):
    """Get dashboard statistics"""
    try:
        # Get all risks
        risks_cursor = db.risks.find()
        risks = []
        total_risks = 0
        high_risks = 0
        medium_risks = 0
        low_risks = 0
        
        # Category and status breakdowns
        risks_by_category = {}
        risks_by_status = {}
        aggregate_by_currency = {}
        
        async for risk_doc in risks_cursor:
            total_risks += 1
            risk_score = risk_doc.get("residual_score") or risk_doc.get("inherent_score", 0)
            category = risk_doc.get("category", "unknown")
            status = risk_doc.get("status", "active")
            impact_unit = risk_doc.get("impact_unit", "")
            
            # Count risks by score ranges (simplified)
            if risk_score >= 15:
                high_risks += 1
            elif risk_score >= 9:
                medium_risks += 1
            else:
                low_risks += 1
            
            # Count by category
            risks_by_category[category] = risks_by_category.get(category, 0) + 1
            
            # Count by status
            risks_by_status[status] = risks_by_status.get(status, 0) + 1
            
            # Aggregate by currency for amount-based risks
            if any(unit in impact_unit for unit in ["amount", "amount_usd", "amount_eur", "amount_tl", "amount_rub"]):
                if impact_unit not in aggregate_by_currency:
                    aggregate_by_currency[impact_unit] = 0
                aggregate_by_currency[impact_unit] += risk_score
        
        # Count overdue actions
        overdue_actions = 0
        try:
            current_time = datetime.utcnow()
            actions_cursor = db.actions.find({
                "due_date": {"$lt": current_time},
                "status": {"$ne": ActionStatus.COMPLETED.value}
            })
            
            async for action_doc in actions_cursor:
                overdue_actions += 1
                
        except Exception as e:
            print(f"Error counting overdue actions: {str(e)}")
            overdue_actions = 0
                
        return {
            "total_risks": total_risks,
            "high_risks": high_risks,
            "medium_risks": medium_risks,
            "low_risks": low_risks,
            "overdue_actions": overdue_actions,
            "risks_by_category": risks_by_category,
            "risks_by_status": risks_by_status,
            "aggregate_by_currency": aggregate_by_currency
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching dashboard stats: {str(e)}")

@api_router.get("/dashboard/heatmap")
async def get_dashboard_heatmap(current_user: dict = Depends(verify_token)):
    """Get heatmap data for dashboard - prioritizes residual risks with KRI-based status"""
    try:
        # Get all risks with appetite status
        response = await get_risks_with_appetite_status(current_user)
        risks = response["risks"]
        
        # Get all impact values to determine normalization range
        all_impacts = []
        for risk in risks:
            if risk.get("residual_impact"):
                all_impacts.append(risk["residual_impact"])
            if risk.get("impact"):
                all_impacts.append(risk["impact"])
        
        # Calculate normalization parameters
        if all_impacts:
            min_impact = min(all_impacts)
            max_impact = max(all_impacts)
            impact_range = max_impact - min_impact if max_impact > min_impact else 1
        else:
            min_impact, max_impact, impact_range = 0, 5, 5
            
        def normalize_impact(impact_value):
            """Normalize impact value to 1-5 scale for heatmap display"""
            if impact_value is None:
                return 1
            # Normalize to 1-5 scale
            normalized = 1 + ((impact_value - min_impact) / impact_range) * 4
            return max(1, min(5, normalized))  # Ensure within 1-5 range
        
        # Transform risks for heatmap - prioritize residual risks
        heatmap_data = []
        
        for risk in risks:
            # Prioritize residual risk data when available
            has_residual = risk.get("residual_likelihood") and risk.get("residual_impact")
            
            if has_residual:
                # Use residual data as primary entry with normalized impact
                risk_entry = {
                    "id": risk["id"],
                    "title": risk["title"],
                    "category": risk["category"],
                    "owner_name": risk.get("owner_name", ""),
                    "owner_email": risk.get("owner_email", ""),
                    "related_department": risk.get("related_department", ""),
                    "likelihood": risk["residual_likelihood"],
                    "impact": normalize_impact(risk["residual_impact"]),  # Normalized impact
                    "raw_impact": risk["residual_impact"],  # Keep original value for reference
                    "impact_unit": risk.get("impact_unit", ""),
                    "score": risk.get("residual_score", 0),  # Added score field
                    "residual_score": risk.get("residual_score", 0),
                    "inherent_score": risk.get("inherent_score", 0),
                    "status": risk.get("status", "active"),
                    "type": "residual",
                    "original_id": risk["id"],  # Added original_id field
                    "description": risk.get("description", ""),
                    "strategic_goals": risk.get("strategic_goals"),
                    "control_description": risk.get("control_description"),
                    "opportunity_description": risk.get("opportunity_description"),
                    "opportunity_impact": risk.get("opportunity_impact"),
                    "opportunity_likelihood": risk.get("opportunity_likelihood"),
                    "kri_id": risk.get("kri_id"),
                    # Use residual appetite status (KRI-based if available)
                    "priority_appetite_status": risk.get("residual_appetite_status"),
                    "residual_appetite_status": risk.get("residual_appetite_status"),
                    "inherent_appetite_status": risk.get("inherent_appetite_status"),
                    "has_kri": bool(risk.get("kri_id")),
                    "threshold_breach": False  # Would need KRI threshold comparison logic
                }
                heatmap_data.append(risk_entry)
            else:
                # Use inherent data when no residual data available with normalized impact
                risk_entry = {
                    "id": risk["id"],
                    "title": risk["title"],
                    "category": risk["category"],
                    "owner_name": risk.get("owner_name", ""),
                    "owner_email": risk.get("owner_email", ""),
                    "related_department": risk.get("related_department", ""),
                    "likelihood": risk.get("likelihood", 0),
                    "impact": normalize_impact(risk.get("impact", 0)),  # Normalized impact
                    "raw_impact": risk.get("impact", 0),  # Keep original value for reference
                    "impact_unit": risk.get("impact_unit", ""),
                    "score": risk.get("inherent_score", 0),  # Added score field
                    "inherent_score": risk.get("inherent_score", 0),
                    "status": risk.get("status", "active"),
                    "type": "inherent",
                    "description": risk.get("description", ""),
                    "strategic_goals": risk.get("strategic_goals"),
                    "control_description": risk.get("control_description"),
                    "opportunity_description": risk.get("opportunity_description"),
                    "opportunity_impact": risk.get("opportunity_impact"),
                    "opportunity_likelihood": risk.get("opportunity_likelihood"),
                    "kri_id": risk.get("kri_id"),
                    # Use inherent appetite status (KRI-based if available)
                    "priority_appetite_status": risk.get("inherent_appetite_status"),
                    "inherent_appetite_status": risk.get("inherent_appetite_status"),
                    "has_kri": bool(risk.get("kri_id")),
                    "threshold_breach": False
                }
                heatmap_data.append(risk_entry)
        
        return {"risks": heatmap_data}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching heatmap data: {str(e)}")

@api_router.get("/dashboard/department-breakdown")
async def get_department_breakdown(current_user: dict = Depends(verify_token)):
    """Get department breakdown data"""
    try:
        # Get all risks
        risks_cursor = db.risks.find()
        department_data = {}
        total_score = 0
        
        async for risk_doc in risks_cursor:
            department = risk_doc.get("related_department", "Unassigned")
            risk_score = risk_doc.get("residual_score") or risk_doc.get("inherent_score", 0)
            
            if department not in department_data:
                department_data[department] = {
                    "department": department,
                    "risk_count": 0,
                    "aggregate_score": 0,
                    "risks": []
                }
            
            department_data[department]["risk_count"] += 1
            department_data[department]["aggregate_score"] += risk_score
            department_data[department]["risks"].append({
                "id": risk_doc.get("id", str(risk_doc["_id"])),
                "title": risk_doc.get("title", ""),
                "score": risk_score,
                "impact_unit": risk_doc.get("impact_unit", "")
            })
            
            total_score += risk_score
        
        # Calculate percentages
        departments = list(department_data.values())
        for dept in departments:
            dept["percentage"] = (dept["aggregate_score"] / total_score * 100) if total_score > 0 else 0
        
        return {
            "departments": departments,
            "total_aggregate_score": total_score,
            "department_count": len(departments)
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching department breakdown: {str(e)}")

@api_router.get("/dashboard/top-amount-risks")
async def get_top_amount_risks(current_user: dict = Depends(verify_token)):
    """Get top 10 amount-based risks with residual scores and tags for dashboard table"""
    try:
        # Get all risks
        risks_cursor = db.risks.find()
        amount_risks = []
        
        # Amount-based impact units
        amount_units = ['amount', 'amount_usd', 'amount_eur', 'amount_tl', 'amount_rub']
        
        async for risk in risks_cursor:
            # Only include risks with amount-based impact units
            impact_unit = risk.get('impact_unit', '')
            if impact_unit in amount_units:
                # Remove MongoDB _id
                risk.pop("_id", None)
                
                # Calculate effective risk score (prioritize residual score if available)
                risk_score = risk.get('residual_score') if risk.get('residual_score') is not None else risk.get('inherent_score', 0)
                
                # Prepare risk data for table
                risk_data = {
                    "id": risk.get("id"),
                    "title": risk.get("title", ""),
                    "category": risk.get("category", "").replace('_', ' ').title(),
                    "related_department": risk.get("related_department", "Unassigned"),
                    "impact_unit": risk.get("impact_unit", ""),
                    "impact": risk.get("impact", 0),
                    "residual_impact": risk.get("residual_impact"),
                    "likelihood": risk.get("likelihood", 0),
                    "residual_likelihood": risk.get("residual_likelihood"),
                    "inherent_score": risk.get("inherent_score", 0),
                    "residual_score": risk.get("residual_score"),
                    "effective_score": risk_score,  # Score used for sorting
                    "status": risk.get("status", "active"),
                    "owner_name": risk.get("owner_name", ""),
                    "owner_email": risk.get("owner_email", ""),
                    "tags": risk.get("tags", []),
                    "created_at": risk.get("created_at"),
                    "updated_at": risk.get("updated_at")
                }
                
                amount_risks.append(risk_data)
        
        # Sort by effective score (residual if available, otherwise inherent) in descending order
        sorted_risks = sorted(amount_risks, key=lambda x: x['effective_score'], reverse=True)
        
        # Return top 10 risks
        top_10_risks = sorted_risks[:10]
        
        return {
            "risks": top_10_risks,
            "total_amount_risks": len(amount_risks),
            "top_count": min(10, len(amount_risks))
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching top amount risks: {str(e)}")

@api_router.get("/dashboard/strategic-goals-breakdown")
async def get_strategic_goals_breakdown(current_user: dict = Depends(verify_token)):
    """Get amount-based aggregate residual risk score breakdown by strategic goals for dashboard card"""
    try:
        # Get all risks with amount-based impact units
        risks_cursor = db.risks.find()
        amount_based_risks = []
        
        # Amount-based impact units
        amount_units = ['amount', 'amount_usd', 'amount_eur', 'amount_tl', 'amount_rub']
        
        async for risk in risks_cursor:
            impact_unit = risk.get('impact_unit', '')
            if impact_unit in amount_units and risk.get('strategic_goals'):
                # Calculate effective risk score (prioritize residual score if available)
                risk_score = risk.get('residual_score') if risk.get('residual_score') is not None else risk.get('inherent_score', 0)
                
                risk_data = {
                    "id": risk.get("id"),
                    "title": risk.get("title", ""),
                    "strategic_goals": risk.get("strategic_goals", ""),
                    "impact_unit": risk.get("impact_unit", ""),
                    "impact": risk.get("impact", 0),
                    "residual_impact": risk.get("residual_impact"),
                    "effective_score": risk_score,
                    "residual_score": risk.get("residual_score"),
                    "inherent_score": risk.get("inherent_score", 0),
                    "status": risk.get("status", "active"),
                    "related_department": risk.get("related_department", "")
                }
                
                amount_based_risks.append(risk_data)
        
        # Group by strategic goals and aggregate scores
        strategic_goals_breakdown = {}
        total_aggregate_score = 0
        
        for risk in amount_based_risks:
            strategic_goal = risk['strategic_goals'].strip()
            if not strategic_goal:
                strategic_goal = "Unspecified Strategic Goal"
                
            # Truncate very long strategic goals for display
            display_goal = strategic_goal[:100] + "..." if len(strategic_goal) > 100 else strategic_goal
            
            if strategic_goal not in strategic_goals_breakdown:
                strategic_goals_breakdown[strategic_goal] = {
                    "goal": display_goal,
                    "full_goal": strategic_goal,
                    "total_score": 0,
                    "risk_count": 0,
                    "risks": [],
                    "average_score": 0,
                    "currency_breakdown": {}
                }
            
            # Add to aggregation
            strategic_goals_breakdown[strategic_goal]["total_score"] += risk["effective_score"]
            strategic_goals_breakdown[strategic_goal]["risk_count"] += 1
            strategic_goals_breakdown[strategic_goal]["risks"].append({
                "id": risk["id"],
                "title": risk["title"],
                "score": risk["effective_score"],
                "impact_unit": risk["impact_unit"],
                "department": risk["related_department"]
            })
            
            # Currency breakdown
            currency = risk["impact_unit"]
            if currency not in strategic_goals_breakdown[strategic_goal]["currency_breakdown"]:
                strategic_goals_breakdown[strategic_goal]["currency_breakdown"][currency] = {
                    "count": 0,
                    "total_score": 0
                }
            
            strategic_goals_breakdown[strategic_goal]["currency_breakdown"][currency]["count"] += 1
            strategic_goals_breakdown[strategic_goal]["currency_breakdown"][currency]["total_score"] += risk["effective_score"]
            
            total_aggregate_score += risk["effective_score"]
        
        # Calculate averages and sort
        breakdown_list = []
        for goal_key, data in strategic_goals_breakdown.items():
            data["average_score"] = data["total_score"] / data["risk_count"] if data["risk_count"] > 0 else 0
            breakdown_list.append(data)
        
        # Sort by total score descending
        breakdown_list.sort(key=lambda x: x["total_score"], reverse=True)
        
        # Take top 5 strategic goals for display
        top_strategic_goals = breakdown_list[:5]
        
        return {
            "strategic_goals": top_strategic_goals,
            "total_aggregate_score": total_aggregate_score,
            "total_amount_risks": len(amount_based_risks),
            "total_goals_count": len(strategic_goals_breakdown),
            "showing_top": min(5, len(strategic_goals_breakdown))
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching strategic goals breakdown: {str(e)}")

@api_router.get("/dashboard/critical-risks")
async def get_critical_risks(current_user: dict = Depends(verify_token)):
    """Get critical risks data for dashboard High Risks card visualization"""
    try:
        # Get all risks
        risks_cursor = db.risks.find()
        critical_risks = []
        
        async for risk in risks_cursor:
            # Remove MongoDB _id
            risk.pop("_id", None)
            
            # Calculate effective risk score (prioritize residual score if available)
            risk_score = risk.get('residual_score') if risk.get('residual_score') is not None else risk.get('inherent_score', 0)
            
            # Define critical threshold (score >= 15 based on 6-level classification)
            if risk_score >= 15:
                risk_data = {
                    "id": risk.get("id"),
                    "title": risk.get("title", ""),
                    "category": risk.get("category", "").replace('_', ' ').title(),
                    "related_department": risk.get("related_department", "Unassigned"),
                    "effective_score": risk_score,
                    "residual_score": risk.get("residual_score"),
                    "inherent_score": risk.get("inherent_score", 0),
                    "impact": risk.get("impact", 0),
                    "residual_impact": risk.get("residual_impact"),
                    "likelihood": risk.get("likelihood", 0),
                    "residual_likelihood": risk.get("residual_likelihood"),
                    "impact_unit": risk.get("impact_unit", ""),
                    "status": risk.get("status", "active"),
                    "owner_name": risk.get("owner_name", ""),
                    "owner_email": risk.get("owner_email", ""),
                    "tags": risk.get("tags", []),
                    "strategic_goals": risk.get("strategic_goals", ""),
                    "created_at": risk.get("created_at"),
                    "updated_at": risk.get("updated_at")
                }
                
                critical_risks.append(risk_data)
        
        # Sort by effective score in descending order (highest risk first)
        sorted_critical_risks = sorted(critical_risks, key=lambda x: x['effective_score'], reverse=True)
        
        # Calculate statistics
        total_critical_count = len(critical_risks)
        
        # Top 5 critical risks for detailed view
        top_critical_risks = sorted_critical_risks[:5]
        
        # Category breakdown
        category_breakdown = {}
        for risk in critical_risks:
            category = risk["category"]
            if category not in category_breakdown:
                category_breakdown[category] = {
                    "count": 0,
                    "total_score": 0,
                    "avg_score": 0
                }
            category_breakdown[category]["count"] += 1
            category_breakdown[category]["total_score"] += risk["effective_score"]
        
        # Calculate averages
        for category, data in category_breakdown.items():
            data["avg_score"] = data["total_score"] / data["count"] if data["count"] > 0 else 0
        
        # Department breakdown
        department_breakdown = {}
        for risk in critical_risks:
            dept = risk["related_department"]
            if dept not in department_breakdown:
                department_breakdown[dept] = {
                    "count": 0,
                    "total_score": 0,
                    "avg_score": 0
                }
            department_breakdown[dept]["count"] += 1
            department_breakdown[dept]["total_score"] += risk["effective_score"]
        
        # Calculate department averages
        for dept, data in department_breakdown.items():
            data["avg_score"] = data["total_score"] / data["count"] if data["count"] > 0 else 0
        
        # Sort breakdowns by count
        sorted_categories = sorted(category_breakdown.items(), key=lambda x: x[1]["count"], reverse=True)
        sorted_departments = sorted(department_breakdown.items(), key=lambda x: x[1]["count"], reverse=True)
        
        return {
            "total_critical_count": total_critical_count,
            "top_critical_risks": top_critical_risks,
            "category_breakdown": dict(sorted_categories[:5]),  # Top 5 categories
            "department_breakdown": dict(sorted_departments[:5]),  # Top 5 departments
            "average_critical_score": sum(risk["effective_score"] for risk in critical_risks) / total_critical_count if total_critical_count > 0 else 0,
            "highest_critical_score": sorted_critical_risks[0]["effective_score"] if sorted_critical_risks else 0,
            "critical_threshold": 15
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching critical risks: {str(e)}")

@api_router.get("/system/status")
async def get_system_status(current_user: dict = Depends(verify_token)):
    """Get system status information"""
    return {
        "version": "2.0.0",
        "features": {
            "email_notifications": True,
            "ldaps_authentication": True,
            "ssl_certificates": True,
            "risk_appetite": True,
            "kri_integration": True
        }
    }

@api_router.get("/kris/by-category/{category}")
async def get_kris_by_category(category: str, current_user: dict = Depends(verify_token)):
    """Get KRIs for a specific risk category"""
    try:
        # Use the same data source as risk-appetite-thresholds for consistency
        appetites_response = await get_kri_thresholds(current_user)
        appetites = appetites_response["kri_thresholds"]
        
        kris = []
        if category in appetites and 'kris' in appetites[category]:
            for kri in appetites[category]['kris']:
                # Return consistent KRI structure
                kri_item = {
                    'id': kri.get('id', ''),
                    'name': kri.get('name', ''),
                    'description': kri.get('description', ''),
                    'unit': kri.get('unit', '%'),
                    'logic': kri.get('logic', 'ascending'),
                    'reference': kri.get('reference', 0),
                    'in_tolerance': kri.get('in_tolerance', 0),
                    'out_of_tolerance': kri.get('out_of_tolerance', 0),
                    'category': category
                }
                kris.append(kri_item)
        
        return {"kris": kris}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching KRIs by category: {str(e)}")

def calculate_kri_based_risk_status(risk_score: float, kri_data: dict) -> dict:
    """Calculate risk status based on KRI thresholds with 6-level classification using median values"""
    if not kri_data:
        return None
        
    try:
        reference = float(kri_data.get('reference', 0))
        in_tolerance = float(kri_data.get('in_tolerance', 0))
        out_of_tolerance = float(kri_data.get('out_of_tolerance', 0))
        logic = kri_data.get('logic', 'ascending')
        
        if logic == 'ascending':
            # Higher values = more risk
            # Calculate median values between thresholds
            median_ref_in = (reference + in_tolerance) / 2  # Median of Reference-InTolerance
            median_in_out = (in_tolerance + out_of_tolerance) / 2  # Median of InTolerance-OutOfTolerance
            
            if risk_score <= reference:
                level = 'very_low'
                label = 'Very Low'
                description = f'Risk score ({risk_score}) is at or below reference threshold ({reference})'
            elif risk_score > reference and risk_score < median_ref_in:
                level = 'low'
                label = 'Low'
                description = f'Risk score ({risk_score}) is between reference ({reference}) and median ({median_ref_in})'
            elif risk_score >= median_ref_in and risk_score < in_tolerance:
                level = 'medium'
                label = 'Medium'
                description = f'Risk score ({risk_score}) is between median ({median_ref_in}) and in-tolerance ({in_tolerance})'
            elif risk_score >= in_tolerance and risk_score < median_in_out:
                level = 'high'
                label = 'High'
                description = f'Risk score ({risk_score}) is between in-tolerance ({in_tolerance}) and median ({median_in_out})'
            elif risk_score >= median_in_out and risk_score < out_of_tolerance:
                level = 'very_high'
                label = 'Very High'
                description = f'Risk score ({risk_score}) is between median ({median_in_out}) and out-of-tolerance ({out_of_tolerance})'
            else:  # risk_score >= out_of_tolerance
                level = 'critical'
                label = 'Critical'
                description = f'Risk score ({risk_score}) is at or above out-of-tolerance threshold ({out_of_tolerance})'
        else:
            # Descending: Lower values = more risk
            # Calculate median values between thresholds  
            median_ref_in = (reference + in_tolerance) / 2  # Median of Reference-InTolerance
            median_in_out = (in_tolerance + out_of_tolerance) / 2  # Median of InTolerance-OutOfTolerance
            
            if risk_score >= reference:
                level = 'very_low'
                label = 'Very Low'
                description = f'Risk score ({risk_score}) is at or above reference threshold ({reference})'
            elif risk_score > median_ref_in:
                level = 'low'
                label = 'Low'
                description = f'Risk score ({risk_score}) is between median ({median_ref_in}) and reference ({reference})'
            elif risk_score > in_tolerance:
                level = 'medium'
                label = 'Medium'
                description = f'Risk score ({risk_score}) is between in-tolerance ({in_tolerance}) and median ({median_ref_in})'
            elif risk_score > median_in_out:
                level = 'high'
                label = 'High'
                description = f'Risk score ({risk_score}) is between median ({median_in_out}) and in-tolerance ({in_tolerance})'
            elif risk_score > out_of_tolerance:
                level = 'very_high'
                label = 'Very High'
                description = f'Risk score ({risk_score}) is between out-of-tolerance ({out_of_tolerance}) and median ({median_in_out})'
            else:
                level = 'critical'
                label = 'Critical'
                description = f'Risk score ({risk_score}) is at or below out-of-tolerance threshold ({out_of_tolerance})'
        
        # Map to 6-level classification colors
        color_map = {
            'very_low': 'rgb(34, 197, 94)',
            'low': 'rgb(250, 180, 20)',
            'medium': 'rgb(255, 100, 0)',
            'high': 'rgb(170, 30, 0)',
            'very_high': 'rgb(100, 0, 0)',
            'critical': 'rgb(0, 0, 0)'
        }
        
        return {
            'level': level,
            'label': label,
            'description': description,
            'color_rgb': color_map.get(level, 'rgb(170, 30, 0)'),
            'kri_based': True,
            'kri_name': kri_data.get('name', 'Unknown KRI'),
            'thresholds': {
                'reference': reference,
                'in_tolerance': in_tolerance,
                'out_of_tolerance': out_of_tolerance,
                'logic': logic
            }
        }
        
    except Exception as e:
        print(f"Error calculating KRI-based status: {str(e)}")
        return None

# Add the app router
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)