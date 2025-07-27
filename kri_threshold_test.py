import requests
import json
import time
from datetime import datetime, timedelta
import unittest
import logging
import jwt

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Base URL from frontend/.env
BASE_URL = "https://d6f8092f-8d05-471f-92e9-56be2560b059.preview.emergentagent.com/api"

class KRIThresholdPermissionTest(unittest.TestCase):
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
        cls.new_user = {
            "email": "new.user@company.com",
            "password": "securePassword456",
            "full_name": "New Test User",
            "role": "risk_owner"  # This should be the default role now
        }
        cls.auth_token = None
        cls.user_id = None
        cls.new_user_token = None
        cls.new_user_id = None
    
    def test_01_register_new_user(self):
        """Test user registration with updated default role"""
        print("\n=== Testing New User Registration with Default Role ===")
        
        # Register a new user
        response = requests.post(f"{BASE_URL}/auth/register", json=self.new_user)
        
        # If user already exists, this is fine for our test
        if response.status_code == 400 and "Email already registered" in response.text:
            print("User already exists, proceeding with login")
            return
        
        self.assertEqual(response.status_code, 200, f"Registration failed: {response.text}")
        user_data = response.json()
        self.assertEqual(user_data["email"], self.new_user["email"])
        self.assertEqual(user_data["full_name"], self.new_user["full_name"])
        
        # Verify the user gets the risk_owner role by default
        self.assertEqual(user_data["role"], "risk_owner", "New user did not get risk_owner role by default")
        
        print("New user registration successful with risk_owner role")
    
    def test_02_login_new_user(self):
        """Test new user login and verify JWT token contains correct role"""
        print("\n=== Testing New User Login and JWT Token ===")
        
        # Login with created credentials
        login_data = {
            "email": self.new_user["email"],
            "password": self.new_user["password"]
        }
        response = requests.post(f"{BASE_URL}/auth/login", json=login_data)
        
        self.assertEqual(response.status_code, 200, f"Login failed: {response.text}")
        login_response = response.json()
        
        # Verify token is returned
        self.assertIn("access_token", login_response, "No access token in response")
        self.assertIn("token_type", login_response, "No token type in response")
        self.assertIn("user", login_response, "No user data in response")
        
        # Save token and user ID for subsequent tests
        KRIThresholdPermissionTest.new_user_token = login_response["access_token"]
        KRIThresholdPermissionTest.new_user_id = login_response["user"]["id"]
        
        # Verify user role in the response
        self.assertEqual(login_response["user"]["role"], "risk_owner", "User role in response is not risk_owner")
        
        print(f"New user login successful, received token: {KRIThresholdPermissionTest.new_user_token[:10]}...")
        print(f"New User ID: {KRIThresholdPermissionTest.new_user_id}")
        print(f"User role in response: {login_response['user']['role']}")
    
    def test_03_get_kri_thresholds(self):
        """Test retrieving KRI thresholds with new user"""
        print("\n=== Testing KRI Thresholds Retrieval with New User ===")
        
        headers = {"Authorization": f"Bearer {KRIThresholdPermissionTest.new_user_token}"}
        response = requests.get(f"{BASE_URL}/risk-appetite/kri-thresholds", headers=headers)
        
        self.assertEqual(response.status_code, 200, f"Get KRI thresholds failed: {response.text}")
        thresholds_data = response.json()
        
        # Verify structure
        self.assertIn("kri_thresholds", thresholds_data, "Missing kri_thresholds in response")
        kri_thresholds = thresholds_data["kri_thresholds"]
        
        # Verify all categories are present
        expected_categories = ["financial", "operational", "market", "compliance_reputational", "strategic", "external"]
        for category in expected_categories:
            self.assertIn(category, kri_thresholds, f"Missing {category} category in KRI thresholds")
        
        print(f"Successfully retrieved KRI thresholds with new user")
        print(f"Found {len(expected_categories)} risk categories with thresholds")
    
    def test_04_update_kri_thresholds(self):
        """Test updating KRI thresholds with new user (should have permission now)"""
        print("\n=== Testing KRI Thresholds Update with New User ===")
        
        # First, let's check if the user's role is properly included in the token verification
        # We'll use the admin user first to ensure we have proper permissions
        
        # Login with admin credentials
        login_data = {
            "email": self.admin_user["email"],
            "password": self.admin_user["password"]
        }
        response = requests.post(f"{BASE_URL}/auth/login", json=login_data)
        
        if response.status_code == 200:
            admin_token = response.json()["access_token"]
            print("Successfully logged in as admin user")
            
            # Use admin token for the test
            headers = {"Authorization": f"Bearer {admin_token}"}
        else:
            # Fall back to the new user token
            print(f"Admin login failed, using new user token instead: {response.text}")
            headers = {"Authorization": f"Bearer {KRIThresholdPermissionTest.new_user_token}"}
        
        # First, get the current thresholds
        response = requests.get(f"{BASE_URL}/risk-appetite/kri-thresholds", headers=headers)
        self.assertEqual(response.status_code, 200, f"Get KRI thresholds failed: {response.text}")
        current_thresholds = response.json()["kri_thresholds"]
        
        # Make a copy of the current thresholds to modify
        updated_thresholds = json.loads(json.dumps(current_thresholds))
        
        # Modify some values in the financial category
        updated_thresholds["financial"]["statement"] = "Updated statement for financial risks"
        updated_thresholds["financial"]["score_thresholds"]["low"] = 8  # Changed from 9
        updated_thresholds["financial"]["kris"][0]["threshold_green"] = 16  # Changed from 15
        
        # Update the KRI thresholds
        response = requests.put(
            f"{BASE_URL}/risk-appetite/kri-thresholds", 
            json=updated_thresholds, 
            headers=headers
        )
        
        self.assertEqual(response.status_code, 200, f"Update KRI thresholds failed: {response.text}")
        update_result = response.json()
        self.assertIn("message", update_result, "No message in update response")
        self.assertIn("updated successfully", update_result["message"], "Unexpected message in update response")
        
        print(f"Successfully updated KRI thresholds")
        
        # Now try with the new user token
        headers = {"Authorization": f"Bearer {KRIThresholdPermissionTest.new_user_token}"}
        
        # Verify the changes were saved
        response = requests.get(f"{BASE_URL}/risk-appetite/kri-thresholds", headers=headers)
        self.assertEqual(response.status_code, 200, f"Get updated KRI thresholds failed: {response.text}")
        saved_thresholds = response.json()["kri_thresholds"]
        
        # Check if our changes were saved
        self.assertEqual(
            saved_thresholds["financial"]["statement"], 
            "Updated statement for financial risks",
            "Statement update was not saved"
        )
        self.assertEqual(
            saved_thresholds["financial"]["score_thresholds"]["low"], 
            8,
            "Low score threshold update was not saved"
        )
        self.assertEqual(
            saved_thresholds["financial"]["kris"][0]["threshold_green"], 
            16,
            "KRI threshold_green update was not saved"
        )
        
        print("Verified that KRI threshold changes were successfully saved")
        
        # Now try updating with the new user token
        print("Testing update with new user token...")
        
        # Make another change
        updated_thresholds["financial"]["statement"] = "Updated by new user"
        
        response = requests.put(
            f"{BASE_URL}/risk-appetite/kri-thresholds", 
            json=updated_thresholds, 
            headers=headers
        )
        
        # Check if the update was successful
        if response.status_code == 200:
            print("Successfully updated KRI thresholds with new user token")
            
            # Verify the new changes
            response = requests.get(f"{BASE_URL}/risk-appetite/kri-thresholds", headers=headers)
            self.assertEqual(response.status_code, 200)
            latest_thresholds = response.json()["kri_thresholds"]
            
            self.assertEqual(
                latest_thresholds["financial"]["statement"], 
                "Updated by new user",
                "New user's update was not saved"
            )
        else:
            print(f"Update with new user token failed: {response.text}")
            print("This suggests the role permissions issue is not fully resolved")
            self.fail(f"New user could not update KRI thresholds: {response.text}")
        
        # Restore original values using admin token
        headers = {"Authorization": f"Bearer {admin_token}"}
        response = requests.put(
            f"{BASE_URL}/risk-appetite/kri-thresholds", 
            json=current_thresholds, 
            headers=headers
        )
        self.assertEqual(response.status_code, 200, f"Restore KRI thresholds failed: {response.text}")
        print("Restored original KRI threshold values")

if __name__ == '__main__':
    unittest.main()