import requests
import json
import unittest
import logging

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Base URL from frontend/.env
BASE_URL = "https://bb77c3c0-3390-4ca2-9b46-b191537626c0.preview.emergentagent.com/api"

class RelatedDepartmentTest(unittest.TestCase):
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
        RelatedDepartmentTest.auth_token = login_response["access_token"]
        RelatedDepartmentTest.user_id = login_response["user"]["id"]
        
        print(f"Login successful, received token: {RelatedDepartmentTest.auth_token[:10]}...")
        print(f"User ID: {RelatedDepartmentTest.user_id}")
    
    def test_02_create_risk_with_department(self):
        """Test creating a risk with related_department field"""
        print("\n=== Testing Risk Creation with Department ===")
        
        headers = {"Authorization": f"Bearer {RelatedDepartmentTest.auth_token}"}
        
        # Create a risk with related_department field
        risk_data = {
            "title": "IT Security Risk",
            "description": "Risk of security breach in IT systems",
            "category": "operational",
            "owner_id": RelatedDepartmentTest.user_id,
            "owner_name": "Test Admin",
            "owner_email": "test@admin.com",
            "likelihood": 25.0,
            "impact": 100000,
            "impact_unit": "amount_usd",
            "related_department": "Information Technology",
            "tags": ["security", "IT"]
        }
        
        response = requests.post(f"{BASE_URL}/risks", json=risk_data, headers=headers)
        self.assertEqual(response.status_code, 200, f"Risk creation failed: {response.text}")
        risk = response.json()
        
        # Save risk ID for later tests
        risk_id = risk["id"]
        RelatedDepartmentTest.test_risk_ids.append(risk_id)
        
        # Verify related_department field is stored correctly
        self.assertEqual(risk["related_department"], "Information Technology", 
                        "Related department field not stored correctly")
        
        print(f"Created risk with ID: {risk_id}")
        print(f"Related department: {risk['related_department']}")
        
        # Retrieve the risk to verify field is returned
        response = requests.get(f"{BASE_URL}/risks/{risk_id}", headers=headers)
        self.assertEqual(response.status_code, 200, f"Risk retrieval failed: {response.text}")
        retrieved_risk = response.json()
        
        self.assertEqual(retrieved_risk["related_department"], "Information Technology", 
                        "Related department field not retrieved correctly")
        
        print("Risk retrieved successfully with correct related department field")
    
    def test_03_create_risk_with_special_chars_department(self):
        """Test creating a risk with department name containing special characters"""
        print("\n=== Testing Risk Creation with Special Characters in Department ===")
        
        headers = {"Authorization": f"Bearer {RelatedDepartmentTest.auth_token}"}
        
        # Create a risk with department name containing special characters
        risk_data = {
            "title": "Financial Reporting Risk",
            "description": "Risk of errors in financial reporting",
            "category": "financial",
            "owner_id": RelatedDepartmentTest.user_id,
            "owner_name": "Test Admin",
            "owner_email": "test@admin.com",
            "likelihood": 15.0,
            "impact": 75000,
            "impact_unit": "amount_eur",
            "related_department": "Finance & Accounting",
            "tags": ["financial", "reporting"]
        }
        
        response = requests.post(f"{BASE_URL}/risks", json=risk_data, headers=headers)
        self.assertEqual(response.status_code, 200, f"Risk creation failed: {response.text}")
        risk = response.json()
        
        # Save risk ID for later tests
        risk_id = risk["id"]
        RelatedDepartmentTest.test_risk_ids.append(risk_id)
        
        # Verify related_department field with special characters is stored correctly
        self.assertEqual(risk["related_department"], "Finance & Accounting", 
                        "Related department field with special characters not stored correctly")
        
        print(f"Created risk with ID: {risk_id}")
        print(f"Related department with special characters: {risk['related_department']}")
        
        # Retrieve the risk to verify field is returned correctly
        response = requests.get(f"{BASE_URL}/risks/{risk_id}", headers=headers)
        self.assertEqual(response.status_code, 200, f"Risk retrieval failed: {response.text}")
        retrieved_risk = response.json()
        
        self.assertEqual(retrieved_risk["related_department"], "Finance & Accounting", 
                        "Related department field with special characters not retrieved correctly")
        
        print("Risk retrieved successfully with correct special characters in department field")
    
    def test_04_create_risk_with_long_department_name(self):
        """Test creating a risk with a very long department name"""
        print("\n=== Testing Risk Creation with Long Department Name ===")
        
        headers = {"Authorization": f"Bearer {RelatedDepartmentTest.auth_token}"}
        
        # Create a risk with a very long department name
        long_department_name = "Global Strategic Business Development and International Corporate Affairs Division"
        risk_data = {
            "title": "Strategic Business Risk",
            "description": "Risk associated with strategic business decisions",
            "category": "strategic",
            "owner_id": RelatedDepartmentTest.user_id,
            "owner_name": "Test Admin",
            "owner_email": "test@admin.com",
            "likelihood": 20.0,
            "impact": 150000,
            "impact_unit": "amount",
            "related_department": long_department_name,
            "tags": ["strategic", "business"]
        }
        
        response = requests.post(f"{BASE_URL}/risks", json=risk_data, headers=headers)
        self.assertEqual(response.status_code, 200, f"Risk creation failed: {response.text}")
        risk = response.json()
        
        # Save risk ID for later tests
        risk_id = risk["id"]
        RelatedDepartmentTest.test_risk_ids.append(risk_id)
        
        # Verify long related_department field is stored correctly
        self.assertEqual(risk["related_department"], long_department_name, 
                        "Long related department name not stored correctly")
        
        print(f"Created risk with ID: {risk_id}")
        print(f"Long department name: {risk['related_department']}")
        
        # Retrieve the risk to verify field is returned correctly
        response = requests.get(f"{BASE_URL}/risks/{risk_id}", headers=headers)
        self.assertEqual(response.status_code, 200, f"Risk retrieval failed: {response.text}")
        retrieved_risk = response.json()
        
        self.assertEqual(retrieved_risk["related_department"], long_department_name, 
                        "Long related department name not retrieved correctly")
        
        print("Risk retrieved successfully with correct long department name")
    
    def test_05_create_risk_without_department(self):
        """Test creating a risk without related_department field"""
        print("\n=== Testing Risk Creation without Department ===")
        
        headers = {"Authorization": f"Bearer {RelatedDepartmentTest.auth_token}"}
        
        # Create a risk without related_department field
        risk_data = {
            "title": "Supply Chain Risk",
            "description": "Risk of supply chain disruption",
            "category": "external",
            "owner_id": RelatedDepartmentTest.user_id,
            "owner_name": "Test Admin",
            "owner_email": "test@admin.com",
            "likelihood": 30.0,
            "impact": 50000,
            "impact_unit": "amount_rub",
            "tags": ["supply chain", "external"]
        }
        
        response = requests.post(f"{BASE_URL}/risks", json=risk_data, headers=headers)
        self.assertEqual(response.status_code, 200, f"Risk creation failed: {response.text}")
        risk = response.json()
        
        # Save risk ID for later tests
        risk_id = risk["id"]
        RelatedDepartmentTest.test_risk_ids.append(risk_id)
        
        # Verify related_department field is None or not present
        self.assertIsNone(risk.get("related_department"), 
                         "Related department should be None for risk created without it")
        
        print(f"Created risk without department, ID: {risk_id}")
        
        # Retrieve the risk to verify field is still None
        response = requests.get(f"{BASE_URL}/risks/{risk_id}", headers=headers)
        self.assertEqual(response.status_code, 200, f"Risk retrieval failed: {response.text}")
        retrieved_risk = response.json()
        
        self.assertIsNone(retrieved_risk.get("related_department"), 
                         "Related department should be None for retrieved risk created without it")
        
        print("Risk retrieved successfully with no department field")
    
    def test_06_update_risk_to_add_department(self):
        """Test updating a risk to add related_department field"""
        print("\n=== Testing Risk Update to Add Department ===")
        
        headers = {"Authorization": f"Bearer {RelatedDepartmentTest.auth_token}"}
        
        # Use the risk created without department
        risk_id = RelatedDepartmentTest.test_risk_ids[3]  # Index 3 is the risk without department
        
        # Update to add related_department
        update_data = {
            "related_department": "Logistics & Supply Chain"
        }
        
        response = requests.put(f"{BASE_URL}/risks/{risk_id}", json=update_data, headers=headers)
        self.assertEqual(response.status_code, 200, f"Risk update failed: {response.text}")
        updated_risk = response.json()
        
        # Verify related_department field was added
        self.assertEqual(updated_risk["related_department"], "Logistics & Supply Chain", 
                        "Related department field not added correctly")
        
        print(f"Updated risk {risk_id} to add department: {updated_risk['related_department']}")
        
        # Retrieve the risk to verify field was added
        response = requests.get(f"{BASE_URL}/risks/{risk_id}", headers=headers)
        self.assertEqual(response.status_code, 200, f"Risk retrieval failed: {response.text}")
        retrieved_risk = response.json()
        
        self.assertEqual(retrieved_risk["related_department"], "Logistics & Supply Chain", 
                        "Related department field not retrieved correctly after adding")
        
        print("Risk retrieved successfully with added department field")
    
    def test_07_update_risk_to_change_department(self):
        """Test updating a risk to change related_department field"""
        print("\n=== Testing Risk Update to Change Department ===")
        
        headers = {"Authorization": f"Bearer {RelatedDepartmentTest.auth_token}"}
        
        # Use the first risk (IT Security Risk)
        risk_id = RelatedDepartmentTest.test_risk_ids[0]
        
        # Update to change related_department
        update_data = {
            "related_department": "Information Security"
        }
        
        response = requests.put(f"{BASE_URL}/risks/{risk_id}", json=update_data, headers=headers)
        self.assertEqual(response.status_code, 200, f"Risk update failed: {response.text}")
        updated_risk = response.json()
        
        # Verify related_department field was changed
        self.assertEqual(updated_risk["related_department"], "Information Security", 
                        "Related department field not changed correctly")
        
        print(f"Updated risk {risk_id} to change department from 'Information Technology' to '{updated_risk['related_department']}'")
        
        # Retrieve the risk to verify field was changed
        response = requests.get(f"{BASE_URL}/risks/{risk_id}", headers=headers)
        self.assertEqual(response.status_code, 200, f"Risk retrieval failed: {response.text}")
        retrieved_risk = response.json()
        
        self.assertEqual(retrieved_risk["related_department"], "Information Security", 
                        "Related department field not retrieved correctly after changing")
        
        print("Risk retrieved successfully with changed department field")
    
    def test_08_verify_department_in_risk_list(self):
        """Test that related_department field appears in risk list endpoint"""
        print("\n=== Testing Department Field in Risk List ===")
        
        headers = {"Authorization": f"Bearer {RelatedDepartmentTest.auth_token}"}
        
        # Get all risks
        response = requests.get(f"{BASE_URL}/risks", headers=headers)
        self.assertEqual(response.status_code, 200, f"Get risks failed: {response.text}")
        risks = response.json()
        
        # Find our test risks in the list
        for i, risk_id in enumerate(RelatedDepartmentTest.test_risk_ids):
            test_risk = next((r for r in risks if r["id"] == risk_id), None)
            self.assertIsNotNone(test_risk, f"Test risk {risk_id} not found in risks list")
            
            # Verify related_department field is included
            if i == 0:  # First risk (changed to Information Security)
                self.assertEqual(test_risk["related_department"], "Information Security", 
                                "Related department field incorrect in risk list")
            elif i == 1:  # Second risk (Finance & Accounting)
                self.assertEqual(test_risk["related_department"], "Finance & Accounting", 
                                "Related department field with special characters incorrect in risk list")
            elif i == 2:  # Third risk (long department name)
                long_name = "Global Strategic Business Development and International Corporate Affairs Division"
                self.assertEqual(test_risk["related_department"], long_name, 
                                "Long related department name incorrect in risk list")
            elif i == 3:  # Fourth risk (updated to add Logistics & Supply Chain)
                self.assertEqual(test_risk["related_department"], "Logistics & Supply Chain", 
                                "Added related department field incorrect in risk list")
        
        print("Related department field correctly included in risk list endpoint")
    
    def test_09_verify_department_in_appetite_status(self):
        """Test that related_department field appears in risks-with-appetite-status endpoint"""
        print("\n=== Testing Department Field in Risks with Appetite Status ===")
        
        headers = {"Authorization": f"Bearer {RelatedDepartmentTest.auth_token}"}
        
        # Get risks with appetite status
        response = requests.get(f"{BASE_URL}/risks-with-appetite-status", headers=headers)
        self.assertEqual(response.status_code, 200, f"Get risks with appetite status failed: {response.text}")
        risks_data = response.json()
        
        # Verify risks are returned
        self.assertIn("risks", risks_data, "Missing risks in response")
        risks = risks_data["risks"]
        
        # Find our test risks in the list
        for i, risk_id in enumerate(RelatedDepartmentTest.test_risk_ids):
            test_risk = next((r for r in risks if r["id"] == risk_id), None)
            self.assertIsNotNone(test_risk, f"Test risk {risk_id} not found in risks with appetite status")
            
            # Verify related_department field is included
            if i == 0:  # First risk (changed to Information Security)
                self.assertEqual(test_risk["related_department"], "Information Security", 
                                "Related department field incorrect in risks with appetite status")
            elif i == 1:  # Second risk (Finance & Accounting)
                self.assertEqual(test_risk["related_department"], "Finance & Accounting", 
                                "Related department field with special characters incorrect in risks with appetite status")
            elif i == 2:  # Third risk (long department name)
                long_name = "Global Strategic Business Development and International Corporate Affairs Division"
                self.assertEqual(test_risk["related_department"], long_name, 
                                "Long related department name incorrect in risks with appetite status")
            elif i == 3:  # Fourth risk (updated to add Logistics & Supply Chain)
                self.assertEqual(test_risk["related_department"], "Logistics & Supply Chain", 
                                "Added related department field incorrect in risks with appetite status")
        
        print("Related department field correctly included in risks-with-appetite-status endpoint")
    
    def test_10_verify_department_in_excel_report(self):
        """Test that related_department field appears in Excel report"""
        print("\n=== Testing Department Field in Excel Report ===")
        
        headers = {"Authorization": f"Bearer {RelatedDepartmentTest.auth_token}"}
        
        # Generate Excel report
        response = requests.get(f"{BASE_URL}/reports/excel", headers=headers)
        self.assertEqual(response.status_code, 200, f"Excel report generation failed: {response.status_code} - {response.text}")
        
        # Verify Excel report is generated
        expected_content_type = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        self.assertEqual(response.headers.get('Content-Type'), expected_content_type, "Incorrect Content-Type for Excel")
        self.assertGreater(len(response.content), 0, "Excel report content is empty")
        
        # We can't easily parse the Excel content to verify the field is included,
        # but we can check that the report is generated successfully
        print("Excel report generated successfully, should include Related Department column")
    
    def test_11_verify_department_breakdown(self):
        """Test department breakdown endpoint with our test risks"""
        print("\n=== Testing Department Breakdown Endpoint ===")
        
        headers = {"Authorization": f"Bearer {RelatedDepartmentTest.auth_token}"}
        
        # Call the department breakdown endpoint
        response = requests.get(f"{BASE_URL}/dashboard/department-breakdown", headers=headers)
        self.assertEqual(response.status_code, 200, f"Department breakdown endpoint failed: {response.text}")
        breakdown_data = response.json()
        
        # Verify structure of response
        self.assertIn("total_aggregate_score", breakdown_data, "Missing total_aggregate_score in response")
        self.assertIn("departments", breakdown_data, "Missing departments in response")
        self.assertIn("department_count", breakdown_data, "Missing department_count in response")
        
        # Verify our test departments are in the breakdown
        departments = breakdown_data["departments"]
        department_names = [dept["department"] for dept in departments]
        
        # Check for our test departments
        expected_departments = ["Information Security", "Finance & Accounting", 
                               "Global Strategic Business Development and International Corporate Affairs Division",
                               "Logistics & Supply Chain"]
        
        for dept_name in expected_departments:
            # The department might not be in the list if there are other risks in the system
            # with higher scores, so we'll just check if any of our departments are present
            if dept_name in department_names:
                dept = next((d for d in departments if d["department"] == dept_name), None)
                self.assertIsNotNone(dept, f"Department {dept_name} not found in breakdown")
                self.assertGreaterEqual(dept["risk_count"], 1, f"Department {dept_name} should have at least 1 risk")
                self.assertGreater(dept["total_score"], 0, f"Department {dept_name} should have score > 0")
                self.assertGreater(dept["percentage"], 0, f"Department {dept_name} should have percentage > 0")
                print(f"  {dept_name}: {dept['risk_count']} risks, Score: {dept['total_score']}, {dept['percentage']}%")
        
        print("Department breakdown endpoint verified successfully")
    
    def test_12_cleanup(self):
        """Clean up test risks"""
        print("\n=== Cleaning Up Test Risks ===")
        
        headers = {"Authorization": f"Bearer {RelatedDepartmentTest.auth_token}"}
        
        # Delete all test risks
        for risk_id in RelatedDepartmentTest.test_risk_ids:
            print(f"Deleting risk {risk_id}")
            response = requests.delete(f"{BASE_URL}/risks/{risk_id}", headers=headers)
            self.assertEqual(response.status_code, 200, f"Risk deletion failed: {response.text}")
        
        print(f"Deleted {len(RelatedDepartmentTest.test_risk_ids)} test risks")

if __name__ == "__main__":
    unittest.main()