import requests
import json
import unittest
import logging

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Base URL from frontend/.env
BASE_URL = "https://84a321e7-bc1e-48f3-a2a8-dfdd5e322ea6.preview.emergentagent.com/api"

class DepartmentBreakdownTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.admin_user = {
            "email": "test@admin.com",
            "password": "password123",
            "full_name": "Test Admin",
            "role": "admin"
        }
        cls.auth_token = None
        cls.user_id = None
        cls.test_risk_ids = []
    
    def test_01_login_user(self):
        """Test user login endpoint"""
        print("\n=== Testing User Login ===")
        
        # Login with admin credentials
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
        DepartmentBreakdownTest.auth_token = login_response["access_token"]
        DepartmentBreakdownTest.user_id = login_response["user"]["id"]
        
        print(f"Login successful, received token: {DepartmentBreakdownTest.auth_token[:10]}...")
        print(f"User ID: {DepartmentBreakdownTest.user_id}")
    
    def test_02_create_test_risks_with_departments(self):
        """Create test risks with different department values"""
        print("\n=== Creating Test Risks with Different Departments ===")
        
        headers = {"Authorization": f"Bearer {DepartmentBreakdownTest.auth_token}"}
        
        # Create risks with different departments and amount-based impact units
        test_risks = [
            # Risk 1: IT Department with amount_usd
            {
                "title": "IT Security Breach",
                "description": "Risk of data breach in IT systems",
                "category": "operational",
                "owner_id": DepartmentBreakdownTest.user_id,
                "owner_name": "Test Admin",
                "owner_email": "test@admin.com",
                "likelihood": 25.0,
                "impact": 100000,
                "impact_unit": "amount_usd",
                "related_department": "Information Technology",
                "tags": ["security", "IT"]
            },
            # Risk 2: Finance Department with amount_eur
            {
                "title": "Financial Reporting Error",
                "description": "Risk of errors in financial reporting",
                "category": "financial",
                "owner_id": DepartmentBreakdownTest.user_id,
                "owner_name": "Test Admin",
                "owner_email": "test@admin.com",
                "likelihood": 15.0,
                "impact": 75000,
                "impact_unit": "amount_eur",
                "related_department": "Finance & Accounting",
                "tags": ["financial", "reporting"]
            },
            # Risk 3: Marketing Department with amount
            {
                "title": "Brand Reputation Damage",
                "description": "Risk of damage to brand reputation",
                "category": "compliance_reputational",
                "owner_id": DepartmentBreakdownTest.user_id,
                "owner_name": "Test Admin",
                "owner_email": "test@admin.com",
                "likelihood": 10.0,
                "impact": 50000,
                "impact_unit": "amount",
                "related_department": "Marketing",
                "tags": ["brand", "reputation"]
            },
            # Risk 4: IT Department with amount_tl (second risk for IT)
            {
                "title": "IT Infrastructure Failure",
                "description": "Risk of critical infrastructure failure",
                "category": "operational",
                "owner_id": DepartmentBreakdownTest.user_id,
                "owner_name": "Test Admin",
                "owner_email": "test@admin.com",
                "likelihood": 5.0,
                "impact": 200000,
                "impact_unit": "amount_tl",
                "related_department": "Information Technology",
                "tags": ["infrastructure", "IT"]
            },
            # Risk 5: No department with amount_rub
            {
                "title": "Supply Chain Disruption",
                "description": "Risk of supply chain disruption",
                "category": "external",
                "owner_id": DepartmentBreakdownTest.user_id,
                "owner_name": "Test Admin",
                "owner_email": "test@admin.com",
                "likelihood": 20.0,
                "impact": 60000,
                "impact_unit": "amount_rub",
                "tags": ["supply chain", "external"]
            },
            # Risk 6: Very long department name
            {
                "title": "Regulatory Compliance Risk",
                "description": "Risk of non-compliance with regulations",
                "category": "compliance_reputational",
                "owner_id": DepartmentBreakdownTest.user_id,
                "owner_name": "Test Admin",
                "owner_email": "test@admin.com",
                "likelihood": 30.0,
                "impact": 40000,
                "impact_unit": "amount",
                "related_department": "Legal, Compliance and Regulatory Affairs Department",
                "tags": ["compliance", "regulatory"]
            },
            # Risk 7: Non-amount impact unit (should not be included in department breakdown)
            {
                "title": "Process Inefficiency",
                "description": "Risk of inefficient processes",
                "category": "operational",
                "owner_id": DepartmentBreakdownTest.user_id,
                "owner_name": "Test Admin",
                "owner_email": "test@admin.com",
                "likelihood": 40.0,
                "impact": 15,
                "impact_unit": "days",
                "related_department": "Operations",
                "tags": ["process", "efficiency"]
            }
        ]
        
        # Create each test risk
        for i, risk_data in enumerate(test_risks):
            print(f"Creating test risk {i+1}: {risk_data['title']} - {risk_data.get('related_department', 'No Department')}")
            response = requests.post(f"{BASE_URL}/risks", json=risk_data, headers=headers)
            self.assertEqual(response.status_code, 200, f"Risk creation failed: {response.text}")
            risk = response.json()
            DepartmentBreakdownTest.test_risk_ids.append(risk["id"])
            
            # Verify risk score calculation
            expected_score = risk_data["impact"] * (risk_data["likelihood"] / 100)
            self.assertEqual(risk["inherent_score"], expected_score, f"Incorrect risk score calculation for {risk_data['title']}")
            
            print(f"  Created with ID: {risk['id']}, Score: {risk['inherent_score']}")
        
        print(f"Created {len(test_risks)} test risks with different departments and impact units")
    
    def test_03_department_breakdown_endpoint(self):
        """Test the department breakdown endpoint"""
        print("\n=== Testing Department Breakdown Endpoint ===")
        
        headers = {"Authorization": f"Bearer {DepartmentBreakdownTest.auth_token}"}
        
        # Call the department breakdown endpoint
        response = requests.get(f"{BASE_URL}/dashboard/department-breakdown", headers=headers)
        self.assertEqual(response.status_code, 200, f"Department breakdown endpoint failed: {response.text}")
        breakdown_data = response.json()
        
        # Verify structure of response
        self.assertIn("total_aggregate_score", breakdown_data, "Missing total_aggregate_score in response")
        self.assertIn("departments", breakdown_data, "Missing departments in response")
        self.assertIn("department_count", breakdown_data, "Missing department_count in response")
        
        # Verify department count matches expected number of departments
        # We expect 4 departments (IT, Finance, Marketing, Legal) plus Unassigned
        expected_departments = ["Information Technology", "Finance & Accounting", "Marketing", 
                               "Legal, Compliance and Regulatory Affairs Department", "Unassigned"]
        
        # Operations department should not be included as it has a non-amount impact unit
        self.assertLessEqual(breakdown_data["department_count"], len(expected_departments), 
                           f"Unexpected number of departments: {breakdown_data['department_count']}")
        
        # Verify each department in the response
        departments = breakdown_data["departments"]
        department_names = [dept["department"] for dept in departments]
        
        print(f"Found {len(departments)} departments in breakdown:")
        for dept in departments:
            print(f"  {dept['department']}: {dept['risk_count']} risks, Score: {dept['total_score']}, {dept['percentage']}%")
            
            # Verify department structure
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
        
        # Verify IT department has 2 risks
        it_dept = next((d for d in departments if d["department"] == "Information Technology"), None)
        if it_dept:
            self.assertEqual(it_dept["risk_count"], 2, "IT department should have 2 risks")
        
        # Verify Unassigned category exists for risk with no department
        unassigned = next((d for d in departments if d["department"] == "Unassigned"), None)
        self.assertIsNotNone(unassigned, "Unassigned category missing for risk with no department")
        
        # Verify Operations department is not included (non-amount impact unit)
        operations_dept = next((d for d in departments if d["department"] == "Operations"), None)
        self.assertIsNone(operations_dept, "Operations department should not be included (non-amount impact unit)")
        
        # Verify total percentage adds up to 100%
        total_percentage = sum(dept["percentage"] for dept in departments)
        self.assertAlmostEqual(total_percentage, 100.0, places=1, 
                              msg=f"Total percentage should be 100%, got {total_percentage}%")
        
        # Verify total_aggregate_score matches sum of department scores
        total_dept_scores = sum(dept["total_score"] for dept in departments)
        self.assertAlmostEqual(breakdown_data["total_aggregate_score"], total_dept_scores, places=1,
                              msg=f"Total aggregate score ({breakdown_data['total_aggregate_score']}) should match sum of department scores ({total_dept_scores})")
        
        print("Department breakdown endpoint verified successfully")
    
    def test_04_update_department_and_verify(self):
        """Test updating a risk's department and verifying the change in breakdown"""
        print("\n=== Testing Department Update and Verification ===")
        
        if not DepartmentBreakdownTest.test_risk_ids:
            self.skipTest("No test risks available for update test")
        
        headers = {"Authorization": f"Bearer {DepartmentBreakdownTest.auth_token}"}
        
        # Get initial department breakdown
        response = requests.get(f"{BASE_URL}/dashboard/department-breakdown", headers=headers)
        self.assertEqual(response.status_code, 200)
        initial_breakdown = response.json()
        
        # Update the department of the first risk (IT Security Breach)
        risk_id = DepartmentBreakdownTest.test_risk_ids[0]
        update_data = {
            "related_department": "Security & Compliance"
        }
        
        print(f"Updating risk {risk_id} department to 'Security & Compliance'")
        response = requests.put(f"{BASE_URL}/risks/{risk_id}", json=update_data, headers=headers)
        self.assertEqual(response.status_code, 200, f"Risk update failed: {response.text}")
        updated_risk = response.json()
        
        # Verify department was updated
        self.assertEqual(updated_risk["related_department"], "Security & Compliance", 
                        "Department not updated correctly")
        
        # Get updated department breakdown
        response = requests.get(f"{BASE_URL}/dashboard/department-breakdown", headers=headers)
        self.assertEqual(response.status_code, 200)
        updated_breakdown = response.json()
        
        # Verify new department appears in breakdown
        departments = updated_breakdown["departments"]
        new_dept = next((d for d in departments if d["department"] == "Security & Compliance"), None)
        self.assertIsNotNone(new_dept, "New department not found in breakdown after update")
        
        # Verify IT department risk count decreased
        it_dept = next((d for d in departments if d["department"] == "Information Technology"), None)
        if it_dept:
            self.assertEqual(it_dept["risk_count"], 1, "IT department should now have 1 risk")
        
        print("Department update verified successfully in breakdown")
    
    def test_05_cleanup(self):
        """Clean up test risks"""
        print("\n=== Cleaning Up Test Risks ===")
        
        headers = {"Authorization": f"Bearer {DepartmentBreakdownTest.auth_token}"}
        
        # Delete all test risks
        for risk_id in DepartmentBreakdownTest.test_risk_ids:
            print(f"Deleting risk {risk_id}")
            response = requests.delete(f"{BASE_URL}/risks/{risk_id}", headers=headers)
            self.assertEqual(response.status_code, 200, f"Risk deletion failed: {response.text}")
        
        print(f"Deleted {len(DepartmentBreakdownTest.test_risk_ids)} test risks")

if __name__ == "__main__":
    unittest.main()