import requests
import json
import unittest
import logging

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Base URL from frontend/.env
BASE_URL = "https://1457f621-b33d-4297-bd92-7c4ce6a2eb43.preview.emergentagent.com/api"

class HeatmapAPITest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.admin_user = {
            "email": "test.heatmap@admin.com",
            "password": "password123",
            "full_name": "Heatmap Test Admin",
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
        
        # Save token and user ID for subsequent tests
        HeatmapAPITest.auth_token = login_response["access_token"]
        HeatmapAPITest.user_id = login_response["user"]["id"]
        
        print(f"Login successful, received token: {HeatmapAPITest.auth_token[:10]}...")
        print(f"User ID: {HeatmapAPITest.user_id}")
    
    def test_03_create_test_risks(self):
        """Create test risks with both inherent and residual values"""
        print("\n=== Creating Test Risks for Heatmap Testing ===")
        
        headers = {"Authorization": f"Bearer {HeatmapAPITest.auth_token}"}
        
        # Risk 1: inherent (25% likelihood, 100,000 impact) + residual (15% likelihood, 50,000 impact)
        risk1_data = {
            "title": "Heatmap Test Risk 1 - With Residual",
            "description": "Risk with both inherent and residual values",
            "category": "financial",
            "owner_id": HeatmapAPITest.user_id,
            "owner_name": "Heatmap Test Admin",
            "owner_email": "test.heatmap@admin.com",
            "likelihood": 25,
            "impact": 100000,
            "impact_unit": "amount",
            "residual_likelihood": 15,
            "residual_impact": 50000,
            "tags": ["test", "residual"]
        }
        
        # Risk 2: inherent only (50% likelihood, 200,000 impact) - no residual values
        risk2_data = {
            "title": "Heatmap Test Risk 2 - Inherent Only",
            "description": "Risk with only inherent values",
            "category": "financial",
            "owner_id": HeatmapAPITest.user_id,
            "owner_name": "Heatmap Test Admin",
            "owner_email": "test.heatmap@admin.com",
            "likelihood": 50,
            "impact": 200000,
            "impact_unit": "amount",
            "tags": ["test", "inherent-only"]
        }
        
        # Risk 3: inherent (10% likelihood, 75,000 impact) + residual (5% likelihood, 25,000 impact)
        risk3_data = {
            "title": "Heatmap Test Risk 3 - With Residual",
            "description": "Another risk with both inherent and residual values",
            "category": "market",
            "owner_id": HeatmapAPITest.user_id,
            "owner_name": "Heatmap Test Admin",
            "owner_email": "test.heatmap@admin.com",
            "likelihood": 10,
            "impact": 75000,
            "impact_unit": "amount",
            "residual_likelihood": 5,
            "residual_impact": 25000,
            "tags": ["test", "residual"]
        }
        
        # Create the test risks
        response1 = requests.post(f"{BASE_URL}/risks", json=risk1_data, headers=headers)
        self.assertEqual(response1.status_code, 200, f"Risk 1 creation failed: {response1.text}")
        risk1 = response1.json()
        risk1_id = risk1["id"]
        HeatmapAPITest.test_risk_ids.append(risk1_id)
        
        response2 = requests.post(f"{BASE_URL}/risks", json=risk2_data, headers=headers)
        self.assertEqual(response2.status_code, 200, f"Risk 2 creation failed: {response2.text}")
        risk2 = response2.json()
        risk2_id = risk2["id"]
        HeatmapAPITest.test_risk_ids.append(risk2_id)
        
        response3 = requests.post(f"{BASE_URL}/risks", json=risk3_data, headers=headers)
        self.assertEqual(response3.status_code, 200, f"Risk 3 creation failed: {response3.text}")
        risk3 = response3.json()
        risk3_id = risk3["id"]
        HeatmapAPITest.test_risk_ids.append(risk3_id)
        
        # Verify risk scores are calculated correctly
        # Risk 1: inherent score = 100000 * (25/100) = 25000
        self.assertEqual(risk1["inherent_score"], 25000, "Risk 1 inherent score calculation incorrect")
        # Risk 1: residual score = 50000 * (15/100) = 7500
        self.assertEqual(risk1["residual_score"], 7500, "Risk 1 residual score calculation incorrect")
        
        # Risk 2: inherent score = 200000 * (50/100) = 100000
        self.assertEqual(risk2["inherent_score"], 100000, "Risk 2 inherent score calculation incorrect")
        # Risk 2: no residual score
        self.assertIsNone(risk2.get("residual_score"), "Risk 2 should not have residual score")
        
        # Risk 3: inherent score = 75000 * (10/100) = 7500
        self.assertEqual(risk3["inherent_score"], 7500, "Risk 3 inherent score calculation incorrect")
        # Risk 3: residual score = 25000 * (5/100) = 1250
        self.assertEqual(risk3["residual_score"], 1250, "Risk 3 residual score calculation incorrect")
        
        print(f"Created 3 test risks with IDs: {HeatmapAPITest.test_risk_ids}")
        print("Test risks created successfully with correct score calculations")
    
    def test_04_verify_heatmap_endpoint(self):
        """Test the dashboard heatmap endpoint"""
        print("\n=== Testing Dashboard Heatmap Endpoint ===")
        
        headers = {"Authorization": f"Bearer {HeatmapAPITest.auth_token}"}
        
        # Get heatmap data
        response = requests.get(f"{BASE_URL}/dashboard/heatmap", headers=headers)
        self.assertEqual(response.status_code, 200, f"Heatmap data failed: {response.text}")
        heatmap_data = response.json()
        
        # Verify heatmap data structure
        self.assertIn("risks", heatmap_data, "Missing risks in heatmap data")
        risks = heatmap_data["risks"]
        
        # Verify we have at least our 3 test risks (plus potentially residual versions)
        self.assertGreaterEqual(len(risks), 5, "Heatmap should contain at least 5 risks (3 inherent + 2 residual)")
        
        # Verify our test risks are in the heatmap
        risk_ids = [risk["id"] for risk in risks]
        for risk_id in HeatmapAPITest.test_risk_ids:
            self.assertIn(risk_id, risk_ids, f"Test risk {risk_id} not found in heatmap")
        
        # Verify residual risks have proper structure
        residual_risks = [r for r in risks if r.get("type") == "residual"]
        self.assertGreaterEqual(len(residual_risks), 2, "Should have at least 2 residual risks")
        
        for residual_risk in residual_risks:
            # Verify residual risk has required fields
            self.assertIn("id", residual_risk, "Residual risk missing id")
            self.assertIn("original_id", residual_risk, "Residual risk missing original_id")
            self.assertIn("title", residual_risk, "Residual risk missing title")
            self.assertIn("likelihood", residual_risk, "Residual risk missing likelihood")
            self.assertIn("impact", residual_risk, "Residual risk missing impact")
            self.assertIn("score", residual_risk, "Residual risk missing score")
            self.assertIn("level", residual_risk, "Residual risk missing level")
            self.assertIn("category", residual_risk, "Residual risk missing category")
            self.assertIn("type", residual_risk, "Residual risk missing type")
            
            # Verify residual risk has correct type
            self.assertEqual(residual_risk["type"], "residual", "Residual risk has incorrect type")
            
            # Verify residual risk ID format
            self.assertTrue(residual_risk["id"].endswith("_residual"), "Residual risk ID should end with _residual")
            
            # Verify residual risk title format
            self.assertTrue(residual_risk["title"].endswith(" (Residual)"), "Residual risk title should end with (Residual)")
            
            # Verify original_id exists in the inherent risks
            original_id = residual_risk["original_id"]
            inherent_risk = next((r for r in risks if r["id"] == original_id and r["type"] == "inherent"), None)
            self.assertIsNotNone(inherent_risk, f"Original risk {original_id} not found for residual risk {residual_risk['id']}")
        
        # Verify inherent risks have proper structure
        inherent_risks = [r for r in risks if r.get("type") == "inherent"]
        self.assertGreaterEqual(len(inherent_risks), 3, "Should have at least 3 inherent risks")
        
        for inherent_risk in inherent_risks:
            # Verify inherent risk has required fields
            self.assertIn("id", inherent_risk, "Inherent risk missing id")
            self.assertIn("title", inherent_risk, "Inherent risk missing title")
            self.assertIn("likelihood", inherent_risk, "Inherent risk missing likelihood")
            self.assertIn("impact", inherent_risk, "Inherent risk missing impact")
            self.assertIn("score", inherent_risk, "Inherent risk missing score")
            self.assertIn("level", inherent_risk, "Inherent risk missing level")
            self.assertIn("category", inherent_risk, "Inherent risk missing category")
            self.assertIn("type", inherent_risk, "Inherent risk missing type")
            
            # Verify inherent risk has correct type
            self.assertEqual(inherent_risk["type"], "inherent", "Inherent risk has incorrect type")
        
        print("Heatmap endpoint verified successfully")
        print(f"Found {len(inherent_risks)} inherent risks and {len(residual_risks)} residual risks")
    
    def test_05_verify_specific_risk_data(self):
        """Verify specific risk data in the heatmap"""
        print("\n=== Verifying Specific Risk Data in Heatmap ===")
        
        if not HeatmapAPITest.test_risk_ids:
            self.skipTest("No test risk IDs available")
        
        headers = {"Authorization": f"Bearer {HeatmapAPITest.auth_token}"}
        
        # Get heatmap data
        response = requests.get(f"{BASE_URL}/dashboard/heatmap", headers=headers)
        self.assertEqual(response.status_code, 200, f"Heatmap data failed: {response.text}")
        heatmap_data = response.json()
        risks = heatmap_data["risks"]
        
        # Get our test risks
        risk1_id = HeatmapAPITest.test_risk_ids[0]
        risk2_id = HeatmapAPITest.test_risk_ids[1]
        risk3_id = HeatmapAPITest.test_risk_ids[2]
        
        # Find our test risks in the heatmap data
        risk1_inherent = next((r for r in risks if r["id"] == risk1_id and r["type"] == "inherent"), None)
        risk1_residual = next((r for r in risks if r["id"] == risk1_id + "_residual" and r["type"] == "residual"), None)
        risk2_inherent = next((r for r in risks if r["id"] == risk2_id and r["type"] == "inherent"), None)
        risk2_residual = next((r for r in risks if r["id"] == risk2_id + "_residual" and r["type"] == "residual"), None)
        risk3_inherent = next((r for r in risks if r["id"] == risk3_id and r["type"] == "inherent"), None)
        risk3_residual = next((r for r in risks if r["id"] == risk3_id + "_residual" and r["type"] == "residual"), None)
        
        # Verify Risk 1 (should have both inherent and residual)
        self.assertIsNotNone(risk1_inherent, "Risk 1 inherent data not found in heatmap")
        self.assertIsNotNone(risk1_residual, "Risk 1 residual data not found in heatmap")
        
        # Verify Risk 2 (should have only inherent)
        self.assertIsNotNone(risk2_inherent, "Risk 2 inherent data not found in heatmap")
        self.assertIsNone(risk2_residual, "Risk 2 should not have residual data in heatmap")
        
        # Verify Risk 3 (should have both inherent and residual)
        self.assertIsNotNone(risk3_inherent, "Risk 3 inherent data not found in heatmap")
        self.assertIsNotNone(risk3_residual, "Risk 3 residual data not found in heatmap")
        
        # Verify Risk 1 inherent data
        self.assertEqual(risk1_inherent["likelihood"], 25, "Risk 1 inherent likelihood incorrect")
        self.assertEqual(risk1_inherent["impact"], 100000, "Risk 1 inherent impact incorrect")
        self.assertEqual(risk1_inherent["score"], 25000, "Risk 1 inherent score incorrect")
        self.assertEqual(risk1_inherent["type"], "inherent", "Risk 1 inherent type incorrect")
        
        # Verify Risk 1 residual data
        self.assertEqual(risk1_residual["likelihood"], 15, "Risk 1 residual likelihood incorrect")
        self.assertEqual(risk1_residual["impact"], 50000, "Risk 1 residual impact incorrect")
        self.assertEqual(risk1_residual["score"], 7500, "Risk 1 residual score incorrect")
        self.assertEqual(risk1_residual["type"], "residual", "Risk 1 residual type incorrect")
        self.assertEqual(risk1_residual["original_id"], risk1_id, "Risk 1 residual original_id incorrect")
        
        # Verify Risk 3 inherent data
        self.assertEqual(risk3_inherent["likelihood"], 10, "Risk 3 inherent likelihood incorrect")
        self.assertEqual(risk3_inherent["impact"], 75000, "Risk 3 inherent impact incorrect")
        self.assertEqual(risk3_inherent["score"], 7500, "Risk 3 inherent score incorrect")
        self.assertEqual(risk3_inherent["type"], "inherent", "Risk 3 inherent type incorrect")
        
        # Verify Risk 3 residual data
        self.assertEqual(risk3_residual["likelihood"], 5, "Risk 3 residual likelihood incorrect")
        self.assertEqual(risk3_residual["impact"], 25000, "Risk 3 residual impact incorrect")
        self.assertEqual(risk3_residual["score"], 1250, "Risk 3 residual score incorrect")
        self.assertEqual(risk3_residual["type"], "residual", "Risk 3 residual type incorrect")
        self.assertEqual(risk3_residual["original_id"], risk3_id, "Risk 3 residual original_id incorrect")
        
        print("Specific risk data verified successfully")
    
    def test_06_cleanup(self):
        """Clean up test data"""
        print("\n=== Cleaning Up Test Data ===")
        
        headers = {"Authorization": f"Bearer {HeatmapAPITest.auth_token}"}
        
        # Delete test risks
        for risk_id in HeatmapAPITest.test_risk_ids:
            response = requests.delete(f"{BASE_URL}/risks/{risk_id}", headers=headers)
            self.assertEqual(response.status_code, 200, f"Risk deletion failed: {response.text}")
            print(f"Deleted risk {risk_id}")
        
        print("Test cleanup completed successfully")

if __name__ == "__main__":
    unittest.main()