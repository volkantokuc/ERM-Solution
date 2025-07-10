import requests
import json
import unittest
import logging
from datetime import datetime, timedelta

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Base URL from frontend/.env
BASE_URL = "https://e83c3fd5-48a3-4386-b27c-26d5cc29b487.preview.emergentagent.com/api"

class UpdatedAggregateRiskTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.admin_user = {
            "email": "test.updated@admin.com",
            "password": "password123",
            "full_name": "Updated Aggregate Test Admin",
            "role": "admin"
        }
        cls.auth_token = None
        cls.user_id = None
        cls.test_risk_ids = []
    
    def test_01_register_user(self):
        """Test user registration for updated aggregate risk testing"""
        print("\n=== Registering User for Updated Aggregate Risk Testing ===")
        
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
        """Test user login for updated aggregate risk testing"""
        print("\n=== Logging in User for Updated Aggregate Risk Testing ===")
        
        # Login with created credentials
        login_data = {
            "email": self.admin_user["email"],
            "password": self.admin_user["password"]
        }
        response = requests.post(f"{BASE_URL}/auth/login", json=login_data)
        
        self.assertEqual(response.status_code, 200, f"Login failed: {response.text}")
        login_response = response.json()
        
        # Save token and user ID for subsequent tests
        UpdatedAggregateRiskTest.auth_token = login_response["access_token"]
        UpdatedAggregateRiskTest.user_id = login_response["user"]["id"]
        
        print(f"Login successful, received token: {UpdatedAggregateRiskTest.auth_token[:10]}...")
        print(f"User ID: {UpdatedAggregateRiskTest.user_id}")
    
    def test_03_dashboard_stats_field_name(self):
        """Test dashboard stats endpoint has aggregate_risk_score field"""
        print("\n=== Testing Dashboard Stats Field Name ===")
        
        # First, delete any existing risks created by this test user
        self._delete_all_test_risks()
        
        # Check dashboard stats
        headers = {"Authorization": f"Bearer {UpdatedAggregateRiskTest.auth_token}"}
        response = requests.get(f"{BASE_URL}/dashboard/stats", headers=headers)
        
        self.assertEqual(response.status_code, 200, f"Dashboard stats failed: {response.text}")
        stats = response.json()
        
        # Verify aggregate_risk_score field exists (not aggregate_risk_amount)
        self.assertIn("aggregate_risk_score", stats, "Missing aggregate_risk_score in dashboard stats")
        self.assertNotIn("aggregate_risk_amount", stats, "Old aggregate_risk_amount field still exists")
        self.assertIsInstance(stats["aggregate_risk_score"], float, "Aggregate risk score should be a float")
        
        print("Dashboard stats field name verified successfully")
        print(f"Aggregate risk score: {stats['aggregate_risk_score']}")
    
    def test_04_create_risks_with_different_impact_units(self):
        """Test creating risks with different impact units for updated aggregate calculation"""
        print("\n=== Creating Risks with Different Impact Units for Updated Aggregate ===")
        
        headers = {"Authorization": f"Bearer {UpdatedAggregateRiskTest.auth_token}"}
        
        # Get initial aggregate score
        response = requests.get(f"{BASE_URL}/dashboard/stats", headers=headers)
        self.assertEqual(response.status_code, 200)
        initial_stats = response.json()
        initial_aggregate = initial_stats["aggregate_risk_score"]
        
        # Create risks with different impact units
        risk_data_list = [
            # Risk with amount impact unit (should be included in aggregate)
            {
                "title": "Financial Risk - Amount",
                "description": "Risk with amount impact unit",
                "category": "financial",
                "owner_id": UpdatedAggregateRiskTest.user_id,
                "owner_name": "Updated Aggregate Test Admin",
                "owner_email": "test.updated@admin.com",
                "likelihood": 25.0,
                "impact": 100000,
                "impact_unit": "amount",
                "related_department": "Finance",
                "tags": ["test", "updated", "amount"]
            },
            # Risk with amount_usd impact unit (should be included in aggregate)
            {
                "title": "Financial Risk - USD",
                "description": "Risk with USD amount impact unit",
                "category": "financial",
                "owner_id": UpdatedAggregateRiskTest.user_id,
                "owner_name": "Updated Aggregate Test Admin",
                "owner_email": "test.updated@admin.com",
                "likelihood": 20.0,
                "impact": 50000,
                "impact_unit": "amount_usd",
                "related_department": "Operations",
                "tags": ["test", "updated", "usd"]
            },
            # Risk with percentage impact unit (should NOT be included in aggregate)
            {
                "title": "Financial Risk - Percentage",
                "description": "Risk with percentage impact unit",
                "category": "financial",
                "owner_id": UpdatedAggregateRiskTest.user_id,
                "owner_name": "Updated Aggregate Test Admin",
                "owner_email": "test.updated@admin.com",
                "likelihood": 30.0,
                "impact": 15.5,
                "impact_unit": "%",
                "related_department": "Marketing",
                "tags": ["test", "updated", "percentage"]
            },
            # Risk with days impact unit (should NOT be included in aggregate)
            {
                "title": "Operational Risk - Days",
                "description": "Risk with days impact unit",
                "category": "operational",
                "owner_id": UpdatedAggregateRiskTest.user_id,
                "owner_name": "Updated Aggregate Test Admin",
                "owner_email": "test.updated@admin.com",
                "likelihood": 40.0,
                "impact": 10.0,
                "impact_unit": "days",
                "related_department": "IT",
                "tags": ["test", "updated", "days"]
            },
            # Risk with amount_eur impact unit (should be included in aggregate)
            {
                "title": "Market Risk - EUR",
                "description": "Risk with EUR amount impact unit",
                "category": "market",
                "owner_id": UpdatedAggregateRiskTest.user_id,
                "owner_name": "Updated Aggregate Test Admin",
                "owner_email": "test.updated@admin.com",
                "likelihood": 15.0,
                "impact": 80000,
                "impact_unit": "amount_eur",
                "related_department": "Sales",
                "tags": ["test", "updated", "eur"]
            }
        ]
        
        # Create the risks
        for risk_data in risk_data_list:
            response = requests.post(f"{BASE_URL}/risks", json=risk_data, headers=headers)
            self.assertEqual(response.status_code, 200, f"Risk creation failed: {response.text}")
            risk = response.json()
            UpdatedAggregateRiskTest.test_risk_ids.append(risk["id"])
            print(f"Created risk: {risk['title']} with ID: {risk['id']}")
        
        # Check dashboard stats
        response = requests.get(f"{BASE_URL}/dashboard/stats", headers=headers)
        self.assertEqual(response.status_code, 200, f"Dashboard stats failed: {response.text}")
        stats = response.json()
        
        # Calculate expected aggregate score
        # Risk 1 (amount): 100000 * 0.25 = 25000
        # Risk 2 (amount_usd): 50000 * 0.20 = 10000
        # Risk 3 (percentage): Not included
        # Risk 4 (days): Not included
        # Risk 5 (amount_eur): 80000 * 0.15 = 12000
        expected_increase = 25000 + 10000 + 12000
        expected_aggregate = initial_aggregate + expected_increase
        
        # Verify aggregate_risk_score field is calculated correctly
        self.assertIn("aggregate_risk_score", stats, "Missing aggregate_risk_score in dashboard stats")
        self.assertAlmostEqual(stats["aggregate_risk_score"], expected_aggregate, delta=0.1,
                         msg=f"Aggregate risk score incorrect. Expected {expected_aggregate}, got {stats['aggregate_risk_score']}")
        
        print("Dashboard stats with different impact units verified successfully")
        print(f"Aggregate risk score: {stats['aggregate_risk_score']}")
        print(f"Expected increase: {expected_increase}")
    
    def test_05_create_risk_with_residual_impact(self):
        """Test creating a risk with both inherent and residual impact for updated aggregate"""
        print("\n=== Creating Risk with Both Inherent and Residual Impact for Updated Aggregate ===")
        
        headers = {"Authorization": f"Bearer {UpdatedAggregateRiskTest.auth_token}"}
        
        # Get current aggregate score
        response = requests.get(f"{BASE_URL}/dashboard/stats", headers=headers)
        self.assertEqual(response.status_code, 200)
        before_stats = response.json()
        before_aggregate = before_stats["aggregate_risk_score"]
        
        # Create a risk with both inherent and residual impact
        risk_data = {
            "title": "Market Risk - With Residual",
            "description": "Risk with both inherent and residual impact",
            "category": "market",
            "owner_id": UpdatedAggregateRiskTest.user_id,
            "owner_name": "Updated Aggregate Test Admin",
            "owner_email": "test.updated@admin.com",
            "likelihood": 50.0,
            "impact": 200000,
            "impact_unit": "amount_tl",
            "residual_likelihood": 25.0,
            "residual_impact": 100000,
            "related_department": "Finance",
            "tags": ["test", "updated", "residual"]
        }
        
        response = requests.post(f"{BASE_URL}/risks", json=risk_data, headers=headers)
        self.assertEqual(response.status_code, 200, f"Risk creation failed: {response.text}")
        risk = response.json()
        UpdatedAggregateRiskTest.test_risk_ids.append(risk["id"])
        print(f"Created risk with residual impact: {risk['title']} with ID: {risk['id']}")
        
        # Check dashboard stats
        response = requests.get(f"{BASE_URL}/dashboard/stats", headers=headers)
        self.assertEqual(response.status_code, 200, f"Dashboard stats failed: {response.text}")
        stats = response.json()
        
        # Calculate expected aggregate score
        # Residual score: 100000 * 0.25 = 25000
        expected_increase = 25000
        expected_aggregate = before_aggregate + expected_increase
        
        # Verify aggregate_risk_score field is updated correctly
        self.assertIn("aggregate_risk_score", stats, "Missing aggregate_risk_score in dashboard stats")
        self.assertAlmostEqual(stats["aggregate_risk_score"], expected_aggregate, delta=0.1,
                         msg=f"Aggregate risk score incorrect. Expected {expected_aggregate}, got {stats['aggregate_risk_score']}")
        
        print("Dashboard stats with residual impact verified successfully")
        print(f"Aggregate risk score: {stats['aggregate_risk_score']}")
        print(f"Expected increase: {expected_increase}")
    
    def test_06_department_breakdown_endpoint(self):
        """Test the new department breakdown endpoint"""
        print("\n=== Testing Department Breakdown Endpoint ===")
        
        headers = {"Authorization": f"Bearer {UpdatedAggregateRiskTest.auth_token}"}
        
        # Create a risk with no department (should show as "Unassigned")
        unassigned_risk = {
            "title": "Unassigned Department Risk",
            "description": "Risk with no department assigned",
            "category": "financial",
            "owner_id": UpdatedAggregateRiskTest.user_id,
            "owner_name": "Updated Aggregate Test Admin",
            "owner_email": "test.updated@admin.com",
            "likelihood": 30.0,
            "impact": 75000,
            "impact_unit": "amount_rub",
            "tags": ["test", "updated", "unassigned"]
        }
        
        response = requests.post(f"{BASE_URL}/risks", json=unassigned_risk, headers=headers)
        self.assertEqual(response.status_code, 200, f"Risk creation failed: {response.text}")
        risk = response.json()
        UpdatedAggregateRiskTest.test_risk_ids.append(risk["id"])
        print(f"Created unassigned risk: {risk['title']} with ID: {risk['id']}")
        
        # Test the department breakdown endpoint
        response = requests.get(f"{BASE_URL}/dashboard/department-breakdown", headers=headers)
        self.assertEqual(response.status_code, 200, f"Department breakdown failed: {response.text}")
        breakdown_data = response.json()
        
        # Verify structure
        self.assertIn("total_aggregate_score", breakdown_data, "Missing total_aggregate_score in response")
        self.assertIn("departments", breakdown_data, "Missing departments in response")
        self.assertIn("department_count", breakdown_data, "Missing department_count in response")
        
        # Verify departments data
        departments = breakdown_data["departments"]
        self.assertIsInstance(departments, list, "Departments should be a list")
        
        # Verify department count matches actual number of departments
        self.assertEqual(breakdown_data["department_count"], len(departments), 
                         "Department count doesn't match actual number of departments")
        
        # Verify each department has the required fields
        for dept in departments:
            self.assertIn("department", dept, "Missing department name")
            self.assertIn("total_score", dept, "Missing total_score")
            self.assertIn("risk_count", dept, "Missing risk_count")
            self.assertIn("risks", dept, "Missing risks list")
            self.assertIn("percentage", dept, "Missing percentage")
            
            # Verify risks list structure
            for risk in dept["risks"]:
                self.assertIn("id", risk, "Missing risk id")
                self.assertIn("title", risk, "Missing risk title")
                self.assertIn("category", risk, "Missing risk category")
                self.assertIn("score", risk, "Missing risk score")
                self.assertIn("impact_unit", risk, "Missing risk impact_unit")
        
        # Verify departments include our test departments
        dept_names = [dept["department"] for dept in departments]
        expected_depts = ["Finance", "Operations", "Sales", "IT", "Marketing", "Unassigned"]
        
        for dept in expected_depts:
            if dept in dept_names:
                print(f"Found department: {dept}")
        
        # Verify Finance department data
        finance_dept = next((d for d in departments if d["department"] == "Finance"), None)
        if finance_dept:
            print(f"Finance department risks: {len(finance_dept['risks'])}")
            print(f"Finance department total score: {finance_dept['total_score']}")
            print(f"Finance department percentage: {finance_dept['percentage']}%")
        
        # Verify Unassigned department data
        unassigned_dept = next((d for d in departments if d["department"] == "Unassigned"), None)
        if unassigned_dept:
            print(f"Unassigned department risks: {len(unassigned_dept['risks'])}")
            print(f"Unassigned department total score: {unassigned_dept['total_score']}")
            print(f"Unassigned department percentage: {unassigned_dept['percentage']}%")
            
            # Verify our unassigned risk is in the unassigned department
            unassigned_risk_ids = [r["id"] for r in unassigned_dept["risks"]]
            self.assertIn(risk["id"], unassigned_risk_ids, 
                         "Unassigned risk not found in Unassigned department")
        
        # Verify total percentage adds up to 100%
        total_percentage = sum(dept["percentage"] for dept in departments)
        self.assertAlmostEqual(total_percentage, 100.0, delta=0.1, 
                         msg=f"Total percentage should be 100%, got {total_percentage}%")
        
        print("Department breakdown endpoint verified successfully")
        print(f"Found {len(departments)} departments with a total of {breakdown_data['total_aggregate_score']} aggregate score")
    
    def test_07_cleanup(self):
        """Clean up created test data"""
        print("\n=== Cleaning Up Test Data ===")
        
        self._delete_all_test_risks()
        print("Test cleanup completed")
    
    def _delete_all_test_risks(self):
        """Helper method to delete all test risks"""
        headers = {"Authorization": f"Bearer {UpdatedAggregateRiskTest.auth_token}"}
        
        # Delete all risks created by this test
        for risk_id in UpdatedAggregateRiskTest.test_risk_ids:
            try:
                response = requests.delete(f"{BASE_URL}/risks/{risk_id}", headers=headers)
                if response.status_code == 200:
                    print(f"Deleted risk with ID: {risk_id}")
            except Exception as e:
                print(f"Error deleting risk {risk_id}: {str(e)}")
        
        # Clear the list
        UpdatedAggregateRiskTest.test_risk_ids = []
        
        # Also delete any other risks created by this test user
        response = requests.get(f"{BASE_URL}/risks", headers=headers)
        if response.status_code == 200:
            risks = response.json()
            for risk in risks:
                if risk.get("owner_email") == "test.updated@admin.com":
                    try:
                        response = requests.delete(f"{BASE_URL}/risks/{risk['id']}", headers=headers)
                        if response.status_code == 200:
                            print(f"Deleted additional risk with ID: {risk['id']}")
                    except Exception as e:
                        print(f"Error deleting additional risk {risk['id']}: {str(e)}")

if __name__ == "__main__":
    unittest.main()