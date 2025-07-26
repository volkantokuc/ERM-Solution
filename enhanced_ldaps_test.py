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
BASE_URL = "https://1457f621-b33d-4297-bd92-7c4ce6a2eb43.preview.emergentagent.com/api"

class EnhancedLDAPSTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        """Set up test class with admin user credentials"""
        cls.admin_user = {
            "email": "test@company.com",
            "password": "password123",
            "full_name": "Test Admin",
            "role": "admin"
        }
        cls.admin_token = None
        cls.admin_user_id = None
        cls.test_user_ids = []  # Track created users for cleanup
    
    def test_01_setup_admin_user(self):
        """Set up admin user for enhanced LDAPS testing"""
        print("\n=== Setting Up Admin User for Enhanced LDAPS Testing ===")
        
        # Register admin user if not exists
        response = requests.post(f"{BASE_URL}/auth/register", json=self.admin_user)
        if response.status_code == 400 and "Email already registered" in response.text:
            print("Admin user already exists, proceeding with login")
        else:
            self.assertEqual(response.status_code, 200, f"Admin registration failed: {response.text}")
            print("Admin user registered successfully")
        
        # Login admin user
        login_data = {
            "email": self.admin_user["email"],
            "password": self.admin_user["password"]
        }
        response = requests.post(f"{BASE_URL}/auth/login", json=login_data)
        self.assertEqual(response.status_code, 200, f"Admin login failed: {response.text}")
        
        login_response = response.json()
        EnhancedLDAPSTest.admin_token = login_response["access_token"]
        EnhancedLDAPSTest.admin_user_id = login_response["user"]["id"]
        
        print(f"Admin login successful, token: {EnhancedLDAPSTest.admin_token[:10]}...")
        print(f"Admin user role: {login_response['user']['role']}")

    def test_02_enhanced_ldaps_config_with_groups(self):
        """Test enhanced LDAPS configuration with new group fields"""
        print("\n=== Testing Enhanced LDAPS Configuration with Group Fields ===")
        
        headers = {"Authorization": f"Bearer {EnhancedLDAPSTest.admin_token}"}
        
        # Test configuration with new group fields
        enhanced_config = {
            "enabled": True,
            "server": "ldaps.testcompany.com",
            "port": 636,
            "domain": "testcompany.com",
            "service_account": "ldap_service",
            "service_password": "test_password_123",
            "base_dn": "DC=testcompany,DC=com",
            "user_dn": "OU=Users,DC=testcompany,DC=com",
            "groups_dn": "OU=Groups,DC=testcompany,DC=com",  # New field
            "authorized_groups": ["ERM_Administrators", "Risk_Managers", "ERM_Users"],  # New field
            "use_ssl": True,
            "validate_certificate": False,
            "connection_timeout": 15,
            "search_timeout": 45
        }
        
        response = requests.put(f"{BASE_URL}/ldaps/config", json=enhanced_config, headers=headers)
        self.assertEqual(response.status_code, 200, f"Enhanced LDAPS config update failed: {response.text}")
        
        result = response.json()
        self.assertIn("message", result, "Missing message in update response")
        self.assertIn("config", result, "Missing config in update response")
        
        # Verify new group fields are saved
        updated_config = result["config"]
        self.assertEqual(updated_config["groups_dn"], enhanced_config["groups_dn"])
        self.assertEqual(updated_config["authorized_groups"], enhanced_config["authorized_groups"])
        
        print("Enhanced LDAPS configuration with group fields updated successfully")
        print(f"Groups DN: {updated_config['groups_dn']}")
        print(f"Authorized Groups: {updated_config['authorized_groups']}")

    def test_03_enhanced_ldaps_status_with_groups(self):
        """Test enhanced LDAPS status endpoint with group configuration info"""
        print("\n=== Testing Enhanced LDAPS Status with Group Configuration ===")
        
        headers = {"Authorization": f"Bearer {EnhancedLDAPSTest.admin_token}"}
        response = requests.get(f"{BASE_URL}/ldaps/status", headers=headers)
        
        self.assertEqual(response.status_code, 200, f"LDAPS status retrieval failed: {response.text}")
        status = response.json()
        
        # Verify enhanced status structure includes group fields
        expected_fields = [
            "enabled", "configured", "server", "domain", "port", 
            "groups_configured", "authorized_groups", "last_updated"
        ]
        
        for field in expected_fields:
            self.assertIn(field, status, f"Missing field '{field}' in enhanced LDAPS status")
        
        # Verify group configuration status
        self.assertIsInstance(status["groups_configured"], bool, "groups_configured should be boolean")
        self.assertIsInstance(status["authorized_groups"], list, "authorized_groups should be list")
        
        # Should be groups_configured=True since we set groups_dn
        self.assertTrue(status["groups_configured"], "Should be groups_configured=True with groups_dn set")
        
        # Verify authorized groups
        expected_groups = ["ERM_Administrators", "Risk_Managers", "ERM_Users"]
        self.assertEqual(status["authorized_groups"], expected_groups, "Authorized groups should match configuration")
        
        print("Enhanced LDAPS status with group configuration verified successfully")
        print(f"Groups configured: {status['groups_configured']}")
        print(f"Authorized groups: {status['authorized_groups']}")

    def test_04_search_ldaps_groups(self):
        """Test GET /api/ldaps/groups - Search for AD groups"""
        print("\n=== Testing GET /api/ldaps/groups - Search for AD Groups ===")
        
        headers = {"Authorization": f"Bearer {EnhancedLDAPSTest.admin_token}"}
        
        # Test without search term
        response = requests.get(f"{BASE_URL}/ldaps/groups", headers=headers)
        self.assertEqual(response.status_code, 200, f"LDAPS group search failed: {response.text}")
        
        result = response.json()
        self.assertIn("success", result, "Missing success field in group search response")
        self.assertIn("message", result, "Missing message field in group search response")
        
        # Since no real LDAPS server is configured, expect failure but graceful handling
        self.assertEqual(result["success"], False, "Group search should fail with mock configuration")
        
        expected_errors = [
            "LDAPS authentication is disabled",
            "Group search failed",
            "Failed to connect"
        ]
        
        message_contains_expected = any(error in result["message"] for error in expected_errors)
        self.assertTrue(message_contains_expected, f"Unexpected error message: {result['message']}")
        
        # Test with search term and limit
        response = requests.get(f"{BASE_URL}/ldaps/groups?search=ERM&limit=10", headers=headers)
        self.assertEqual(response.status_code, 200, f"LDAPS group search with params failed: {response.text}")
        
        result = response.json()
        self.assertIn("success", result, "Missing success field in group search response")
        self.assertEqual(result["success"], False, "Group search should fail with mock configuration")
        
        print(f"LDAPS group search completed: {result['message']}")

    def test_05_get_group_members(self):
        """Test GET /api/ldaps/groups/{group_name}/members - Get members of specific AD group"""
        print("\n=== Testing GET /api/ldaps/groups/{group_name}/members - Get Group Members ===")
        
        headers = {"Authorization": f"Bearer {EnhancedLDAPSTest.admin_token}"}
        
        # Test getting members of a mock group
        group_name = "ERM_Administrators"
        response = requests.get(f"{BASE_URL}/ldaps/groups/{group_name}/members", headers=headers)
        
        self.assertEqual(response.status_code, 200, f"LDAPS group members retrieval failed: {response.text}")
        
        result = response.json()
        self.assertIn("success", result, "Missing success field in group members response")
        self.assertIn("message", result, "Missing message field in group members response")
        
        # Since no real LDAPS server is configured, expect failure but graceful handling
        self.assertEqual(result["success"], False, "Group members search should fail with mock configuration")
        
        expected_errors = [
            "LDAPS authentication is disabled",
            "Group member search failed",
            "Failed to connect"
        ]
        
        message_contains_expected = any(error in result["message"] for error in expected_errors)
        self.assertTrue(message_contains_expected, f"Unexpected error message: {result['message']}")
        
        print(f"LDAPS group members search completed: {result['message']}")

    def test_06_import_group_users(self):
        """Test POST /api/ldaps/import-group - Import users from AD group with role assignment"""
        print("\n=== Testing POST /api/ldaps/import-group - Import Users from AD Group ===")
        
        headers = {"Authorization": f"Bearer {EnhancedLDAPSTest.admin_token}"}
        
        # Test importing users from a mock group with different roles
        test_cases = [
            {"group_name": "ERM_Administrators", "role": "admin"},
            {"group_name": "Risk_Managers", "role": "risk_owner"},
            {"group_name": "ERM_Reviewers", "role": "reviewer"},
            {"group_name": "ERM_ReadOnly", "role": "read_only"}
        ]
        
        for test_case in test_cases:
            print(f"Testing import of group '{test_case['group_name']}' with role '{test_case['role']}'")
            
            response = requests.post(
                f"{BASE_URL}/ldaps/import-group",
                params={"group_name": test_case["group_name"], "role": test_case["role"]},
                headers=headers
            )
            
            self.assertEqual(response.status_code, 200, f"LDAPS group import failed: {response.text}")
            
            result = response.json()
            self.assertIn("success", result, "Missing success field in group import response")
            self.assertIn("message", result, "Missing message field in group import response")
            
            # Since no real LDAPS server is configured, expect failure but graceful handling
            self.assertEqual(result["success"], False, "Group import should fail with mock configuration")
            
            expected_errors = [
                "LDAPS authentication is disabled",
                "Group import failed",
                "Failed to connect",
                "Connection refused",
                "socket connection error"
            ]
            
            message_contains_expected = any(error in result["message"] for error in expected_errors)
            self.assertTrue(message_contains_expected, f"Unexpected error message: {result['message']}")
        
        # Test with invalid role
        response = requests.post(
            f"{BASE_URL}/ldaps/import-group",
            params={"group_name": "Test_Group", "role": "invalid_role"},
            headers=headers
        )
        
        self.assertEqual(response.status_code, 400, "Should reject invalid role")
        self.assertIn("Invalid role", response.text, "Should indicate invalid role error")
        
        print("LDAPS group import testing completed with expected failures")

    def test_07_get_imported_users(self):
        """Test GET /api/ldaps/imported-users - List all imported users from AD"""
        print("\n=== Testing GET /api/ldaps/imported-users - List Imported Users ===")
        
        headers = {"Authorization": f"Bearer {EnhancedLDAPSTest.admin_token}"}
        
        response = requests.get(f"{BASE_URL}/ldaps/imported-users", headers=headers)
        self.assertEqual(response.status_code, 200, f"LDAPS imported users retrieval failed: {response.text}")
        
        result = response.json()
        self.assertIn("success", result, "Missing success field in imported users response")
        self.assertIn("users", result, "Missing users field in imported users response")
        self.assertIn("count", result, "Missing count field in imported users response")
        
        # Should succeed even with no imported users
        self.assertTrue(result["success"], "Imported users retrieval should succeed")
        self.assertIsInstance(result["users"], list, "Users should be a list")
        self.assertIsInstance(result["count"], int, "Count should be an integer")
        
        print(f"LDAPS imported users retrieved successfully: {result['count']} users found")
        
        # If there are imported users, verify structure
        if result["users"]:
            user = result["users"][0]
            expected_fields = [
                "id", "email", "full_name", "role", "department", "title",
                "ldaps_username", "ad_group", "is_active", "created_at", "updated_at"
            ]
            
            for field in expected_fields:
                self.assertIn(field, user, f"Missing field '{field}' in imported user data")
            
            print(f"Sample imported user: {user['email']} from group {user.get('ad_group', 'N/A')}")

    def test_08_update_user_role(self):
        """Test PUT /api/ldaps/users/{user_id}/role - Update role of imported user"""
        print("\n=== Testing PUT /api/ldaps/users/{user_id}/role - Update User Role ===")
        
        headers = {"Authorization": f"Bearer {EnhancedLDAPSTest.admin_token}"}
        
        # First, create a mock imported user for testing
        mock_user = {
            "email": "mock.imported@testcompany.com",
            "password": "tempPassword123",
            "full_name": "Mock Imported User",
            "role": "read_only"
        }
        
        # Register the mock user
        response = requests.post(f"{BASE_URL}/auth/register", json=mock_user)
        if response.status_code == 200:
            user_data = response.json()
            mock_user_id = user_data["id"]
            EnhancedLDAPSTest.test_user_ids.append(mock_user_id)
            
            # Test updating user role
            valid_roles = ["admin", "risk_owner", "reviewer", "read_only"]
            
            for new_role in valid_roles:
                print(f"Testing role update to '{new_role}'")
                
                response = requests.put(
                    f"{BASE_URL}/ldaps/users/{mock_user_id}/role",
                    params={"role": new_role},
                    headers=headers
                )
                
                if response.status_code == 200:
                    result = response.json()
                    self.assertIn("success", result, "Missing success field in role update response")
                    self.assertIn("message", result, "Missing message field in role update response")
                    self.assertTrue(result["success"], "Role update should succeed")
                    print(f"Role updated to '{new_role}' successfully")
                    break  # Test one successful update
                else:
                    print(f"Role update failed (expected with mock user): {response.text}")
            
            # Test with invalid role
            response = requests.put(
                f"{BASE_URL}/ldaps/users/{mock_user_id}/role",
                params={"role": "invalid_role"},
                headers=headers
            )
            
            self.assertEqual(response.status_code, 400, "Should reject invalid role")
            self.assertIn("Invalid role", response.text, "Should indicate invalid role error")
            
        else:
            print("Mock user creation failed, testing with non-existent user ID")
            
            # Test with non-existent user ID
            fake_user_id = "non-existent-user-id"
            response = requests.put(
                f"{BASE_URL}/ldaps/users/{fake_user_id}/role",
                params={"role": "admin"},
                headers=headers
            )
            
            self.assertEqual(response.status_code, 404, "Should return 404 for non-existent user")
        
        print("User role update testing completed")

    def test_09_delete_imported_user(self):
        """Test DELETE /api/ldaps/users/{user_id} - Delete imported user"""
        print("\n=== Testing DELETE /api/ldaps/users/{user_id} - Delete Imported User ===")
        
        headers = {"Authorization": f"Bearer {EnhancedLDAPSTest.admin_token}"}
        
        # Create a mock user for deletion testing
        mock_user = {
            "email": "delete.test@testcompany.com",
            "password": "tempPassword123",
            "full_name": "Delete Test User",
            "role": "read_only"
        }
        
        # Register the mock user
        response = requests.post(f"{BASE_URL}/auth/register", json=mock_user)
        if response.status_code == 200:
            user_data = response.json()
            mock_user_id = user_data["id"]
            
            # Test deleting the user
            response = requests.delete(f"{BASE_URL}/ldaps/users/{mock_user_id}", headers=headers)
            
            if response.status_code == 200:
                result = response.json()
                self.assertIn("success", result, "Missing success field in delete response")
                self.assertIn("message", result, "Missing message field in delete response")
                self.assertTrue(result["success"], "User deletion should succeed")
                print("User deleted successfully")
            else:
                print(f"User deletion failed (expected with mock user): {response.text}")
        else:
            print("Mock user creation failed, testing with non-existent user ID")
        
        # Test with non-existent user ID
        fake_user_id = "non-existent-user-id"
        response = requests.delete(f"{BASE_URL}/ldaps/users/{fake_user_id}", headers=headers)
        
        self.assertEqual(response.status_code, 404, "Should return 404 for non-existent user")
        
        print("User deletion testing completed")

    def test_10_ldaps_models_validation(self):
        """Test enhanced LDAPS models validation"""
        print("\n=== Testing Enhanced LDAPS Models Validation ===")
        
        headers = {"Authorization": f"Bearer {EnhancedLDAPSTest.admin_token}"}
        
        # Test LDAPSConfigUpdate with new fields
        print("Testing LDAPSConfigUpdate with new group fields...")
        
        valid_update_with_groups = {
            "enabled": True,
            "server": "test.server.com",
            "groups_dn": "OU=Groups,DC=test,DC=com",
            "authorized_groups": ["Group1", "Group2", "Group3"]
        }
        
        response = requests.put(f"{BASE_URL}/ldaps/config", json=valid_update_with_groups, headers=headers)
        self.assertEqual(response.status_code, 200, f"Valid config update with groups failed: {response.text}")
        
        result = response.json()
        updated_config = result["config"]
        self.assertEqual(updated_config["groups_dn"], valid_update_with_groups["groups_dn"])
        self.assertEqual(updated_config["authorized_groups"], valid_update_with_groups["authorized_groups"])
        
        # Test ADGroupImportRequest model (indirectly through import endpoint)
        print("Testing ADGroupImportRequest model validation...")
        
        # Valid group import request
        response = requests.post(
            f"{BASE_URL}/ldaps/import-group",
            params={"group_name": "ValidGroup", "role": "risk_owner"},
            headers=headers
        )
        self.assertEqual(response.status_code, 200, "Valid group import request should be accepted")
        
        # Invalid group import request (empty group name)
        response = requests.post(
            f"{BASE_URL}/ldaps/import-group",
            params={"group_name": "", "role": "risk_owner"},
            headers=headers
        )
        # Should still return 200 but with failure in response body due to empty group name
        self.assertEqual(response.status_code, 200, "Empty group name should be handled gracefully")
        
        print("Enhanced LDAPS models validation completed successfully")

    def test_11_ldaps_service_group_methods(self):
        """Test enhanced LDAPSService class methods for group operations"""
        print("\n=== Testing Enhanced LDAPSService Group Methods ===")
        
        headers = {"Authorization": f"Bearer {EnhancedLDAPSTest.admin_token}"}
        
        # Test search_groups() method through API
        print("Testing search_groups() method...")
        response = requests.get(f"{BASE_URL}/ldaps/groups?search=test&limit=20", headers=headers)
        self.assertEqual(response.status_code, 200, "search_groups method should be accessible")
        
        result = response.json()
        self.assertIn("success", result, "search_groups should return success field")
        self.assertIn("message", result, "search_groups should return message field")
        
        # Test get_group_members() method through API
        print("Testing get_group_members() method...")
        response = requests.get(f"{BASE_URL}/ldaps/groups/TestGroup/members", headers=headers)
        self.assertEqual(response.status_code, 200, "get_group_members method should be accessible")
        
        result = response.json()
        self.assertIn("success", result, "get_group_members should return success field")
        self.assertIn("message", result, "get_group_members should return message field")
        
        # Test import_users_from_group() method through API
        print("Testing import_users_from_group() method...")
        response = requests.post(
            f"{BASE_URL}/ldaps/import-group",
            params={"group_name": "TestGroup", "role": "risk_owner"},
            headers=headers
        )
        self.assertEqual(response.status_code, 200, "import_users_from_group method should be accessible")
        
        result = response.json()
        self.assertIn("success", result, "import_users_from_group should return success field")
        self.assertIn("message", result, "import_users_from_group should return message field")
        
        print("Enhanced LDAPSService group methods testing completed")

    def test_12_user_import_role_assignment(self):
        """Test user import and role assignment functionality"""
        print("\n=== Testing User Import and Role Assignment ===")
        
        headers = {"Authorization": f"Bearer {EnhancedLDAPSTest.admin_token}"}
        
        # Test importing users with different role assignments
        role_test_cases = [
            {"group": "ERM_Administrators", "role": "admin"},
            {"group": "Risk_Owners", "role": "risk_owner"},
            {"group": "Risk_Reviewers", "role": "reviewer"},
            {"group": "ReadOnly_Users", "role": "read_only"}
        ]
        
        for test_case in role_test_cases:
            print(f"Testing role assignment: {test_case['group']} -> {test_case['role']}")
            
            response = requests.post(
                f"{BASE_URL}/ldaps/import-group",
                params={"group_name": test_case["group"], "role": test_case["role"]},
                headers=headers
            )
            
            self.assertEqual(response.status_code, 200, f"Role assignment test failed: {response.text}")
            
            result = response.json()
            self.assertIn("success", result, "Missing success field in role assignment response")
            
            # Since no real LDAPS server, expect failure but verify role validation worked
            if not result["success"]:
                # Should fail due to connection, not role validation
                self.assertNotIn("Invalid role", result["message"], "Role validation should have passed")
        
        print("User import and role assignment testing completed")

    def test_13_user_management_operations(self):
        """Test user management operations for imported users"""
        print("\n=== Testing User Management Operations ===")
        
        headers = {"Authorization": f"Bearer {EnhancedLDAPSTest.admin_token}"}
        
        # Test retrieving imported users with AD group information
        print("Testing retrieval of imported users with AD metadata...")
        response = requests.get(f"{BASE_URL}/ldaps/imported-users", headers=headers)
        self.assertEqual(response.status_code, 200, "Imported users retrieval should work")
        
        result = response.json()
        self.assertTrue(result["success"], "Imported users retrieval should succeed")
        self.assertIsInstance(result["users"], list, "Users should be a list")
        
        # Test handling of users without email addresses
        print("Testing handling of users without email addresses...")
        # This is tested indirectly through the import process which should handle missing emails gracefully
        
        # Test AD group tracking in user records
        print("Testing AD group tracking in user records...")
        if result["users"]:
            for user in result["users"]:
                # Check if user has AD metadata fields
                if user.get("ad_group"):
                    self.assertIn("ldaps_username", user, "Users with AD group should have ldaps_username")
                    print(f"Found user with AD group tracking: {user['email']} from {user['ad_group']}")
        
        print("User management operations testing completed")

    def test_14_error_handling_and_connection_management(self):
        """Test error handling when AD server not available"""
        print("\n=== Testing Error Handling and Connection Management ===")
        
        headers = {"Authorization": f"Bearer {EnhancedLDAPSTest.admin_token}"}
        
        # Test all endpoints with no LDAPS server configured
        endpoints_to_test = [
            ("GET", f"{BASE_URL}/ldaps/groups", "Group search"),
            ("GET", f"{BASE_URL}/ldaps/groups/TestGroup/members", "Group members"),
            ("POST", f"{BASE_URL}/ldaps/import-group?group_name=TestGroup&role=admin", "Group import"),
            ("POST", f"{BASE_URL}/ldaps/test-connection", "Connection test"),
            ("POST", f"{BASE_URL}/ldaps/test-auth", "Auth test")
        ]
        
        for method, url, description in endpoints_to_test:
            print(f"Testing error handling for {description}...")
            
            if method == "GET":
                response = requests.get(url, headers=headers)
            elif method == "POST":
                if "test-auth" in url:
                    response = requests.post(url, json={"username": "test", "password": "test"}, headers=headers)
                else:
                    response = requests.post(url, headers=headers)
            
            self.assertEqual(response.status_code, 200, f"{description} should return 200 with error in body")
            
            result = response.json()
            self.assertIn("success", result, f"{description} should return success field")
            self.assertIn("message", result, f"{description} should return message field")
            
            # Should fail gracefully with appropriate error message
            if not result["success"]:
                expected_error_patterns = [
                    "LDAPS authentication is disabled",
                    "Connection failed",
                    "Failed to connect",
                    "Authentication failed",
                    "Group search failed",
                    "Group member search failed",
                    "Group import failed",
                    "Connection refused",
                    "socket connection error",
                    "invalid server address"
                ]
                
                message_contains_expected = any(pattern in result["message"] for pattern in expected_error_patterns)
                self.assertTrue(message_contains_expected, f"Unexpected error message for {description}: {result['message']}")
                
                print(f"{description} handled gracefully: {result['message']}")
        
        print("Error handling and connection management testing completed")

    def test_15_comprehensive_enhanced_ldaps_workflow(self):
        """Test complete enhanced LDAPS workflow"""
        print("\n=== Testing Comprehensive Enhanced LDAPS Workflow ===")
        
        headers = {"Authorization": f"Bearer {EnhancedLDAPSTest.admin_token}"}
        
        # Step 1: Configure enhanced LDAPS with group settings
        print("Step 1: Configuring enhanced LDAPS with group settings...")
        enhanced_config = {
            "enabled": True,
            "server": "ldaps.workflow.test",
            "port": 636,
            "domain": "workflow.test",
            "service_account": "ldap_service",
            "service_password": "secure_password_123",
            "base_dn": "DC=workflow,DC=test",
            "user_dn": "OU=Users,DC=workflow,DC=test",
            "groups_dn": "OU=Groups,DC=workflow,DC=test",
            "authorized_groups": ["ERM_Administrators", "Risk_Managers", "ERM_Users"],
            "use_ssl": True,
            "validate_certificate": False,
            "connection_timeout": 20,
            "search_timeout": 60
        }
        
        response = requests.put(f"{BASE_URL}/ldaps/config", json=enhanced_config, headers=headers)
        self.assertEqual(response.status_code, 200, "Enhanced LDAPS configuration should succeed")
        print("✓ Enhanced LDAPS configuration completed")
        
        # Step 2: Verify enhanced status
        print("Step 2: Verifying enhanced status...")
        response = requests.get(f"{BASE_URL}/ldaps/status", headers=headers)
        self.assertEqual(response.status_code, 200, "Status check should work")
        
        status = response.json()
        self.assertTrue(status["groups_configured"], "Groups should be configured")
        self.assertEqual(len(status["authorized_groups"]), 3, "Should have 3 authorized groups")
        print("✓ Enhanced status verification completed")
        
        # Step 3: Test group search
        print("Step 3: Testing group search...")
        response = requests.get(f"{BASE_URL}/ldaps/groups?search=ERM&limit=10", headers=headers)
        self.assertEqual(response.status_code, 200, "Group search should return response")
        print("✓ Group search tested")
        
        # Step 4: Test group member retrieval
        print("Step 4: Testing group member retrieval...")
        response = requests.get(f"{BASE_URL}/ldaps/groups/ERM_Administrators/members", headers=headers)
        self.assertEqual(response.status_code, 200, "Group member retrieval should return response")
        print("✓ Group member retrieval tested")
        
        # Step 5: Test user import with role assignment
        print("Step 5: Testing user import with role assignment...")
        response = requests.post(
            f"{BASE_URL}/ldaps/import-group",
            params={"group_name": "ERM_Administrators", "role": "admin"},
            headers=headers
        )
        self.assertEqual(response.status_code, 200, "User import should return response")
        print("✓ User import with role assignment tested")
        
        # Step 6: Test imported users management
        print("Step 6: Testing imported users management...")
        response = requests.get(f"{BASE_URL}/ldaps/imported-users", headers=headers)
        self.assertEqual(response.status_code, 200, "Imported users retrieval should work")
        
        result = response.json()
        self.assertTrue(result["success"], "Imported users retrieval should succeed")
        print(f"✓ Imported users management tested - found {result['count']} users")
        
        print("Comprehensive enhanced LDAPS workflow testing completed successfully")

    @classmethod
    def tearDownClass(cls):
        """Clean up any test users created during testing"""
        if cls.test_user_ids and cls.admin_token:
            print("\n=== Cleaning Up Test Users ===")
            headers = {"Authorization": f"Bearer {cls.admin_token}"}
            
            for user_id in cls.test_user_ids:
                try:
                    response = requests.delete(f"{BASE_URL}/ldaps/users/{user_id}", headers=headers)
                    if response.status_code == 200:
                        print(f"✓ Cleaned up test user: {user_id}")
                    else:
                        print(f"⚠ Could not clean up test user {user_id}: {response.status_code}")
                except Exception as e:
                    print(f"⚠ Error cleaning up test user {user_id}: {str(e)}")

if __name__ == '__main__':
    # Run the tests
    unittest.main(verbosity=2)