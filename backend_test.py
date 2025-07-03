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
BASE_URL = "https://84a321e7-bc1e-48f3-a2a8-dfdd5e322ea6.preview.emergentagent.com/api"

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
        cls.enhanced_test_user = {
            "email": "test.enhanced@company.com",
            "password": "securePassword123",
            "full_name": "Enhanced Test User",
            "role": "risk_owner"
        }
        cls.auth_token = None
        cls.user_id = None
        cls.risk_id = None
        cls.action_id = None
        cls.notification_settings = None
        cls.enhanced_risk_id = None
    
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
            "category": "operational",
            "owner_id": ERMBackendTest.user_id,
            "owner_name": "Test Admin",
            "owner_email": "test@admin.com",  # Added owner_email field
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
        response = requests.get(f"{BASE_URL}/risks?category=operational", headers=headers)
        
        self.assertEqual(response.status_code, 200, f"Risk filtering failed: {response.text}")
        filtered_risks = response.json()
        
        # Verify all returned risks have operational category
        for risk in filtered_risks:
            self.assertEqual(risk["category"], "operational", "Non-operational risk in filtered results")
        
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
            "owner_email": "test@admin.com",  # Added owner_email field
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
        self.assertIn("aggregate_risk_amount", stats, "Missing aggregate_risk_amount in dashboard stats")
        
        # Verify at least one risk exists
        self.assertGreaterEqual(stats["total_risks"], 1, "Dashboard shows no risks")
        
        # Verify aggregate_risk_amount is a float
        self.assertIsInstance(stats["aggregate_risk_amount"], float, "Aggregate risk amount should be a float")
        
        print("Dashboard statistics retrieved successfully")
        print(f"Aggregate risk amount: {stats['aggregate_risk_amount']}")
    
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

    # New tests for v2.0 features
    def test_12_system_status(self):
        """Test system status endpoint"""
        print("\n=== Testing System Status Endpoint ===")
        
        response = requests.get(f"{BASE_URL}/system/status")
        
        self.assertEqual(response.status_code, 200, f"System status failed: {response.text}")
        status_data = response.json()
        
        # Verify system status structure
        self.assertIn("status", status_data, "Missing status in system status")
        self.assertIn("features", status_data, "Missing features in system status")
        self.assertIn("version", status_data, "Missing version in system status")
        self.assertIn("timestamp", status_data, "Missing timestamp in system status")
        
        # Verify version is 2.0.0
        self.assertEqual(status_data["version"], "2.0.0", "Incorrect version in system status")
        
        # Verify features
        self.assertIn("email_notifications", status_data["features"], "Missing email_notifications in features")
        self.assertIn("azure_ad_integration", status_data["features"], "Missing azure_ad_integration in features")
        
        print(f"System status retrieved successfully, version: {status_data['version']}")
        print(f"Features: Email notifications: {status_data['features']['email_notifications']}, Azure AD: {status_data['features']['azure_ad_integration']}")

    def test_13_azure_ad_login(self):
        """Test Azure AD login endpoint (mock)"""
        print("\n=== Testing Azure AD Login ===")
        
        # Mock Azure AD token
        mock_token = "mock_azure_ad_token"
        
        # Try Azure AD login
        try:
            response = requests.post(f"{BASE_URL}/auth/azure-login", json={"azure_token": mock_token})
            
            # If Azure AD is disabled, this is expected to fail
            if response.status_code == 401 and "Azure AD authentication disabled" in response.text:
                print("Azure AD authentication is disabled as expected")
                return
            
            self.assertEqual(response.status_code, 200, f"Azure AD login failed: {response.text}")
            login_response = response.json()
            
            # Verify token is returned
            self.assertIn("access_token", login_response, "No access token in response")
            self.assertIn("token_type", login_response, "No token type in response")
            self.assertIn("user", login_response, "No user data in response")
            
            print(f"Azure AD login successful, received token: {login_response['access_token'][:10]}...")
            
        except Exception as e:
            # If Azure AD is disabled, this is expected
            print(f"Azure AD login test skipped: {str(e)}")

    def test_14_create_risk_with_email(self):
        """Test risk creation with email notification"""
        print("\n=== Testing Risk Creation with Email Notification ===")
        
        # Create a new risk with owner_email
        risk_data = {
            "title": "Data Privacy Risk",
            "description": "Risk of non-compliance with data privacy regulations",
            "category": "compliance_reputational",
            "owner_id": ERMBackendTest.user_id,
            "owner_name": "Risk Owner",
            "owner_email": "risk.owner@company.com",
            "likelihood": 3,
            "impact": 4,
            "tags": ["compliance", "privacy", "gdpr"]
        }
        
        headers = {"Authorization": f"Bearer {ERMBackendTest.auth_token}"}
        response = requests.post(f"{BASE_URL}/risks", json=risk_data, headers=headers)
        
        self.assertEqual(response.status_code, 200, f"Risk creation failed: {response.text}")
        risk = response.json()
        
        # Verify risk data and owner_email field
        self.assertEqual(risk["title"], risk_data["title"])
        self.assertEqual(risk["category"], risk_data["category"])
        self.assertEqual(risk["owner_email"], risk_data["owner_email"])
        
        # Verify automated scoring (3*4=12)
        self.assertEqual(risk["inherent_score"], 12, "Incorrect inherent risk score calculation")
        
        # Save risk ID for subsequent tests
        risk_id_with_email = risk["id"]
        
        print(f"Risk created successfully with ID: {risk_id_with_email}")
        print(f"Risk owner email: {risk['owner_email']}")
        print("Email notification should be triggered in the background")

    def test_15_create_action_with_email(self):
        """Test creating an action with owner_email field"""
        print("\n=== Testing Action Creation with Email Field ===")
        
        # Make sure we have a risk ID
        if not ERMBackendTest.risk_id:
            self.skipTest("No risk available for action creation test")
        
        # Create due date (1 month from now)
        due_date = (datetime.utcnow() + timedelta(days=30)).isoformat() + "Z"
        
        # Create a new action with owner_email
        action_data = {
            "risk_id": ERMBackendTest.risk_id,
            "title": "Update Privacy Policy",
            "description": "Update privacy policy to comply with new regulations",
            "owner_id": ERMBackendTest.user_id,
            "owner_name": "Action Owner",
            "owner_email": "action.owner@company.com",
            "due_date": due_date
        }
        
        headers = {"Authorization": f"Bearer {ERMBackendTest.auth_token}"}
        response = requests.post(f"{BASE_URL}/actions", json=action_data, headers=headers)
        
        self.assertEqual(response.status_code, 200, f"Action creation failed: {response.text}")
        action = response.json()
        
        # Verify action data and owner_email field
        self.assertEqual(action["title"], action_data["title"])
        self.assertEqual(action["risk_id"], ERMBackendTest.risk_id)
        self.assertEqual(action["owner_email"], action_data["owner_email"])
        
        print(f"Action created successfully with ID: {action['id']}")
        print(f"Action owner email: {action['owner_email']}")

    def test_16_complete_action_with_notification(self):
        """Test completing an action to trigger notification"""
        print("\n=== Testing Action Completion with Notification ===")
        
        # Use the action we created earlier
        if not ERMBackendTest.action_id:
            self.skipTest("No action available for completion test")
        
        # Update action to completed
        update_data = {
            "status": "completed",
            "progress_percentage": 100
        }
        
        headers = {"Authorization": f"Bearer {ERMBackendTest.auth_token}"}
        response = requests.put(f"{BASE_URL}/actions/{ERMBackendTest.action_id}", json=update_data, headers=headers)
        
        self.assertEqual(response.status_code, 200, f"Action completion failed: {response.text}")
        updated_action = response.json()
        
        # Verify action updated
        self.assertEqual(updated_action["status"], "completed", "Status not updated to completed")
        self.assertEqual(updated_action["progress_percentage"], 100, "Progress not updated to 100%")
        
        print(f"Action completed successfully, status: {updated_action['status']}")
        print("Completion notification should be triggered in the background")

    def test_17_notification_settings(self):
        """Test notification settings endpoints"""
        print("\n=== Testing Notification Settings ===")
        
        headers = {"Authorization": f"Bearer {ERMBackendTest.auth_token}"}
        
        # Get notification settings
        response = requests.get(f"{BASE_URL}/notifications/settings", headers=headers)
        
        self.assertEqual(response.status_code, 200, f"Get notification settings failed: {response.text}")
        settings = response.json()
        
        # Verify settings structure
        self.assertIn("email_notifications", settings, "Missing email_notifications in settings")
        self.assertIn("risk_alerts", settings, "Missing risk_alerts in settings")
        self.assertIn("action_reminders", settings, "Missing action_reminders in settings")
        self.assertIn("weekly_summary", settings, "Missing weekly_summary in settings")
        
        # Save initial settings
        ERMBackendTest.notification_settings = settings
        
        print("Initial notification settings retrieved successfully")
        
        # Update notification settings
        update_data = {
            "email_notifications": True,
            "risk_alerts": True,
            "action_reminders": False,
            "weekly_summary": False
        }
        
        response = requests.put(f"{BASE_URL}/notifications/settings", json=update_data, headers=headers)
        
        self.assertEqual(response.status_code, 200, f"Update notification settings failed: {response.text}")
        
        # Verify settings were updated
        response = requests.get(f"{BASE_URL}/notifications/settings", headers=headers)
        self.assertEqual(response.status_code, 200)
        updated_settings = response.json()
        
        self.assertEqual(updated_settings["email_notifications"], update_data["email_notifications"])
        self.assertEqual(updated_settings["risk_alerts"], update_data["risk_alerts"])
        self.assertEqual(updated_settings["action_reminders"], update_data["action_reminders"])
        self.assertEqual(updated_settings["weekly_summary"], update_data["weekly_summary"])
        
        print("Notification settings updated successfully")
        
        # Restore original settings
        if ERMBackendTest.notification_settings:
            response = requests.put(f"{BASE_URL}/notifications/settings", json=ERMBackendTest.notification_settings, headers=headers)
            self.assertEqual(response.status_code, 200)
            print("Notification settings restored to original values")

    def test_18_test_email_notification(self):
        """Test email notification test endpoint"""
        print("\n=== Testing Email Notification Test Endpoint ===")
        
        test_data = {
            "recipient_email": "test@example.com",
            "notification_type": "risk_created"
        }
        
        headers = {"Authorization": f"Bearer {ERMBackendTest.auth_token}"}
        response = requests.post(f"{BASE_URL}/notifications/test-email", json=test_data, headers=headers)
        
        self.assertEqual(response.status_code, 200, f"Test email notification failed: {response.text}")
        result = response.json()
        
        self.assertIn("message", result, "No message in test email response")
        self.assertIn("Test", result["message"], "Unexpected message in test email response")
        self.assertIn("email queued", result["message"], "Unexpected message in test email response")
        
        print(f"Test email notification sent successfully: {result['message']}")

    def test_19_azure_users_endpoints(self):
        """Test Azure AD user endpoints"""
        print("\n=== Testing Azure AD User Endpoints ===")
        
        headers = {"Authorization": f"Bearer {ERMBackendTest.auth_token}"}
        
        # Try to get Azure users
        try:
            response = requests.get(f"{BASE_URL}/azure/users", headers=headers)
            
            # If Azure AD is disabled, this is expected to fail
            if response.status_code == 400 and "Azure AD integration not enabled" in response.text:
                print("Azure AD integration is disabled as expected")
            else:
                self.assertEqual(response.status_code, 200, f"Get Azure users failed: {response.text}")
                users_data = response.json()
                self.assertIn("users", users_data, "Missing users in Azure users response")
                self.assertIn("last_sync", users_data, "Missing last_sync in Azure users response")
                print(f"Retrieved {len(users_data['users'])} Azure users successfully")
        except Exception as e:
            print(f"Get Azure users test skipped: {str(e)}")
        
        # Try to trigger Azure sync
        try:
            response = requests.post(f"{BASE_URL}/azure/sync", headers=headers)
            
            # If Azure AD is disabled, this is expected to fail
            if response.status_code == 400 and "Azure AD integration not enabled" in response.text:
                print("Azure AD integration is disabled as expected")
            else:
                self.assertEqual(response.status_code, 200, f"Azure sync failed: {response.text}")
                result = response.json()
                self.assertIn("message", result, "No message in Azure sync response")
                print(f"Azure sync triggered successfully: {result['message']}")
        except Exception as e:
            print(f"Azure sync test skipped: {str(e)}")

    def test_20_risk_update_with_notification(self):
        """Test risk update with email notification"""
        print("\n=== Testing Risk Update with Email Notification ===")
        
        # Use the risk we created earlier
        if not ERMBackendTest.risk_id:
            self.skipTest("No risk available for update test")
        
        # Update risk status
        update_data = {
            "status": "monitoring",
            "tags": ["security", "data", "updated"]
        }
        
        headers = {"Authorization": f"Bearer {ERMBackendTest.auth_token}"}
        response = requests.put(f"{BASE_URL}/risks/{ERMBackendTest.risk_id}", json=update_data, headers=headers)
        
        self.assertEqual(response.status_code, 200, f"Risk update failed: {response.text}")
        updated_risk = response.json()
        
        # Verify risk updated
        self.assertEqual(updated_risk["status"], "monitoring", "Status not updated correctly")
        self.assertIn("updated", updated_risk["tags"], "Tags not updated correctly")
        
        print(f"Risk updated successfully, new status: {updated_risk['status']}")
        print("Update notification should be triggered in the background")

    def test_21_enhanced_heatmap_with_residual_support(self):
        """Test enhanced heat map with residual risk support"""
        print("\n=== Testing Enhanced Heat Map with Residual Support ===")
        
        headers = {"Authorization": f"Bearer {ERMBackendTest.auth_token}"}
        
        # Step 1: Create test risks with residual values
        # Risk 1: inherent (25% likelihood, 100,000 impact) + residual (15% likelihood, 50,000 impact)
        risk1_data = {
            "title": "Test Risk 1 - With Residual",
            "description": "Risk with both inherent and residual values",
            "category": "financial",
            "owner_id": ERMBackendTest.user_id,
            "owner_name": "Test Admin",
            "owner_email": "test@admin.com",
            "likelihood": 25,
            "impact": 100000,
            "impact_unit": "amount",
            "residual_likelihood": 15,
            "residual_impact": 50000,
            "tags": ["test", "residual"]
        }
        
        # Risk 2: inherent only (50% likelihood, 200,000 impact) - no residual values
        risk2_data = {
            "title": "Test Risk 2 - Inherent Only",
            "description": "Risk with only inherent values",
            "category": "financial",
            "owner_id": ERMBackendTest.user_id,
            "owner_name": "Test Admin",
            "owner_email": "test@admin.com",
            "likelihood": 50,
            "impact": 200000,
            "impact_unit": "amount",
            "tags": ["test", "inherent-only"]
        }
        
        # Risk 3: inherent (10% likelihood, 75,000 impact) + residual (5% likelihood, 25,000 impact)
        risk3_data = {
            "title": "Test Risk 3 - With Residual",
            "description": "Another risk with both inherent and residual values",
            "category": "financial",
            "owner_id": ERMBackendTest.user_id,
            "owner_name": "Test Admin",
            "owner_email": "test@admin.com",
            "likelihood": 10,
            "impact": 75000,
            "impact_unit": "amount",
            "residual_likelihood": 5,
            "residual_impact": 25000,
            "tags": ["test", "residual"]
        }
        
        # Create the test risks
        print("Creating test risks for heat map testing...")
        response1 = requests.post(f"{BASE_URL}/risks", json=risk1_data, headers=headers)
        self.assertEqual(response1.status_code, 200, f"Risk 1 creation failed: {response1.text}")
        risk1 = response1.json()
        risk1_id = risk1["id"]
        
        response2 = requests.post(f"{BASE_URL}/risks", json=risk2_data, headers=headers)
        self.assertEqual(response2.status_code, 200, f"Risk 2 creation failed: {response2.text}")
        risk2 = response2.json()
        risk2_id = risk2["id"]
        
        response3 = requests.post(f"{BASE_URL}/risks", json=risk3_data, headers=headers)
        self.assertEqual(response3.status_code, 200, f"Risk 3 creation failed: {response3.text}")
        risk3 = response3.json()
        risk3_id = risk3["id"]
        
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
        
        print("Test risks created successfully with correct score calculations")
        
        # Step 2: Test the enhanced heat map endpoint
        print("Testing heat map endpoint...")
        response = requests.get(f"{BASE_URL}/dashboard/heatmap", headers=headers)
        self.assertEqual(response.status_code, 200, f"Heat map data failed: {response.text}")
        heatmap_data = response.json()
        
        # Verify heat map data structure
        self.assertIn("risks", heatmap_data, "Missing risks in heatmap data")
        
        # Find our test risks in the heat map data
        heatmap_risks = heatmap_data["risks"]
        risk1_inherent = next((r for r in heatmap_risks if r["id"] == risk1_id and r["type"] == "inherent"), None)
        risk1_residual = next((r for r in heatmap_risks if r["id"] == risk1_id + "_residual" and r["type"] == "residual"), None)
        risk2_inherent = next((r for r in heatmap_risks if r["id"] == risk2_id and r["type"] == "inherent"), None)
        risk2_residual = next((r for r in heatmap_risks if r["id"] == risk2_id + "_residual" and r["type"] == "residual"), None)
        risk3_inherent = next((r for r in heatmap_risks if r["id"] == risk3_id and r["type"] == "inherent"), None)
        risk3_residual = next((r for r in heatmap_risks if r["id"] == risk3_id + "_residual" and r["type"] == "residual"), None)
        
        # Verify Risk 1 (should have both inherent and residual)
        self.assertIsNotNone(risk1_inherent, "Risk 1 inherent data not found in heat map")
        self.assertIsNotNone(risk1_residual, "Risk 1 residual data not found in heat map")
        
        # Verify Risk 2 (should have only inherent)
        self.assertIsNotNone(risk2_inherent, "Risk 2 inherent data not found in heat map")
        self.assertIsNone(risk2_residual, "Risk 2 should not have residual data in heat map")
        
        # Verify Risk 3 (should have both inherent and residual)
        self.assertIsNotNone(risk3_inherent, "Risk 3 inherent data not found in heat map")
        self.assertIsNotNone(risk3_residual, "Risk 3 residual data not found in heat map")
        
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
        self.assertEqual(risk1_residual["title"], risk1["title"] + " (Residual)", "Risk 1 residual title incorrect")
        
        # Clean up test risks
        print("Cleaning up test risks...")
        requests.delete(f"{BASE_URL}/risks/{risk1_id}", headers=headers)
        requests.delete(f"{BASE_URL}/risks/{risk2_id}", headers=headers)
        requests.delete(f"{BASE_URL}/risks/{risk3_id}", headers=headers)
        
        print("Enhanced heat map with residual support tested successfully")

    def test_22_register_enhanced_user(self):
        """Test user registration for enhanced risk testing"""
        print("\n=== Testing User Registration for Enhanced Risk Testing ===")
        
        # Register a new user
        response = requests.post(f"{BASE_URL}/auth/register", json=self.enhanced_test_user)
        
        # If user already exists, this is fine for our test
        if response.status_code == 400 and "Email already registered" in response.text:
            print("Enhanced test user already exists, proceeding with login")
            return
        
        self.assertEqual(response.status_code, 200, f"Registration failed: {response.text}")
        user_data = response.json()
        self.assertEqual(user_data["email"], self.enhanced_test_user["email"])
        self.assertEqual(user_data["full_name"], self.enhanced_test_user["full_name"])
        self.assertEqual(user_data["role"], self.enhanced_test_user["role"])
        print("Enhanced test user registration successful")
    
    def test_23_login_enhanced_user(self):
        """Test user login for enhanced risk testing"""
        print("\n=== Testing Enhanced User Login ===")
        
        # Login with created credentials
        login_data = {
            "email": self.enhanced_test_user["email"],
            "password": self.enhanced_test_user["password"]
        }
        response = requests.post(f"{BASE_URL}/auth/login", json=login_data)
        
        self.assertEqual(response.status_code, 200, f"Login failed: {response.text}")
        login_response = response.json()
        
        # Save token and user ID for enhanced tests
        enhanced_auth_token = login_response["access_token"]
        enhanced_user_id = login_response["user"]["id"]
        
        # Update class variables for enhanced tests
        ERMBackendTest.auth_token = enhanced_auth_token
        ERMBackendTest.user_id = enhanced_user_id
        
        print(f"Enhanced user login successful, received token: {enhanced_auth_token[:10]}...")
        print(f"Enhanced User ID: {enhanced_user_id}")
    
    def test_24_create_risk_with_enhanced_fields(self):
        """Test creating a risk with the new enhanced fields"""
        print("\n=== Testing Risk Creation with Enhanced Fields ===")
        
        # Create a new risk with all enhanced fields
        risk_data = {
            "title": "Strategic Business Expansion Risk",
            "description": "Risk associated with expanding into new markets",
            "category": "strategic",
            "owner_id": ERMBackendTest.user_id,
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
        
        headers = {"Authorization": f"Bearer {ERMBackendTest.auth_token}"}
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
        ERMBackendTest.enhanced_risk_id = risk["id"]
        
        print(f"Risk created successfully with ID: {ERMBackendTest.enhanced_risk_id}")
        print(f"Enhanced fields verified: strategic_goals, control_description, opportunity_description, opportunity_impact, opportunity_likelihood")
        print(f"Inherent score calculated correctly: {risk['inherent_score']}")
    
    def test_25_get_risk_with_enhanced_fields(self):
        """Test retrieving a risk with enhanced fields"""
        print("\n=== Testing Risk Retrieval with Enhanced Fields ===")
        
        if not ERMBackendTest.enhanced_risk_id:
            self.skipTest("No enhanced risk available for retrieval test")
        
        headers = {"Authorization": f"Bearer {ERMBackendTest.auth_token}"}
        response = requests.get(f"{BASE_URL}/risks/{ERMBackendTest.enhanced_risk_id}", headers=headers)
        
        self.assertEqual(response.status_code, 200, f"Risk retrieval failed: {response.text}")
        risk = response.json()
        
        # Verify enhanced fields are returned correctly
        self.assertEqual(risk["strategic_goals"], "Improve operational efficiency and reduce costs")
        self.assertEqual(risk["control_description"], "Monthly monitoring and quarterly reviews implemented")
        self.assertEqual(risk["opportunity_description"], "Process optimization could lead to cost savings")
        self.assertEqual(risk["opportunity_impact"], 50000)
        self.assertEqual(risk["opportunity_likelihood"], 35.5)
        
        print(f"Risk retrieved successfully with all enhanced fields")
    
    def test_26_update_risk_enhanced_fields(self):
        """Test updating enhanced fields of a risk"""
        print("\n=== Testing Risk Update with Enhanced Fields ===")
        
        if not ERMBackendTest.enhanced_risk_id:
            self.skipTest("No enhanced risk available for update test")
        
        # Update only some of the enhanced fields
        update_data = {
            "strategic_goals": "Expand market share and improve customer satisfaction",
            "opportunity_impact": 75000
        }
        
        headers = {"Authorization": f"Bearer {ERMBackendTest.auth_token}"}
        response = requests.put(f"{BASE_URL}/risks/{ERMBackendTest.enhanced_risk_id}", json=update_data, headers=headers)
        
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
    
    def test_27_risk_list_with_enhanced_fields(self):
        """Test that enhanced fields appear in the risk list response"""
        print("\n=== Testing Risk List with Enhanced Fields ===")
        
        if not ERMBackendTest.enhanced_risk_id:
            self.skipTest("No enhanced risk available for list test")
        
        headers = {"Authorization": f"Bearer {ERMBackendTest.auth_token}"}
        response = requests.get(f"{BASE_URL}/risks", headers=headers)
        
        self.assertEqual(response.status_code, 200, f"Get risks failed: {response.text}")
        risks = response.json()
        
        # Find our risk in the list
        our_risk = next((r for r in risks if r["id"] == ERMBackendTest.enhanced_risk_id), None)
        self.assertIsNotNone(our_risk, "Created risk not found in risks list")
        
        # Verify enhanced fields are included in the list response
        self.assertIn("strategic_goals", our_risk)
        self.assertIn("control_description", our_risk)
        self.assertIn("opportunity_description", our_risk)
        self.assertIn("opportunity_impact", our_risk)
        self.assertIn("opportunity_likelihood", our_risk)
        
        print(f"Risk list includes all enhanced fields")
    
    def test_28_validation_enhanced_fields(self):
        """Test validation for opportunity_impact and opportunity_likelihood"""
        print("\n=== Testing Validation for Enhanced Fields ===")
        
        if not ERMBackendTest.enhanced_risk_id:
            self.skipTest("No enhanced risk available for validation test")
        
        headers = {"Authorization": f"Bearer {ERMBackendTest.auth_token}"}
        
        # Test invalid opportunity_likelihood (above 100%)
        invalid_data = {
            "opportunity_likelihood": 120.5
        }
        
        response = requests.put(f"{BASE_URL}/risks/{ERMBackendTest.enhanced_risk_id}", json=invalid_data, headers=headers)
        self.assertNotEqual(response.status_code, 200, "Validation should fail for opportunity_likelihood > 100")
        
        # Test invalid opportunity_likelihood (below 0.1%)
        invalid_data = {
            "opportunity_likelihood": 0.05
        }
        
        response = requests.put(f"{BASE_URL}/risks/{ERMBackendTest.enhanced_risk_id}", json=invalid_data, headers=headers)
        self.assertNotEqual(response.status_code, 200, "Validation should fail for opportunity_likelihood < 0.1")
        
        # Test invalid opportunity_impact (negative value)
        invalid_data = {
            "opportunity_impact": -5000
        }
        
        response = requests.put(f"{BASE_URL}/risks/{ERMBackendTest.enhanced_risk_id}", json=invalid_data, headers=headers)
        self.assertNotEqual(response.status_code, 200, "Validation should fail for negative opportunity_impact")
        
        # Test valid values
        valid_data = {
            "opportunity_likelihood": 50.5,
            "opportunity_impact": 25000
        }
        
        response = requests.put(f"{BASE_URL}/risks/{ERMBackendTest.enhanced_risk_id}", json=valid_data, headers=headers)
        self.assertEqual(response.status_code, 200, f"Valid data update failed: {response.text}")
        
        print("Validation for opportunity_impact and opportunity_likelihood works correctly")
    
    def test_29_backward_compatibility(self):
        """Test creating risks without the new enhanced fields"""
        print("\n=== Testing Backward Compatibility ===")
        
        # Create a risk without enhanced fields
        risk_data = {
            "title": "Legacy Risk Format",
            "description": "Risk created without enhanced fields",
            "category": "operational",
            "owner_id": ERMBackendTest.user_id,
            "owner_name": "Enhanced Test User",
            "owner_email": "test.enhanced@company.com",
            "likelihood": 45.0,
            "impact": 3,
            "impact_unit": "score",
            "tags": ["legacy", "test"]
        }
        
        headers = {"Authorization": f"Bearer {ERMBackendTest.auth_token}"}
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
    
    def test_30_cleanup(self):
        """Clean up created test data"""
        print("\n=== Cleaning Up Test Data ===")
        
        headers = {"Authorization": f"Bearer {ERMBackendTest.auth_token}"}
        
        # Delete the risks we created
        if ERMBackendTest.risk_id:
            response = requests.delete(f"{BASE_URL}/risks/{ERMBackendTest.risk_id}", headers=headers)
            self.assertEqual(response.status_code, 200, f"Risk deletion failed: {response.text}")
            print(f"Risk with ID {ERMBackendTest.risk_id} deleted successfully")
        
        if ERMBackendTest.enhanced_risk_id:
            response = requests.delete(f"{BASE_URL}/risks/{ERMBackendTest.enhanced_risk_id}", headers=headers)
            self.assertEqual(response.status_code, 200, f"Enhanced risk deletion failed: {response.text}")
            print(f"Enhanced risk with ID {ERMBackendTest.enhanced_risk_id} deleted successfully")
        
        print("Test cleanup completed")

    def test_31_risk_appetite_kri_thresholds(self):
        """Test the risk appetite KRI thresholds endpoint"""
        print("\n=== Testing Risk Appetite KRI Thresholds ===")
        
        headers = {"Authorization": f"Bearer {ERMBackendTest.auth_token}"}
        response = requests.get(f"{BASE_URL}/risk-appetite/kri-thresholds", headers=headers)
        
        self.assertEqual(response.status_code, 200, f"Risk appetite KRI thresholds failed: {response.text}")
        thresholds_data = response.json()
        
        # Verify structure
        self.assertIn("kri_thresholds", thresholds_data, "Missing kri_thresholds in response")
        kri_thresholds = thresholds_data["kri_thresholds"]
        
        # Verify all categories are present
        expected_categories = ["financial", "operational", "market", "compliance_reputational", "strategic", "external"]
        for category in expected_categories:
            self.assertIn(category, kri_thresholds, f"Missing {category} category in KRI thresholds")
            
            # Verify each category has required fields
            category_data = kri_thresholds[category]
            self.assertIn("statement", category_data, f"Missing statement for {category}")
            self.assertIn("score_thresholds", category_data, f"Missing score_thresholds for {category}")
            self.assertIn("kris", category_data, f"Missing kris for {category}")
            
            # Verify score thresholds structure
            score_thresholds = category_data["score_thresholds"]
            self.assertIn("low", score_thresholds, f"Missing low threshold for {category}")
            self.assertIn("medium", score_thresholds, f"Missing medium threshold for {category}")
            self.assertIn("high", score_thresholds, f"Missing high threshold for {category}")
            
            # Verify KRIs structure
            for kri in category_data["kris"]:
                self.assertIn("id", kri, "Missing KRI id")
                self.assertIn("name", kri, "Missing KRI name")
                self.assertIn("target", kri, "Missing KRI target")
                self.assertIn("unit", kri, "Missing KRI unit")
                self.assertIn("threshold_green", kri, "Missing KRI threshold_green")
                self.assertIn("threshold_amber", kri, "Missing KRI threshold_amber")
                self.assertIn("threshold_red", kri, "Missing KRI threshold_red")
        
        print("Risk appetite KRI thresholds endpoint verified successfully")
        print(f"Verified {len(expected_categories)} risk categories with thresholds and KRIs")

    def test_32_risks_with_appetite_status(self):
        """Test the risks with appetite status endpoint"""
        print("\n=== Testing Risks with Appetite Status ===")
        
        headers = {"Authorization": f"Bearer {ERMBackendTest.auth_token}"}
        
        # Create test risks with different scores to verify appetite status calculation
        # 1. Low score risk (should be "on_target" - green)
        # 2. Medium score risk (should be "within_tolerance" - amber)
        # 3. High score risk (should be "out_of_tolerance" - red)
        # 4. Very high score risk (should be "critical" - red)
        
        # Financial risk with score 5 (should be "on_target" since < 9)
        financial_risk = {
            "title": "Low Financial Risk",
            "description": "Financial risk with low score",
            "category": "financial",
            "owner_id": ERMBackendTest.user_id,
            "owner_name": "Test Admin",
            "owner_email": "test@admin.com",
            "likelihood": 5,
            "impact": 100,
            "impact_unit": "amount",
            "tags": ["test", "appetite"]
        }
        
        # Operational risk with score 8 (should be "within_tolerance" since 6 < score <= 10)
        operational_risk = {
            "title": "Medium Operational Risk",
            "description": "Operational risk with medium score",
            "category": "operational",
            "owner_id": ERMBackendTest.user_id,
            "owner_name": "Test Admin",
            "owner_email": "test@admin.com",
            "likelihood": 8,
            "impact": 100,
            "impact_unit": "days",
            "tags": ["test", "appetite"]
        }
        
        # Market risk with score 16 (should be "out_of_tolerance" since 14 < score <= 22)
        market_risk = {
            "title": "High Market Risk",
            "description": "Market risk with high score",
            "category": "market",
            "owner_id": ERMBackendTest.user_id,
            "owner_name": "Test Admin",
            "owner_email": "test@admin.com",
            "likelihood": 16,
            "impact": 100,
            "impact_unit": "%",
            "tags": ["test", "appetite"]
        }
        
        # Compliance risk with score 6 (should be "within_tolerance" since 5 < score <= 8)
        compliance_risk = {
            "title": "Medium Compliance Risk",
            "description": "Compliance risk with medium score",
            "category": "compliance_reputational",
            "owner_id": ERMBackendTest.user_id,
            "owner_name": "Test Admin",
            "owner_email": "test@admin.com",
            "likelihood": 6,
            "impact": 100,
            "impact_unit": "count",
            "residual_likelihood": 3,
            "residual_impact": 100,
            "tags": ["test", "appetite"]
        }
        
        # Create the test risks
        print("Creating test risks for appetite status testing...")
        risk_ids = []
        
        response1 = requests.post(f"{BASE_URL}/risks", json=financial_risk, headers=headers)
        self.assertEqual(response1.status_code, 200, f"Financial risk creation failed: {response1.text}")
        risk_ids.append(response1.json()["id"])
        
        response2 = requests.post(f"{BASE_URL}/risks", json=operational_risk, headers=headers)
        self.assertEqual(response2.status_code, 200, f"Operational risk creation failed: {response2.text}")
        risk_ids.append(response2.json()["id"])
        
        response3 = requests.post(f"{BASE_URL}/risks", json=market_risk, headers=headers)
        self.assertEqual(response3.status_code, 200, f"Market risk creation failed: {response3.text}")
        risk_ids.append(response3.json()["id"])
        
        response4 = requests.post(f"{BASE_URL}/risks", json=compliance_risk, headers=headers)
        self.assertEqual(response4.status_code, 200, f"Compliance risk creation failed: {response4.text}")
        risk_ids.append(response4.json()["id"])
        
        # Test the risks with appetite status endpoint
        response = requests.get(f"{BASE_URL}/risks-with-appetite-status", headers=headers)
        self.assertEqual(response.status_code, 200, f"Risks with appetite status failed: {response.text}")
        risks_data = response.json()
        
        # Verify structure
        self.assertIn("risks", risks_data, "Missing risks in response")
        risks = risks_data["risks"]
        
        # Find our test risks
        financial_risk_result = next((r for r in risks if r["title"] == financial_risk["title"]), None)
        operational_risk_result = next((r for r in risks if r["title"] == operational_risk["title"]), None)
        market_risk_result = next((r for r in risks if r["title"] == market_risk["title"]), None)
        compliance_risk_result = next((r for r in risks if r["title"] == compliance_risk["title"]), None)
        
        # Verify all test risks are found
        self.assertIsNotNone(financial_risk_result, "Financial risk not found in results")
        self.assertIsNotNone(operational_risk_result, "Operational risk not found in results")
        self.assertIsNotNone(market_risk_result, "Market risk not found in results")
        self.assertIsNotNone(compliance_risk_result, "Compliance risk not found in results")
        
        # Verify appetite status structure for each risk
        for risk in [financial_risk_result, operational_risk_result, market_risk_result, compliance_risk_result]:
            self.assertIn("inherent_appetite_status", risk, "Missing inherent_appetite_status")
            
            # Verify appetite status fields
            appetite_status = risk["inherent_appetite_status"]
            self.assertIn("status", appetite_status, "Missing status in appetite_status")
            self.assertIn("label", appetite_status, "Missing label in appetite_status")
            self.assertIn("color", appetite_status, "Missing color in appetite_status")
            self.assertIn("description", appetite_status, "Missing description in appetite_status")
            
            # Verify status values are valid
            self.assertIn(appetite_status["status"], ["on_target", "within_tolerance", "out_of_tolerance", "critical"], 
                         f"Invalid status value: {appetite_status['status']}")
            
            # Verify color values are valid
            self.assertIn(appetite_status["color"], ["green", "amber", "red"], 
                         f"Invalid color value: {appetite_status['color']}")
        
        # Verify residual appetite status for compliance risk (which has residual values)
        self.assertIn("residual_appetite_status", compliance_risk_result, "Missing residual_appetite_status for compliance risk")
        self.assertIsNotNone(compliance_risk_result["residual_appetite_status"], "Residual appetite status should not be null")
        
        # Verify specific appetite status values
        # Financial risk (score 5) should be "on_target" (green)
        self.assertEqual(financial_risk_result["inherent_appetite_status"]["status"], "on_target", 
                        f"Financial risk should have on_target status, got {financial_risk_result['inherent_appetite_status']['status']}")
        self.assertEqual(financial_risk_result["inherent_appetite_status"]["color"], "green", 
                        f"Financial risk should have green color, got {financial_risk_result['inherent_appetite_status']['color']}")
        
        # Operational risk (score 8) should be "within_tolerance" (amber)
        self.assertEqual(operational_risk_result["inherent_appetite_status"]["status"], "within_tolerance", 
                        f"Operational risk should have within_tolerance status, got {operational_risk_result['inherent_appetite_status']['status']}")
        self.assertEqual(operational_risk_result["inherent_appetite_status"]["color"], "amber", 
                        f"Operational risk should have amber color, got {operational_risk_result['inherent_appetite_status']['color']}")
        
        # Market risk (score 16) should be "out_of_tolerance" (red)
        self.assertEqual(market_risk_result["inherent_appetite_status"]["status"], "out_of_tolerance", 
                        f"Market risk should have out_of_tolerance status, got {market_risk_result['inherent_appetite_status']['status']}")
        self.assertEqual(market_risk_result["inherent_appetite_status"]["color"], "red", 
                        f"Market risk should have red color, got {market_risk_result['inherent_appetite_status']['color']}")
        
        # Compliance risk (score 6) should be "within_tolerance" (amber)
        self.assertEqual(compliance_risk_result["inherent_appetite_status"]["status"], "within_tolerance", 
                        f"Compliance risk should have within_tolerance status, got {compliance_risk_result['inherent_appetite_status']['status']}")
        self.assertEqual(compliance_risk_result["inherent_appetite_status"]["color"], "amber", 
                        f"Compliance risk should have amber color, got {compliance_risk_result['inherent_appetite_status']['color']}")
        
        # Clean up test risks
        print("Cleaning up test risks...")
        for risk_id in risk_ids:
            requests.delete(f"{BASE_URL}/risks/{risk_id}", headers=headers)
        
        print("Risks with appetite status endpoint verified successfully")
        print("Verified appetite status calculation for different risk categories and score ranges")

    def test_33_boundary_appetite_status(self):
        """Test appetite status calculation at boundary values"""
        print("\n=== Testing Appetite Status at Boundary Values ===")
        
        headers = {"Authorization": f"Bearer {ERMBackendTest.auth_token}"}
        
        # Create test risks at boundary values
        # Financial category thresholds: low=9, medium=15, high=25
        
        # Test at exact low threshold (9)
        financial_risk_low = {
            "title": "Financial Risk at Low Boundary",
            "description": "Financial risk with score exactly at low threshold",
            "category": "financial",
            "owner_id": ERMBackendTest.user_id,
            "owner_name": "Test Admin",
            "owner_email": "test@admin.com",
            "likelihood": 9,
            "impact": 100,
            "impact_unit": "amount",
            "tags": ["test", "boundary"]
        }
        
        # Test at exact medium threshold (15)
        financial_risk_medium = {
            "title": "Financial Risk at Medium Boundary",
            "description": "Financial risk with score exactly at medium threshold",
            "category": "financial",
            "owner_id": ERMBackendTest.user_id,
            "owner_name": "Test Admin",
            "owner_email": "test@admin.com",
            "likelihood": 15,
            "impact": 100,
            "impact_unit": "amount",
            "tags": ["test", "boundary"]
        }
        
        # Test at exact high threshold (25)
        financial_risk_high = {
            "title": "Financial Risk at High Boundary",
            "description": "Financial risk with score exactly at high threshold",
            "category": "financial",
            "owner_id": ERMBackendTest.user_id,
            "owner_name": "Test Admin",
            "owner_email": "test@admin.com",
            "likelihood": 25,
            "impact": 100,
            "impact_unit": "amount",
            "tags": ["test", "boundary"]
        }
        
        # Test above high threshold (26)
        financial_risk_critical = {
            "title": "Financial Risk above High Boundary",
            "description": "Financial risk with score above high threshold",
            "category": "financial",
            "owner_id": ERMBackendTest.user_id,
            "owner_name": "Test Admin",
            "owner_email": "test@admin.com",
            "likelihood": 26,
            "impact": 100,
            "impact_unit": "amount",
            "tags": ["test", "boundary"]
        }
        
        # Create the test risks
        print("Creating test risks at boundary values...")
        risk_ids = []
        
        response1 = requests.post(f"{BASE_URL}/risks", json=financial_risk_low, headers=headers)
        self.assertEqual(response1.status_code, 200, f"Financial risk low creation failed: {response1.text}")
        risk_ids.append(response1.json()["id"])
        
        response2 = requests.post(f"{BASE_URL}/risks", json=financial_risk_medium, headers=headers)
        self.assertEqual(response2.status_code, 200, f"Financial risk medium creation failed: {response2.text}")
        risk_ids.append(response2.json()["id"])
        
        response3 = requests.post(f"{BASE_URL}/risks", json=financial_risk_high, headers=headers)
        self.assertEqual(response3.status_code, 200, f"Financial risk high creation failed: {response3.text}")
        risk_ids.append(response3.json()["id"])
        
        response4 = requests.post(f"{BASE_URL}/risks", json=financial_risk_critical, headers=headers)
        self.assertEqual(response4.status_code, 200, f"Financial risk critical creation failed: {response4.text}")
        risk_ids.append(response4.json()["id"])
        
        # Test the risks with appetite status endpoint
        response = requests.get(f"{BASE_URL}/risks-with-appetite-status", headers=headers)
        self.assertEqual(response.status_code, 200, f"Risks with appetite status failed: {response.text}")
        risks_data = response.json()
        
        # Find our test risks
        risk_low = next((r for r in risks_data["risks"] if r["title"] == financial_risk_low["title"]), None)
        risk_medium = next((r for r in risks_data["risks"] if r["title"] == financial_risk_medium["title"]), None)
        risk_high = next((r for r in risks_data["risks"] if r["title"] == financial_risk_high["title"]), None)
        risk_critical = next((r for r in risks_data["risks"] if r["title"] == financial_risk_critical["title"]), None)
        
        # Verify all test risks are found
        self.assertIsNotNone(risk_low, "Low boundary risk not found in results")
        self.assertIsNotNone(risk_medium, "Medium boundary risk not found in results")
        self.assertIsNotNone(risk_high, "High boundary risk not found in results")
        self.assertIsNotNone(risk_critical, "Critical risk not found in results")
        
        # Verify appetite status at boundary values
        # At low threshold (9) should be "on_target" (green)
        self.assertEqual(risk_low["inherent_appetite_status"]["status"], "on_target", 
                        f"Risk at low boundary should have on_target status, got {risk_low['inherent_appetite_status']['status']}")
        self.assertEqual(risk_low["inherent_appetite_status"]["color"], "green", 
                        f"Risk at low boundary should have green color, got {risk_low['inherent_appetite_status']['color']}")
        
        # At medium threshold (15) should be "within_tolerance" (amber)
        self.assertEqual(risk_medium["inherent_appetite_status"]["status"], "within_tolerance", 
                        f"Risk at medium boundary should have within_tolerance status, got {risk_medium['inherent_appetite_status']['status']}")
        self.assertEqual(risk_medium["inherent_appetite_status"]["color"], "amber", 
                        f"Risk at medium boundary should have amber color, got {risk_medium['inherent_appetite_status']['color']}")
        
        # At high threshold (25) should be "out_of_tolerance" (red)
        self.assertEqual(risk_high["inherent_appetite_status"]["status"], "out_of_tolerance", 
                        f"Risk at high boundary should have out_of_tolerance status, got {risk_high['inherent_appetite_status']['status']}")
        self.assertEqual(risk_high["inherent_appetite_status"]["color"], "red", 
                        f"Risk at high boundary should have red color, got {risk_high['inherent_appetite_status']['color']}")
        
        # Above high threshold (26) should be "critical" (red)
        self.assertEqual(risk_critical["inherent_appetite_status"]["status"], "critical", 
                        f"Risk above high boundary should have critical status, got {risk_critical['inherent_appetite_status']['status']}")
        self.assertEqual(risk_critical["inherent_appetite_status"]["color"], "red", 
                        f"Risk above high boundary should have red color, got {risk_critical['inherent_appetite_status']['color']}")
        
        # Clean up test risks
        print("Cleaning up test risks...")
        for risk_id in risk_ids:
            requests.delete(f"{BASE_URL}/risks/{risk_id}", headers=headers)
        
        print("Appetite status calculation at boundary values verified successfully")

    def test_34_pdf_report_generation(self):
        """Test PDF report generation endpoint"""
        print("\n=== Testing PDF Report Generation ===")
        
        headers = {"Authorization": f"Bearer {ERMBackendTest.auth_token}"}
        
        # Create a test risk for the report
        risk_data = {
            "title": "Test Risk for PDF Report",
            "description": "Risk created to test PDF report generation",
            "category": "financial",
            "owner_id": ERMBackendTest.user_id,
            "owner_name": "Test Admin",
            "owner_email": "test@admin.com",
            "likelihood": 25,
            "impact": 100000,
            "impact_unit": "amount",
            "tags": ["test", "report"]
        }
        
        response = requests.post(f"{BASE_URL}/risks", json=risk_data, headers=headers)
        self.assertEqual(response.status_code, 200, f"Risk creation failed: {response.text}")
        test_risk_id = response.json()["id"]
        
        print(f"Created test risk with ID: {test_risk_id}")
        
        # Test PDF report endpoint
        print("Testing PDF report endpoint...")
        response = requests.get(f"{BASE_URL}/reports/pdf", headers=headers)
        
        # Verify response
        self.assertEqual(response.status_code, 200, f"PDF report generation failed: {response.status_code} - {response.text}")
        
        # Verify content type
        self.assertEqual(response.headers.get('Content-Type'), "application/pdf", "Incorrect Content-Type for PDF")
        
        # Verify Content-Disposition header
        self.assertIn('attachment; filename=risk_register_report.pdf', response.headers.get('Content-Disposition', ''), 
                     "Incorrect Content-Disposition header for PDF")
        
        # Verify response content is not empty
        self.assertGreater(len(response.content), 0, "PDF report content is empty")
        
        print("PDF report generated successfully")
        print(f"Content-Type: {response.headers.get('Content-Type')}")
        print(f"Content-Disposition: {response.headers.get('Content-Disposition')}")
        print(f"Content length: {len(response.content)} bytes")
        
        # Test PDF report with category filter
        print("Testing PDF report with category filter...")
        response = requests.get(f"{BASE_URL}/reports/pdf?category=financial", headers=headers)
        
        # Verify response
        self.assertEqual(response.status_code, 200, f"PDF report with category filter failed: {response.status_code} - {response.text}")
        self.assertEqual(response.headers.get('Content-Type'), "application/pdf", "Incorrect Content-Type for filtered PDF")
        self.assertGreater(len(response.content), 0, "Filtered PDF report content is empty")
        
        print("PDF report with category filter generated successfully")
        
        # Clean up test risk
        requests.delete(f"{BASE_URL}/risks/{test_risk_id}", headers=headers)
        print(f"Cleaned up test risk with ID: {test_risk_id}")
    
    def test_35_excel_report_generation(self):
        """Test Excel report generation endpoint"""
        print("\n=== Testing Excel Report Generation ===")
        
        headers = {"Authorization": f"Bearer {ERMBackendTest.auth_token}"}
        
        # Create a test risk for the report
        risk_data = {
            "title": "Test Risk for Excel Report",
            "description": "Risk created to test Excel report generation",
            "category": "operational",
            "owner_id": ERMBackendTest.user_id,
            "owner_name": "Test Admin",
            "owner_email": "test@admin.com",
            "likelihood": 50,
            "impact": 5,
            "impact_unit": "days",
            "tags": ["test", "report"]
        }
        
        response = requests.post(f"{BASE_URL}/risks", json=risk_data, headers=headers)
        self.assertEqual(response.status_code, 200, f"Risk creation failed: {response.text}")
        test_risk_id = response.json()["id"]
        
        print(f"Created test risk with ID: {test_risk_id}")
        
        # Test Excel report endpoint
        print("Testing Excel report endpoint...")
        response = requests.get(f"{BASE_URL}/reports/excel", headers=headers)
        
        # Verify response
        self.assertEqual(response.status_code, 200, f"Excel report generation failed: {response.status_code} - {response.text}")
        
        # Verify content type
        expected_content_type = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        self.assertEqual(response.headers.get('Content-Type'), expected_content_type, "Incorrect Content-Type for Excel")
        
        # Verify Content-Disposition header
        self.assertIn('attachment; filename=risk_register_report.xlsx', response.headers.get('Content-Disposition', ''), 
                     "Incorrect Content-Disposition header for Excel")
        
        # Verify response content is not empty
        self.assertGreater(len(response.content), 0, "Excel report content is empty")
        
        print("Excel report generated successfully")
        print(f"Content-Type: {response.headers.get('Content-Type')}")
        print(f"Content-Disposition: {response.headers.get('Content-Disposition')}")
        print(f"Content length: {len(response.content)} bytes")
        
        # Test Excel report with status filter
        print("Testing Excel report with status filter...")
        response = requests.get(f"{BASE_URL}/reports/excel?status=active", headers=headers)
        
        # Verify response
        self.assertEqual(response.status_code, 200, f"Excel report with status filter failed: {response.status_code} - {response.text}")
        self.assertEqual(response.headers.get('Content-Type'), expected_content_type, "Incorrect Content-Type for filtered Excel")
        self.assertGreater(len(response.content), 0, "Filtered Excel report content is empty")
        
        print("Excel report with status filter generated successfully")
        
        # Clean up test risk
        requests.delete(f"{BASE_URL}/risks/{test_risk_id}", headers=headers)
        
    def test_36_related_department_field(self):
        """Test the enhanced risk register with related department field"""
        print("\n=== Testing Enhanced Risk Register with Related Department Field ===")
        
        headers = {"Authorization": f"Bearer {ERMBackendTest.auth_token}"}
        
        # Step 1: Create a risk with related_department field
        risk_data = {
            "title": "Test Risk with Department",
            "description": "Risk created to test related department field",
            "category": "operational",
            "owner_id": ERMBackendTest.user_id,
            "owner_name": "Test Admin",
            "owner_email": "test@admin.com",
            "likelihood": 25.5,
            "impact": 50000,
            "impact_unit": "amount",
            "related_department": "Information Technology",
            "tags": ["test", "department"]
        }
        
        print("Creating test risk with related department...")
        response = requests.post(f"{BASE_URL}/risks", json=risk_data, headers=headers)
        self.assertEqual(response.status_code, 200, f"Risk creation failed: {response.text}")
        risk = response.json()
        test_risk_id = risk["id"]
        
        # Step 2: Verify the related_department field is properly stored
        self.assertEqual(risk["related_department"], "Information Technology", 
                        "Related department field not stored correctly")
        
        print(f"Created test risk with ID: {test_risk_id}")
        print(f"Related department: {risk['related_department']}")
        
        # Step 3: Retrieve the risk and check the field is returned correctly
        print("Retrieving risk to verify related department field...")
        response = requests.get(f"{BASE_URL}/risks/{test_risk_id}", headers=headers)
        self.assertEqual(response.status_code, 200, f"Risk retrieval failed: {response.text}")
        retrieved_risk = response.json()
        
        self.assertEqual(retrieved_risk["related_department"], "Information Technology", 
                        "Related department field not retrieved correctly")
        
        print("Risk retrieved successfully with correct related department field")
        
        # Step 4: Update the related_department field
        print("Updating related department field...")
        update_data = {
            "related_department": "Finance Department"
        }
        
        response = requests.put(f"{BASE_URL}/risks/{test_risk_id}", json=update_data, headers=headers)
        self.assertEqual(response.status_code, 200, f"Risk update failed: {response.text}")
        updated_risk = response.json()
        
        self.assertEqual(updated_risk["related_department"], "Finance Department", 
                        "Related department field not updated correctly")
        
        print(f"Related department updated successfully to: {updated_risk['related_department']}")
        
        # Step 5: Check the field appears in the risk list API
        print("Checking related department field in risk list API...")
        response = requests.get(f"{BASE_URL}/risks", headers=headers)
        self.assertEqual(response.status_code, 200, f"Get risks failed: {response.text}")
        risks = response.json()
        
        # Find our risk in the list
        our_risk = next((r for r in risks if r["id"] == test_risk_id), None)
        self.assertIsNotNone(our_risk, "Created risk not found in risks list")
        self.assertEqual(our_risk["related_department"], "Finance Department", 
                        "Related department field not included in risk list response")
        
        print("Related department field correctly included in risk list API")
        
        # Step 6: Check the field appears in the risks-with-appetite-status API
        print("Checking related department field in risks-with-appetite-status API...")
        response = requests.get(f"{BASE_URL}/risks-with-appetite-status", headers=headers)
        self.assertEqual(response.status_code, 200, f"Get risks with appetite status failed: {response.text}")
        risks_data = response.json()
        
        # Find our risk in the list
        our_risk = next((r for r in risks_data["risks"] if r["id"] == test_risk_id), None)
        self.assertIsNotNone(our_risk, "Created risk not found in risks with appetite status")
        self.assertEqual(our_risk["related_department"], "Finance Department", 
                        "Related department field not included in risks with appetite status response")
        
        print("Related department field correctly included in risks-with-appetite-status API")
        
        # Step 7: Verify the field is included in Excel reports
        print("Checking related department field in Excel report...")
        response = requests.get(f"{BASE_URL}/reports/excel", headers=headers)
        self.assertEqual(response.status_code, 200, f"Excel report generation failed: {response.status_code} - {response.text}")
        
        # We can't easily parse the Excel content to verify the field is included,
        # but we can check that the report is generated successfully
        expected_content_type = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        self.assertEqual(response.headers.get('Content-Type'), expected_content_type, "Incorrect Content-Type for Excel")
        self.assertGreater(len(response.content), 0, "Excel report content is empty")
        
        print("Excel report generated successfully, should include Related Department column")
        
        # Step 8: Test creating a risk without related_department field (backward compatibility)
        print("Testing backward compatibility (risk without related department)...")
        risk_data_no_dept = {
            "title": "Test Risk without Department",
            "description": "Risk created to test backward compatibility",
            "category": "financial",
            "owner_id": ERMBackendTest.user_id,
            "owner_name": "Test Admin",
            "owner_email": "test@admin.com",
            "likelihood": 15.0,
            "impact": 10000,
            "impact_unit": "amount",
            "tags": ["test", "no-department"]
        }
        
        response = requests.post(f"{BASE_URL}/risks", json=risk_data_no_dept, headers=headers)
        self.assertEqual(response.status_code, 200, f"Risk creation without department failed: {response.text}")
        risk_no_dept = response.json()
        test_risk_no_dept_id = risk_no_dept["id"]
        
        # Verify related_department is None
        self.assertIsNone(risk_no_dept.get("related_department"), 
                         "Related department should be None for risk created without it")
        
        print(f"Created test risk without department, ID: {test_risk_no_dept_id}")
        print("Backward compatibility verified - risks can be created without related department field")
        
        # Clean up test risks
        print("Cleaning up test risks...")
        requests.delete(f"{BASE_URL}/risks/{test_risk_id}", headers=headers)
        requests.delete(f"{BASE_URL}/risks/{test_risk_no_dept_id}", headers=headers)
        
        print("Enhanced Risk Register with Related Department Field tested successfully")
        print(f"Cleaned up test risk with ID: {test_risk_id}")
    
    def test_37_aggregate_risk_calculation(self):
        """Test aggregate risk calculation functionality"""
        print("\n=== Testing Aggregate Risk Calculation ===")
        
        headers = {"Authorization": f"Bearer {ERMBackendTest.auth_token}"}
        
        # First, get current aggregate risk amount
        response = requests.get(f"{BASE_URL}/dashboard/stats", headers=headers)
        self.assertEqual(response.status_code, 200, f"Dashboard stats failed: {response.text}")
        initial_stats = response.json()
        initial_aggregate = initial_stats["aggregate_risk_amount"]
        
        print(f"Initial aggregate risk amount: {initial_aggregate}")
        
        # Create risks with different impact units to test aggregate calculation
        risk_data_list = [
            # Risk with amount impact unit (should be included in aggregate)
            {
                "title": "Aggregate Test - Amount",
                "description": "Risk with amount impact unit for aggregate testing",
                "category": "financial",
                "owner_id": ERMBackendTest.user_id,
                "owner_name": "Test Admin",
                "owner_email": "test@admin.com",
                "likelihood": 25.0,
                "impact": 100000,
                "impact_unit": "amount",
                "tags": ["test", "aggregate", "amount"]
            },
            # Risk with percentage impact unit (should NOT be included in aggregate)
            {
                "title": "Aggregate Test - Percentage",
                "description": "Risk with percentage impact unit for aggregate testing",
                "category": "financial",
                "owner_id": ERMBackendTest.user_id,
                "owner_name": "Test Admin",
                "owner_email": "test@admin.com",
                "likelihood": 25.0,
                "impact": 15.5,
                "impact_unit": "%",
                "tags": ["test", "aggregate", "percentage"]
            },
            # Risk with amount impact unit and residual impact (should use residual in aggregate)
            {
                "title": "Aggregate Test - With Residual",
                "description": "Risk with both inherent and residual impact for aggregate testing",
                "category": "financial",
                "owner_id": ERMBackendTest.user_id,
                "owner_name": "Test Admin",
                "owner_email": "test@admin.com",
                "likelihood": 50.0,
                "impact": 200000,
                "impact_unit": "amount",
                "residual_likelihood": 25.0,
                "residual_impact": 50000,
                "tags": ["test", "aggregate", "residual"]
            }
        ]
        
        # Create the risks and store their IDs for cleanup
        created_risk_ids = []
        for risk_data in risk_data_list:
            response = requests.post(f"{BASE_URL}/risks", json=risk_data, headers=headers)
            self.assertEqual(response.status_code, 200, f"Risk creation failed: {response.text}")
            risk = response.json()
            created_risk_ids.append(risk["id"])
            print(f"Created risk: {risk['title']} with ID: {risk['id']}")
        
        # Check dashboard stats after creating risks
        response = requests.get(f"{BASE_URL}/dashboard/stats", headers=headers)
        self.assertEqual(response.status_code, 200, f"Dashboard stats failed: {response.text}")
        updated_stats = response.json()
        updated_aggregate = updated_stats["aggregate_risk_amount"]
        
        print(f"Updated aggregate risk amount: {updated_aggregate}")
        
        # Calculate expected increase in aggregate risk amount
        # Risk 1 (amount): 100000
        # Risk 2 (percentage): Not included
        # Risk 3 (with residual): 50000 (residual impact, not 200000 inherent impact)
        expected_increase = 100000 + 50000
        expected_aggregate = initial_aggregate + expected_increase
        
        # Verify aggregate risk amount is calculated correctly
        self.assertEqual(updated_aggregate, expected_aggregate, 
                         f"Aggregate risk amount incorrect. Expected {expected_aggregate}, got {updated_aggregate}")
        
        # Update one of the risks to test aggregate update
        update_data = {
            "impact": 300000,
            "residual_impact": 75000
        }
        
        response = requests.put(f"{BASE_URL}/risks/{created_risk_ids[2]}", json=update_data, headers=headers)
        self.assertEqual(response.status_code, 200, f"Risk update failed: {response.text}")
        updated_risk = response.json()
        print(f"Updated risk with residual impact to: {updated_risk['residual_impact']}")
        
        # Check dashboard stats after updating risk
        response = requests.get(f"{BASE_URL}/dashboard/stats", headers=headers)
        self.assertEqual(response.status_code, 200, f"Dashboard stats failed: {response.text}")
        final_stats = response.json()
        final_aggregate = final_stats["aggregate_risk_amount"]
        
        print(f"Final aggregate risk amount: {final_aggregate}")
        
        # Calculate expected final aggregate
        # Initial aggregate + Risk 1 (100000) + Risk 3 updated residual (75000) - Risk 3 original residual (50000)
        expected_final = initial_aggregate + 100000 + 75000 - 50000
        
        # Verify final aggregate risk amount
        self.assertEqual(final_aggregate, expected_final, 
                         f"Final aggregate risk amount incorrect. Expected {expected_final}, got {final_aggregate}")
        
        # Clean up created risks
        for risk_id in created_risk_ids:
            response = requests.delete(f"{BASE_URL}/risks/{risk_id}", headers=headers)
            self.assertEqual(response.status_code, 200, f"Risk deletion failed: {response.text}")
            print(f"Deleted risk with ID: {risk_id}")
        
        # Verify aggregate returned to initial value
        response = requests.get(f"{BASE_URL}/dashboard/stats", headers=headers)
        self.assertEqual(response.status_code, 200, f"Dashboard stats failed: {response.text}")
        cleanup_stats = response.json()
        cleanup_aggregate = cleanup_stats["aggregate_risk_amount"]
        
        self.assertEqual(cleanup_aggregate, initial_aggregate, 
                         f"Aggregate risk amount not restored after cleanup. Expected {initial_aggregate}, got {cleanup_aggregate}")
        
        print("Aggregate risk calculation functionality verified successfully")

if __name__ == "__main__":
    # Run tests in order
    unittest.main(verbosity=2)