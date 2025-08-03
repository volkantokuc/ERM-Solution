#!/usr/bin/env python3
"""
Simple Risk Appetite Backend API Test
Tests the Phase #2 Multi-Enterprise Risk Appetite implementation backend endpoints
"""

import requests
import json

# Base URL from frontend/.env
BASE_URL = "https://d6b9f6b2-42cd-4353-8bf6-2b56e9ffaafc.preview.emergentagent.com/api"

def test_risk_appetite_endpoints():
    """Test risk appetite endpoints"""
    print("=" * 60)
    print("RISK APPETITE BACKEND API TESTS")
    print("Testing Phase #2 Multi-Enterprise Risk Appetite Implementation")
    print("=" * 60)
    
    # Step 1: Authentication
    print("\n=== Step 1: Authentication ===")
    login_data = {
        "email": "test@company.com",
        "password": "password123"
    }
    
    try:
        response = requests.post(f"{BASE_URL}/auth/login", json=login_data)
        if response.status_code == 200:
            login_response = response.json()
            auth_token = login_response["access_token"]
            print(f"✅ Authentication successful")
        else:
            print(f"❌ Authentication failed: {response.status_code} - {response.text}")
            return
    except Exception as e:
        print(f"❌ Authentication error: {str(e)}")
        return
    
    headers = {"Authorization": f"Bearer {auth_token}"}
    
    # Step 2: Test basic risks endpoint (to verify backend is working)
    print("\n=== Step 2: Testing Basic Risks Endpoint ===")
    try:
        response = requests.get(f"{BASE_URL}/risks", headers=headers)
        if response.status_code == 200:
            risks = response.json()
            print(f"✅ GET /api/risks - SUCCESS ({len(risks)} risks found)")
        else:
            print(f"❌ GET /api/risks - FAILED ({response.status_code})")
            print(f"Response: {response.text}")
    except Exception as e:
        print(f"❌ Error testing basic risks endpoint: {str(e)}")
    
    # Step 3: Test GET /api/risk-appetite/kri-thresholds
    print("\n=== Step 3: Testing GET /api/risk-appetite/kri-thresholds ===")
    try:
        response = requests.get(f"{BASE_URL}/risk-appetite/kri-thresholds", headers=headers)
        print(f"Response Status: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            print("✅ GET /api/risk-appetite/kri-thresholds - SUCCESS")
            print(f"Response keys: {list(data.keys()) if isinstance(data, dict) else 'Not a dict'}")
            
            if isinstance(data, dict) and "kri_thresholds" in data:
                kri_thresholds = data["kri_thresholds"]
                print(f"KRI Categories: {list(kri_thresholds.keys())}")
                
                # Check for expected categories
                expected_categories = ["financial", "operational", "market", "compliance_reputational", "strategic", "external"]
                missing_categories = [cat for cat in expected_categories if cat not in kri_thresholds]
                
                if missing_categories:
                    print(f"⚠️  Missing categories: {missing_categories}")
                else:
                    print("✅ All expected categories present")
            else:
                print(f"⚠️  Unexpected response structure")
                
        elif response.status_code == 404:
            print("❌ GET /api/risk-appetite/kri-thresholds - NOT FOUND (404)")
            print("This endpoint may not be implemented yet")
        else:
            print(f"❌ GET /api/risk-appetite/kri-thresholds - FAILED ({response.status_code})")
            print(f"Response: {response.text}")
            
    except Exception as e:
        print(f"❌ Error testing KRI thresholds endpoint: {str(e)}")
    
    # Step 4: Test PUT /api/risk-appetite/kri-thresholds
    print("\n=== Step 4: Testing PUT /api/risk-appetite/kri-thresholds ===")
    test_data = {
        "financial": {
            "statement": "Financial risks should be managed within acceptable limits",
            "score_thresholds": {
                "low": 9,
                "medium": 15,
                "high": 25
            },
            "kris": [
                {
                    "id": "fin_001",
                    "name": "Revenue Impact",
                    "target": "100000 TL",
                    "unit": "amount_tl",
                    "threshold_green": 50000,
                    "threshold_amber": 100000,
                    "threshold_red": 200000
                }
            ]
        }
    }
    
    try:
        response = requests.put(f"{BASE_URL}/risk-appetite/kri-thresholds", json=test_data, headers=headers)
        print(f"Response Status: {response.status_code}")
        
        if response.status_code == 200:
            print("✅ PUT /api/risk-appetite/kri-thresholds - SUCCESS")
            try:
                data = response.json()
                print(f"Response: {json.dumps(data, indent=2)}")
            except:
                print(f"Response (text): {response.text}")
        elif response.status_code == 404:
            print("❌ PUT /api/risk-appetite/kri-thresholds - NOT FOUND (404)")
            print("This endpoint may not be implemented yet")
        elif response.status_code == 403:
            print("❌ PUT /api/risk-appetite/kri-thresholds - FORBIDDEN (403)")
            print("May require admin privileges")
        else:
            print(f"❌ PUT /api/risk-appetite/kri-thresholds - FAILED ({response.status_code})")
            print(f"Response: {response.text}")
            
    except Exception as e:
        print(f"❌ Error testing PUT KRI thresholds endpoint: {str(e)}")
    
    # Step 5: Test GET /api/risks-with-appetite-status (if it exists)
    print("\n=== Step 5: Testing GET /api/risks-with-appetite-status ===")
    try:
        response = requests.get(f"{BASE_URL}/risks-with-appetite-status", headers=headers)
        print(f"Response Status: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            print("✅ GET /api/risks-with-appetite-status - SUCCESS")
            print(f"Response keys: {list(data.keys()) if isinstance(data, dict) else 'Not a dict'}")
            
            if isinstance(data, dict) and "risks" in data:
                risks = data["risks"]
                print(f"Number of risks with appetite status: {len(risks)}")
                
                # Check first risk for appetite status structure
                if risks:
                    first_risk = risks[0]
                    appetite_fields = [key for key in first_risk.keys() if 'appetite' in key.lower()]
                    print(f"Appetite-related fields in risk: {appetite_fields}")
                    
        elif response.status_code == 404:
            print("❌ GET /api/risks-with-appetite-status - NOT FOUND (404)")
            print("This endpoint may not be implemented yet")
        else:
            print(f"❌ GET /api/risks-with-appetite-status - FAILED ({response.status_code})")
            print(f"Response: {response.text}")
            
    except Exception as e:
        print(f"❌ Error testing risks with appetite status endpoint: {str(e)}")
    
    print("\n" + "=" * 60)
    print("TEST COMPLETED")
    print("=" * 60)

if __name__ == "__main__":
    test_risk_appetite_endpoints()