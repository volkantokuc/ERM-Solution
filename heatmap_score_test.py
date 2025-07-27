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
BASE_URL = "https://aaccceb9-0d9d-4617-9545-273ebb254e10.preview.emergentagent.com/api"

class HeatmapScoreTest(unittest.TestCase):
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
        HeatmapScoreTest.auth_token = login_response["access_token"]
        HeatmapScoreTest.user_id = login_response["user"]["id"]
        
        print(f"Login successful, received token: {HeatmapScoreTest.auth_token[:10]}...")
        print(f"User ID: {HeatmapScoreTest.user_id}")
    
    def test_02_create_high_score_risks(self):
        """Create test risks with high scores to test risk level calculation"""
        print("\n=== Creating Test Risks with High Scores ===")
        
        headers = {"Authorization": f"Bearer {HeatmapScoreTest.auth_token}"}
        
        # Create risks with high scores
        risk_configs = [
            # Risk 1: Medium score (likelihood=50%, impact=20) - should be medium level
            {
                "title": "Score Test - Medium Level",
                "description": "Risk with medium score",
                "category": "financial",
                "owner_id": HeatmapScoreTest.user_id,
                "owner_name": "Test Admin",
                "owner_email": "test@admin.com",
                "likelihood": 50,
                "impact": 20,
                "impact_unit": "score",
                "tags": ["score", "heatmap", "medium"]
            },
            # Risk 2: High score (likelihood=75%, impact=30) - should be high level
            {
                "title": "Score Test - High Level",
                "description": "Risk with high score",
                "category": "strategic",
                "owner_id": HeatmapScoreTest.user_id,
                "owner_name": "Test Admin",
                "owner_email": "test@admin.com",
                "likelihood": 75,
                "impact": 30,
                "impact_unit": "score",
                "tags": ["score", "heatmap", "high"]
            }
        ]
        
        # Create each risk and store IDs
        for i, risk_data in enumerate(risk_configs):
            response = requests.post(f"{BASE_URL}/risks", json=risk_data, headers=headers)
            self.assertEqual(response.status_code, 200, f"Risk {i+1} creation failed: {response.text}")
            risk = response.json()
            HeatmapScoreTest.test_risk_ids.append(risk["id"])
            
            # Verify risk was created with correct data
            self.assertEqual(risk["title"], risk_data["title"])
            self.assertEqual(risk["category"], risk_data["category"])
            self.assertEqual(risk["likelihood"], risk_data["likelihood"])
            self.assertEqual(risk["impact"], risk_data["impact"])
            
            # Verify score calculation
            expected_score = risk_data["impact"] * (risk_data["likelihood"] / 100)
            self.assertEqual(risk["inherent_score"], expected_score, f"Risk {i+1} inherent score calculation incorrect")
            
            print(f"Created Risk {i+1}: {risk['title']} (ID: {risk['id']}) with likelihood={risk['likelihood']}%, impact={risk['impact']}, score={risk['inherent_score']}")
        
        print(f"Successfully created {len(risk_configs)} test risks with high scores")
    
    def test_03_verify_risk_levels(self):
        """Verify that the risk levels are calculated correctly based on scores"""
        print("\n=== Verifying Risk Levels Based on Scores ===")
        
        headers = {"Authorization": f"Bearer {HeatmapScoreTest.auth_token}"}
        response = requests.get(f"{BASE_URL}/dashboard/heatmap", headers=headers)
        
        self.assertEqual(response.status_code, 200, f"Heatmap data failed: {response.text}")
        heatmap_data = response.json()
        
        # Verify heatmap data structure
        self.assertIn("risks", heatmap_data, "Missing 'risks' key in heatmap data")
        risks = heatmap_data["risks"]
        
        # Find our test risks in the heatmap
        medium_risk = next((r for r in risks if "Score Test - Medium Level" in r["title"]), None)
        high_risk = next((r for r in risks if "Score Test - High Level" in r["title"]), None)
        
        self.assertIsNotNone(medium_risk, "Medium risk not found in heatmap data")
        self.assertIsNotNone(high_risk, "High risk not found in heatmap data")
        
        # Print risk scores and levels for analysis
        print("\nRisk scores and levels:")
        print(f"  Medium risk: score={medium_risk['score']}, level={medium_risk['level']}")
        print(f"  High risk: score={high_risk['score']}, level={high_risk['level']}")
        
        # Check the risk level calculation logic in the backend
        # According to server.py, risk levels are:
        # - high: score >= 15
        # - medium: score >= 9
        # - low: score < 9
        
        # Calculate expected levels based on scores
        medium_expected_level = "high" if medium_risk["score"] >= 15 else "medium" if medium_risk["score"] >= 9 else "low"
        high_expected_level = "high" if high_risk["score"] >= 15 else "medium" if high_risk["score"] >= 9 else "low"
        
        print("\nExpected levels based on backend logic:")
        print(f"  Medium risk: expected level={medium_expected_level}")
        print(f"  High risk: expected level={high_expected_level}")
        
        # Verify risk levels match the expected levels based on the backend logic
        self.assertEqual(medium_risk["level"], medium_expected_level, 
                        f"Medium risk level incorrect: score={medium_risk['score']}, level={medium_risk['level']}, expected={medium_expected_level}")
        self.assertEqual(high_risk["level"], high_expected_level, 
                        f"High risk level incorrect: score={high_risk['score']}, level={high_risk['level']}, expected={high_expected_level}")
        
        print("Risk levels are calculated correctly based on scores")
    
    def test_04_cleanup(self):
        """Clean up test risks created for this test"""
        print("\n=== Cleaning Up Test Risks ===")
        
        headers = {"Authorization": f"Bearer {HeatmapScoreTest.auth_token}"}
        
        for risk_id in HeatmapScoreTest.test_risk_ids:
            response = requests.delete(f"{BASE_URL}/risks/{risk_id}", headers=headers)
            self.assertEqual(response.status_code, 200, f"Risk deletion failed for ID {risk_id}: {response.text}")
            print(f"Deleted risk with ID: {risk_id}")
        
        print(f"Successfully cleaned up {len(HeatmapScoreTest.test_risk_ids)} test risks")

if __name__ == "__main__":
    unittest.main()