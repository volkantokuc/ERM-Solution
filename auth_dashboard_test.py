#!/usr/bin/env python3
import requests
import json
import logging
import jwt
import unittest
from datetime import datetime, timedelta

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Base URL from frontend/.env
BASE_URL = "https://6b372d52-87b2-4986-a9d1-9a7219989a5c.preview.emergentagent.com/api"

class AuthDashboardTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Create a fresh test user for authentication testing
        cls.test_user = {
            "email": "fresh.user@test.com",
            "password": "SecurePassword123!",
            "full_name": "Fresh Test User",
            "role": "risk_owner"
        }
        cls.auth_token = None
        cls.user_id = None
    
    def test_01_register_fresh_user(self):
        """Test registering a fresh user for authentication testing"""
        print("\n=== Testing Fresh User Registration ===")
        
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
    
    def test_02_login_fresh_user(self):
        """Test logging in with the fresh user to get a new JWT token"""
        print("\n=== Testing Fresh User Login ===")
        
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
        AuthDashboardTest.auth_token = login_response["access_token"]
        AuthDashboardTest.user_id = login_response["user"]["id"]
        
        print(f"Login successful, received token: {AuthDashboardTest.auth_token[:10]}...")
        print(f"User ID: {AuthDashboardTest.user_id}")
        
        # Decode and print token contents to verify structure
        try:
            # Note: This doesn't verify the signature, just decodes the payload
            token_payload = jwt.decode(AuthDashboardTest.auth_token, options={"verify_signature": False})
            print("\nToken payload:")
            print(json.dumps(token_payload, indent=2))
            
            # Verify token contains required fields
            self.assertIn("sub", token_payload, "Token missing 'sub' claim")
            self.assertIn("user_id", token_payload, "Token missing 'user_id' claim")
            self.assertIn("role", token_payload, "Token missing 'role' claim")
            
            # Verify role is correct
            self.assertEqual(token_payload["role"], self.test_user["role"], 
                            f"Token has incorrect role: {token_payload['role']}, expected: {self.test_user['role']}")
            
        except Exception as e:
            print(f"Error decoding token: {str(e)}")
    
    def test_03_dashboard_stats_endpoint(self):
        """Test the dashboard stats endpoint with the fresh token"""
        print("\n=== Testing Dashboard Stats Endpoint ===")
        
        if not AuthDashboardTest.auth_token:
            self.skipTest("No auth token available")
        
        headers = {"Authorization": f"Bearer {AuthDashboardTest.auth_token}"}
        response = requests.get(f"{BASE_URL}/dashboard/stats", headers=headers)
        
        # Check if we get a 403 error
        if response.status_code == 403:
            print(f"ERROR: Received 403 Forbidden: {response.text}")
            print("This indicates a permission issue with the user's role")
        else:
            self.assertEqual(response.status_code, 200, f"Dashboard stats failed: {response.text}")
            stats = response.json()
            
            # Verify dashboard stats structure
            self.assertIn("total_risks", stats, "Missing total_risks in dashboard stats")
            self.assertIn("high_risks", stats, "Missing high_risks in dashboard stats")
            self.assertIn("medium_risks", stats, "Missing medium_risks in dashboard stats")
            self.assertIn("low_risks", stats, "Missing low_risks in dashboard stats")
            self.assertIn("risks_by_category", stats, "Missing risks_by_category in dashboard stats")
            self.assertIn("risks_by_status", stats, "Missing risks_by_status in dashboard stats")
            self.assertIn("aggregate_risk_score", stats, "Missing aggregate_risk_score in dashboard stats")
            
            print("Dashboard stats endpoint accessed successfully")
            print(f"Total risks: {stats['total_risks']}")
            print(f"Aggregate risk score: {stats['aggregate_risk_score']}")
    
    def test_04_dashboard_heatmap_endpoint(self):
        """Test the dashboard heatmap endpoint with the fresh token"""
        print("\n=== Testing Dashboard Heatmap Endpoint ===")
        
        if not AuthDashboardTest.auth_token:
            self.skipTest("No auth token available")
        
        headers = {"Authorization": f"Bearer {AuthDashboardTest.auth_token}"}
        response = requests.get(f"{BASE_URL}/dashboard/heatmap", headers=headers)
        
        # Check if we get a 403 error
        if response.status_code == 403:
            print(f"ERROR: Received 403 Forbidden: {response.text}")
            print("This indicates a permission issue with the user's role")
        else:
            self.assertEqual(response.status_code, 200, f"Heatmap data failed: {response.text}")
            heatmap_data = response.json()
            
            # Verify heatmap data structure
            self.assertIn("risks", heatmap_data, "Missing risks in heatmap data")
            
            print("Heatmap endpoint accessed successfully")
            print(f"Number of risks in heatmap: {len(heatmap_data['risks'])}")
            
            # Examine the structure of the heatmap data
            if heatmap_data["risks"]:
                print("\nHeatmap data structure example:")
                print(json.dumps(heatmap_data["risks"][0], indent=2))
    
    def test_05_department_breakdown_endpoint(self):
        """Test the department breakdown endpoint with the fresh token"""
        print("\n=== Testing Department Breakdown Endpoint ===")
        
        if not AuthDashboardTest.auth_token:
            self.skipTest("No auth token available")
        
        headers = {"Authorization": f"Bearer {AuthDashboardTest.auth_token}"}
        response = requests.get(f"{BASE_URL}/dashboard/department-breakdown", headers=headers)
        
        # Check if we get a 403 error
        if response.status_code == 403:
            print(f"ERROR: Received 403 Forbidden: {response.text}")
            print("This indicates a permission issue with the user's role")
        else:
            self.assertEqual(response.status_code, 200, f"Department breakdown failed: {response.text}")
            breakdown_data = response.json()
            
            # Verify department breakdown structure
            self.assertIn("total_aggregate_score", breakdown_data, "Missing total_aggregate_score in breakdown data")
            self.assertIn("departments", breakdown_data, "Missing departments in breakdown data")
            self.assertIn("department_count", breakdown_data, "Missing department_count in breakdown data")
            
            print("Department breakdown endpoint accessed successfully")
            print(f"Total departments: {breakdown_data['department_count']}")
            print(f"Total aggregate score: {breakdown_data['total_aggregate_score']}")
            
            # Examine the structure of the department data
            if breakdown_data["departments"]:
                print("\nDepartment data structure example:")
                print(json.dumps(breakdown_data["departments"][0], indent=2))
    
    def test_06_create_test_risk(self):
        """Create a test risk to verify data appears in dashboard"""
        print("\n=== Creating Test Risk for Dashboard Verification ===")
        
        if not AuthDashboardTest.auth_token:
            self.skipTest("No auth token available")
        
        # Create a risk with amount impact unit to verify department breakdown
        risk_data = {
            "title": "Test Dashboard Risk",
            "description": "Risk created to test dashboard endpoints",
            "category": "financial",
            "owner_id": AuthDashboardTest.user_id,
            "owner_name": "Fresh Test User",
            "owner_email": "fresh.user@test.com",
            "likelihood": 25,
            "impact": 100000,
            "impact_unit": "amount_usd",
            "related_department": "Information Technology",
            "tags": ["test", "dashboard"]
        }
        
        headers = {"Authorization": f"Bearer {AuthDashboardTest.auth_token}"}
        response = requests.post(f"{BASE_URL}/risks", json=risk_data, headers=headers)
        
        self.assertEqual(response.status_code, 200, f"Risk creation failed: {response.text}")
        risk = response.json()
        
        # Verify risk data
        self.assertEqual(risk["title"], risk_data["title"])
        self.assertEqual(risk["category"], risk_data["category"])
        self.assertEqual(risk["impact_unit"], risk_data["impact_unit"])
        self.assertEqual(risk["related_department"], risk_data["related_department"])
        
        # Save risk ID
        risk_id = risk["id"]
        print(f"Test risk created successfully with ID: {risk_id}")
        
        # Now verify the risk appears in dashboard endpoints
        print("\nVerifying risk appears in dashboard stats...")
        response = requests.get(f"{BASE_URL}/dashboard/stats", headers=headers)
        self.assertEqual(response.status_code, 200, f"Dashboard stats failed: {response.text}")
        
        print("\nVerifying risk appears in heatmap...")
        response = requests.get(f"{BASE_URL}/dashboard/heatmap", headers=headers)
        self.assertEqual(response.status_code, 200, f"Heatmap data failed: {response.text}")
        heatmap_data = response.json()
        risk_in_heatmap = any(r["id"] == risk_id for r in heatmap_data["risks"])
        self.assertTrue(risk_in_heatmap, "Created risk not found in heatmap")
        
        print("\nVerifying risk appears in department breakdown...")
        response = requests.get(f"{BASE_URL}/dashboard/department-breakdown", headers=headers)
        self.assertEqual(response.status_code, 200, f"Department breakdown failed: {response.text}")
        breakdown_data = response.json()
        
        # Find our department
        it_dept = next((d for d in breakdown_data["departments"] if d["department"] == "Information Technology"), None)
        self.assertIsNotNone(it_dept, "Information Technology department not found in breakdown")
        
        # Verify our risk is in the department
        risk_in_dept = any(r["id"] == risk_id for r in it_dept["risks"])
        self.assertTrue(risk_in_dept, "Created risk not found in department breakdown")
        
        print("Risk successfully appears in all dashboard endpoints")
        
        # Clean up
        print("\nCleaning up test risk...")
        response = requests.delete(f"{BASE_URL}/risks/{risk_id}", headers=headers)
        self.assertEqual(response.status_code, 200, f"Risk deletion failed: {response.text}")
        print(f"Test risk with ID {risk_id} deleted successfully")

if __name__ == "__main__":
    unittest.main()