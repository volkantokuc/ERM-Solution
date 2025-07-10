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

def print_json(data):
    """Print JSON data in a readable format"""
    print(json.dumps(data, indent=2, default=str))

class HeatmapFrontendIntegrationTest(unittest.TestCase):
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
        HeatmapFrontendIntegrationTest.auth_token = login_response["access_token"]
        HeatmapFrontendIntegrationTest.user_id = login_response["user"]["id"]
        
        print(f"Login successful, received token: {HeatmapFrontendIntegrationTest.auth_token[:10]}...")
        print(f"User ID: {HeatmapFrontendIntegrationTest.user_id}")
    
    def test_02_create_test_risks_for_frontend(self):
        """Create test risks with specific values for frontend integration testing"""
        print("\n=== Creating Test Risks for Frontend Integration Testing ===")
        
        headers = {"Authorization": f"Bearer {HeatmapFrontendIntegrationTest.auth_token}"}
        
        # Create risks with specific values for heatmap grid positioning
        risk_configs = [
            # Risk 1: Low likelihood (10%), Low impact (1) - should be in bottom-left corner
            {
                "title": "Frontend Test - Low/Low",
                "description": "Risk with low likelihood and low impact",
                "category": "operational",
                "owner_id": HeatmapFrontendIntegrationTest.user_id,
                "owner_name": "Test Admin",
                "owner_email": "test@admin.com",
                "likelihood": 10,
                "impact": 1,
                "impact_unit": "score",
                "tags": ["frontend", "heatmap", "low"]
            },
            # Risk 2: Medium likelihood (50%), Medium impact (3) - should be in middle
            {
                "title": "Frontend Test - Medium/Medium",
                "description": "Risk with medium likelihood and medium impact",
                "category": "financial",
                "owner_id": HeatmapFrontendIntegrationTest.user_id,
                "owner_name": "Test Admin",
                "owner_email": "test@admin.com",
                "likelihood": 50,
                "impact": 3,
                "impact_unit": "score",
                "tags": ["frontend", "heatmap", "medium"]
            },
            # Risk 3: High likelihood (90%), High impact (5) - should be in top-right corner
            {
                "title": "Frontend Test - High/High",
                "description": "Risk with high likelihood and high impact",
                "category": "strategic",
                "owner_id": HeatmapFrontendIntegrationTest.user_id,
                "owner_name": "Test Admin",
                "owner_email": "test@admin.com",
                "likelihood": 90,
                "impact": 5,
                "impact_unit": "score",
                "residual_likelihood": 30,
                "residual_impact": 2,
                "tags": ["frontend", "heatmap", "high"]
            }
        ]
        
        # Create each risk and store IDs
        for i, risk_data in enumerate(risk_configs):
            response = requests.post(f"{BASE_URL}/risks", json=risk_data, headers=headers)
            self.assertEqual(response.status_code, 200, f"Risk {i+1} creation failed: {response.text}")
            risk = response.json()
            HeatmapFrontendIntegrationTest.test_risk_ids.append(risk["id"])
            
            # Verify risk was created with correct data
            self.assertEqual(risk["title"], risk_data["title"])
            self.assertEqual(risk["category"], risk_data["category"])
            self.assertEqual(risk["likelihood"], risk_data["likelihood"])
            self.assertEqual(risk["impact"], risk_data["impact"])
            
            # Verify score calculation
            expected_score = risk_data["impact"] * (risk_data["likelihood"] / 100)
            self.assertEqual(risk["inherent_score"], expected_score, f"Risk {i+1} inherent score calculation incorrect")
            
            print(f"Created Risk {i+1}: {risk['title']} (ID: {risk['id']}) with likelihood={risk['likelihood']}%, impact={risk['impact']}")
        
        print(f"Successfully created {len(risk_configs)} test risks for frontend integration testing")
    
    def test_03_verify_heatmap_api_format(self):
        """Verify that the heatmap API returns data in the format expected by the frontend"""
        print("\n=== Verifying Heatmap API Format for Frontend Integration ===")
        
        headers = {"Authorization": f"Bearer {HeatmapFrontendIntegrationTest.auth_token}"}
        response = requests.get(f"{BASE_URL}/dashboard/heatmap", headers=headers)
        
        self.assertEqual(response.status_code, 200, f"Heatmap data failed: {response.text}")
        heatmap_data = response.json()
        
        # Verify top-level structure
        self.assertIn("risks", heatmap_data, "Missing 'risks' key in heatmap data")
        risks = heatmap_data["risks"]
        
        # Verify there are risks in the response
        self.assertGreater(len(risks), 0, "No risks found in heatmap data")
        
        # Verify our test risks are in the heatmap
        test_risks_in_heatmap = [r for r in risks if r["id"] in HeatmapFrontendIntegrationTest.test_risk_ids]
        self.assertEqual(len(test_risks_in_heatmap), len(HeatmapFrontendIntegrationTest.test_risk_ids), 
                        "Not all test risks found in heatmap data")
        
        # Verify required fields for frontend rendering
        required_fields = ["id", "title", "likelihood", "impact", "score", "level", "category", "type"]
        
        for risk in risks:
            for field in required_fields:
                self.assertIn(field, risk, f"Missing required field '{field}' in risk data")
        
        # Verify field types for frontend compatibility
        for risk in risks:
            self.assertIsInstance(risk["id"], str, "Risk ID should be a string")
            self.assertIsInstance(risk["title"], str, "Risk title should be a string")
            self.assertIsInstance(risk["likelihood"], (int, float), "Risk likelihood should be a number")
            self.assertIsInstance(risk["impact"], (int, float), "Risk impact should be a number")
            self.assertIsInstance(risk["score"], (int, float), "Risk score should be a number")
            self.assertIsInstance(risk["level"], str, "Risk level should be a string")
            self.assertIsInstance(risk["category"], str, "Risk category should be a string")
            self.assertIsInstance(risk["type"], str, "Risk type should be a string")
        
        # Verify residual risks have the correct structure
        residual_risks = [r for r in risks if r["type"] == "residual"]
        for risk in residual_risks:
            self.assertIn("original_id", risk, "Residual risk missing 'original_id' field")
            self.assertIsInstance(risk["original_id"], str, "Residual risk original_id should be a string")
            self.assertTrue(risk["title"].endswith(" (Residual)"), "Residual risk title should end with ' (Residual)'")
        
        print("Heatmap API returns data in the format expected by the frontend")
        
        # Print sample of the heatmap data for reference
        print("\nSample of heatmap data structure:")
        if len(risks) > 0:
            sample_risk = risks[0]
            for key, value in sample_risk.items():
                print(f"  {key}: {value}")
        
        # Verify specific test risks have the expected values
        low_risk = next((r for r in risks if r["title"] == "Frontend Test - Low/Low"), None)
        medium_risk = next((r for r in risks if r["title"] == "Frontend Test - Medium/Medium"), None)
        high_risk = next((r for r in risks if r["title"] == "Frontend Test - High/High"), None)
        
        self.assertIsNotNone(low_risk, "Low risk not found in heatmap data")
        self.assertIsNotNone(medium_risk, "Medium risk not found in heatmap data")
        self.assertIsNotNone(high_risk, "High risk not found in heatmap data")
        
        # Print risk scores and levels for analysis
        print("\nRisk scores and levels:")
        print(f"  Low risk: score={low_risk['score']}, level={low_risk['level']}")
        print(f"  Medium risk: score={medium_risk['score']}, level={medium_risk['level']}")
        print(f"  High risk: score={high_risk['score']}, level={high_risk['level']}")
        
        # Check the risk level calculation logic in the backend
        # According to server.py, risk levels are:
        # - high: score >= 15
        # - medium: score >= 9
        # - low: score < 9
        
        # Calculate expected levels based on scores
        low_expected_level = "high" if low_risk["score"] >= 15 else "medium" if low_risk["score"] >= 9 else "low"
        medium_expected_level = "high" if medium_risk["score"] >= 15 else "medium" if medium_risk["score"] >= 9 else "low"
        high_expected_level = "high" if high_risk["score"] >= 15 else "medium" if high_risk["score"] >= 9 else "low"
        
        print("\nExpected levels based on backend logic:")
        print(f"  Low risk: expected level={low_expected_level}")
        print(f"  Medium risk: expected level={medium_expected_level}")
        print(f"  High risk: expected level={high_expected_level}")
        
        # Verify risk levels match the expected levels based on the backend logic
        self.assertEqual(low_risk["level"], low_expected_level, f"Low risk level incorrect: score={low_risk['score']}, level={low_risk['level']}, expected={low_expected_level}")
        self.assertEqual(medium_risk["level"], medium_expected_level, f"Medium risk level incorrect: score={medium_risk['score']}, level={medium_risk['level']}, expected={medium_expected_level}")
        self.assertEqual(high_risk["level"], high_expected_level, f"High risk level incorrect: score={high_risk['score']}, level={high_risk['level']}, expected={high_expected_level}")
        
        print("\nVerified test risks have the expected values in heatmap data")
    
    def test_04_cleanup(self):
        """Clean up test risks created for this test"""
        print("\n=== Cleaning Up Test Risks ===")
        
        headers = {"Authorization": f"Bearer {HeatmapFrontendIntegrationTest.auth_token}"}
        
        for risk_id in HeatmapFrontendIntegrationTest.test_risk_ids:
            response = requests.delete(f"{BASE_URL}/risks/{risk_id}", headers=headers)
            self.assertEqual(response.status_code, 200, f"Risk deletion failed for ID {risk_id}: {response.text}")
            print(f"Deleted risk with ID: {risk_id}")
        
        print(f"Successfully cleaned up {len(HeatmapFrontendIntegrationTest.test_risk_ids)} test risks")

if __name__ == "__main__":
    unittest.main()