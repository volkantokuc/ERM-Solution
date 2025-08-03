import requests
import json
import unittest
import logging
from datetime import datetime, timedelta

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Base URL from frontend/.env
BASE_URL = "https://d6b9f6b2-42cd-4353-8bf6-2b56e9ffaafc.preview.emergentagent.com/api"

class AggregateRiskTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.admin_user = {
            "email": "test.aggregate@admin.com",
            "password": "password123",
            "full_name": "Aggregate Test Admin",
            "role": "admin"
        }
        cls.auth_token = None
        cls.user_id = None
        cls.test_risk_ids = []
    
    def test_01_register_user(self):
        """Test user registration for aggregate risk testing"""
        print("\n=== Registering User for Aggregate Risk Testing ===")
        
        # Register a new admin user
        response = requests.post(f"{BASE_URL}/auth/register", json=self.admin_user)
        
        # If user already exists, this is fine for our test
        if response.status_code == 400 and "Email already registered" in response.text:
            print("User already exists, proceeding with login")
            return
        
        self.assertEqual(response.status_code, 200, f"Registration failed: {response.text}")
        user_data = response.json()
        self.assertEqual(user_data["email"], self.admin_user["email"])
        print("User registration successful")
    
    def test_02_login_user(self):
        """Test user login for aggregate risk testing"""
        print("\n=== Logging in User for Aggregate Risk Testing ===")
        
        # Login with created credentials
        login_data = {
            "email": self.admin_user["email"],
            "password": self.admin_user["password"]
        }
        response = requests.post(f"{BASE_URL}/auth/login", json=login_data)
        
        self.assertEqual(response.status_code, 200, f"Login failed: {response.text}")
        login_response = response.json()
        
        # Save token and user ID for subsequent tests
        AggregateRiskTest.auth_token = login_response["access_token"]
        AggregateRiskTest.user_id = login_response["user"]["id"]
        
        print(f"Login successful, received token: {AggregateRiskTest.auth_token[:10]}...")
        print(f"User ID: {AggregateRiskTest.user_id}")
    
    def test_03_dashboard_stats_with_no_risks(self):
        """Test dashboard stats endpoint with no risks"""
        print("\n=== Testing Dashboard Stats with No Risks ===")
        
        # First, delete any existing risks created by this test user
        self._delete_all_test_risks()
        
        # Check dashboard stats
        headers = {"Authorization": f"Bearer {AggregateRiskTest.auth_token}"}
        response = requests.get(f"{BASE_URL}/dashboard/stats", headers=headers)
        
        self.assertEqual(response.status_code, 200, f"Dashboard stats failed: {response.text}")
        stats = response.json()
        
        # Verify aggregate_risk_amount field exists and is 0
        self.assertIn("aggregate_risk_amount", stats, "Missing aggregate_risk_amount in dashboard stats")
        self.assertEqual(stats["aggregate_risk_amount"], 0.0, "Aggregate risk amount should be 0 with no risks")
        
        print("Dashboard stats with no risks verified successfully")
        print(f"Aggregate risk amount: {stats['aggregate_risk_amount']}")
    
    def test_04_create_risks_with_different_impact_units(self):
        """Test creating risks with different impact units"""
        print("\n=== Creating Risks with Different Impact Units ===")
        
        headers = {"Authorization": f"Bearer {AggregateRiskTest.auth_token}"}
        
        # Create risks with different impact units
        risk_data_list = [
            # Risk with amount impact unit (should be included in aggregate)
            {
                "title": "Financial Risk - Amount",
                "description": "Risk with amount impact unit",
                "category": "financial",
                "owner_id": AggregateRiskTest.user_id,
                "owner_name": "Aggregate Test Admin",
                "owner_email": "test.aggregate@admin.com",
                "likelihood": 25.0,
                "impact": 100000,
                "impact_unit": "amount",
                "tags": ["test", "aggregate", "amount"]
            },
            # Risk with percentage impact unit (should NOT be included in aggregate)
            {
                "title": "Financial Risk - Percentage",
                "description": "Risk with percentage impact unit",
                "category": "financial",
                "owner_id": AggregateRiskTest.user_id,
                "owner_name": "Aggregate Test Admin",
                "owner_email": "test.aggregate@admin.com",
                "likelihood": 25.0,
                "impact": 15.5,
                "impact_unit": "%",
                "tags": ["test", "aggregate", "percentage"]
            },
            # Risk with days impact unit (should NOT be included in aggregate)
            {
                "title": "Operational Risk - Days",
                "description": "Risk with days impact unit",
                "category": "operational",
                "owner_id": AggregateRiskTest.user_id,
                "owner_name": "Aggregate Test Admin",
                "owner_email": "test.aggregate@admin.com",
                "likelihood": 25.0,
                "impact": 10.0,
                "impact_unit": "days",
                "tags": ["test", "aggregate", "days"]
            },
            # Risk with count impact unit (should NOT be included in aggregate)
            {
                "title": "Compliance Risk - Count",
                "description": "Risk with count impact unit",
                "category": "compliance_reputational",
                "owner_id": AggregateRiskTest.user_id,
                "owner_name": "Aggregate Test Admin",
                "owner_email": "test.aggregate@admin.com",
                "likelihood": 25.0,
                "impact": 5.0,
                "impact_unit": "count",
                "tags": ["test", "aggregate", "count"]
            }
        ]
        
        # Create the risks
        for risk_data in risk_data_list:
            response = requests.post(f"{BASE_URL}/risks", json=risk_data, headers=headers)
            self.assertEqual(response.status_code, 200, f"Risk creation failed: {response.text}")
            risk = response.json()
            AggregateRiskTest.test_risk_ids.append(risk["id"])
            print(f"Created risk: {risk['title']} with ID: {risk['id']}")
        
        # Check dashboard stats
        response = requests.get(f"{BASE_URL}/dashboard/stats", headers=headers)
        self.assertEqual(response.status_code, 200, f"Dashboard stats failed: {response.text}")
        stats = response.json()
        
        # Verify aggregate_risk_amount field exists and only includes amount impact unit
        self.assertIn("aggregate_risk_amount", stats, "Missing aggregate_risk_amount in dashboard stats")
        self.assertEqual(stats["aggregate_risk_amount"], 100000.0, "Aggregate risk amount should only include amount impact unit")
        
        print("Dashboard stats with different impact units verified successfully")
        print(f"Aggregate risk amount: {stats['aggregate_risk_amount']}")
    
    def test_05_create_risk_with_residual_impact(self):
        """Test creating a risk with both inherent and residual impact"""
        print("\n=== Creating Risk with Both Inherent and Residual Impact ===")
        
        headers = {"Authorization": f"Bearer {AggregateRiskTest.auth_token}"}
        
        # Create a risk with both inherent and residual impact
        risk_data = {
            "title": "Market Risk - With Residual",
            "description": "Risk with both inherent and residual impact",
            "category": "market",
            "owner_id": AggregateRiskTest.user_id,
            "owner_name": "Aggregate Test Admin",
            "owner_email": "test.aggregate@admin.com",
            "likelihood": 50.0,
            "impact": 200000,
            "impact_unit": "amount",
            "residual_likelihood": 25.0,
            "residual_impact": 100000,
            "tags": ["test", "aggregate", "residual"]
        }
        
        response = requests.post(f"{BASE_URL}/risks", json=risk_data, headers=headers)
        self.assertEqual(response.status_code, 200, f"Risk creation failed: {response.text}")
        risk = response.json()
        AggregateRiskTest.test_risk_ids.append(risk["id"])
        print(f"Created risk with residual impact: {risk['title']} with ID: {risk['id']}")
        
        # Check dashboard stats
        response = requests.get(f"{BASE_URL}/dashboard/stats", headers=headers)
        self.assertEqual(response.status_code, 200, f"Dashboard stats failed: {response.text}")
        stats = response.json()
        
        # Verify aggregate_risk_amount field exists and prioritizes residual impact
        # Previous amount (100000) + residual impact (100000) = 200000
        self.assertIn("aggregate_risk_amount", stats, "Missing aggregate_risk_amount in dashboard stats")
        self.assertEqual(stats["aggregate_risk_amount"], 200000.0, "Aggregate risk amount should prioritize residual impact")
        
        print("Dashboard stats with residual impact verified successfully")
        print(f"Aggregate risk amount: {stats['aggregate_risk_amount']}")
    
    def test_06_update_risk_impact(self):
        """Test updating a risk's impact and verifying aggregate updates"""
        print("\n=== Updating Risk Impact and Verifying Aggregate Updates ===")
        
        headers = {"Authorization": f"Bearer {AggregateRiskTest.auth_token}"}
        
        # Get the first risk with amount impact unit
        response = requests.get(f"{BASE_URL}/risks", headers=headers)
        self.assertEqual(response.status_code, 200, f"Get risks failed: {response.text}")
        risks = response.json()
        
        amount_risk = next((r for r in risks if r["impact_unit"] == "amount" and r.get("residual_impact") is None), None)
        self.assertIsNotNone(amount_risk, "No risk with amount impact unit found")
        
        # Update the risk's impact
        update_data = {
            "impact": 150000
        }
        
        response = requests.put(f"{BASE_URL}/risks/{amount_risk['id']}", json=update_data, headers=headers)
        self.assertEqual(response.status_code, 200, f"Risk update failed: {response.text}")
        updated_risk = response.json()
        self.assertEqual(updated_risk["impact"], 150000, "Risk impact not updated correctly")
        
        print(f"Updated risk impact to: {updated_risk['impact']}")
        
        # Check dashboard stats
        response = requests.get(f"{BASE_URL}/dashboard/stats", headers=headers)
        self.assertEqual(response.status_code, 200, f"Dashboard stats failed: {response.text}")
        stats = response.json()
        
        # Verify aggregate_risk_amount field is updated
        # Previous amount (200000) - old impact (100000) + new impact (150000) = 250000
        self.assertIn("aggregate_risk_amount", stats, "Missing aggregate_risk_amount in dashboard stats")
        self.assertEqual(stats["aggregate_risk_amount"], 250000.0, "Aggregate risk amount not updated correctly after risk update")
        
        print("Dashboard stats after risk update verified successfully")
        print(f"Aggregate risk amount: {stats['aggregate_risk_amount']}")
    
    def test_07_update_risk_impact_unit(self):
        """Test updating a risk's impact unit and verifying aggregate updates"""
        print("\n=== Updating Risk Impact Unit and Verifying Aggregate Updates ===")
        
        headers = {"Authorization": f"Bearer {AggregateRiskTest.auth_token}"}
        
        # Get a risk with non-amount impact unit
        response = requests.get(f"{BASE_URL}/risks", headers=headers)
        self.assertEqual(response.status_code, 200, f"Get risks failed: {response.text}")
        risks = response.json()
        
        non_amount_risk = next((r for r in risks if r["impact_unit"] != "amount" and r["owner_email"] == "test.aggregate@admin.com"), None)
        self.assertIsNotNone(non_amount_risk, "No risk with non-amount impact unit found")
        
        # Update the risk's impact unit to amount
        update_data = {
            "impact_unit": "amount",
            "impact": 50000
        }
        
        response = requests.put(f"{BASE_URL}/risks/{non_amount_risk['id']}", json=update_data, headers=headers)
        self.assertEqual(response.status_code, 200, f"Risk update failed: {response.text}")
        updated_risk = response.json()
        self.assertEqual(updated_risk["impact_unit"], "amount", "Risk impact unit not updated correctly")
        self.assertEqual(updated_risk["impact"], 50000, "Risk impact not updated correctly")
        
        print(f"Updated risk impact unit to: {updated_risk['impact_unit']} with impact: {updated_risk['impact']}")
        
        # Check dashboard stats
        response = requests.get(f"{BASE_URL}/dashboard/stats", headers=headers)
        self.assertEqual(response.status_code, 200, f"Dashboard stats failed: {response.text}")
        stats = response.json()
        
        # Verify aggregate_risk_amount field is updated
        # Previous amount (250000) + new amount risk (50000) = 300000
        self.assertIn("aggregate_risk_amount", stats, "Missing aggregate_risk_amount in dashboard stats")
        self.assertEqual(stats["aggregate_risk_amount"], 300000.0, "Aggregate risk amount not updated correctly after impact unit update")
        
        print("Dashboard stats after impact unit update verified successfully")
        print(f"Aggregate risk amount: {stats['aggregate_risk_amount']}")
    
    def test_08_delete_risk_and_verify_aggregate(self):
        """Test deleting a risk and verifying aggregate updates"""
        print("\n=== Deleting Risk and Verifying Aggregate Updates ===")
        
        headers = {"Authorization": f"Bearer {AggregateRiskTest.auth_token}"}
        
        # Get a risk with amount impact unit
        response = requests.get(f"{BASE_URL}/risks", headers=headers)
        self.assertEqual(response.status_code, 200, f"Get risks failed: {response.text}")
        risks = response.json()
        
        amount_risk = next((r for r in risks if r["impact_unit"] == "amount" and r.get("residual_impact") is None), None)
        self.assertIsNotNone(amount_risk, "No risk with amount impact unit found")
        
        # Record the impact value
        impact_value = amount_risk["impact"]
        
        # Delete the risk
        response = requests.delete(f"{BASE_URL}/risks/{amount_risk['id']}", headers=headers)
        self.assertEqual(response.status_code, 200, f"Risk deletion failed: {response.text}")
        
        # Remove from test_risk_ids if it's there
        if amount_risk["id"] in AggregateRiskTest.test_risk_ids:
            AggregateRiskTest.test_risk_ids.remove(amount_risk["id"])
        
        print(f"Deleted risk with ID: {amount_risk['id']} and impact: {impact_value}")
        
        # Check dashboard stats
        response = requests.get(f"{BASE_URL}/dashboard/stats", headers=headers)
        self.assertEqual(response.status_code, 200, f"Dashboard stats failed: {response.text}")
        stats = response.json()
        
        # Verify aggregate_risk_amount field is updated
        # Previous amount (300000) - deleted risk impact (impact_value) = new aggregate
        expected_aggregate = 300000.0 - float(impact_value)
        self.assertIn("aggregate_risk_amount", stats, "Missing aggregate_risk_amount in dashboard stats")
        self.assertEqual(stats["aggregate_risk_amount"], expected_aggregate, "Aggregate risk amount not updated correctly after risk deletion")
        
        print("Dashboard stats after risk deletion verified successfully")
        print(f"Aggregate risk amount: {stats['aggregate_risk_amount']}")
    
    def test_09_multiple_amount_risks_calculation(self):
        """Test calculation accuracy with multiple amount unit risks"""
        print("\n=== Testing Calculation Accuracy with Multiple Amount Unit Risks ===")
        
        # First, delete any existing risks created by this test user
        self._delete_all_test_risks()
        
        headers = {"Authorization": f"Bearer {AggregateRiskTest.auth_token}"}
        
        # Create multiple risks with amount impact unit
        risk_data_list = [
            {
                "title": "Financial Risk 1",
                "description": "First financial risk with amount impact",
                "category": "financial",
                "owner_id": AggregateRiskTest.user_id,
                "owner_name": "Aggregate Test Admin",
                "owner_email": "test.aggregate@admin.com",
                "likelihood": 25.0,
                "impact": 100000,
                "impact_unit": "amount",
                "tags": ["test", "aggregate", "amount"]
            },
            {
                "title": "Financial Risk 2",
                "description": "Second financial risk with amount impact",
                "category": "financial",
                "owner_id": AggregateRiskTest.user_id,
                "owner_name": "Aggregate Test Admin",
                "owner_email": "test.aggregate@admin.com",
                "likelihood": 50.0,
                "impact": 200000,
                "impact_unit": "amount",
                "tags": ["test", "aggregate", "amount"]
            },
            {
                "title": "Market Risk with Residual",
                "description": "Market risk with both inherent and residual impact",
                "category": "market",
                "owner_id": AggregateRiskTest.user_id,
                "owner_name": "Aggregate Test Admin",
                "owner_email": "test.aggregate@admin.com",
                "likelihood": 75.0,
                "impact": 300000,
                "impact_unit": "amount",
                "residual_likelihood": 25.0,
                "residual_impact": 150000,
                "tags": ["test", "aggregate", "amount", "residual"]
            }
        ]
        
        # Create the risks
        for risk_data in risk_data_list:
            response = requests.post(f"{BASE_URL}/risks", json=risk_data, headers=headers)
            self.assertEqual(response.status_code, 200, f"Risk creation failed: {response.text}")
            risk = response.json()
            AggregateRiskTest.test_risk_ids.append(risk["id"])
            print(f"Created risk: {risk['title']} with ID: {risk['id']}")
        
        # Check dashboard stats
        response = requests.get(f"{BASE_URL}/dashboard/stats", headers=headers)
        self.assertEqual(response.status_code, 200, f"Dashboard stats failed: {response.text}")
        stats = response.json()
        
        # Verify aggregate_risk_amount field is calculated correctly
        # Risk 1 (100000) + Risk 2 (200000) + Risk 3 residual (150000) = 450000
        self.assertIn("aggregate_risk_amount", stats, "Missing aggregate_risk_amount in dashboard stats")
        self.assertEqual(stats["aggregate_risk_amount"], 450000.0, "Aggregate risk amount calculation incorrect with multiple risks")
        
        print("Dashboard stats with multiple amount unit risks verified successfully")
        print(f"Aggregate risk amount: {stats['aggregate_risk_amount']}")
    
    def test_10_cleanup(self):
        """Clean up created test data"""
        print("\n=== Cleaning Up Test Data ===")
        
        self._delete_all_test_risks()
        print("Test cleanup completed")
    
    def _delete_all_test_risks(self):
        """Helper method to delete all test risks"""
        headers = {"Authorization": f"Bearer {AggregateRiskTest.auth_token}"}
        
        # Delete all risks created by this test
        for risk_id in AggregateRiskTest.test_risk_ids:
            try:
                response = requests.delete(f"{BASE_URL}/risks/{risk_id}", headers=headers)
                if response.status_code == 200:
                    print(f"Deleted risk with ID: {risk_id}")
            except Exception as e:
                print(f"Error deleting risk {risk_id}: {str(e)}")
        
        # Clear the list
        AggregateRiskTest.test_risk_ids = []
        
        # Also delete any other risks created by this test user
        response = requests.get(f"{BASE_URL}/risks", headers=headers)
        if response.status_code == 200:
            risks = response.json()
            for risk in risks:
                if risk.get("owner_email") == "test.aggregate@admin.com":
                    try:
                        response = requests.delete(f"{BASE_URL}/risks/{risk['id']}", headers=headers)
                        if response.status_code == 200:
                            print(f"Deleted additional risk with ID: {risk['id']}")
                    except Exception as e:
                        print(f"Error deleting additional risk {risk['id']}: {str(e)}")

if __name__ == "__main__":
    unittest.main()