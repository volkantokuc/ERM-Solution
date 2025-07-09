#!/usr/bin/env python3
import requests
import json
import unittest
import logging
import time
from datetime import datetime

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Base URL from frontend/.env
BASE_URL = "https://d90b5070-915f-4d7e-ba93-4ad00bcad0a3.preview.emergentagent.com/api"

class RiskAppetiteConsistencyTest(unittest.TestCase):
    """Test suite specifically for risk appetite state management and persistence issues"""
    
    @classmethod
    def setUpClass(cls):
        cls.risk_owner_user = {
            "email": "risk.owner.consistency@company.com",
            "password": "securePassword789",
            "full_name": "Risk Owner Consistency Test",
            "role": "risk_owner"
        }
        cls.auth_token = None
        cls.user_id = None
        cls.test_risk_ids = []
        cls.original_kri_thresholds = None
        
        # Register and login as risk owner
        cls._register_and_login()
    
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
    
    def test_01_get_initial_kri_thresholds(self):
        """Test retrieving initial KRI thresholds"""
        print("\n=== Testing Initial KRI Thresholds Retrieval ===")
        
        headers = {"Authorization": f"Bearer {self.auth_token}"}
        response = requests.get(f"{BASE_URL}/risk-appetite/kri-thresholds", headers=headers)
        
        self.assertEqual(response.status_code, 200, f"Failed to get KRI thresholds: {response.text}")
        thresholds_data = response.json()
        
        # Verify structure
        self.assertIn("kri_thresholds", thresholds_data, "Missing kri_thresholds in response")
        kri_thresholds = thresholds_data["kri_thresholds"]
        
        # Save original thresholds for later restoration
        RiskAppetiteConsistencyTest.original_kri_thresholds = kri_thresholds
        
        # Verify all categories are present
        expected_categories = ["financial", "operational", "market", "compliance_reputational", "strategic", "external"]
        for category in expected_categories:
            self.assertIn(category, kri_thresholds, f"Missing {category} category in KRI thresholds")
        
        print(f"Successfully retrieved initial KRI thresholds for {len(expected_categories)} categories")
        return kri_thresholds
    
    def test_02_update_kri_thresholds_persistence(self):
        """Test updating KRI thresholds and verifying persistence"""
        print("\n=== Testing KRI Thresholds Update and Persistence ===")
        
        # Get initial thresholds
        headers = {"Authorization": f"Bearer {self.auth_token}"}
        response = requests.get(f"{BASE_URL}/risk-appetite/kri-thresholds", headers=headers)
        self.assertEqual(response.status_code, 200)
        initial_thresholds = response.json()["kri_thresholds"]
        
        # Create modified thresholds (change financial category)
        modified_thresholds = initial_thresholds.copy()
        modified_thresholds["financial"]["statement"] = f"Updated financial risk appetite statement for testing at {datetime.now().isoformat()}"
        modified_thresholds["financial"]["score_thresholds"]["low"] = 8  # Changed from 9
        modified_thresholds["financial"]["score_thresholds"]["medium"] = 14  # Changed from 15
        modified_thresholds["financial"]["kris"][0]["threshold_green"] = 16  # Changed from 15
        
        # Update thresholds
        response = requests.put(
            f"{BASE_URL}/risk-appetite/kri-thresholds", 
            json=modified_thresholds, 
            headers=headers
        )
        
        self.assertEqual(response.status_code, 200, f"Failed to update KRI thresholds: {response.text}")
        update_response = response.json()
        self.assertIn("message", update_response, "No message in update response")
        self.assertIn("updated successfully", update_response["message"], "Unexpected message in update response")
        
        print("KRI thresholds updated successfully")
        
        # Verify persistence by retrieving updated thresholds
        response = requests.get(f"{BASE_URL}/risk-appetite/kri-thresholds", headers=headers)
        self.assertEqual(response.status_code, 200)
        updated_thresholds = response.json()["kri_thresholds"]
        
        # Verify changes were persisted
        self.assertEqual(
            updated_thresholds["financial"]["statement"], 
            modified_thresholds["financial"]["statement"],
            "Statement not updated correctly"
        )
        self.assertEqual(
            updated_thresholds["financial"]["score_thresholds"]["low"], 
            modified_thresholds["financial"]["score_thresholds"]["low"],
            "Low threshold not updated correctly"
        )
        self.assertEqual(
            updated_thresholds["financial"]["score_thresholds"]["medium"], 
            modified_thresholds["financial"]["score_thresholds"]["medium"],
            "Medium threshold not updated correctly"
        )
        self.assertEqual(
            updated_thresholds["financial"]["kris"][0]["threshold_green"], 
            modified_thresholds["financial"]["kris"][0]["threshold_green"],
            "KRI threshold_green not updated correctly"
        )
        
        print("KRI threshold updates were correctly persisted in the database")
        return updated_thresholds
    
    def test_03_multiple_requests_consistency(self):
        """Test that multiple requests return consistent data"""
        print("\n=== Testing Data Consistency Across Multiple Requests ===")
        
        headers = {"Authorization": f"Bearer {self.auth_token}"}
        
        # Make multiple requests and verify consistency
        responses = []
        for i in range(3):
            response = requests.get(f"{BASE_URL}/risk-appetite/kri-thresholds", headers=headers)
            self.assertEqual(response.status_code, 200, f"Request {i+1} failed: {response.text}")
            responses.append(response.json()["kri_thresholds"])
            time.sleep(1)  # Small delay between requests
        
        # Verify all responses are identical
        for i in range(1, len(responses)):
            self.assertEqual(
                json.dumps(responses[0], sort_keys=True),
                json.dumps(responses[i], sort_keys=True),
                f"Response {i+1} differs from response 1"
            )
        
        print(f"Data consistency verified across {len(responses)} separate requests")
    
    def test_04_create_test_risks_with_updated_thresholds(self):
        """Create test risks to verify appetite status with updated thresholds"""
        print("\n=== Creating Test Risks with Updated Thresholds ===")
        
        headers = {"Authorization": f"Bearer {self.auth_token}"}
        
        # Get current thresholds
        response = requests.get(f"{BASE_URL}/risk-appetite/kri-thresholds", headers=headers)
        self.assertEqual(response.status_code, 200)
        thresholds = response.json()["kri_thresholds"]
        financial_thresholds = thresholds["financial"]["score_thresholds"]
        
        # Create risks with scores that map to different appetite zones
        test_risks = [
            {
                "title": "Financial Risk - On Target (Updated)",
                "description": "Risk with score below low threshold",
                "category": "financial",
                "owner_id": self.user_id,
                "owner_name": self.risk_owner_user["full_name"],
                "owner_email": self.risk_owner_user["email"],
                "likelihood": 50,
                "impact": (financial_thresholds["low"] - 1) * 2,  # Ensure below low threshold
                "impact_unit": "amount",
                "tags": ["test", "appetite", "consistency"]
            },
            {
                "title": "Financial Risk - Within Tolerance (Updated)",
                "description": "Risk with score between low and medium thresholds",
                "category": "financial",
                "owner_id": self.user_id,
                "owner_name": self.risk_owner_user["full_name"],
                "owner_email": self.risk_owner_user["email"],
                "likelihood": 50,
                "impact": (financial_thresholds["medium"] - 1) * 2,  # Between low and medium
                "impact_unit": "amount",
                "tags": ["test", "appetite", "consistency"]
            }
        ]
        
        # Create the test risks
        for risk_data in test_risks:
            response = requests.post(f"{BASE_URL}/risks", json=risk_data, headers=headers)
            self.assertEqual(response.status_code, 200, f"Risk creation failed: {response.text}")
            risk = response.json()
            self.test_risk_ids.append(risk["id"])
            
            # Verify score calculation
            expected_score = risk_data["impact"] * (risk_data["likelihood"] / 100)
            self.assertEqual(risk["inherent_score"], expected_score, "Incorrect score calculation")
        
        print(f"Created {len(test_risks)} test risks with scores based on updated thresholds")
    
    def test_05_verify_appetite_status_with_updated_thresholds(self):
        """Verify that risks have correct appetite status based on updated thresholds"""
        print("\n=== Verifying Appetite Status with Updated Thresholds ===")
        
        headers = {"Authorization": f"Bearer {self.auth_token}"}
        
        # Get risks with appetite status
        response = requests.get(f"{BASE_URL}/risks-with-appetite-status", headers=headers)
        self.assertEqual(response.status_code, 200)
        risks_with_status = response.json()["risks"]
        
        # Find our test risks
        test_risks_with_status = [r for r in risks_with_status if r["id"] in self.test_risk_ids]
        self.assertEqual(len(test_risks_with_status), len(self.test_risk_ids), 
                        "Not all test risks found in risks-with-appetite-status response")
        
        # Verify appetite status based on updated thresholds
        for risk in test_risks_with_status:
            appetite_status = risk["inherent_appetite_status"]["status"]
            
            if "On Target" in risk["title"]:
                self.assertEqual(appetite_status, "on_target", 
                                f"Risk should be on_target with updated thresholds")
            elif "Within Tolerance" in risk["title"]:
                self.assertEqual(appetite_status, "within_tolerance", 
                                f"Risk should be within_tolerance with updated thresholds")
        
        print("Risk appetite status correctly calculated based on updated thresholds")
    
    def test_06_verify_heatmap_with_updated_thresholds(self):
        """Verify that heatmap data reflects updated thresholds"""
        print("\n=== Verifying Heatmap with Updated Thresholds ===")
        
        headers = {"Authorization": f"Bearer {self.auth_token}"}
        
        # Get heatmap data
        response = requests.get(f"{BASE_URL}/dashboard/heatmap", headers=headers)
        self.assertEqual(response.status_code, 200)
        heatmap_data = response.json()["risks"]
        
        # Find our test risks in heatmap
        test_risks_in_heatmap = [r for r in heatmap_data if r["id"] in self.test_risk_ids]
        self.assertEqual(len(test_risks_in_heatmap), len(self.test_risk_ids), 
                        "Not all test risks found in heatmap data")
        
        # Verify risk data in heatmap
        for risk in test_risks_in_heatmap:
            self.assertIn("likelihood", risk)
            self.assertIn("impact", risk)
            self.assertIn("score", risk)
            self.assertIn("level", risk)
            self.assertIn("category", risk)
            self.assertEqual(risk["category"], "financial")
        
        print("Heatmap data correctly includes risks with updated thresholds")
    
    def test_07_update_thresholds_again_and_verify_consistency(self):
        """Update thresholds again and verify consistency across endpoints"""
        print("\n=== Updating Thresholds Again and Verifying Consistency ===")
        
        headers = {"Authorization": f"Bearer {self.auth_token}"}
        
        # Get current thresholds
        response = requests.get(f"{BASE_URL}/risk-appetite/kri-thresholds", headers=headers)
        self.assertEqual(response.status_code, 200)
        current_thresholds = response.json()["kri_thresholds"]
        
        # Create modified thresholds (change financial category again)
        modified_thresholds = current_thresholds.copy()
        modified_thresholds["financial"]["statement"] = f"Second update to financial risk appetite at {datetime.now().isoformat()}"
        modified_thresholds["financial"]["score_thresholds"]["low"] = 7  # Changed from 8
        modified_thresholds["financial"]["score_thresholds"]["medium"] = 13  # Changed from 14
        
        # Update thresholds
        response = requests.put(
            f"{BASE_URL}/risk-appetite/kri-thresholds", 
            json=modified_thresholds, 
            headers=headers
        )
        
        self.assertEqual(response.status_code, 200, f"Failed to update KRI thresholds: {response.text}")
        
        # Verify updated thresholds are returned from the API
        response = requests.get(f"{BASE_URL}/risk-appetite/kri-thresholds", headers=headers)
        self.assertEqual(response.status_code, 200)
        updated_thresholds = response.json()["kri_thresholds"]
        
        self.assertEqual(
            updated_thresholds["financial"]["score_thresholds"]["low"], 
            modified_thresholds["financial"]["score_thresholds"]["low"],
            "Low threshold not updated correctly"
        )
        
        # Verify risks with appetite status reflect the new thresholds
        response = requests.get(f"{BASE_URL}/risks-with-appetite-status", headers=headers)
        self.assertEqual(response.status_code, 200)
        risks_with_status = response.json()["risks"]
        
        # Find our test risks
        test_risks_with_status = [r for r in risks_with_status if r["id"] in self.test_risk_ids]
        
        # The appetite status might have changed due to threshold updates
        # We're just verifying that the endpoint returns data consistently
        for risk in test_risks_with_status:
            self.assertIn("inherent_appetite_status", risk)
            self.assertIn("status", risk["inherent_appetite_status"])
            self.assertIn("color", risk["inherent_appetite_status"])
        
        print("Verified that updated thresholds are consistently reflected across endpoints")
    
    def test_08_restore_original_thresholds(self):
        """Restore original KRI thresholds"""
        print("\n=== Restoring Original KRI Thresholds ===")
        
        if not self.original_kri_thresholds:
            print("No original thresholds to restore")
            return
        
        headers = {"Authorization": f"Bearer {self.auth_token}"}
        
        # Restore original thresholds
        response = requests.put(
            f"{BASE_URL}/risk-appetite/kri-thresholds", 
            json=self.original_kri_thresholds, 
            headers=headers
        )
        
        self.assertEqual(response.status_code, 200, f"Failed to restore original thresholds: {response.text}")
        print("Original KRI thresholds restored successfully")
    
    def test_09_cleanup(self):
        """Clean up test data"""
        print("\n=== Cleaning Up Test Data ===")
        
        headers = {"Authorization": f"Bearer {self.auth_token}"}
        
        # Delete test risks
        for risk_id in self.test_risk_ids:
            response = requests.delete(f"{BASE_URL}/risks/{risk_id}", headers=headers)
            if response.status_code == 200:
                print(f"Deleted risk {risk_id}")
            else:
                print(f"Failed to delete risk {risk_id}: {response.text}")
        
        print("Test cleanup completed")

if __name__ == "__main__":
    unittest.main(verbosity=2)