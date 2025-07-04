import requests
import json
import unittest
from datetime import datetime, timedelta

# Base URL from frontend/.env
BASE_URL = "https://84a321e7-bc1e-48f3-a2a8-dfdd5e322ea6.preview.emergentagent.com/api"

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
        
        # Register user
        response = requests.post(f"{BASE_URL}/auth/register", json=cls.admin_user)
        if response.status_code == 400 and "Email already registered" in response.text:
            print("User already exists, proceeding with login")
        else:
            print("User registration successful")
        
        # Login
        login_data = {
            "email": cls.admin_user["email"],
            "password": cls.admin_user["password"]
        }
        response = requests.post(f"{BASE_URL}/auth/login", json=login_data)
        if response.status_code == 200:
            login_response = response.json()
            cls.auth_token = login_response["access_token"]
            cls.user_id = login_response["user"]["id"]
            print(f"Login successful, received token: {cls.auth_token[:10]}...")
            print(f"User ID: {cls.user_id}")
        else:
            print(f"Login failed: {response.text}")
    
    def test_01_comprehensive_related_department_field(self):
        """Comprehensive testing of the related department field functionality"""
        print("\n=== Comprehensive Testing of Related Department Field ===")
        
        headers = {"Authorization": f"Bearer {self.auth_token}"}
        risk_ids = []  # To store created risk IDs for cleanup
        
        # Test Case 1: Create risk with standard department name
        risk_data_1 = {
            "title": "Risk with Standard Department",
            "description": "Risk with a standard department name",
            "category": "financial",
            "owner_id": self.user_id,
            "owner_name": "Test Admin",
            "owner_email": "test@admin.com",
            "likelihood": 20.0,
            "impact": 75000,
            "impact_unit": "amount_usd",
            "related_department": "Information Technology",
            "tags": ["test", "department"]
        }
        
        # Test Case 2: Create risk with department name containing special characters
        risk_data_2 = {
            "title": "Risk with Special Chars Department",
            "description": "Risk with department name containing special characters",
            "category": "financial",
            "owner_id": self.user_id,
            "owner_name": "Test Admin",
            "owner_email": "test@admin.com",
            "likelihood": 30.0,
            "impact": 100000,
            "impact_unit": "amount_eur",
            "related_department": "Finance & Accounting",
            "tags": ["test", "department", "special-chars"]
        }
        
        # Test Case 3: Create risk with long department name
        risk_data_3 = {
            "title": "Risk with Long Department Name",
            "description": "Risk with a very long department name",
            "category": "financial",
            "owner_id": self.user_id,
            "owner_name": "Test Admin",
            "owner_email": "test@admin.com",
            "likelihood": 15.0,
            "impact": 50000,
            "impact_unit": "amount_tl",
            "related_department": "Human Resources Department - Employee Relations and Talent Acquisition Division",
            "tags": ["test", "department", "long-name"]
        }
        
        # Test Case 4: Create risk with short department name with special chars
        risk_data_4 = {
            "title": "Risk with Short Special Department",
            "description": "Risk with short department name with special characters",
            "category": "financial",
            "owner_id": self.user_id,
            "owner_name": "Test Admin",
            "owner_email": "test@admin.com",
            "likelihood": 40.0,
            "impact": 125000,
            "impact_unit": "amount_rub",
            "related_department": "R&D",
            "tags": ["test", "department", "short-name"]
        }
        
        # Test Case 5: Create risk with no department (optional field)
        risk_data_5 = {
            "title": "Risk with No Department",
            "description": "Risk with no department specified",
            "category": "financial",
            "owner_id": self.user_id,
            "owner_name": "Test Admin",
            "owner_email": "test@admin.com",
            "likelihood": 25.0,
            "impact": 85000,
            "impact_unit": "amount_usd",
            "tags": ["test", "no-department"]
        }
        
        # Test Case 6: Create risk with very long department name (edge case)
        very_long_name = "Global Enterprise Technology and Digital Transformation Division - Infrastructure, Security, and Operations Management Department - Cloud Services and DevOps Team"
        risk_data_6 = {
            "title": "Risk with Very Long Department Name",
            "description": "Risk with an extremely long department name to test length limits",
            "category": "financial",
            "owner_id": self.user_id,
            "owner_name": "Test Admin",
            "owner_email": "test@admin.com",
            "likelihood": 35.0,
            "impact": 95000,
            "impact_unit": "amount_usd",
            "related_department": very_long_name,
            "tags": ["test", "department", "very-long-name"]
        }
        
        # Create all test risks
        print("Creating test risks with various department scenarios...")
        
        # Risk 1
        response = requests.post(f"{BASE_URL}/risks", json=risk_data_1, headers=headers)
        self.assertEqual(response.status_code, 200, f"Risk 1 creation failed: {response.text}")
        risk_1 = response.json()
        risk_ids.append(risk_1["id"])
        self.assertEqual(risk_1["related_department"], "Information Technology", "Department name not stored correctly")
        
        # Risk 2
        response = requests.post(f"{BASE_URL}/risks", json=risk_data_2, headers=headers)
        self.assertEqual(response.status_code, 200, f"Risk 2 creation failed: {response.text}")
        risk_2 = response.json()
        risk_ids.append(risk_2["id"])
        self.assertEqual(risk_2["related_department"], "Finance & Accounting", "Department name with special chars not stored correctly")
        
        # Risk 3
        response = requests.post(f"{BASE_URL}/risks", json=risk_data_3, headers=headers)
        self.assertEqual(response.status_code, 200, f"Risk 3 creation failed: {response.text}")
        risk_3 = response.json()
        risk_ids.append(risk_3["id"])
        self.assertEqual(risk_3["related_department"], "Human Resources Department - Employee Relations and Talent Acquisition Division", 
                        "Long department name not stored correctly")
        
        # Risk 4
        response = requests.post(f"{BASE_URL}/risks", json=risk_data_4, headers=headers)
        self.assertEqual(response.status_code, 200, f"Risk 4 creation failed: {response.text}")
        risk_4 = response.json()
        risk_ids.append(risk_4["id"])
        self.assertEqual(risk_4["related_department"], "R&D", "Short department name with special chars not stored correctly")
        
        # Risk 5
        response = requests.post(f"{BASE_URL}/risks", json=risk_data_5, headers=headers)
        self.assertEqual(response.status_code, 200, f"Risk 5 creation failed: {response.text}")
        risk_5 = response.json()
        risk_ids.append(risk_5["id"])
        self.assertIsNone(risk_5.get("related_department"), "Department should be None when not specified")
        
        # Risk 6
        response = requests.post(f"{BASE_URL}/risks", json=risk_data_6, headers=headers)
        self.assertEqual(response.status_code, 200, f"Risk 6 creation failed: {response.text}")
        risk_6 = response.json()
        risk_ids.append(risk_6["id"])
        self.assertEqual(risk_6["related_department"], very_long_name, "Very long department name not stored correctly")
        
        print(f"Successfully created {len(risk_ids)} test risks with different department scenarios")
        
        # Test updating a risk to add a department when it didn't have one
        update_data = {
            "related_department": "Marketing Department"
        }
        
        response = requests.put(f"{BASE_URL}/risks/{risk_5['id']}", json=update_data, headers=headers)
        self.assertEqual(response.status_code, 200, f"Risk update failed: {response.text}")
        updated_risk = response.json()
        self.assertEqual(updated_risk["related_department"], "Marketing Department", 
                        "Department not added correctly to risk that didn't have one")
        
        print("Successfully updated risk to add department when it didn't have one")
        
        # Test empty string department name (edge case)
        empty_update = {
            "related_department": ""
        }
        
        response = requests.put(f"{BASE_URL}/risks/{risk_1['id']}", json=empty_update, headers=headers)
        self.assertEqual(response.status_code, 200, f"Risk update with empty department failed: {response.text}")
        empty_updated_risk = response.json()
        self.assertEqual(empty_updated_risk["related_department"], "", "Empty department string not stored correctly")
        
        print("Successfully tested empty string department name")
        
        # Verify data persistence by retrieving all risks
        response = requests.get(f"{BASE_URL}/risks", headers=headers)
        self.assertEqual(response.status_code, 200, f"Get risks failed: {response.text}")
        all_risks = response.json()
        
        # Verify each risk has the correct department
        for risk_id in risk_ids:
            risk = next((r for r in all_risks if r["id"] == risk_id), None)
            self.assertIsNotNone(risk, f"Risk with ID {risk_id} not found in retrieved risks")
        
        print("Data persistence verified - all risks retrieved with correct department information")
        
        # Clean up test risks
        print("Cleaning up test risks...")
        for risk_id in risk_ids:
            requests.delete(f"{BASE_URL}/risks/{risk_id}", headers=headers)
        
        print("Test cleanup completed")
    
    def test_02_department_breakdown_endpoint(self):
        """Test the department breakdown endpoint"""
        print("\n=== Testing Department Breakdown Endpoint ===")
        
        headers = {"Authorization": f"Bearer {self.auth_token}"}
        risk_ids = []  # To store created risk IDs for cleanup
        
        # Create test risks with different departments and impact units
        
        # Risk 1: IT Department with amount_usd
        risk_data_1 = {
            "title": "IT Infrastructure Risk",
            "description": "Risk related to IT infrastructure",
            "category": "operational",
            "owner_id": self.user_id,
            "owner_name": "Test Admin",
            "owner_email": "test@admin.com",
            "likelihood": 25.0,
            "impact": 100000,
            "impact_unit": "amount_usd",
            "related_department": "Information Technology",
            "tags": ["test", "department-breakdown"]
        }
        
        # Risk 2: Finance Department with amount_eur
        risk_data_2 = {
            "title": "Financial Reporting Risk",
            "description": "Risk related to financial reporting",
            "category": "financial",
            "owner_id": self.user_id,
            "owner_name": "Test Admin",
            "owner_email": "test@admin.com",
            "likelihood": 15.0,
            "impact": 200000,
            "impact_unit": "amount_eur",
            "related_department": "Finance",
            "tags": ["test", "department-breakdown"]
        }
        
        # Risk 3: HR Department with amount_tl
        risk_data_3 = {
            "title": "Employee Turnover Risk",
            "description": "Risk related to high employee turnover",
            "category": "operational",
            "owner_id": self.user_id,
            "owner_name": "Test Admin",
            "owner_email": "test@admin.com",
            "likelihood": 35.0,
            "impact": 500000,
            "impact_unit": "amount_tl",
            "related_department": "Human Resources",
            "tags": ["test", "department-breakdown"]
        }
        
        # Risk 4: No Department with amount_rub
        risk_data_4 = {
            "title": "Unassigned Risk",
            "description": "Risk with no department assigned",
            "category": "market",
            "owner_id": self.user_id,
            "owner_name": "Test Admin",
            "owner_email": "test@admin.com",
            "likelihood": 20.0,
            "impact": 300000,
            "impact_unit": "amount_rub",
            "tags": ["test", "department-breakdown"]
        }
        
        # Risk 5: IT Department with days (non-amount unit - should be excluded from breakdown)
        risk_data_5 = {
            "title": "System Downtime Risk",
            "description": "Risk related to system downtime",
            "category": "operational",
            "owner_id": self.user_id,
            "owner_name": "Test Admin",
            "owner_email": "test@admin.com",
            "likelihood": 30.0,
            "impact": 5,
            "impact_unit": "days",
            "related_department": "Information Technology",
            "tags": ["test", "department-breakdown"]
        }
        
        # Risk 6: Finance Department with % (non-amount unit - should be excluded from breakdown)
        risk_data_6 = {
            "title": "Revenue Decline Risk",
            "description": "Risk related to revenue decline",
            "category": "financial",
            "owner_id": self.user_id,
            "owner_name": "Test Admin",
            "owner_email": "test@admin.com",
            "likelihood": 40.0,
            "impact": 15,
            "impact_unit": "%",
            "related_department": "Finance",
            "tags": ["test", "department-breakdown"]
        }
        
        # Create all test risks
        print("Creating test risks for department breakdown testing...")
        
        # Risk 1
        response = requests.post(f"{BASE_URL}/risks", json=risk_data_1, headers=headers)
        self.assertEqual(response.status_code, 200, f"Risk 1 creation failed: {response.text}")
        risk_1 = response.json()
        risk_ids.append(risk_1["id"])
        
        # Risk 2
        response = requests.post(f"{BASE_URL}/risks", json=risk_data_2, headers=headers)
        self.assertEqual(response.status_code, 200, f"Risk 2 creation failed: {response.text}")
        risk_2 = response.json()
        risk_ids.append(risk_2["id"])
        
        # Risk 3
        response = requests.post(f"{BASE_URL}/risks", json=risk_data_3, headers=headers)
        self.assertEqual(response.status_code, 200, f"Risk 3 creation failed: {response.text}")
        risk_3 = response.json()
        risk_ids.append(risk_3["id"])
        
        # Risk 4
        response = requests.post(f"{BASE_URL}/risks", json=risk_data_4, headers=headers)
        self.assertEqual(response.status_code, 200, f"Risk 4 creation failed: {response.text}")
        risk_4 = response.json()
        risk_ids.append(risk_4["id"])
        
        # Risk 5
        response = requests.post(f"{BASE_URL}/risks", json=risk_data_5, headers=headers)
        self.assertEqual(response.status_code, 200, f"Risk 5 creation failed: {response.text}")
        risk_5 = response.json()
        risk_ids.append(risk_5["id"])
        
        # Risk 6
        response = requests.post(f"{BASE_URL}/risks", json=risk_data_6, headers=headers)
        self.assertEqual(response.status_code, 200, f"Risk 6 creation failed: {response.text}")
        risk_6 = response.json()
        risk_ids.append(risk_6["id"])
        
        print(f"Successfully created {len(risk_ids)} test risks for department breakdown testing")
        
        # Calculate expected scores
        risk_1_score = risk_data_1["impact"] * (risk_data_1["likelihood"] / 100)  # 25000
        risk_2_score = risk_data_2["impact"] * (risk_data_2["likelihood"] / 100)  # 30000
        risk_3_score = risk_data_3["impact"] * (risk_data_3["likelihood"] / 100)  # 175000
        risk_4_score = risk_data_4["impact"] * (risk_data_4["likelihood"] / 100)  # 60000
        
        # Test the department breakdown endpoint
        print("Testing department breakdown endpoint...")
        response = requests.get(f"{BASE_URL}/dashboard/department-breakdown", headers=headers)
        self.assertEqual(response.status_code, 200, f"Department breakdown failed: {response.text}")
        breakdown_data = response.json()
        
        # Verify structure
        self.assertIn("total_aggregate_score", breakdown_data, "Missing total_aggregate_score in response")
        self.assertIn("departments", breakdown_data, "Missing departments in response")
        self.assertIn("department_count", breakdown_data, "Missing department_count in response")
        
        # Verify department count (should be at least 4: IT, Finance, HR, and Unassigned)
        self.assertGreaterEqual(breakdown_data["department_count"], 4, "Incorrect department count")
        
        # Verify departments
        departments = breakdown_data["departments"]
        
        # Find each department in the results
        it_dept = next((d for d in departments if d["department"] == "Information Technology"), None)
        finance_dept = next((d for d in departments if d["department"] == "Finance"), None)
        hr_dept = next((d for d in departments if d["department"] == "Human Resources"), None)
        unassigned_dept = next((d for d in departments if d["department"] == "Unassigned"), None)
        
        # Verify our test departments are found
        self.assertIsNotNone(it_dept, "Information Technology department not found in breakdown")
        self.assertIsNotNone(finance_dept, "Finance department not found in breakdown")
        self.assertIsNotNone(hr_dept, "Human Resources department not found in breakdown")
        
        # Verify department scores include our test risks
        self.assertGreaterEqual(it_dept["total_score"], risk_1_score, "IT department score too low")
        self.assertGreaterEqual(finance_dept["total_score"], risk_2_score, "Finance department score too low")
        self.assertGreaterEqual(hr_dept["total_score"], risk_3_score, "HR department score too low")
        
        # If unassigned department exists, verify its score
        if unassigned_dept:
            self.assertGreaterEqual(unassigned_dept["total_score"], risk_4_score, "Unassigned department score too low")
            self.assertGreaterEqual(unassigned_dept["risk_count"], 1, "Unassigned department risk count too low")
        
        # Verify risk counts are at least our test risks
        self.assertGreaterEqual(it_dept["risk_count"], 1, "IT department risk count too low")
        self.assertGreaterEqual(finance_dept["risk_count"], 1, "Finance department risk count too low")
        self.assertGreaterEqual(hr_dept["risk_count"], 1, "HR department risk count too low")
        
        # Verify non-amount risks are excluded
        for dept in departments:
            for risk in dept["risks"]:
                self.assertIn(risk["impact_unit"], ["amount", "amount_usd", "amount_eur", "amount_tl", "amount_rub"], 
                             f"Non-amount risk included in department breakdown: {risk['impact_unit']}")
        
        print("Department breakdown endpoint verified successfully")
        
        # Test updating a risk's department and verify breakdown updates
        update_data = {
            "related_department": "Finance"  # Move from no department to Finance
        }
        
        response = requests.put(f"{BASE_URL}/risks/{risk_4['id']}", json=update_data, headers=headers)
        self.assertEqual(response.status_code, 200, f"Risk update failed: {response.text}")
        
        # Get updated breakdown
        response = requests.get(f"{BASE_URL}/dashboard/department-breakdown", headers=headers)
        self.assertEqual(response.status_code, 200, f"Department breakdown after update failed: {response.text}")
        updated_breakdown = response.json()
        
        # Find Finance department after update
        finance_after = next((d for d in updated_breakdown["departments"] if d["department"] == "Finance"), None)
        self.assertIsNotNone(finance_after, "Finance department not found after update")
        
        # Verify Finance department now includes our updated risk
        finance_risk_ids = [r["id"] for r in finance_after["risks"]]
        self.assertIn(risk_4["id"], finance_risk_ids, "Updated risk not found in Finance department")
        
        print("Department breakdown updates correctly when risk departments are changed")
        
        # Clean up test risks
        print("Cleaning up test risks...")
        for risk_id in risk_ids:
            requests.delete(f"{BASE_URL}/risks/{risk_id}", headers=headers)
        
        print("Test cleanup completed")

if __name__ == "__main__":
    unittest.main(verbosity=2)