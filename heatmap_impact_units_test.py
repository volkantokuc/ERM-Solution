import requests
import json
import time
from datetime import datetime, timedelta
import unittest
import logging

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Base URL from frontend/.env
BASE_URL = "https://3ad7b7a4-c6c3-429c-bc9f-b327347e018e.preview.emergentagent.com/api"

class HeatmapImpactUnitsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.admin_user = {
            "email": "test@admin.com",
            "password": "password123",
            "full_name": "Test Admin",
            "role": "admin"
        }
        cls.auth_token = None
        cls.user_id = None
        cls.test_risk_ids = []
    
    def test_01_login_user(self):
        """Test user login endpoint"""
        print("\n=== Testing User Login ===")
        
        # Login with created credentials
        login_data = {
            "email": self.admin_user["email"],
            "password": self.admin_user["password"]
        }
        response = requests.post(f"{BASE_URL}/auth/login", json=login_data)
        
        self.assertEqual(response.status_code, 200, f"Login failed: {response.text}")
        login_response = response.json()
        
        # Save token and user ID for subsequent tests
        HeatmapImpactUnitsTest.auth_token = login_response["access_token"]
        HeatmapImpactUnitsTest.user_id = login_response["user"]["id"]
        
        print(f"Login successful, received token: {HeatmapImpactUnitsTest.auth_token[:10]}...")
        print(f"User ID: {HeatmapImpactUnitsTest.user_id}")
    
    def test_02_create_risks_with_different_impact_units(self):
        """Create test risks with different impact units and high scores"""
        print("\n=== Creating Test Risks with Different Impact Units ===")
        
        headers = {"Authorization": f"Bearer {HeatmapImpactUnitsTest.auth_token}"}
        
        # Create risks with different impact units but similar scores
        risk_configs = [
            # Risk with amount_usd impact unit
            {
                "title": "Impact Unit Test - USD Amount",
                "description": "Risk with USD amount impact unit",
                "category": "financial",
                "owner_id": HeatmapImpactUnitsTest.user_id,
                "owner_name": "Test Admin",
                "owner_email": "test@admin.com",
                "likelihood": 50,
                "impact": 30000,
                "impact_unit": "amount_usd",
                "tags": ["impact_unit", "heatmap", "amount_usd"]
            },
            # Risk with percentage impact unit
            {
                "title": "Impact Unit Test - Percentage",
                "description": "Risk with percentage impact unit",
                "category": "market",
                "owner_id": HeatmapImpactUnitsTest.user_id,
                "owner_name": "Test Admin",
                "owner_email": "test@admin.com",
                "likelihood": 50,
                "impact": 30,
                "impact_unit": "%",
                "tags": ["impact_unit", "heatmap", "percentage"]
            },
            # Risk with days impact unit
            {
                "title": "Impact Unit Test - Days",
                "description": "Risk with days impact unit",
                "category": "operational",
                "owner_id": HeatmapImpactUnitsTest.user_id,
                "owner_name": "Test Admin",
                "owner_email": "test@admin.com",
                "likelihood": 50,
                "impact": 30,
                "impact_unit": "days",
                "tags": ["impact_unit", "heatmap", "days"]
            },
            # Risk with count impact unit
            {
                "title": "Impact Unit Test - Count",
                "description": "Risk with count impact unit",
                "category": "compliance_reputational",
                "owner_id": HeatmapImpactUnitsTest.user_id,
                "owner_name": "Test Admin",
                "owner_email": "test@admin.com",
                "likelihood": 50,
                "impact": 30,
                "impact_unit": "count",
                "tags": ["impact_unit", "heatmap", "count"]
            },
            # Risk with score impact unit
            {
                "title": "Impact Unit Test - Score",
                "description": "Risk with score impact unit",
                "category": "strategic",
                "owner_id": HeatmapImpactUnitsTest.user_id,
                "owner_name": "Test Admin",
                "owner_email": "test@admin.com",
                "likelihood": 50,
                "impact": 30,
                "impact_unit": "score",
                "tags": ["impact_unit", "heatmap", "score"]
            }
        ]
        
        # Create each risk and store IDs
        for i, risk_data in enumerate(risk_configs):
            response = requests.post(f"{BASE_URL}/risks", json=risk_data, headers=headers)
            self.assertEqual(response.status_code, 200, f"Risk {i+1} creation failed: {response.text}")
            risk = response.json()
            HeatmapImpactUnitsTest.test_risk_ids.append(risk["id"])
            
            # Verify risk was created with correct data
            self.assertEqual(risk["title"], risk_data["title"])
            self.assertEqual(risk["category"], risk_data["category"])
            self.assertEqual(risk["likelihood"], risk_data["likelihood"])
            self.assertEqual(risk["impact"], risk_data["impact"])
            self.assertEqual(risk["impact_unit"], risk_data["impact_unit"])
            
            # Verify score calculation
            expected_score = risk_data["impact"] * (risk_data["likelihood"] / 100)
            self.assertEqual(risk["inherent_score"], expected_score, f"Risk {i+1} inherent score calculation incorrect")
            
            print(f"Created Risk {i+1}: {risk['title']} (ID: {risk['id']}) with impact_unit: {risk['impact_unit']}, score={risk['inherent_score']}")
        
        print(f"Successfully created {len(risk_configs)} test risks with different impact units")
    
    def test_03_verify_risks_in_heatmap(self):
        """Verify that risks with different impact units appear correctly in the heatmap"""
        print("\n=== Verifying Risks with Different Impact Units in Heatmap ===")
        
        headers = {"Authorization": f"Bearer {HeatmapImpactUnitsTest.auth_token}"}
        response = requests.get(f"{BASE_URL}/dashboard/heatmap", headers=headers)
        
        self.assertEqual(response.status_code, 200, f"Heatmap data failed: {response.text}")
        heatmap_data = response.json()
        
        # Verify heatmap data structure
        self.assertIn("risks", heatmap_data, "Missing 'risks' key in heatmap data")
        risks = heatmap_data["risks"]
        
        # Find our test risks in the heatmap
        test_risks_in_heatmap = []
        for risk_id in HeatmapImpactUnitsTest.test_risk_ids:
            risk = next((r for r in risks if r["id"] == risk_id), None)
            if risk:
                test_risks_in_heatmap.append(risk)
                print(f"Found risk with ID: {risk_id} in heatmap")
            else:
                print(f"WARNING: Risk with ID: {risk_id} not found in heatmap")
        
        print(f"Found {len(test_risks_in_heatmap)} out of {len(HeatmapImpactUnitsTest.test_risk_ids)} test risks in heatmap")
        
        # Verify all our test risks are in the heatmap
        self.assertEqual(len(test_risks_in_heatmap), len(HeatmapImpactUnitsTest.test_risk_ids), 
                        "Not all test risks found in heatmap data")
        
        # Get the original risk data for comparison
        all_test_risks = []
        for risk_id in HeatmapImpactUnitsTest.test_risk_ids:
            response = requests.get(f"{BASE_URL}/risks/{risk_id}", headers=headers)
            self.assertEqual(response.status_code, 200, f"Get risk failed: {response.text}")
            all_test_risks.append(response.json())
        
        # Print risk details for analysis
        print("\nRisk details from heatmap:")
        for risk in test_risks_in_heatmap:
            original_risk = next((r for r in all_test_risks if r["id"] == risk["id"]), None)
            print(f"\nRisk: {risk['title']}")
            print(f"  ID: {risk['id']}")
            print(f"  Category: {risk['category']}")
            print(f"  Likelihood: {risk['likelihood']}")
            print(f"  Impact: {risk['impact']}")
            print(f"  Impact Unit: {original_risk['impact_unit']}")
            print(f"  Score: {risk['score']}")
            print(f"  Level: {risk['level']}")
            
            # Verify the risk data in the heatmap matches the original risk
            self.assertEqual(risk["likelihood"], original_risk["likelihood"], 
                            f"Likelihood mismatch for risk {risk['id']}")
            self.assertEqual(risk["impact"], original_risk["impact"], 
                            f"Impact mismatch for risk {risk['id']}")
            self.assertEqual(risk["score"], original_risk["inherent_score"], 
                            f"Score mismatch for risk {risk['id']}")
            
            # Verify risk level based on score
            expected_level = "high" if risk["score"] >= 15 else "medium" if risk["score"] >= 9 else "low"
            self.assertEqual(risk["level"], expected_level, 
                            f"Risk level incorrect for risk {risk['id']}: score={risk['score']}, level={risk['level']}, expected={expected_level}")
        
        print("\nAll risks with different impact units appear correctly in the heatmap")
    
    def test_04_cleanup(self):
        """Clean up test risks created for this test"""
        print("\n=== Cleaning Up Test Risks ===")
        
        headers = {"Authorization": f"Bearer {HeatmapImpactUnitsTest.auth_token}"}
        
        for risk_id in HeatmapImpactUnitsTest.test_risk_ids:
            response = requests.delete(f"{BASE_URL}/risks/{risk_id}", headers=headers)
            self.assertEqual(response.status_code, 200, f"Risk deletion failed for ID {risk_id}: {response.text}")
            print(f"Deleted risk with ID: {risk_id}")
        
        print(f"Successfully cleaned up {len(HeatmapImpactUnitsTest.test_risk_ids)} test risks")

if __name__ == "__main__":
    unittest.main()