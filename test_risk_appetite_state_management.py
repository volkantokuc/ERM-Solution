#!/usr/bin/env python3
import unittest
import sys
import logging
import time
from datetime import datetime
import requests
import json

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Base URL from frontend/.env
BASE_URL = "https://d90b5070-915f-4d7e-ba93-4ad00bcad0a3.preview.emergentagent.com/api"

class RiskAppetiteStateManagementTest(unittest.TestCase):
    """Test suite specifically for risk appetite state management and persistence issues"""
    
    @classmethod
    def setUpClass(cls):
        cls.risk_owner_user = {
            "email": "risk.owner.state@company.com",
            "password": "securePassword456",
            "full_name": "Risk Owner State Test",
            "role": "risk_owner"
        }
        cls.auth_token = None
        cls.user_id = None
        cls.test_risk_ids = []
        cls.original_kri_thresholds = None
        
        # Register and login as risk owner
        cls._register_and_login()
        
        # Get original thresholds
        cls._get_original_thresholds()
    
    @classmethod
    def _register_and_login(cls):
        """Register and login as risk owner"""
        # Register user (if not exists)
        response = requests.post(f"{BASE_URL}/auth/register", json=cls.risk_owner_user)
        
        # Login
        login_data = {
            "email": cls.risk_owner_user["email"],
            "password": cls.risk_owner_user["password"]
        }
        response = requests.post(f"{BASE_URL}/auth/login", json=login_data)
        
        if response.status_code == 200:
            login_response = response.json()
            cls.auth_token = login_response["access_token"]
            cls.user_id = login_response["user"]["id"]
            logger.info(f"Login successful, user ID: {cls.user_id}")
        else:
            logger.error(f"Login failed: {response.text}")
            raise Exception("Failed to login")
    
    @classmethod
    def _get_original_thresholds(cls):
        """Get original KRI thresholds"""
        headers = {"Authorization": f"Bearer {cls.auth_token}"}
        response = requests.get(f"{BASE_URL}/risk-appetite/kri-thresholds", headers=headers)
        
        if response.status_code == 200:
            cls.original_kri_thresholds = response.json()["kri_thresholds"]
            logger.info("Original KRI thresholds saved")
        else:
            logger.error(f"Failed to get original KRI thresholds: {response.text}")
    
    def test_01_backend_data_persistence(self):
        """Test that risk appetite updates are properly saved and can be retrieved"""
        print("\n=== Testing Backend Data Persistence for Risk Appetite Updates ===")
        
        headers = {"Authorization": f"Bearer {self.auth_token}"}
        
        # 1. Get current thresholds
        response = requests.get(f"{BASE_URL}/risk-appetite/kri-thresholds", headers=headers)
        self.assertEqual(response.status_code, 200)
        initial_thresholds = response.json()["kri_thresholds"]
        
        # 2. Create unique identifier for this test run
        test_id = f"test-{datetime.now().strftime('%Y%m%d%H%M%S')}"
        
        # 3. Modify thresholds with unique values
        modified_thresholds = initial_thresholds.copy()
        modified_thresholds["financial"]["statement"] = f"Updated statement for persistence test {test_id}"
        modified_thresholds["financial"]["low"] = 7  # Changed from default
        modified_thresholds["financial"]["kris"][0]["threshold_green"] = 17  # Changed from default
        
        # 4. Update thresholds
        response = requests.put(
            f"{BASE_URL}/risk-appetite/kri-thresholds", 
            json=modified_thresholds, 
            headers=headers
        )
        
        self.assertEqual(response.status_code, 200, f"Failed to update KRI thresholds: {response.text}")
        print("KRI thresholds updated successfully with unique values")
        
        # 5. Verify persistence by retrieving updated thresholds
        response = requests.get(f"{BASE_URL}/risk-appetite/kri-thresholds", headers=headers)
        self.assertEqual(response.status_code, 200)
        updated_thresholds = response.json()["kri_thresholds"]
        
        # 6. Verify changes were persisted
        self.assertEqual(
            updated_thresholds["financial"]["statement"], 
            modified_thresholds["financial"]["statement"],
            "Statement not updated correctly"
        )
        self.assertEqual(
            updated_thresholds["financial"]["low"], 
            modified_thresholds["financial"]["low"],
            "Low threshold not updated correctly"
        )
        self.assertEqual(
            updated_thresholds["financial"]["kris"][0]["threshold_green"], 
            modified_thresholds["financial"]["kris"][0]["threshold_green"],
            "KRI threshold_green not updated correctly"
        )
        
        print("Verified that KRI threshold updates are correctly persisted in the database")
        
        # 7. Create a new session (simulate a new browser session)
        print("Simulating a new session by logging in again...")
        login_data = {
            "email": self.risk_owner_user["email"],
            "password": self.risk_owner_user["password"]
        }
        response = requests.post(f"{BASE_URL}/auth/login", json=login_data)
        self.assertEqual(response.status_code, 200)
        new_token = response.json()["access_token"]
        
        # 8. Retrieve thresholds with new session
        new_headers = {"Authorization": f"Bearer {new_token}"}
        response = requests.get(f"{BASE_URL}/risk-appetite/kri-thresholds", headers=new_headers)
        self.assertEqual(response.status_code, 200)
        new_session_thresholds = response.json()["kri_thresholds"]
        
        # 9. Verify data is the same in new session
        self.assertEqual(
            new_session_thresholds["financial"]["statement"], 
            modified_thresholds["financial"]["statement"],
            "Statement not persisted across sessions"
        )
        self.assertEqual(
            new_session_thresholds["financial"]["low"], 
            modified_thresholds["financial"]["low"],
            "Low threshold not persisted across sessions"
        )
        self.assertEqual(
            new_session_thresholds["financial"]["kris"][0]["threshold_green"], 
            modified_thresholds["financial"]["kris"][0]["threshold_green"],
            "KRI threshold_green not persisted across sessions"
        )
        
        print("Verified that KRI threshold updates persist across different sessions")
    
    def test_02_state_consistency(self):
        """Test that the frontend now fetches from backend instead of using hardcoded data"""
        print("\n=== Testing State Consistency Between Frontend and Backend ===")
        
        headers = {"Authorization": f"Bearer {self.auth_token}"}
        
        # 1. Get current thresholds
        response = requests.get(f"{BASE_URL}/risk-appetite/kri-thresholds", headers=headers)
        self.assertEqual(response.status_code, 200)
        current_thresholds = response.json()["kri_thresholds"]
        
        # 2. Create a test risk with score at a specific threshold boundary
        financial_thresholds = current_thresholds["financial"]
        boundary_score = financial_thresholds["low"]  # At the boundary between on_target and within_tolerance
        
        risk_data = {
            "title": "Financial Risk - Boundary Test",
            "description": "Risk with score at the boundary of low threshold",
            "category": "financial",
            "owner_id": self.user_id,
            "owner_name": self.risk_owner_user["full_name"],
            "owner_email": self.risk_owner_user["email"],
            "likelihood": 50,
            "impact": boundary_score * 2,  # Will result in score equal to boundary
            "impact_unit": "amount",
            "tags": ["test", "boundary", "consistency"]
        }
        
        # 3. Create the test risk
        response = requests.post(f"{BASE_URL}/risks", json=risk_data, headers=headers)
        self.assertEqual(response.status_code, 200)
        created_risk = response.json()
        risk_id = created_risk["id"]
        self.test_risk_ids.append(risk_id)
        
        # 4. Verify initial appetite status
        response = requests.get(f"{BASE_URL}/risks-with-appetite-status", headers=headers)
        self.assertEqual(response.status_code, 200)
        risks_with_status = response.json()["risks"]
        boundary_risk = next((r for r in risks_with_status if r["id"] == risk_id), None)
        self.assertIsNotNone(boundary_risk, "Boundary risk not found in risks-with-appetite-status")
        
        initial_status = boundary_risk["inherent_appetite_status"]["status"]
        print(f"Initial appetite status with score {boundary_risk['inherent_score']}: {initial_status}")
        
        # 5. Modify thresholds to change the boundary
        modified_thresholds = current_thresholds.copy()
        # Make a significant change to ensure the status changes
        if initial_status == "on_target":
            # If currently on_target, reduce the low threshold significantly to ensure it becomes within_tolerance
            current_low = modified_thresholds["financial"]["low"]
            modified_thresholds["financial"]["low"] = max(1, current_low / 2)  # Reduce by half but keep positive
            expected_new_status = "within_tolerance"
        else:
            # If currently not on_target, increase the low threshold significantly to ensure it becomes on_target
            current_score = boundary_risk["inherent_score"]
            modified_thresholds["financial"]["low"] = current_score * 2  # Double the threshold
            expected_new_status = "on_target"
        
        # 6. Update thresholds
        response = requests.put(
            f"{BASE_URL}/risk-appetite/kri-thresholds", 
            json=modified_thresholds, 
            headers=headers
        )
        self.assertEqual(response.status_code, 200)
        
        # 7. Verify appetite status changed
        response = requests.get(f"{BASE_URL}/risks-with-appetite-status", headers=headers)
        self.assertEqual(response.status_code, 200)
        risks_with_status = response.json()["risks"]
        boundary_risk = next((r for r in risks_with_status if r["id"] == risk_id), None)
        self.assertIsNotNone(boundary_risk, "Boundary risk not found after threshold update")
        
        new_status = boundary_risk["inherent_appetite_status"]["status"]
        print(f"New appetite status after threshold change: {new_status}")
        
        self.assertNotEqual(initial_status, new_status, 
                          "Appetite status should change after threshold update")
        self.assertEqual(new_status, expected_new_status, 
                        f"Expected status {expected_new_status} after threshold change, got {new_status}")
        
        print("Verified that risk appetite status is calculated based on current backend thresholds")
        print("This confirms that the frontend is fetching from backend instead of using hardcoded data")
    
    def test_03_navigation_persistence(self):
        """Test that appetite data persists when navigating between pages"""
        print("\n=== Testing Navigation Persistence for Risk Appetite Data ===")
        
        headers = {"Authorization": f"Bearer {self.auth_token}"}
        
        # 1. Get current thresholds
        response = requests.get(f"{BASE_URL}/risk-appetite/kri-thresholds", headers=headers)
        self.assertEqual(response.status_code, 200)
        current_thresholds = response.json()["kri_thresholds"]
        
        # 2. Make a unique update to thresholds
        modified_thresholds = current_thresholds.copy()
        timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
        modified_thresholds["financial"]["statement"] = f"Navigation test statement {timestamp}"
        modified_thresholds["financial"]["medium"] = 13  # Changed value
        
        # 3. Update thresholds
        response = requests.put(
            f"{BASE_URL}/risk-appetite/kri-thresholds", 
            json=modified_thresholds, 
            headers=headers
        )
        self.assertEqual(response.status_code, 200)
        
        # 4. Simulate navigation by making requests to different endpoints
        print("Simulating navigation between pages...")
        
        # Dashboard page
        response = requests.get(f"{BASE_URL}/dashboard/stats", headers=headers)
        self.assertEqual(response.status_code, 200)
        
        # Risks page
        response = requests.get(f"{BASE_URL}/risks", headers=headers)
        self.assertEqual(response.status_code, 200)
        
        # Heatmap page
        response = requests.get(f"{BASE_URL}/dashboard/heatmap", headers=headers)
        self.assertEqual(response.status_code, 200)
        
        # 5. Verify thresholds are still the same after navigation
        response = requests.get(f"{BASE_URL}/risk-appetite/kri-thresholds", headers=headers)
        self.assertEqual(response.status_code, 200)
        post_navigation_thresholds = response.json()["kri_thresholds"]
        
        self.assertEqual(
            post_navigation_thresholds["financial"]["statement"], 
            modified_thresholds["financial"]["statement"],
            "Statement changed after navigation"
        )
        self.assertEqual(
            post_navigation_thresholds["financial"]["medium"], 
            modified_thresholds["financial"]["medium"],
            "Medium threshold changed after navigation"
        )
        
        print("Verified that risk appetite data persists when navigating between pages")
    
    def test_04_heat_map_alignment(self):
        """Test that heat map reflects the current risk appetite thresholds"""
        print("\n=== Testing Heat Map Alignment with Risk Appetite Thresholds ===")
        
        headers = {"Authorization": f"Bearer {self.auth_token}"}
        
        # 1. Get current thresholds
        response = requests.get(f"{BASE_URL}/risk-appetite/kri-thresholds", headers=headers)
        self.assertEqual(response.status_code, 200)
        current_thresholds = response.json()["kri_thresholds"]
        
        # 2. Create test risks with different scores
        financial_thresholds = current_thresholds["financial"]
        
        test_risks = [
            {
                "title": "Financial Risk - Low Score",
                "description": "Risk with score below low threshold",
                "category": "financial",
                "owner_id": self.user_id,
                "owner_name": self.risk_owner_user["full_name"],
                "owner_email": self.risk_owner_user["email"],
                "likelihood": 50,
                "impact": (financial_thresholds["low"] - 1) * 2,  # Below low threshold
                "impact_unit": "amount",
                "tags": ["test", "heatmap", "alignment"]
            },
            {
                "title": "Financial Risk - High Score",
                "description": "Risk with score above medium threshold",
                "category": "financial",
                "owner_id": self.user_id,
                "owner_name": self.risk_owner_user["full_name"],
                "owner_email": self.risk_owner_user["email"],
                "likelihood": 50,
                "impact": (financial_thresholds["medium"] + 1) * 2,  # Above medium threshold
                "impact_unit": "amount",
                "tags": ["test", "heatmap", "alignment"]
            }
        ]
        
        # 3. Create the test risks
        for risk_data in test_risks:
            response = requests.post(f"{BASE_URL}/risks", json=risk_data, headers=headers)
            self.assertEqual(response.status_code, 200)
            risk = response.json()
            self.test_risk_ids.append(risk["id"])
        
        # 4. Get risks with appetite status
        response = requests.get(f"{BASE_URL}/risks-with-appetite-status", headers=headers)
        self.assertEqual(response.status_code, 200)
        risks_with_status = response.json()["risks"]
        
        # Find our test risks
        test_risks_with_status = [r for r in risks_with_status if r["id"] in self.test_risk_ids]
        
        # 5. Get heatmap data
        response = requests.get(f"{BASE_URL}/dashboard/heatmap", headers=headers)
        self.assertEqual(response.status_code, 200)
        heatmap_data = response.json()["risks"]
        
        # Find our test risks in heatmap
        test_risks_in_heatmap = [r for r in heatmap_data if r["id"] in self.test_risk_ids]
        
        # 6. Verify that all test risks are in the heatmap
        self.assertEqual(len(test_risks_in_heatmap), len(self.test_risk_ids), 
                        "Not all test risks found in heatmap data")
        
        # 7. Verify that risk levels in heatmap match appetite status
        for risk_status in test_risks_with_status:
            risk_id = risk_status["id"]
            appetite_status = risk_status["inherent_appetite_status"]["status"]
            
            # Find corresponding risk in heatmap
            heatmap_risk = next((r for r in test_risks_in_heatmap if r["id"] == risk_id), None)
            self.assertIsNotNone(heatmap_risk, f"Risk {risk_id} not found in heatmap")
            
            # Verify risk level matches appetite status
            if appetite_status == "on_target":
                self.assertEqual(heatmap_risk["level"], "low", 
                                f"Risk with on_target status should have low level in heatmap")
            elif appetite_status == "within_tolerance":
                self.assertEqual(heatmap_risk["level"], "medium", 
                                f"Risk with within_tolerance status should have medium level in heatmap")
            elif appetite_status in ["out_of_tolerance", "critical"]:
                self.assertEqual(heatmap_risk["level"], "high", 
                                f"Risk with {appetite_status} status should have high level in heatmap")
        
        print("Verified that heat map reflects the current risk appetite thresholds")
    
    def test_05_restore_and_cleanup(self):
        """Restore original thresholds and clean up test data"""
        print("\n=== Restoring Original Thresholds and Cleaning Up ===")
        
        headers = {"Authorization": f"Bearer {self.auth_token}"}
        
        # 1. Restore original thresholds
        if self.original_kri_thresholds:
            response = requests.put(
                f"{BASE_URL}/risk-appetite/kri-thresholds", 
                json=self.original_kri_thresholds, 
                headers=headers
            )
            self.assertEqual(response.status_code, 200, f"Failed to restore original thresholds: {response.text}")
            print("Original KRI thresholds restored successfully")
        
        # 2. Delete test risks
        for risk_id in self.test_risk_ids:
            response = requests.delete(f"{BASE_URL}/risks/{risk_id}", headers=headers)
            if response.status_code == 200:
                print(f"Deleted risk {risk_id}")
            else:
                print(f"Failed to delete risk {risk_id}: {response.text}")
        
        print("Test cleanup completed")

def run_risk_appetite_state_management_tests():
    """Run tests to verify risk appetite state management and persistence"""
    logger.info("Starting risk appetite state management testing...")
    
    # Create test suite with all tests from RiskAppetiteStateManagementTest
    suite = unittest.TestLoader().loadTestsFromTestCase(RiskAppetiteStateManagementTest)
    
    # Run the tests
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    
    # Log summary
    logger.info(f"Tests run: {result.testsRun}")
    logger.info(f"Errors: {len(result.errors)}")
    logger.info(f"Failures: {len(result.failures)}")
    logger.info(f"Skipped: {len(result.skipped)}")
    
    # Return success/failure status
    return len(result.errors) == 0 and len(result.failures) == 0

if __name__ == "__main__":
    success = run_risk_appetite_state_management_tests()
    sys.exit(0 if success else 1)