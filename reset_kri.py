#!/usr/bin/env python3
"""
Clean up the database and reset KRI data to default state
"""

import requests
import json

BASE_URL = "https://d6b9f6b2-42cd-4353-8bf6-2b56e9ffaafc.preview.emergentagent.com/api"

def authenticate():
    """Get authentication token"""
    try:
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

def reset_kri_data():
    """Reset KRI data to default configuration"""
    token = authenticate()
    if not token:
        print("Failed to authenticate")
        return
    
    headers = {"Authorization": f"Bearer {token}"}
    
    # Default configuration that should be saved
    default_config = {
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
    
    print("Resetting KRI data to default configuration...")
    
    # Send PUT request to reset
    response = requests.put(
        f"{BASE_URL}/risk-appetite/kri-thresholds", 
        headers=headers,
        json=default_config
    )
    
    if response.status_code == 200:
        print("✅ KRI data reset successfully")
        
        # Verify the reset worked
        verify_response = requests.get(f"{BASE_URL}/risk-appetite/kri-thresholds", headers=headers)
        if verify_response.status_code == 200:
            data = verify_response.json()
            print(f"✅ Verification successful. Response structure: {list(data.keys())}")
            
            # Check if we have the correct structure now
            kri_thresholds = data.get("kri_thresholds", {})
            if "financial" in kri_thresholds:
                print(f"✅ Financial category found with {len(kri_thresholds['financial'].get('kris', []))} KRIs")
            else:
                print(f"❌ Financial category not found. Available keys: {list(kri_thresholds.keys())}")
        else:
            print(f"❌ Verification failed: {verify_response.status_code}")
    else:
        print(f"❌ Reset failed: {response.status_code} - {response.text}")

if __name__ == "__main__":
    reset_kri_data()