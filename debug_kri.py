#!/usr/bin/env python3
"""
Debug script to check the actual KRI API responses
"""

import requests
import json

BASE_URL = "https://6b372d52-87b2-4986-a9d1-9a7219989a5c.preview.emergentagent.com/api"

def authenticate():
    """Get authentication token"""
    try:
        # Try to register a test user first
        register_response = requests.post(f"{BASE_URL}/auth/register", json={
            "email": "debug_test@company.com",
            "password": "password123",
            "full_name": "Debug Test User",
            "role": "admin"
        })
        
        # Login to get token
        response = requests.post(f"{BASE_URL}/auth/login", json={
            "email": "debug_test@company.com",
            "password": "password123"
        })
        
        if response.status_code == 200:
            data = response.json()
            return data.get("access_token")
        else:
            print(f"Authentication failed: {response.status_code} - {response.text}")
            return None
            
    except Exception as e:
        print(f"Authentication error: {str(e)}")
        return None

def debug_kri_endpoints():
    """Debug KRI endpoints to see actual responses"""
    token = authenticate()
    if not token:
        print("Failed to authenticate")
        return
    
    headers = {"Authorization": f"Bearer {token}"}
    
    print("=== Debugging KRI Endpoints ===")
    
    # Test GET /api/risk-appetite/kri-thresholds
    print("\n1. Testing GET /api/risk-appetite/kri-thresholds")
    try:
        response = requests.get(f"{BASE_URL}/risk-appetite/kri-thresholds", headers=headers)
        print(f"Status: {response.status_code}")
        if response.status_code == 200:
            data = response.json()
            print(f"Response keys: {list(data.keys())}")
            print(f"Full response structure:")
            print(json.dumps(data, indent=2)[:1000] + "..." if len(json.dumps(data, indent=2)) > 1000 else json.dumps(data, indent=2))
        else:
            print(f"Error response: {response.text}")
    except Exception as e:
        print(f"Exception: {str(e)}")
    
    # Test GET /api/kris/by-category/financial
    print("\n2. Testing GET /api/kris/by-category/financial")
    try:
        response = requests.get(f"{BASE_URL}/kris/by-category/financial", headers=headers)
        print(f"Status: {response.status_code}")
        if response.status_code == 200:
            data = response.json()
            print(f"Response keys: {list(data.keys())}")
            print(f"Full response:")
            print(json.dumps(data, indent=2))
        else:
            print(f"Error response: {response.text}")
    except Exception as e:
        print(f"Exception: {str(e)}")

if __name__ == "__main__":
    debug_kri_endpoints()