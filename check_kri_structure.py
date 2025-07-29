#!/usr/bin/env python3
import requests
import json
import logging

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Base URL from frontend/.env
BASE_URL = "https://296fe896-dbab-4643-9cef-30486580cbb2.preview.emergentagent.com/api"

def check_kri_thresholds_structure():
    """Check the structure of the KRI thresholds response"""
    # Login as risk owner
    risk_owner_user = {
        "email": "risk.owner.check@company.com",
        "password": "securePassword123",
        "full_name": "Risk Owner Check",
        "role": "risk_owner"
    }
    
    # Register user (if not exists)
    response = requests.post(f"{BASE_URL}/auth/register", json=risk_owner_user)
    
    # Login
    login_data = {
        "email": risk_owner_user["email"],
        "password": risk_owner_user["password"]
    }
    response = requests.post(f"{BASE_URL}/auth/login", json=login_data)
    
    if response.status_code == 200:
        login_response = response.json()
        auth_token = login_response["access_token"]
        logger.info(f"Login successful")
        
        # Get KRI thresholds
        headers = {"Authorization": f"Bearer {auth_token}"}
        response = requests.get(f"{BASE_URL}/risk-appetite/kri-thresholds", headers=headers)
        
        if response.status_code == 200:
            thresholds_data = response.json()
            logger.info("KRI thresholds structure:")
            logger.info(json.dumps(thresholds_data, indent=2))
            
            # Check if financial category exists
            if "kri_thresholds" in thresholds_data and "financial" in thresholds_data["kri_thresholds"]:
                financial = thresholds_data["kri_thresholds"]["financial"]
                logger.info("Financial category structure:")
                logger.info(json.dumps(financial, indent=2))
            else:
                logger.error("Financial category not found in KRI thresholds")
        else:
            logger.error(f"Failed to get KRI thresholds: {response.text}")
    else:
        logger.error(f"Login failed: {response.text}")

if __name__ == "__main__":
    check_kri_thresholds_structure()