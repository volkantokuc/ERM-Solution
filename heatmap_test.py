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
BASE_URL = "https://e83c3fd5-48a3-4386-b27c-26d5cc29b487.preview.emergentagent.com/api"

class HeatMapRiskPositioningTest(unittest.TestCase):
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
    
    def test_01_register_user(self):
        """Test user registration endpoint"""
        print("\n=== Testing User Registration ===")
        
        # Register a new admin user
        response = requests.post(f"{BASE_URL}/auth/register", json=self.admin_user)
        
        # If user already exists, this is fine for our test
        if response.status_code == 400 and "Email already registered" in response.text:
            print("User already exists, proceeding with login")
            return
        
        self.assertEqual(response.status_code, 200, f"Registration failed: {response.text}")
        user_data = response.json()
        self.assertEqual(user_data["email"], self.admin_user["email"])
        self.assertEqual(user_data["full_name"], self.admin_user["full_name"])
        self.assertEqual(user_data["role"], self.admin_user["role"])
        print("User registration successful")
    
    def test_02_login_user(self):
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
        
        # Verify token is returned
        self.assertIn("access_token", login_response, "No access token in response")
        self.assertIn("token_type", login_response, "No token type in response")
        self.assertIn("user", login_response, "No user data in response")
        
        # Save token and user ID for subsequent tests
        HeatMapRiskPositioningTest.auth_token = login_response["access_token"]
        HeatMapRiskPositioningTest.user_id = login_response["user"]["id"]
        
        print(f"Login successful, received token: {HeatMapRiskPositioningTest.auth_token[:10]}...")
        print(f"User ID: {HeatMapRiskPositioningTest.user_id}")
    
    def test_03_heatmap_risk_positioning(self):
        """Test heat map risk positioning logic"""
        print("\n=== Testing Heat Map Risk Positioning Logic ===")
        
        headers = {"Authorization": f"Bearer {HeatMapRiskPositioningTest.auth_token}"}
        
        # Create test risks with specific likelihood and impact values
        test_risks = [
            # Risk 1: likelihood=15%, impact=2 (should be in likelihood column 1, impact row 2)
            {
                "title": "Test Risk - Low Likelihood Low Impact",
                "description": "Risk with 15% likelihood and impact 2",
                "category": "operational",
                "owner_id": HeatMapRiskPositioningTest.user_id,
                "owner_name": "Test Admin",
                "owner_email": "test@admin.com",
                "likelihood": 15,
                "impact": 2,
                "impact_unit": "score",
                "tags": ["test", "heatmap", "positioning"]
            },
            # Risk 2: likelihood=35%, impact=3 (should be in likelihood column 2, impact row 3)
            {
                "title": "Test Risk - Low-Medium Likelihood Medium Impact",
                "description": "Risk with 35% likelihood and impact 3",
                "category": "operational",
                "owner_id": HeatMapRiskPositioningTest.user_id,
                "owner_name": "Test Admin",
                "owner_email": "test@admin.com",
                "likelihood": 35,
                "impact": 3,
                "impact_unit": "score",
                "tags": ["test", "heatmap", "positioning"]
            },
            # Risk 3: likelihood=55%, impact=3.5 (should be in likelihood column 3, impact row 4)
            {
                "title": "Test Risk - Medium Likelihood Medium-High Impact",
                "description": "Risk with 55% likelihood and impact 3.5",
                "category": "operational",
                "owner_id": HeatMapRiskPositioningTest.user_id,
                "owner_name": "Test Admin",
                "owner_email": "test@admin.com",
                "likelihood": 55,
                "impact": 3.5,
                "impact_unit": "score",
                "tags": ["test", "heatmap", "positioning"]
            },
            # Risk 4: likelihood=75%, impact=4 (should be in likelihood column 4, impact row 4)
            {
                "title": "Test Risk - High Likelihood High Impact",
                "description": "Risk with 75% likelihood and impact 4",
                "category": "operational",
                "owner_id": HeatMapRiskPositioningTest.user_id,
                "owner_name": "Test Admin",
                "owner_email": "test@admin.com",
                "likelihood": 75,
                "impact": 4,
                "impact_unit": "score",
                "tags": ["test", "heatmap", "positioning"]
            },
            # Risk 5: likelihood=95%, impact=5 (should be in likelihood column 5, impact row 5)
            {
                "title": "Test Risk - Very High Likelihood Very High Impact",
                "description": "Risk with 95% likelihood and impact 5",
                "category": "operational",
                "owner_id": HeatMapRiskPositioningTest.user_id,
                "owner_name": "Test Admin",
                "owner_email": "test@admin.com",
                "likelihood": 95,
                "impact": 5,
                "impact_unit": "score",
                "tags": ["test", "heatmap", "positioning"]
            },
            # Risk 6: likelihood=45%, impact=2.7 (should be in likelihood column 3, impact row 3)
            {
                "title": "Test Risk - Medium Likelihood Medium Impact with Decimal",
                "description": "Risk with 45% likelihood and impact 2.7",
                "category": "operational",
                "owner_id": HeatMapRiskPositioningTest.user_id,
                "owner_name": "Test Admin",
                "owner_email": "test@admin.com",
                "likelihood": 45,
                "impact": 2.7,
                "impact_unit": "score",
                "tags": ["test", "heatmap", "positioning", "decimal"]
            }
        ]
        
        # Create the test risks
        print("Creating test risks for heat map positioning testing...")
        risk_ids = []
        
        for risk_data in test_risks:
            response = requests.post(f"{BASE_URL}/risks", json=risk_data, headers=headers)
            self.assertEqual(response.status_code, 200, f"Risk creation failed: {response.text}")
            risk = response.json()
            risk_ids.append(risk["id"])
            
            # Verify risk score calculation
            expected_score = risk_data["impact"] * (risk_data["likelihood"] / 100)
            self.assertEqual(risk["inherent_score"], expected_score, 
                            f"Incorrect score calculation for {risk_data['title']}")
            
            print(f"Created risk: {risk_data['title']} with likelihood={risk_data['likelihood']}%, impact={risk_data['impact']}, score={risk['inherent_score']}")
        
        # Save risk IDs for cleanup
        HeatMapRiskPositioningTest.test_risk_ids = risk_ids
        
        # Test the heat map endpoint
        print("Testing heat map endpoint...")
        response = requests.get(f"{BASE_URL}/dashboard/heatmap", headers=headers)
        self.assertEqual(response.status_code, 200, f"Heat map data failed: {response.text}")
        heatmap_data = response.json()
        
        # Verify heat map data structure
        self.assertIn("risks", heatmap_data, "Missing risks in heat map data")
        
        # Find our test risks in the heat map data
        heatmap_risks = heatmap_data["risks"]
        
        # Create a dictionary to store our test risks by title
        test_risks_by_title = {}
        for risk_data in test_risks:
            title = risk_data["title"]
            test_risks_by_title[title] = risk_data
        
        # Find and verify each test risk in the heat map
        for risk in heatmap_risks:
            if risk["title"] in test_risks_by_title:
                original_risk_data = test_risks_by_title[risk["title"]]
                
                # Verify likelihood and impact values
                self.assertEqual(risk["likelihood"], original_risk_data["likelihood"], 
                                f"Incorrect likelihood for {risk['title']}")
                self.assertEqual(risk["impact"], original_risk_data["impact"], 
                                f"Incorrect impact for {risk['title']}")
                
                # Verify score calculation
                expected_score = original_risk_data["impact"] * (original_risk_data["likelihood"] / 100)
                self.assertEqual(risk["score"], expected_score, 
                                f"Incorrect score for {risk['title']}")
                
                # Verify risk level based on score
                if risk["score"] >= 15:
                    expected_level = "high"
                elif risk["score"] >= 9:
                    expected_level = "medium"
                else:
                    expected_level = "low"
                
                self.assertEqual(risk["level"], expected_level, 
                                f"Incorrect risk level for {risk['title']}")
                
                print(f"Verified risk: {risk['title']} with likelihood={risk['likelihood']}%, impact={risk['impact']}, score={risk['score']}, level={risk['level']}")
        
        # Verify specific positioning for each test risk
        # Risk 1: likelihood=15%, impact=2 (should be in likelihood column 1, impact row 2)
        risk1 = next((r for r in heatmap_risks if r["title"] == test_risks[0]["title"]), None)
        self.assertIsNotNone(risk1, "Risk 1 not found in heat map")
        self.assertEqual(risk1["likelihood"], 15, "Risk 1 incorrect likelihood")
        self.assertEqual(risk1["impact"], 2, "Risk 1 incorrect impact")
        
        # Risk 2: likelihood=35%, impact=3 (should be in likelihood column 2, impact row 3)
        risk2 = next((r for r in heatmap_risks if r["title"] == test_risks[1]["title"]), None)
        self.assertIsNotNone(risk2, "Risk 2 not found in heat map")
        self.assertEqual(risk2["likelihood"], 35, "Risk 2 incorrect likelihood")
        self.assertEqual(risk2["impact"], 3, "Risk 2 incorrect impact")
        
        # Risk 3: likelihood=55%, impact=3.5 (should be in likelihood column 3, impact row 4)
        risk3 = next((r for r in heatmap_risks if r["title"] == test_risks[2]["title"]), None)
        self.assertIsNotNone(risk3, "Risk 3 not found in heat map")
        self.assertEqual(risk3["likelihood"], 55, "Risk 3 incorrect likelihood")
        self.assertEqual(risk3["impact"], 3.5, "Risk 3 incorrect impact")
        
        # Risk 4: likelihood=75%, impact=4 (should be in likelihood column 4, impact row 4)
        risk4 = next((r for r in heatmap_risks if r["title"] == test_risks[3]["title"]), None)
        self.assertIsNotNone(risk4, "Risk 4 not found in heat map")
        self.assertEqual(risk4["likelihood"], 75, "Risk 4 incorrect likelihood")
        self.assertEqual(risk4["impact"], 4, "Risk 4 incorrect impact")
        
        # Risk 5: likelihood=95%, impact=5 (should be in likelihood column 5, impact row 5)
        risk5 = next((r for r in heatmap_risks if r["title"] == test_risks[4]["title"]), None)
        self.assertIsNotNone(risk5, "Risk 5 not found in heat map")
        self.assertEqual(risk5["likelihood"], 95, "Risk 5 incorrect likelihood")
        self.assertEqual(risk5["impact"], 5, "Risk 5 incorrect impact")
        
        # Risk 6: likelihood=45%, impact=2.7 (should be in likelihood column 3, impact row 3)
        risk6 = next((r for r in heatmap_risks if r["title"] == test_risks[5]["title"]), None)
        self.assertIsNotNone(risk6, "Risk 6 not found in heat map")
        self.assertEqual(risk6["likelihood"], 45, "Risk 6 incorrect likelihood")
        self.assertEqual(risk6["impact"], 2.7, "Risk 6 incorrect impact")
        
        print("Heat map risk positioning verified successfully")
    
    def test_04_residual_risk_positioning(self):
        """Test residual risk positioning in heat map"""
        print("\n=== Testing Residual Risk Positioning in Heat Map ===")
        
        headers = {"Authorization": f"Bearer {HeatMapRiskPositioningTest.auth_token}"}
        
        # Create test risks with both inherent and residual values
        test_risks = [
            # Risk with inherent (75% likelihood, 4 impact) and residual (35% likelihood, 2 impact)
            {
                "title": "Test Risk - With Residual Values",
                "description": "Risk with both inherent and residual values",
                "category": "financial",
                "owner_id": HeatMapRiskPositioningTest.user_id,
                "owner_name": "Test Admin",
                "owner_email": "test@admin.com",
                "likelihood": 75,
                "impact": 4,
                "impact_unit": "score",
                "residual_likelihood": 35,
                "residual_impact": 2,
                "tags": ["test", "heatmap", "residual"]
            },
            # Risk with inherent (95% likelihood, 5 impact) and residual (15% likelihood, 1.5 impact)
            {
                "title": "Test Risk - High to Low Residual",
                "description": "Risk with high inherent and low residual values",
                "category": "financial",
                "owner_id": HeatMapRiskPositioningTest.user_id,
                "owner_name": "Test Admin",
                "owner_email": "test@admin.com",
                "likelihood": 95,
                "impact": 5,
                "impact_unit": "score",
                "residual_likelihood": 15,
                "residual_impact": 1.5,
                "tags": ["test", "heatmap", "residual"]
            }
        ]
        
        # Create the test risks
        print("Creating test risks with residual values...")
        risk_ids = []
        
        for risk_data in test_risks:
            response = requests.post(f"{BASE_URL}/risks", json=risk_data, headers=headers)
            self.assertEqual(response.status_code, 200, f"Risk creation failed: {response.text}")
            risk = response.json()
            risk_ids.append(risk["id"])
            
            # Verify inherent risk score calculation
            expected_inherent_score = risk_data["impact"] * (risk_data["likelihood"] / 100)
            self.assertEqual(risk["inherent_score"], expected_inherent_score, 
                            f"Incorrect inherent score calculation for {risk_data['title']}")
            
            # Verify residual risk score calculation
            expected_residual_score = risk_data["residual_impact"] * (risk_data["residual_likelihood"] / 100)
            self.assertEqual(risk["residual_score"], expected_residual_score, 
                            f"Incorrect residual score calculation for {risk_data['title']}")
            
            print(f"Created risk: {risk_data['title']} with inherent (likelihood={risk_data['likelihood']}%, impact={risk_data['impact']}, score={risk['inherent_score']}) and residual (likelihood={risk_data['residual_likelihood']}%, impact={risk_data['residual_impact']}, score={risk['residual_score']})")
        
        # Add to risk IDs for cleanup
        HeatMapRiskPositioningTest.test_risk_ids.extend(risk_ids)
        
        # Test the heat map endpoint
        print("Testing heat map endpoint for residual risks...")
        response = requests.get(f"{BASE_URL}/dashboard/heatmap", headers=headers)
        self.assertEqual(response.status_code, 200, f"Heat map data failed: {response.text}")
        heatmap_data = response.json()
        
        # Find our test risks in the heat map data
        heatmap_risks = heatmap_data["risks"]
        
        # Verify each test risk has both inherent and residual entries
        for risk_id in risk_ids:
            # Find inherent risk
            inherent_risk = next((r for r in heatmap_risks if r["id"] == risk_id and r["type"] == "inherent"), None)
            self.assertIsNotNone(inherent_risk, f"Inherent risk with ID {risk_id} not found in heat map")
            
            # Find residual risk
            residual_risk = next((r for r in heatmap_risks if r["id"] == risk_id + "_residual" and r["type"] == "residual"), None)
            self.assertIsNotNone(residual_risk, f"Residual risk with ID {risk_id}_residual not found in heat map")
            
            # Verify residual risk has reference to original risk
            self.assertEqual(residual_risk["original_id"], risk_id, f"Residual risk has incorrect original_id")
            
            # Verify residual risk title has "(Residual)" suffix
            self.assertTrue(residual_risk["title"].endswith(" (Residual)"), f"Residual risk title does not have (Residual) suffix")
            
            print(f"Verified risk with ID {risk_id} has both inherent and residual entries in heat map")
        
        # Verify specific positioning for first test risk
        risk1_id = risk_ids[0]
        inherent_risk1 = next((r for r in heatmap_risks if r["id"] == risk1_id and r["type"] == "inherent"), None)
        residual_risk1 = next((r for r in heatmap_risks if r["id"] == risk1_id + "_residual" and r["type"] == "residual"), None)
        
        # Verify inherent risk positioning (75% likelihood, 4 impact)
        self.assertEqual(inherent_risk1["likelihood"], 75, "Risk 1 inherent incorrect likelihood")
        self.assertEqual(inherent_risk1["impact"], 4, "Risk 1 inherent incorrect impact")
        
        # Verify residual risk positioning (35% likelihood, 2 impact)
        self.assertEqual(residual_risk1["likelihood"], 35, "Risk 1 residual incorrect likelihood")
        self.assertEqual(residual_risk1["impact"], 2, "Risk 1 residual incorrect impact")
        
        # Verify specific positioning for second test risk
        risk2_id = risk_ids[1]
        inherent_risk2 = next((r for r in heatmap_risks if r["id"] == risk2_id and r["type"] == "inherent"), None)
        residual_risk2 = next((r for r in heatmap_risks if r["id"] == risk2_id + "_residual" and r["type"] == "residual"), None)
        
        # Verify inherent risk positioning (95% likelihood, 5 impact)
        self.assertEqual(inherent_risk2["likelihood"], 95, "Risk 2 inherent incorrect likelihood")
        self.assertEqual(inherent_risk2["impact"], 5, "Risk 2 inherent incorrect impact")
        
        # Verify residual risk positioning (15% likelihood, 1.5 impact)
        self.assertEqual(residual_risk2["likelihood"], 15, "Risk 2 residual incorrect likelihood")
        self.assertEqual(residual_risk2["impact"], 1.5, "Risk 2 residual incorrect impact")
        
        print("Residual risk positioning in heat map verified successfully")
    
    def test_05_cleanup(self):
        """Clean up created test data"""
        print("\n=== Cleaning Up Test Data ===")
        
        headers = {"Authorization": f"Bearer {HeatMapRiskPositioningTest.auth_token}"}
        
        # Delete the risks we created
        for risk_id in HeatMapRiskPositioningTest.test_risk_ids:
            response = requests.delete(f"{BASE_URL}/risks/{risk_id}", headers=headers)
            self.assertEqual(response.status_code, 200, f"Risk deletion failed: {response.text}")
            print(f"Risk with ID {risk_id} deleted successfully")
        
        print("Test cleanup completed")

if __name__ == "__main__":
    unittest.main()