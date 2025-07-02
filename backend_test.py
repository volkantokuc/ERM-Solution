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
BASE_URL = "https://5a6fb7a9-091d-479e-ade4-cea472c6d1dd.preview.emergentagent.com/api"

class ERMBackendTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.admin_user = {
            "email": "test@admin.com",
            "password": "password123",
            "full_name": "Test Admin",
            "role": "admin"
        }
        cls.risk_owner_user = {
            "email": "risk.owner@company.com",
            "password": "secure123",
            "full_name": "Risk Owner",
            "role": "risk_owner"
        }
        cls.auth_token = None
        cls.user_id = None
        cls.risk_id = None
        cls.action_id = None
        cls.notification_settings = None
    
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
        ERMBackendTest.auth_token = login_response["access_token"]
        ERMBackendTest.user_id = login_response["user"]["id"]
        
        print(f"Login successful, received token: {ERMBackendTest.auth_token[:10]}...")
        print(f"User ID: {ERMBackendTest.user_id}")
    
    def test_03_create_risk(self):
        """Test risk creation with automated scoring"""
        print("\n=== Testing Risk Creation ===")
        
        # Create a new risk
        risk_data = {
            "title": "Data Breach Risk",
            "description": "Risk of unauthorized access to customer data",
            "category": "technology",
            "owner_id": ERMBackendTest.user_id,
            "owner_name": "Test Admin",
            "likelihood": 4,
            "impact": 5,
            "tags": ["security", "data"]
        }
        
        headers = {"Authorization": f"Bearer {ERMBackendTest.auth_token}"}
        response = requests.post(f"{BASE_URL}/risks", json=risk_data, headers=headers)
        
        self.assertEqual(response.status_code, 200, f"Risk creation failed: {response.text}")
        risk = response.json()
        
        # Verify risk data and scoring
        self.assertEqual(risk["title"], risk_data["title"])
        self.assertEqual(risk["category"], risk_data["category"])
        self.assertEqual(risk["likelihood"], risk_data["likelihood"])
        self.assertEqual(risk["impact"], risk_data["impact"])
        
        # Verify automated scoring (4*5=20)
        self.assertEqual(risk["inherent_score"], 20, "Incorrect inherent risk score calculation")
        
        # Save risk ID for subsequent tests
        ERMBackendTest.risk_id = risk["id"]
        
        print(f"Risk created successfully with ID: {ERMBackendTest.risk_id}")
        print(f"Inherent score calculated correctly: {risk['inherent_score']}")
    
    def test_04_get_risks(self):
        """Test retrieving all risks"""
        print("\n=== Testing Get All Risks ===")
        
        headers = {"Authorization": f"Bearer {ERMBackendTest.auth_token}"}
        response = requests.get(f"{BASE_URL}/risks", headers=headers)
        
        self.assertEqual(response.status_code, 200, f"Get risks failed: {response.text}")
        risks = response.json()
        
        # Verify our created risk is in the list
        risk_ids = [risk["id"] for risk in risks]
        self.assertIn(ERMBackendTest.risk_id, risk_ids, "Created risk not found in risks list")
        
        print(f"Retrieved {len(risks)} risks successfully")
    
    def test_05_update_risk(self):
        """Test updating risk and verifying score recalculation"""
        print("\n=== Testing Risk Update ===")
        
        # Update risk likelihood to 2 (from 4)
        update_data = {
            "likelihood": 2
        }
        
        headers = {"Authorization": f"Bearer {ERMBackendTest.auth_token}"}
        response = requests.put(f"{BASE_URL}/risks/{ERMBackendTest.risk_id}", json=update_data, headers=headers)
        
        self.assertEqual(response.status_code, 200, f"Risk update failed: {response.text}")
        updated_risk = response.json()
        
        # Verify likelihood updated
        self.assertEqual(updated_risk["likelihood"], 2, "Likelihood not updated correctly")
        
        # Verify score recalculated (2*5=10)
        self.assertEqual(updated_risk["inherent_score"], 10, "Score not recalculated correctly after update")
        
        print(f"Risk updated successfully, new score: {updated_risk['inherent_score']}")
    
    def test_06_filter_risks(self):
        """Test risk filtering by category"""
        print("\n=== Testing Risk Filtering ===")
        
        headers = {"Authorization": f"Bearer {ERMBackendTest.auth_token}"}
        response = requests.get(f"{BASE_URL}/risks?category=technology", headers=headers)
        
        self.assertEqual(response.status_code, 200, f"Risk filtering failed: {response.text}")
        filtered_risks = response.json()
        
        # Verify all returned risks have technology category
        for risk in filtered_risks:
            self.assertEqual(risk["category"], "technology", "Non-technology risk in filtered results")
        
        # Verify our risk is in the filtered list
        risk_ids = [risk["id"] for risk in filtered_risks]
        self.assertIn(ERMBackendTest.risk_id, risk_ids, "Created risk not found in filtered list")
        
        print(f"Filtering by category works, found {len(filtered_risks)} technology risks")
    
    def test_07_create_action(self):
        """Test creating a mitigation action for a risk"""
        print("\n=== Testing Action Creation ===")
        
        # Create due date (1 month from now)
        due_date = (datetime.utcnow() + timedelta(days=30)).isoformat() + "Z"
        
        # Create a new action
        action_data = {
            "risk_id": ERMBackendTest.risk_id,
            "title": "Implement Multi-Factor Authentication",
            "description": "Deploy MFA across all systems",
            "owner_id": ERMBackendTest.user_id,
            "owner_name": "Test Admin",
            "due_date": due_date
        }
        
        headers = {"Authorization": f"Bearer {ERMBackendTest.auth_token}"}
        response = requests.post(f"{BASE_URL}/actions", json=action_data, headers=headers)
        
        self.assertEqual(response.status_code, 200, f"Action creation failed: {response.text}")
        action = response.json()
        
        # Verify action data
        self.assertEqual(action["title"], action_data["title"])
        self.assertEqual(action["risk_id"], ERMBackendTest.risk_id)
        self.assertEqual(action["status"], "not_started")
        self.assertEqual(action["progress_percentage"], 0)
        
        # Save action ID for subsequent tests
        ERMBackendTest.action_id = action["id"]
        
        print(f"Action created successfully with ID: {ERMBackendTest.action_id}")
    
    def test_08_update_action(self):
        """Test updating action status and progress"""
        print("\n=== Testing Action Update ===")
        
        # Update action status and progress
        update_data = {
            "status": "in_progress",
            "progress_percentage": 50
        }
        
        headers = {"Authorization": f"Bearer {ERMBackendTest.auth_token}"}
        response = requests.put(f"{BASE_URL}/actions/{ERMBackendTest.action_id}", json=update_data, headers=headers)
        
        self.assertEqual(response.status_code, 200, f"Action update failed: {response.text}")
        updated_action = response.json()
        
        # Verify action updated
        self.assertEqual(updated_action["status"], "in_progress", "Status not updated correctly")
        self.assertEqual(updated_action["progress_percentage"], 50, "Progress not updated correctly")
        
        print(f"Action updated successfully, new status: {updated_action['status']}, progress: {updated_action['progress_percentage']}%")
    
    def test_09_add_comment(self):
        """Test adding a comment to an action"""
        print("\n=== Testing Comment Addition ===")
        
        # Add a comment
        comment_data = {
            "comment": "MFA deployment started"
        }
        
        headers = {"Authorization": f"Bearer {ERMBackendTest.auth_token}"}
        response = requests.post(f"{BASE_URL}/actions/{ERMBackendTest.action_id}/comments", json=comment_data, headers=headers)
        
        self.assertEqual(response.status_code, 200, f"Comment addition failed: {response.text}")
        
        # Verify comment was added by getting the action
        response = requests.get(f"{BASE_URL}/actions?risk_id={ERMBackendTest.risk_id}", headers=headers)
        self.assertEqual(response.status_code, 200)
        
        actions = response.json()
        action = next((a for a in actions if a["id"] == ERMBackendTest.action_id), None)
        self.assertIsNotNone(action, "Action not found after adding comment")
        
        # Verify comment exists
        self.assertTrue(any("MFA deployment started" in comment for comment in action["comments"]), 
                       "Comment not found in action comments")
        
        print("Comment added successfully")
    
    def test_10_dashboard_stats(self):
        """Test dashboard statistics endpoint"""
        print("\n=== Testing Dashboard Statistics ===")
        
        headers = {"Authorization": f"Bearer {ERMBackendTest.auth_token}"}
        response = requests.get(f"{BASE_URL}/dashboard/stats", headers=headers)
        
        self.assertEqual(response.status_code, 200, f"Dashboard stats failed: {response.text}")
        stats = response.json()
        
        # Verify dashboard stats structure
        self.assertIn("total_risks", stats, "Missing total_risks in dashboard stats")
        self.assertIn("high_risks", stats, "Missing high_risks in dashboard stats")
        self.assertIn("medium_risks", stats, "Missing medium_risks in dashboard stats")
        self.assertIn("low_risks", stats, "Missing low_risks in dashboard stats")
        self.assertIn("risks_by_category", stats, "Missing risks_by_category in dashboard stats")
        self.assertIn("risks_by_status", stats, "Missing risks_by_status in dashboard stats")
        
        # Verify at least one risk exists
        self.assertGreaterEqual(stats["total_risks"], 1, "Dashboard shows no risks")
        
        # Verify technology category has at least one risk
        self.assertGreaterEqual(stats["risks_by_category"]["technology"], 1, 
                              "Dashboard shows no technology risks")
        
        print("Dashboard statistics retrieved successfully")
    
    def test_11_heatmap_data(self):
        """Test heatmap data endpoint"""
        print("\n=== Testing Heatmap Data ===")
        
        headers = {"Authorization": f"Bearer {ERMBackendTest.auth_token}"}
        response = requests.get(f"{BASE_URL}/dashboard/heatmap", headers=headers)
        
        self.assertEqual(response.status_code, 200, f"Heatmap data failed: {response.text}")
        heatmap_data = response.json()
        
        # Verify heatmap data structure
        self.assertIn("risks", heatmap_data, "Missing risks in heatmap data")
        
        # Verify at least one risk in heatmap
        self.assertGreaterEqual(len(heatmap_data["risks"]), 1, "Heatmap shows no risks")
        
        # Verify our risk is in the heatmap
        risk_ids = [risk["id"] for risk in heatmap_data["risks"]]
        self.assertIn(ERMBackendTest.risk_id, risk_ids, "Created risk not found in heatmap")
        
        # Find our risk in the heatmap
        our_risk = next((r for r in heatmap_data["risks"] if r["id"] == ERMBackendTest.risk_id), None)
        self.assertIsNotNone(our_risk, "Our risk not found in heatmap data")
        
        # Verify risk coordinates and level
        self.assertEqual(our_risk["likelihood"], 2, "Incorrect likelihood in heatmap")
        self.assertEqual(our_risk["impact"], 5, "Incorrect impact in heatmap")
        self.assertEqual(our_risk["score"], 10, "Incorrect score in heatmap")
        self.assertEqual(our_risk["level"], "medium", "Incorrect risk level in heatmap")
        
        print("Heatmap data retrieved successfully")

if __name__ == "__main__":
    # Run tests in order
    unittest.main(verbosity=2)