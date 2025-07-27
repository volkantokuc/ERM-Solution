import requests
import json
import unittest
import logging
from datetime import datetime, timedelta

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Base URL from frontend/.env
BASE_URL = "https://aaccceb9-0d9d-4617-9545-273ebb254e10.preview.emergentagent.com/api"

class EnhancedRiskRegisterTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.test_user = {
            "email": "test.enhanced@company.com",
            "password": "securePassword123",
            "full_name": "Enhanced Test User",
            "role": "risk_owner"
        }
        cls.auth_token = None
        cls.user_id = None
        cls.risk_id = None
    
    def test_01_register_user(self):
        """Test user registration for enhanced risk testing"""
        print("\n=== Testing User Registration for Enhanced Risk Testing ===")
        
        # Register a new user
        response = requests.post(f"{BASE_URL}/auth/register", json=self.test_user)
        
        # If user already exists, this is fine for our test
        if response.status_code == 400 and "Email already registered" in response.text:
            print("User already exists, proceeding with login")
            return
        
        self.assertEqual(response.status_code, 200, f"Registration failed: {response.text}")
        user_data = response.json()
        self.assertEqual(user_data["email"], self.test_user["email"])
        self.assertEqual(user_data["full_name"], self.test_user["full_name"])
        self.assertEqual(user_data["role"], self.test_user["role"])
        print("User registration successful")
    
    def test_02_login_user(self):
        """Test user login to get authentication token"""
        print("\n=== Testing User Login for Enhanced Risk Testing ===")
        
        # Login with created credentials
        login_data = {
            "email": self.test_user["email"],
            "password": self.test_user["password"]
        }
        response = requests.post(f"{BASE_URL}/auth/login", json=login_data)
        
        self.assertEqual(response.status_code, 200, f"Login failed: {response.text}")
        login_response = response.json()
        
        # Verify token is returned
        self.assertIn("access_token", login_response, "No access token in response")
        self.assertIn("token_type", login_response, "No token type in response")
        self.assertIn("user", login_response, "No user data in response")
        
        # Save token and user ID for subsequent tests
        EnhancedRiskRegisterTest.auth_token = login_response["access_token"]
        EnhancedRiskRegisterTest.user_id = login_response["user"]["id"]
        
        print(f"Login successful, received token: {EnhancedRiskRegisterTest.auth_token[:10]}...")
        print(f"User ID: {EnhancedRiskRegisterTest.user_id}")
    
    def test_03_create_risk_with_enhanced_fields(self):
        """Test creating a risk with the new enhanced fields"""
        print("\n=== Testing Risk Creation with Enhanced Fields ===")
        
        # Create a new risk with all enhanced fields
        risk_data = {
            "title": "Strategic Business Expansion Risk",
            "description": "Risk associated with expanding into new markets",
            "category": "strategic",
            "owner_id": EnhancedRiskRegisterTest.user_id,
            "owner_name": "Enhanced Test User",
            "owner_email": "test.enhanced@company.com",
            "likelihood": 35.5,
            "impact": 200000,
            "impact_unit": "amount",
            "tags": ["strategic", "expansion", "market"],
            # New enhanced fields
            "strategic_goals": "Improve operational efficiency and reduce costs",
            "control_description": "Monthly monitoring and quarterly reviews implemented",
            "opportunity_description": "Process optimization could lead to cost savings",
            "opportunity_impact": 50000,
            "opportunity_likelihood": 35.5
        }
        
        headers = {"Authorization": f"Bearer {EnhancedRiskRegisterTest.auth_token}"}
        response = requests.post(f"{BASE_URL}/risks", json=risk_data, headers=headers)
        
        self.assertEqual(response.status_code, 200, f"Risk creation failed: {response.text}")
        risk = response.json()
        
        # Verify risk data and enhanced fields
        self.assertEqual(risk["title"], risk_data["title"])
        self.assertEqual(risk["category"], risk_data["category"])
        self.assertEqual(risk["likelihood"], risk_data["likelihood"])
        self.assertEqual(risk["impact"], risk_data["impact"])
        
        # Verify enhanced fields
        self.assertEqual(risk["strategic_goals"], risk_data["strategic_goals"])
        self.assertEqual(risk["control_description"], risk_data["control_description"])
        self.assertEqual(risk["opportunity_description"], risk_data["opportunity_description"])
        self.assertEqual(risk["opportunity_impact"], risk_data["opportunity_impact"])
        self.assertEqual(risk["opportunity_likelihood"], risk_data["opportunity_likelihood"])
        
        # Verify automated scoring (impact * likelihood/100)
        expected_score = risk_data["impact"] * (risk_data["likelihood"] / 100)
        self.assertEqual(risk["inherent_score"], expected_score, "Incorrect inherent risk score calculation")
        
        # Save risk ID for subsequent tests
        EnhancedRiskRegisterTest.risk_id = risk["id"]
        
        print(f"Risk created successfully with ID: {EnhancedRiskRegisterTest.risk_id}")
        print(f"Enhanced fields verified: strategic_goals, control_description, opportunity_description, opportunity_impact, opportunity_likelihood")
        print(f"Inherent score calculated correctly: {risk['inherent_score']}")
    
    def test_04_get_risk_with_enhanced_fields(self):
        """Test retrieving a risk with enhanced fields"""
        print("\n=== Testing Risk Retrieval with Enhanced Fields ===")
        
        headers = {"Authorization": f"Bearer {EnhancedRiskRegisterTest.auth_token}"}
        response = requests.get(f"{BASE_URL}/risks/{EnhancedRiskRegisterTest.risk_id}", headers=headers)
        
        self.assertEqual(response.status_code, 200, f"Risk retrieval failed: {response.text}")
        risk = response.json()
        
        # Verify enhanced fields are returned correctly
        self.assertEqual(risk["strategic_goals"], "Improve operational efficiency and reduce costs")
        self.assertEqual(risk["control_description"], "Monthly monitoring and quarterly reviews implemented")
        self.assertEqual(risk["opportunity_description"], "Process optimization could lead to cost savings")
        self.assertEqual(risk["opportunity_impact"], 50000)
        self.assertEqual(risk["opportunity_likelihood"], 35.5)
        
        print(f"Risk retrieved successfully with all enhanced fields")
    
    def test_05_update_risk_enhanced_fields(self):
        """Test updating enhanced fields of a risk"""
        print("\n=== Testing Risk Update with Enhanced Fields ===")
        
        # Update only some of the enhanced fields
        update_data = {
            "strategic_goals": "Expand market share and improve customer satisfaction",
            "opportunity_impact": 75000
        }
        
        headers = {"Authorization": f"Bearer {EnhancedRiskRegisterTest.auth_token}"}
        response = requests.put(f"{BASE_URL}/risks/{EnhancedRiskRegisterTest.risk_id}", json=update_data, headers=headers)
        
        self.assertEqual(response.status_code, 200, f"Risk update failed: {response.text}")
        updated_risk = response.json()
        
        # Verify updated fields
        self.assertEqual(updated_risk["strategic_goals"], update_data["strategic_goals"])
        self.assertEqual(updated_risk["opportunity_impact"], update_data["opportunity_impact"])
        
        # Verify other enhanced fields remain unchanged
        self.assertEqual(updated_risk["control_description"], "Monthly monitoring and quarterly reviews implemented")
        self.assertEqual(updated_risk["opportunity_description"], "Process optimization could lead to cost savings")
        self.assertEqual(updated_risk["opportunity_likelihood"], 35.5)
        
        print(f"Risk enhanced fields updated successfully")
        print(f"Updated fields: strategic_goals, opportunity_impact")
        print(f"Unchanged fields: control_description, opportunity_description, opportunity_likelihood")
    
    def test_06_risk_list_with_enhanced_fields(self):
        """Test that enhanced fields appear in the risk list response"""
        print("\n=== Testing Risk List with Enhanced Fields ===")
        
        headers = {"Authorization": f"Bearer {EnhancedRiskRegisterTest.auth_token}"}
        response = requests.get(f"{BASE_URL}/risks", headers=headers)
        
        self.assertEqual(response.status_code, 200, f"Get risks failed: {response.text}")
        risks = response.json()
        
        # Find our risk in the list
        our_risk = next((r for r in risks if r["id"] == EnhancedRiskRegisterTest.risk_id), None)
        self.assertIsNotNone(our_risk, "Created risk not found in risks list")
        
        # Verify enhanced fields are included in the list response
        self.assertIn("strategic_goals", our_risk)
        self.assertIn("control_description", our_risk)
        self.assertIn("opportunity_description", our_risk)
        self.assertIn("opportunity_impact", our_risk)
        self.assertIn("opportunity_likelihood", our_risk)
        
        print(f"Risk list includes all enhanced fields")
    
    def test_07_validation_enhanced_fields(self):
        """Test validation for opportunity_impact and opportunity_likelihood"""
        print("\n=== Testing Validation for Enhanced Fields ===")
        
        headers = {"Authorization": f"Bearer {EnhancedRiskRegisterTest.auth_token}"}
        
        # Test invalid opportunity_likelihood (above 100%)
        invalid_data = {
            "opportunity_likelihood": 120.5
        }
        
        response = requests.put(f"{BASE_URL}/risks/{EnhancedRiskRegisterTest.risk_id}", json=invalid_data, headers=headers)
        self.assertNotEqual(response.status_code, 200, "Validation should fail for opportunity_likelihood > 100")
        
        # Test invalid opportunity_likelihood (below 0.1%)
        invalid_data = {
            "opportunity_likelihood": 0.05
        }
        
        response = requests.put(f"{BASE_URL}/risks/{EnhancedRiskRegisterTest.risk_id}", json=invalid_data, headers=headers)
        self.assertNotEqual(response.status_code, 200, "Validation should fail for opportunity_likelihood < 0.1")
        
        # Test invalid opportunity_impact (negative value)
        invalid_data = {
            "opportunity_impact": -5000
        }
        
        response = requests.put(f"{BASE_URL}/risks/{EnhancedRiskRegisterTest.risk_id}", json=invalid_data, headers=headers)
        self.assertNotEqual(response.status_code, 200, "Validation should fail for negative opportunity_impact")
        
        # Test valid values
        valid_data = {
            "opportunity_likelihood": 50.5,
            "opportunity_impact": 25000
        }
        
        response = requests.put(f"{BASE_URL}/risks/{EnhancedRiskRegisterTest.risk_id}", json=valid_data, headers=headers)
        self.assertEqual(response.status_code, 200, f"Valid data update failed: {response.text}")
        
        print("Validation for opportunity_impact and opportunity_likelihood works correctly")
    
    def test_08_backward_compatibility(self):
        """Test creating risks without the new enhanced fields"""
        print("\n=== Testing Backward Compatibility ===")
        
        # Create a risk without enhanced fields
        risk_data = {
            "title": "Legacy Risk Format",
            "description": "Risk created without enhanced fields",
            "category": "operational",
            "owner_id": EnhancedRiskRegisterTest.user_id,
            "owner_name": "Enhanced Test User",
            "owner_email": "test.enhanced@company.com",
            "likelihood": 45.0,
            "impact": 3,
            "impact_unit": "score",
            "tags": ["legacy", "test"]
        }
        
        headers = {"Authorization": f"Bearer {EnhancedRiskRegisterTest.auth_token}"}
        response = requests.post(f"{BASE_URL}/risks", json=risk_data, headers=headers)
        
        self.assertEqual(response.status_code, 200, f"Legacy risk creation failed: {response.text}")
        risk = response.json()
        
        # Verify risk was created successfully
        self.assertEqual(risk["title"], risk_data["title"])
        self.assertEqual(risk["category"], risk_data["category"])
        
        # Verify enhanced fields are null/None
        self.assertIsNone(risk.get("strategic_goals"))
        self.assertIsNone(risk.get("control_description"))
        self.assertIsNone(risk.get("opportunity_description"))
        self.assertIsNone(risk.get("opportunity_impact"))
        self.assertIsNone(risk.get("opportunity_likelihood"))
        
        # Verify score calculation still works
        expected_score = risk_data["impact"] * (risk_data["likelihood"] / 100)
        self.assertEqual(risk["inherent_score"], expected_score, "Incorrect inherent risk score calculation")
        
        # Clean up
        legacy_risk_id = risk["id"]
        requests.delete(f"{BASE_URL}/risks/{legacy_risk_id}", headers=headers)
        
        print("Backward compatibility verified - risks can be created without enhanced fields")
    
    def test_09_cleanup(self):
        """Clean up created test data"""
        print("\n=== Cleaning Up Test Data ===")
        
        headers = {"Authorization": f"Bearer {EnhancedRiskRegisterTest.auth_token}"}
        
        # Delete the risk we created
        if EnhancedRiskRegisterTest.risk_id:
            response = requests.delete(f"{BASE_URL}/risks/{EnhancedRiskRegisterTest.risk_id}", headers=headers)
            self.assertEqual(response.status_code, 200, f"Risk deletion failed: {response.text}")
            print(f"Risk with ID {EnhancedRiskRegisterTest.risk_id} deleted successfully")
        
        print("Test cleanup completed")

if __name__ == "__main__":
    # Run tests in order
    unittest.main(verbosity=2)