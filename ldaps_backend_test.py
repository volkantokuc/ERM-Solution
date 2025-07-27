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

class LDAPSBackendTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        """Set up test class with admin user credentials"""
        cls.admin_user = {
            "email": "test@company.com",
            "password": "password123",
            "full_name": "Test Admin",
            "role": "admin"
        }
        cls.regular_user = {
            "email": "regular@company.com", 
            "password": "password123",
            "full_name": "Regular User",
            "role": "risk_owner"
        }
        cls.admin_token = None
        cls.regular_token = None
        cls.admin_user_id = None
        cls.regular_user_id = None
    
    def test_01_setup_admin_user(self):
        """Set up admin user for LDAPS testing"""
        print("\n=== Setting Up Admin User for LDAPS Testing ===")
        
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
        LDAPSBackendTest.admin_token = login_response["access_token"]
        LDAPSBackendTest.admin_user_id = login_response["user"]["id"]
        
        print(f"Admin login successful, token: {LDAPSBackendTest.admin_token[:10]}...")
        print(f"Admin user role: {login_response['user']['role']}")
    
    def test_02_setup_regular_user(self):
        """Set up regular user for permission testing"""
        print("\n=== Setting Up Regular User for Permission Testing ===")
        
        # Register regular user if not exists
        response = requests.post(f"{BASE_URL}/auth/register", json=self.regular_user)
        if response.status_code == 400 and "Email already registered" in response.text:
            print("Regular user already exists, proceeding with login")
        else:
            self.assertEqual(response.status_code, 200, f"Regular user registration failed: {response.text}")
            print("Regular user registered successfully")
        
        # Login regular user
        login_data = {
            "email": self.regular_user["email"],
            "password": self.regular_user["password"]
        }
        response = requests.post(f"{BASE_URL}/auth/login", json=login_data)
        self.assertEqual(response.status_code, 200, f"Regular user login failed: {response.text}")
        
        login_response = response.json()
        LDAPSBackendTest.regular_token = login_response["access_token"]
        LDAPSBackendTest.regular_user_id = login_response["user"]["id"]
        
        print(f"Regular user login successful, token: {LDAPSBackendTest.regular_token[:10]}...")
        print(f"Regular user role: {login_response['user']['role']}")
    
    def test_03_get_ldaps_config_admin(self):
        """Test GET /api/ldaps/config endpoint with admin credentials"""
        print("\n=== Testing GET /api/ldaps/config (Admin Access) ===")
        
        headers = {"Authorization": f"Bearer {LDAPSBackendTest.admin_token}"}
        response = requests.get(f"{BASE_URL}/ldaps/config", headers=headers)
        
        self.assertEqual(response.status_code, 200, f"LDAPS config retrieval failed: {response.text}")
        config = response.json()
        
        # Verify config structure
        expected_fields = [
            "enabled", "server", "port", "domain", "service_account", 
            "base_dn", "user_dn", "use_ssl", "validate_certificate",
            "connection_timeout", "search_timeout"
        ]
        
        for field in expected_fields:
            self.assertIn(field, config, f"Missing field '{field}' in LDAPS config")
        
        # Verify sensitive password is masked
        if "service_password" in config:
            self.assertEqual(config["service_password"], "***", "Service password should be masked in response")
        
        # Verify default values (may have been updated by previous tests)
        self.assertEqual(config["port"], 636, "Default LDAPS port should be 636")
        self.assertEqual(config["use_ssl"], True, "Default use_ssl should be True")
        self.assertEqual(config["validate_certificate"], False, "Default validate_certificate should be False")
        self.assertIsInstance(config["connection_timeout"], int, "connection_timeout should be integer")
        self.assertIsInstance(config["search_timeout"], int, "search_timeout should be integer")
        
        print("LDAPS config retrieved successfully with admin credentials")
        print(f"Config enabled: {config['enabled']}")
        print(f"Config server: {config['server']}")
        print(f"Config domain: {config['domain']}")
    
    def test_04_get_ldaps_config_regular_user(self):
        """Test GET /api/ldaps/config endpoint with regular user (should fail)"""
        print("\n=== Testing GET /api/ldaps/config (Regular User - Should Fail) ===")
        
        headers = {"Authorization": f"Bearer {LDAPSBackendTest.regular_token}"}
        response = requests.get(f"{BASE_URL}/ldaps/config", headers=headers)
        
        self.assertEqual(response.status_code, 403, "Regular user should not have access to LDAPS config")
        self.assertIn("Admin access required", response.text, "Should return admin access required error")
        
        print("Regular user correctly denied access to LDAPS config")
    
    def test_05_update_ldaps_config_admin(self):
        """Test PUT /api/ldaps/config endpoint with admin credentials"""
        print("\n=== Testing PUT /api/ldaps/config (Admin Access) ===")
        
        # Test configuration update
        config_update = {
            "enabled": True,
            "server": "ldaps.testcompany.com",
            "port": 636,
            "domain": "testcompany.com",
            "service_account": "ldap_service",
            "service_password": "test_password_123",
            "base_dn": "DC=testcompany,DC=com",
            "user_dn": "OU=Users,DC=testcompany,DC=com",
            "use_ssl": True,
            "validate_certificate": False,
            "connection_timeout": 15,
            "search_timeout": 45
        }
        
        headers = {"Authorization": f"Bearer {LDAPSBackendTest.admin_token}"}
        response = requests.put(f"{BASE_URL}/ldaps/config", json=config_update, headers=headers)
        
        self.assertEqual(response.status_code, 200, f"LDAPS config update failed: {response.text}")
        result = response.json()
        
        # Verify response structure
        self.assertIn("message", result, "Missing message in update response")
        self.assertIn("config", result, "Missing config in update response")
        self.assertIn("successfully", result["message"], "Update message should indicate success")
        
        # Verify updated config
        updated_config = result["config"]
        self.assertEqual(updated_config["enabled"], config_update["enabled"])
        self.assertEqual(updated_config["server"], config_update["server"])
        self.assertEqual(updated_config["port"], config_update["port"])
        self.assertEqual(updated_config["domain"], config_update["domain"])
        self.assertEqual(updated_config["service_account"], config_update["service_account"])
        self.assertEqual(updated_config["base_dn"], config_update["base_dn"])
        self.assertEqual(updated_config["user_dn"], config_update["user_dn"])
        self.assertEqual(updated_config["connection_timeout"], config_update["connection_timeout"])
        self.assertEqual(updated_config["search_timeout"], config_update["search_timeout"])
        
        # Verify password is masked in response
        if "service_password" in updated_config:
            self.assertEqual(updated_config["service_password"], "***", "Service password should be masked in response")
        
        print("LDAPS config updated successfully")
        print(f"Updated server: {updated_config['server']}")
        print(f"Updated domain: {updated_config['domain']}")
    
    def test_06_update_ldaps_config_regular_user(self):
        """Test PUT /api/ldaps/config endpoint with regular user (should fail)"""
        print("\n=== Testing PUT /api/ldaps/config (Regular User - Should Fail) ===")
        
        config_update = {
            "enabled": False,
            "server": "malicious.server.com"
        }
        
        headers = {"Authorization": f"Bearer {LDAPSBackendTest.regular_token}"}
        response = requests.put(f"{BASE_URL}/ldaps/config", json=config_update, headers=headers)
        
        self.assertEqual(response.status_code, 403, "Regular user should not be able to update LDAPS config")
        self.assertIn("Admin access required", response.text, "Should return admin access required error")
        
        print("Regular user correctly denied access to update LDAPS config")
    
    def test_07_update_ldaps_config_validation(self):
        """Test PUT /api/ldaps/config endpoint with invalid data"""
        print("\n=== Testing PUT /api/ldaps/config Validation ===")
        
        headers = {"Authorization": f"Bearer {LDAPSBackendTest.admin_token}"}
        
        # Test invalid port (too high)
        invalid_config = {"port": 70000}
        response = requests.put(f"{BASE_URL}/ldaps/config", json=invalid_config, headers=headers)
        self.assertNotEqual(response.status_code, 200, "Should reject invalid port number")
        
        # Test invalid connection timeout (too low)
        invalid_config = {"connection_timeout": 2}
        response = requests.put(f"{BASE_URL}/ldaps/config", json=invalid_config, headers=headers)
        self.assertNotEqual(response.status_code, 200, "Should reject invalid connection timeout")
        
        # Test invalid search timeout (too high)
        invalid_config = {"search_timeout": 200}
        response = requests.put(f"{BASE_URL}/ldaps/config", json=invalid_config, headers=headers)
        self.assertNotEqual(response.status_code, 200, "Should reject invalid search timeout")
        
        # Test empty update (should fail)
        response = requests.put(f"{BASE_URL}/ldaps/config", json={}, headers=headers)
        self.assertEqual(response.status_code, 400, "Should reject empty update")
        self.assertIn("No valid fields provided", response.text, "Should indicate no valid fields")
        
        print("LDAPS config validation working correctly")
    
    def test_08_test_ldaps_connection_admin(self):
        """Test POST /api/ldaps/test-connection endpoint"""
        print("\n=== Testing POST /api/ldaps/test-connection (Admin Access) ===")
        
        headers = {"Authorization": f"Bearer {LDAPSBackendTest.admin_token}"}
        response = requests.post(f"{BASE_URL}/ldaps/test-connection", headers=headers)
        
        self.assertEqual(response.status_code, 200, f"LDAPS connection test failed: {response.text}")
        result = response.json()
        
        # Verify response structure
        self.assertIn("success", result, "Missing success field in connection test response")
        self.assertIn("message", result, "Missing message field in connection test response")
        
        # Since no real LDAPS server is configured, expect failure
        self.assertEqual(result["success"], False, "Connection test should fail with mock configuration")
        
        # Verify appropriate error message
        expected_errors = [
            "Missing required fields",
            "Connection failed",
            "LDAPS authentication is disabled"
        ]
        
        message_contains_expected = any(error in result["message"] for error in expected_errors)
        self.assertTrue(message_contains_expected, f"Unexpected error message: {result['message']}")
        
        print(f"LDAPS connection test completed: {result['message']}")
    
    def test_09_test_ldaps_connection_regular_user(self):
        """Test POST /api/ldaps/test-connection endpoint with regular user (should fail)"""
        print("\n=== Testing POST /api/ldaps/test-connection (Regular User - Should Fail) ===")
        
        headers = {"Authorization": f"Bearer {LDAPSBackendTest.regular_token}"}
        response = requests.post(f"{BASE_URL}/ldaps/test-connection", headers=headers)
        
        self.assertEqual(response.status_code, 403, "Regular user should not have access to connection test")
        self.assertIn("Admin access required", response.text, "Should return admin access required error")
        
        print("Regular user correctly denied access to LDAPS connection test")
    
    def test_10_test_ldaps_auth_admin(self):
        """Test POST /api/ldaps/test-auth endpoint"""
        print("\n=== Testing POST /api/ldaps/test-auth (Admin Access) ===")
        
        test_credentials = {
            "username": "testuser",
            "password": "testpassword"
        }
        
        headers = {"Authorization": f"Bearer {LDAPSBackendTest.admin_token}"}
        response = requests.post(f"{BASE_URL}/ldaps/test-auth", json=test_credentials, headers=headers)
        
        self.assertEqual(response.status_code, 200, f"LDAPS auth test failed: {response.text}")
        result = response.json()
        
        # Verify response structure
        self.assertIn("success", result, "Missing success field in auth test response")
        self.assertIn("message", result, "Missing message field in auth test response")
        
        # Since no real LDAPS server is configured, expect failure
        self.assertEqual(result["success"], False, "Auth test should fail with mock configuration")
        
        # Verify appropriate error message
        expected_errors = [
            "Authentication failed",
            "LDAPS authentication is disabled",
            "Connection failed"
        ]
        
        message_contains_expected = any(error in result["message"] for error in expected_errors)
        self.assertTrue(message_contains_expected, f"Unexpected error message: {result['message']}")
        
        print(f"LDAPS auth test completed: {result['message']}")
    
    def test_11_test_ldaps_auth_regular_user(self):
        """Test POST /api/ldaps/test-auth endpoint with regular user (should fail)"""
        print("\n=== Testing POST /api/ldaps/test-auth (Regular User - Should Fail) ===")
        
        test_credentials = {
            "username": "testuser",
            "password": "testpassword"
        }
        
        headers = {"Authorization": f"Bearer {LDAPSBackendTest.regular_token}"}
        response = requests.post(f"{BASE_URL}/ldaps/test-auth", json=test_credentials, headers=headers)
        
        self.assertEqual(response.status_code, 403, "Regular user should not have access to auth test")
        self.assertIn("Admin access required", response.text, "Should return admin access required error")
        
        print("Regular user correctly denied access to LDAPS auth test")
    
    def test_12_search_ldaps_users_admin(self):
        """Test GET /api/ldaps/search-users endpoint"""
        print("\n=== Testing GET /api/ldaps/search-users (Admin Access) ===")
        
        headers = {"Authorization": f"Bearer {LDAPSBackendTest.admin_token}"}
        
        # Test without search term
        response = requests.get(f"{BASE_URL}/ldaps/search-users", headers=headers)
        self.assertEqual(response.status_code, 200, f"LDAPS user search failed: {response.text}")
        result = response.json()
        
        # Verify response structure
        self.assertIn("success", result, "Missing success field in user search response")
        self.assertIn("message", result, "Missing message field in user search response")
        
        # Since no real LDAPS server is configured, expect failure
        self.assertEqual(result["success"], False, "User search should fail with mock configuration")
        
        # Test with search term
        response = requests.get(f"{BASE_URL}/ldaps/search-users?search=john&limit=10", headers=headers)
        self.assertEqual(response.status_code, 200, f"LDAPS user search with params failed: {response.text}")
        result = response.json()
        
        self.assertIn("success", result, "Missing success field in user search response")
        self.assertEqual(result["success"], False, "User search should fail with mock configuration")
        
        print(f"LDAPS user search completed: {result['message']}")
    
    def test_13_search_ldaps_users_regular_user(self):
        """Test GET /api/ldaps/search-users endpoint with regular user (should fail)"""
        print("\n=== Testing GET /api/ldaps/search-users (Regular User - Should Fail) ===")
        
        headers = {"Authorization": f"Bearer {LDAPSBackendTest.regular_token}"}
        response = requests.get(f"{BASE_URL}/ldaps/search-users", headers=headers)
        
        self.assertEqual(response.status_code, 403, "Regular user should not have access to user search")
        self.assertIn("Admin access required", response.text, "Should return admin access required error")
        
        print("Regular user correctly denied access to LDAPS user search")
    
    def test_14_get_ldaps_status_admin(self):
        """Test GET /api/ldaps/status endpoint"""
        print("\n=== Testing GET /api/ldaps/status (Admin Access) ===")
        
        headers = {"Authorization": f"Bearer {LDAPSBackendTest.admin_token}"}
        response = requests.get(f"{BASE_URL}/ldaps/status", headers=headers)
        
        self.assertEqual(response.status_code, 200, f"LDAPS status retrieval failed: {response.text}")
        status = response.json()
        
        # Verify status structure
        expected_fields = ["enabled", "configured", "server", "domain", "port"]
        for field in expected_fields:
            self.assertIn(field, status, f"Missing field '{field}' in LDAPS status")
        
        # Verify status values
        self.assertIsInstance(status["enabled"], bool, "enabled should be boolean")
        self.assertIsInstance(status["configured"], bool, "configured should be boolean")
        self.assertEqual(status["port"], 636, "Port should be 636")
        
        # Since we updated config in previous test, should be configured
        if status["server"] and status["domain"]:
            self.assertTrue(status["configured"], "Should be configured if server and domain are set")
        
        print(f"LDAPS status retrieved successfully")
        print(f"Enabled: {status['enabled']}")
        print(f"Configured: {status['configured']}")
        print(f"Server: {status['server']}")
        print(f"Domain: {status['domain']}")
    
    def test_15_get_ldaps_status_regular_user(self):
        """Test GET /api/ldaps/status endpoint with regular user (should fail)"""
        print("\n=== Testing GET /api/ldaps/status (Regular User - Should Fail) ===")
        
        headers = {"Authorization": f"Bearer {LDAPSBackendTest.regular_token}"}
        response = requests.get(f"{BASE_URL}/ldaps/status", headers=headers)
        
        self.assertEqual(response.status_code, 403, "Regular user should not have access to LDAPS status")
        self.assertIn("Admin access required", response.text, "Should return admin access required error")
        
        print("Regular user correctly denied access to LDAPS status")
    
    def test_16_ldaps_login_endpoint(self):
        """Test POST /api/auth/ldaps-login endpoint"""
        print("\n=== Testing POST /api/auth/ldaps-login ===")
        
        # Test LDAPS login with mock credentials
        ldaps_credentials = {
            "email": "testuser",  # Using email field as per UserLogin model
            "password": "testpassword"
        }
        
        response = requests.post(f"{BASE_URL}/auth/ldaps-login", json=ldaps_credentials)
        
        # Since no real LDAPS server is configured, expect authentication failure
        self.assertEqual(response.status_code, 401, "LDAPS login should fail with mock configuration")
        
        # Verify appropriate error message
        expected_errors = [
            "LDAPS authentication is disabled",
            "Authentication failed",
            "Invalid credentials"
        ]
        
        message_contains_expected = any(error in response.text for error in expected_errors)
        self.assertTrue(message_contains_expected, f"Unexpected error message: {response.text}")
        
        print(f"LDAPS login test completed with expected failure: {response.text}")
    
    def test_17_ldaps_models_validation(self):
        """Test LDAPS model validation through API endpoints"""
        print("\n=== Testing LDAPS Models Validation ===")
        
        headers = {"Authorization": f"Bearer {LDAPSBackendTest.admin_token}"}
        
        # Test LDAPSConfigUpdate model validation
        print("Testing LDAPSConfigUpdate model validation...")
        
        # Valid partial update
        valid_update = {
            "enabled": True,
            "server": "valid.server.com",
            "port": 636
        }
        response = requests.put(f"{BASE_URL}/ldaps/config", json=valid_update, headers=headers)
        self.assertEqual(response.status_code, 200, f"Valid config update failed: {response.text}")
        
        # Test LDAPSTestRequest model validation
        print("Testing LDAPSTestRequest model validation...")
        
        # Valid test request
        valid_test = {
            "username": "testuser",
            "password": "testpass"
        }
        response = requests.post(f"{BASE_URL}/ldaps/test-auth", json=valid_test, headers=headers)
        self.assertEqual(response.status_code, 200, f"Valid auth test failed: {response.text}")
        
        # Invalid test request (missing fields)
        invalid_test = {
            "username": "testuser"
            # Missing password
        }
        response = requests.post(f"{BASE_URL}/ldaps/test-auth", json=invalid_test, headers=headers)
        self.assertNotEqual(response.status_code, 200, "Should reject request with missing password")
        
        print("LDAPS models validation completed successfully")
    
    def test_18_ldaps_service_error_handling(self):
        """Test LDAPS service error handling"""
        print("\n=== Testing LDAPS Service Error Handling ===")
        
        headers = {"Authorization": f"Bearer {LDAPSBackendTest.admin_token}"}
        
        # Test connection with incomplete configuration
        incomplete_config = {
            "enabled": True,
            "server": "test.server.com",
            # Missing required fields like domain, service_account, etc.
        }
        
        # Update config with incomplete data
        response = requests.put(f"{BASE_URL}/ldaps/config", json=incomplete_config, headers=headers)
        self.assertEqual(response.status_code, 200, "Config update should succeed")
        
        # Test connection with incomplete config
        response = requests.post(f"{BASE_URL}/ldaps/test-connection", headers=headers)
        self.assertEqual(response.status_code, 200, "Connection test should return graceful error")
        
        result = response.json()
        self.assertEqual(result["success"], False, "Connection should fail with incomplete config")
        self.assertIn("Missing required fields", result["message"], "Should indicate missing fields")
        
        print("LDAPS service error handling working correctly")
    
    def test_19_ldaps_configuration_persistence(self):
        """Test LDAPS configuration persistence in database"""
        print("\n=== Testing LDAPS Configuration Persistence ===")
        
        headers = {"Authorization": f"Bearer {LDAPSBackendTest.admin_token}"}
        
        # Set a unique configuration
        unique_config = {
            "enabled": True,
            "server": "persistence.test.com",
            "domain": "persistence.local",
            "service_account": "persist_user",
            "base_dn": "DC=persistence,DC=local"
        }
        
        # Update configuration
        response = requests.put(f"{BASE_URL}/ldaps/config", json=unique_config, headers=headers)
        self.assertEqual(response.status_code, 200, f"Config update failed: {response.text}")
        
        # Retrieve configuration to verify persistence
        response = requests.get(f"{BASE_URL}/ldaps/config", headers=headers)
        self.assertEqual(response.status_code, 200, f"Config retrieval failed: {response.text}")
        
        retrieved_config = response.json()
        
        # Verify persisted values
        self.assertEqual(retrieved_config["enabled"], unique_config["enabled"])
        self.assertEqual(retrieved_config["server"], unique_config["server"])
        self.assertEqual(retrieved_config["domain"], unique_config["domain"])
        self.assertEqual(retrieved_config["service_account"], unique_config["service_account"])
        self.assertEqual(retrieved_config["base_dn"], unique_config["base_dn"])
        
        # Verify timestamps are present
        self.assertIn("created_at", retrieved_config, "Missing created_at timestamp")
        self.assertIn("updated_at", retrieved_config, "Missing updated_at timestamp")
        
        print("LDAPS configuration persistence verified successfully")
    
    def test_20_ldaps_security_validation(self):
        """Test LDAPS security and input sanitization"""
        print("\n=== Testing LDAPS Security and Input Sanitization ===")
        
        headers = {"Authorization": f"Bearer {LDAPSBackendTest.admin_token}"}
        
        # Test with potentially malicious input
        malicious_config = {
            "server": "'; DROP TABLE users; --",
            "domain": "<script>alert('xss')</script>",
            "service_account": "admin'; DELETE FROM ldaps_config; --",
            "base_dn": "CN=<script>alert('xss')</script>"
        }
        
        # Update with malicious input
        response = requests.put(f"{BASE_URL}/ldaps/config", json=malicious_config, headers=headers)
        self.assertEqual(response.status_code, 200, "Config update should handle malicious input gracefully")
        
        # Retrieve config to verify input was sanitized/stored safely
        response = requests.get(f"{BASE_URL}/ldaps/config", headers=headers)
        self.assertEqual(response.status_code, 200, "Config retrieval should work after malicious input")
        
        config = response.json()
        
        # Verify the malicious input was stored (but should be handled safely by the system)
        # The key point is that the system doesn't crash and handles it gracefully
        self.assertIsInstance(config["server"], str, "Server should be stored as string")
        self.assertIsInstance(config["domain"], str, "Domain should be stored as string")
        
        print("LDAPS security validation completed - system handles malicious input gracefully")
    
    def test_21_ldaps_authentication_integration(self):
        """Test LDAPS authentication integration with user creation"""
        print("\n=== Testing LDAPS Authentication Integration ===")
        
        # Test LDAPS login endpoint behavior
        ldaps_login_data = {
            "email": "integration.test@company.com",
            "password": "testpassword123"
        }
        
        response = requests.post(f"{BASE_URL}/auth/ldaps-login", json=ldaps_login_data)
        
        # Since LDAPS is not actually configured, expect failure
        self.assertEqual(response.status_code, 401, "LDAPS login should fail without proper configuration")
        
        # Verify error handling
        error_response = response.json() if response.headers.get('content-type') == 'application/json' else {"detail": response.text}
        
        if "detail" in error_response:
            expected_errors = [
                "LDAPS authentication is disabled",
                "Authentication failed",
                "Connection failed"
            ]
            
            message_contains_expected = any(error in error_response["detail"] for error in expected_errors)
            self.assertTrue(message_contains_expected, f"Unexpected error: {error_response['detail']}")
        
        print("LDAPS authentication integration test completed with expected failure")
    
    def test_22_comprehensive_ldaps_workflow(self):
        """Test comprehensive LDAPS configuration workflow"""
        print("\n=== Testing Comprehensive LDAPS Workflow ===")
        
        headers = {"Authorization": f"Bearer {LDAPSBackendTest.admin_token}"}
        
        # Step 1: Check initial status
        response = requests.get(f"{BASE_URL}/ldaps/status", headers=headers)
        self.assertEqual(response.status_code, 200, "Status check should work")
        initial_status = response.json()
        print(f"Initial LDAPS status: {initial_status}")
        
        # Step 2: Configure LDAPS
        full_config = {
            "enabled": True,
            "server": "ldaps.workflow.test",
            "port": 636,
            "domain": "workflow.test",
            "service_account": "ldap_service",
            "service_password": "secure_password_123",
            "base_dn": "DC=workflow,DC=test",
            "user_dn": "OU=Users,DC=workflow,DC=test",
            "use_ssl": True,
            "validate_certificate": False,
            "connection_timeout": 20,
            "search_timeout": 60
        }
        
        response = requests.put(f"{BASE_URL}/ldaps/config", json=full_config, headers=headers)
        self.assertEqual(response.status_code, 200, f"Full config update failed: {response.text}")
        print("LDAPS configuration updated successfully")
        
        # Step 3: Verify configuration
        response = requests.get(f"{BASE_URL}/ldaps/config", headers=headers)
        self.assertEqual(response.status_code, 200, "Config retrieval should work")
        config = response.json()
        
        self.assertEqual(config["enabled"], True)
        self.assertEqual(config["server"], full_config["server"])
        self.assertEqual(config["domain"], full_config["domain"])
        print("LDAPS configuration verified")
        
        # Step 4: Check updated status
        response = requests.get(f"{BASE_URL}/ldaps/status", headers=headers)
        self.assertEqual(response.status_code, 200, "Status check should work")
        updated_status = response.json()
        
        self.assertTrue(updated_status["configured"], "Should be configured after full setup")
        self.assertEqual(updated_status["server"], full_config["server"])
        self.assertEqual(updated_status["domain"], full_config["domain"])
        print("LDAPS status updated correctly")
        
        # Step 5: Test connection (will fail but should handle gracefully)
        response = requests.post(f"{BASE_URL}/ldaps/test-connection", headers=headers)
        self.assertEqual(response.status_code, 200, "Connection test should return response")
        
        connection_result = response.json()
        self.assertIn("success", connection_result)
        self.assertIn("message", connection_result)
        print(f"Connection test result: {connection_result['message']}")
        
        # Step 6: Test authentication (will fail but should handle gracefully)
        auth_test = {
            "username": "testuser",
            "password": "testpass"
        }
        
        response = requests.post(f"{BASE_URL}/ldaps/test-auth", json=auth_test, headers=headers)
        self.assertEqual(response.status_code, 200, "Auth test should return response")
        
        auth_result = response.json()
        self.assertIn("success", auth_result)
        self.assertIn("message", auth_result)
        print(f"Auth test result: {auth_result['message']}")
        
        # Step 7: Test user search (will fail but should handle gracefully)
        response = requests.get(f"{BASE_URL}/ldaps/search-users?search=test&limit=5", headers=headers)
        self.assertEqual(response.status_code, 200, "User search should return response")
        
        search_result = response.json()
        self.assertIn("success", search_result)
        self.assertIn("message", search_result)
        print(f"User search result: {search_result['message']}")
        
        print("Comprehensive LDAPS workflow test completed successfully")

if __name__ == '__main__':
    # Run the tests
    unittest.main(verbosity=2)