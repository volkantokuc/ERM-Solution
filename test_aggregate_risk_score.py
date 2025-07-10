import requests
import json
import unittest
import logging

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Base URL from frontend/.env
BASE_URL = "https://3ad7b7a4-c6c3-429c-bc9f-b327347e018e.preview.emergentagent.com/api"

class TestAggregateRiskScore(unittest.TestCase):
    """Test the updated aggregate risk score functionality"""
    
    def setUp(self):
        """Set up test environment"""
        # Login credentials
        self.login_data = {
            "email": "test@admin.com",
            "password": "password123"
        }
        
        # Login and get token
        response = requests.post(f"{BASE_URL}/auth/login", json=self.login_data)
        self.assertEqual(response.status_code, 200, f"Login failed: {response.text}")
        login_response = response.json()
        self.token = login_response["access_token"]
        self.user_id = login_response["user"]["id"]
        self.headers = {"Authorization": f"Bearer {self.token}"}
        
        # List to track created risk IDs for cleanup
        self.risk_ids = []
    
    def tearDown(self):
        """Clean up after tests"""
        # Delete all risks created during the test
        for risk_id in self.risk_ids:
            try:
                requests.delete(f"{BASE_URL}/risks/{risk_id}", headers=self.headers)
                print(f"Deleted risk {risk_id}")
            except Exception as e:
                print(f"Error deleting risk {risk_id}: {str(e)}")
    
    def test_aggregate_risk_score_calculation(self):
        """Test that aggregate risk score is calculated based on residual scores"""
        print("\n=== Testing Aggregate Risk Score Calculation ===")
        
        # Get initial dashboard stats
        response = requests.get(f"{BASE_URL}/dashboard/stats", headers=self.headers)
        self.assertEqual(response.status_code, 200, f"Dashboard stats failed: {response.text}")
        initial_stats = response.json()
        initial_score = initial_stats["aggregate_risk_score"]
        print(f"Initial aggregate risk score: {initial_score}")
        
        # Create test risks
        test_risks = [
            # Risk 1: Only inherent score
            {
                "title": "Test Aggregate Score - Inherent Only",
                "description": "Risk with only inherent score for testing",
                "category": "financial",
                "owner_id": self.user_id,
                "owner_name": "Test Admin",
                "owner_email": "test@admin.com",
                "likelihood": 25.0,
                "impact": 100,
                "impact_unit": "score",
                "tags": ["test_aggregate_score"]
            },
            # Risk 2: Both inherent and residual scores
            {
                "title": "Test Aggregate Score - With Residual",
                "description": "Risk with both inherent and residual scores for testing",
                "category": "operational",
                "owner_id": self.user_id,
                "owner_name": "Test Admin",
                "owner_email": "test@admin.com",
                "likelihood": 50.0,
                "impact": 80,
                "impact_unit": "score",
                "residual_likelihood": 20.0,
                "residual_impact": 40,
                "tags": ["test_aggregate_score"]
            }
        ]
        
        # Expected scores
        expected_inherent_score_1 = 100 * (25.0 / 100)  # 25
        expected_inherent_score_2 = 80 * (50.0 / 100)   # 40
        expected_residual_score_2 = 40 * (20.0 / 100)   # 8
        
        # Create risks and verify scores
        for risk_data in test_risks:
            response = requests.post(f"{BASE_URL}/risks", json=risk_data, headers=self.headers)
            self.assertEqual(response.status_code, 200, f"Risk creation failed: {response.text}")
            risk = response.json()
            self.risk_ids.append(risk["id"])
            
            # Verify inherent score calculation
            self.assertAlmostEqual(
                risk["inherent_score"],
                risk_data["impact"] * (risk_data["likelihood"] / 100),
                delta=0.01,
                msg=f"Inherent score calculation incorrect for {risk['title']}"
            )
            
            # Verify residual score calculation if applicable
            if "residual_likelihood" in risk_data and "residual_impact" in risk_data:
                self.assertAlmostEqual(
                    risk["residual_score"],
                    risk_data["residual_impact"] * (risk_data["residual_likelihood"] / 100),
                    delta=0.01,
                    msg=f"Residual score calculation incorrect for {risk['title']}"
                )
            
            print(f"Created risk: {risk['title']} with ID: {risk['id']}")
            print(f"  Inherent score: {risk['inherent_score']}")
            if "residual_score" in risk:
                print(f"  Residual score: {risk['residual_score']}")
        
        # Get updated dashboard stats
        response = requests.get(f"{BASE_URL}/dashboard/stats", headers=self.headers)
        self.assertEqual(response.status_code, 200, f"Dashboard stats failed: {response.text}")
        updated_stats = response.json()
        updated_score = updated_stats["aggregate_risk_score"]
        print(f"Updated aggregate risk score: {updated_score}")
        
        # Calculate expected increase in aggregate score
        # Risk 1: inherent_score = 25
        # Risk 2: residual_score = 8 (should use residual instead of inherent)
        expected_increase = expected_inherent_score_1 + expected_residual_score_2
        expected_score = initial_score + expected_increase
        
        # Verify the increase in aggregate score
        self.assertAlmostEqual(
            updated_score - initial_score,
            expected_increase,
            delta=0.01,
            msg=f"Aggregate score increase incorrect. Expected {expected_increase}, got {updated_score - initial_score}"
        )
        
        print(f"Aggregate score increased by {updated_score - initial_score}, expected {expected_increase}")
        
        # Now update Risk 2 to change residual values
        risk_id = self.risk_ids[1]
        update_data = {
            "residual_likelihood": 10.0,  # Decrease from 20.0 to 10.0
            "residual_impact": 20         # Decrease from 40 to 20
        }
        
        response = requests.put(f"{BASE_URL}/risks/{risk_id}", json=update_data, headers=self.headers)
        self.assertEqual(response.status_code, 200, f"Risk update failed: {response.text}")
        updated_risk = response.json()
        
        # Verify residual score is updated
        expected_new_residual = 20 * (10.0 / 100)  # 2
        self.assertAlmostEqual(
            updated_risk["residual_score"],
            expected_new_residual,
            delta=0.01,
            msg="Updated residual score calculation incorrect"
        )
        
        print(f"Updated risk residual values, new residual score: {updated_risk['residual_score']}")
        
        # Get final dashboard stats
        response = requests.get(f"{BASE_URL}/dashboard/stats", headers=self.headers)
        self.assertEqual(response.status_code, 200, f"Dashboard stats failed: {response.text}")
        final_stats = response.json()
        final_score = final_stats["aggregate_risk_score"]
        print(f"Final aggregate risk score: {final_score}")
        
        # Calculate expected change in aggregate score
        # Risk 2 now uses residual_score (2) instead of previous residual_score (8)
        # Change = new_residual_score - old_residual_score = 2 - 8 = -6
        expected_change = expected_new_residual - expected_residual_score_2
        expected_final_score = updated_score + expected_change
        
        # Verify the change in aggregate score
        self.assertAlmostEqual(
            final_score - updated_score,
            expected_change,
            delta=0.01,
            msg=f"Aggregate score change incorrect. Expected {expected_change}, got {final_score - updated_score}"
        )
        
        print(f"Aggregate score changed by {final_score - updated_score}, expected {expected_change}")
        
        # Final verification: delete risks and check aggregate returns to initial value
        for risk_id in self.risk_ids:
            response = requests.delete(f"{BASE_URL}/risks/{risk_id}", headers=self.headers)
            self.assertEqual(response.status_code, 200, f"Risk deletion failed: {response.text}")
        
        # Clear risk_ids list since we've deleted them
        self.risk_ids = []
        
        # Get final dashboard stats after deletion
        response = requests.get(f"{BASE_URL}/dashboard/stats", headers=self.headers)
        self.assertEqual(response.status_code, 200, f"Dashboard stats failed: {response.text}")
        after_deletion_stats = response.json()
        after_deletion_score = after_deletion_stats["aggregate_risk_score"]
        print(f"Aggregate risk score after deletion: {after_deletion_score}")
        
        # Verify aggregate score returned to initial value
        self.assertAlmostEqual(
            after_deletion_score,
            initial_score,
            delta=0.01,
            msg=f"Aggregate score not restored after deletion. Expected {initial_score}, got {after_deletion_score}"
        )
        
        print(f"Aggregate score restored to initial value after deletion")

if __name__ == "__main__":
    unittest.main()