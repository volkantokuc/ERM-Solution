import requests
import json
import unittest
import logging
from datetime import datetime, timedelta

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Base URL from frontend/.env
BASE_URL = "https://84a321e7-bc1e-48f3-a2a8-dfdd5e322ea6.preview.emergentagent.com/api"

class RiskCalculationTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.test_user = {
            "email": "risk.tester@company.com",
            "password": "secure456",
            "full_name": "Risk Tester",
            "role": "risk_owner"
        }
        cls.auth_token = None
        cls.user_id = None
        cls.test_risks = []
    
    def test_01_register_user(self):
        """Test user registration for risk calculation tests"""
        print("\n=== Registering Test User ===")
        
        # Register a new user
        response = requests.post(f"{BASE_URL}/auth/register", json=self.test_user)
        
        # If user already exists, this is fine for our test
        if response.status_code == 400 and "Email already registered" in response.text:
            print("User already exists, proceeding with login")
            return
        
        self.assertEqual(response.status_code, 200, f"Registration failed: {response.text}")
        user_data = response.json()
        self.assertEqual(user_data["email"], self.test_user["email"])
        print("User registration successful")
    
    def test_02_login_user(self):
        """Test user login to get authentication token"""
        print("\n=== Logging in Test User ===")
        
        # Login with created credentials
        login_data = {
            "email": self.test_user["email"],
            "password": self.test_user["password"]
        }
        response = requests.post(f"{BASE_URL}/auth/login", json=login_data)
        
        self.assertEqual(response.status_code, 200, f"Login failed: {response.text}")
        login_response = response.json()
        
        # Verify token is returned
        self.assertIn("access_token", login_response, "No access token in response")
        
        # Save token and user ID for subsequent tests
        RiskCalculationTest.auth_token = login_response["access_token"]
        RiskCalculationTest.user_id = login_response["user"]["id"]
        
        print(f"Login successful, received token: {RiskCalculationTest.auth_token[:10]}...")
    
    def test_03_create_risk_example1(self):
        """Test risk creation with specific values - Example 1"""
        print("\n=== Testing Risk Creation - Example 1 ===")
        
        # Create a risk with likelihood = 25.5%, impact = 15
        risk_data = {
            "title": "Test Risk - Example 1",
            "description": "Risk with likelihood = 25.5%, impact = 15",
            "category": "financial",
            "owner_id": RiskCalculationTest.user_id,
            "owner_name": "Risk Tester",
            "owner_email": "risk.tester@company.com",
            "likelihood": 25.5,  # 25.5%
            "impact": 15,        # 15 units
            "impact_unit": "%",  # Using percentage unit
            "tags": ["test", "example1"]
        }
        
        headers = {"Authorization": f"Bearer {RiskCalculationTest.auth_token}"}
        response = requests.post(f"{BASE_URL}/risks", json=risk_data, headers=headers)
        
        self.assertEqual(response.status_code, 200, f"Risk creation failed: {response.text}")
        risk = response.json()
        
        # Verify risk data
        self.assertEqual(risk["title"], risk_data["title"])
        self.assertEqual(risk["likelihood"], risk_data["likelihood"])
        self.assertEqual(risk["impact"], risk_data["impact"])
        
        # Verify score calculation: 25.5 × 15 = 382.5
        expected_score = 25.5 * 15
        self.assertEqual(risk["inherent_score"], expected_score, 
                         f"Incorrect inherent risk score calculation. Expected: {expected_score}, Got: {risk['inherent_score']}")
        
        # Save risk ID
        RiskCalculationTest.test_risks.append(risk["id"])
        
        print(f"Risk created successfully with ID: {risk['id']}")
        print(f"Inherent score calculated correctly: {risk['inherent_score']} (25.5 × 15 = {expected_score})")
    
    def test_04_create_risk_example2(self):
        """Test risk creation with specific values - Example 2"""
        print("\n=== Testing Risk Creation - Example 2 ===")
        
        # Create a risk with likelihood = 50%, impact = 3
        risk_data = {
            "title": "Test Risk - Example 2",
            "description": "Risk with likelihood = 50%, impact = 3",
            "category": "operational",
            "owner_id": RiskCalculationTest.user_id,
            "owner_name": "Risk Tester",
            "owner_email": "risk.tester@company.com",
            "likelihood": 50,    # 50%
            "impact": 3,         # 3 units
            "impact_unit": "days", # Using days unit
            "tags": ["test", "example2"]
        }
        
        headers = {"Authorization": f"Bearer {RiskCalculationTest.auth_token}"}
        response = requests.post(f"{BASE_URL}/risks", json=risk_data, headers=headers)
        
        self.assertEqual(response.status_code, 200, f"Risk creation failed: {response.text}")
        risk = response.json()
        
        # Verify risk data
        self.assertEqual(risk["likelihood"], risk_data["likelihood"])
        self.assertEqual(risk["impact"], risk_data["impact"])
        
        # Verify score calculation: 50 × 3 = 150
        expected_score = 50 * 3
        self.assertEqual(risk["inherent_score"], expected_score, 
                         f"Incorrect inherent risk score calculation. Expected: {expected_score}, Got: {risk['inherent_score']}")
        
        # Save risk ID
        RiskCalculationTest.test_risks.append(risk["id"])
        
        print(f"Risk created successfully with ID: {risk['id']}")
        print(f"Inherent score calculated correctly: {risk['inherent_score']} (50 × 3 = {expected_score})")
    
    def test_05_create_risk_example3(self):
        """Test risk creation with specific values - Example 3"""
        print("\n=== Testing Risk Creation - Example 3 ===")
        
        # Create a risk with likelihood = 10.2%, impact = 7.8
        risk_data = {
            "title": "Test Risk - Example 3",
            "description": "Risk with likelihood = 10.2%, impact = 7.8",
            "category": "market",
            "owner_id": RiskCalculationTest.user_id,
            "owner_name": "Risk Tester",
            "owner_email": "risk.tester@company.com",
            "likelihood": 10.2,  # 10.2%
            "impact": 7.8,       # 7.8 units
            "impact_unit": "amount", # Using amount unit
            "tags": ["test", "example3"]
        }
        
        headers = {"Authorization": f"Bearer {RiskCalculationTest.auth_token}"}
        response = requests.post(f"{BASE_URL}/risks", json=risk_data, headers=headers)
        
        self.assertEqual(response.status_code, 200, f"Risk creation failed: {response.text}")
        risk = response.json()
        
        # Verify risk data
        self.assertEqual(risk["likelihood"], risk_data["likelihood"])
        self.assertEqual(risk["impact"], risk_data["impact"])
        
        # Verify score calculation: 10.2 × 7.8 = 79.56
        expected_score = 10.2 * 7.8
        self.assertEqual(risk["inherent_score"], expected_score, 
                         f"Incorrect inherent risk score calculation. Expected: {expected_score}, Got: {risk['inherent_score']}")
        
        # Save risk ID
        RiskCalculationTest.test_risks.append(risk["id"])
        
        print(f"Risk created successfully with ID: {risk['id']}")
        print(f"Inherent score calculated correctly: {risk['inherent_score']} (10.2 × 7.8 = {expected_score})")
    
    def test_06_update_risk_likelihood(self):
        """Test updating risk likelihood and verifying score recalculation"""
        print("\n=== Testing Risk Update (Likelihood) ===")
        
        # Use the first risk we created
        if not RiskCalculationTest.test_risks:
            self.skipTest("No risk available for update test")
        
        risk_id = RiskCalculationTest.test_risks[0]
        
        # Get current risk data
        headers = {"Authorization": f"Bearer {RiskCalculationTest.auth_token}"}
        response = requests.get(f"{BASE_URL}/risks/{risk_id}", headers=headers)
        self.assertEqual(response.status_code, 200)
        current_risk = response.json()
        
        # Update risk likelihood to 30%
        update_data = {
            "likelihood": 30.0
        }
        
        response = requests.put(f"{BASE_URL}/risks/{risk_id}", json=update_data, headers=headers)
        
        self.assertEqual(response.status_code, 200, f"Risk update failed: {response.text}")
        updated_risk = response.json()
        
        # Verify likelihood updated
        self.assertEqual(updated_risk["likelihood"], 30.0, "Likelihood not updated correctly")
        
        # Verify score recalculated: 30 × 15 = 450
        expected_score = 30.0 * current_risk["impact"]
        self.assertEqual(updated_risk["inherent_score"], expected_score, 
                         f"Score not recalculated correctly after update. Expected: {expected_score}, Got: {updated_risk['inherent_score']}")
        
        print(f"Risk likelihood updated successfully, new score: {updated_risk['inherent_score']} (30 × {current_risk['impact']} = {expected_score})")
    
    def test_07_update_risk_impact(self):
        """Test updating risk impact and verifying score recalculation"""
        print("\n=== Testing Risk Update (Impact) ===")
        
        # Use the second risk we created
        if len(RiskCalculationTest.test_risks) < 2:
            self.skipTest("No risk available for update test")
        
        risk_id = RiskCalculationTest.test_risks[1]
        
        # Get current risk data
        headers = {"Authorization": f"Bearer {RiskCalculationTest.auth_token}"}
        response = requests.get(f"{BASE_URL}/risks/{risk_id}", headers=headers)
        self.assertEqual(response.status_code, 200)
        current_risk = response.json()
        
        # Update risk impact to 5
        update_data = {
            "impact": 5.0
        }
        
        response = requests.put(f"{BASE_URL}/risks/{risk_id}", json=update_data, headers=headers)
        
        self.assertEqual(response.status_code, 200, f"Risk update failed: {response.text}")
        updated_risk = response.json()
        
        # Verify impact updated
        self.assertEqual(updated_risk["impact"], 5.0, "Impact not updated correctly")
        
        # Verify score recalculated: 50 × 5 = 250
        expected_score = current_risk["likelihood"] * 5.0
        self.assertEqual(updated_risk["inherent_score"], expected_score, 
                         f"Score not recalculated correctly after update. Expected: {expected_score}, Got: {updated_risk['inherent_score']}")
        
        print(f"Risk impact updated successfully, new score: {updated_risk['inherent_score']} ({current_risk['likelihood']} × 5 = {expected_score})")
    
    def test_08_residual_risk_calculation(self):
        """Test residual risk calculation"""
        print("\n=== Testing Residual Risk Calculation ===")
        
        # Create a risk with residual likelihood and impact values
        risk_data = {
            "title": "Test Risk with Residual Values",
            "description": "Risk with residual likelihood = 15%, residual impact = 2.5",
            "category": "compliance_reputational",
            "owner_id": RiskCalculationTest.user_id,
            "owner_name": "Risk Tester",
            "owner_email": "risk.tester@company.com",
            "likelihood": 40,    # 40%
            "impact": 8,         # 8 units
            "impact_unit": "count", # Using count unit
            "residual_likelihood": 15,  # 15%
            "residual_impact": 2.5,     # 2.5 units
            "tags": ["test", "residual"]
        }
        
        headers = {"Authorization": f"Bearer {RiskCalculationTest.auth_token}"}
        response = requests.post(f"{BASE_URL}/risks", json=risk_data, headers=headers)
        
        self.assertEqual(response.status_code, 200, f"Risk creation failed: {response.text}")
        risk = response.json()
        
        # Verify inherent score calculation: 40 × 8 = 320
        expected_inherent_score = 40 * 8
        self.assertEqual(risk["inherent_score"], expected_inherent_score, 
                         f"Incorrect inherent risk score. Expected: {expected_inherent_score}, Got: {risk['inherent_score']}")
        
        # Verify residual score calculation: 15 × 2.5 = 37.5
        expected_residual_score = 15 * 2.5
        self.assertEqual(risk["residual_score"], expected_residual_score, 
                         f"Incorrect residual risk score. Expected: {expected_residual_score}, Got: {risk['residual_score']}")
        
        # Save risk ID
        RiskCalculationTest.test_risks.append(risk["id"])
        
        print(f"Risk created successfully with ID: {risk['id']}")
        print(f"Inherent score calculated correctly: {risk['inherent_score']} (40 × 8 = {expected_inherent_score})")
        print(f"Residual score calculated correctly: {risk['residual_score']} (15 × 2.5 = {expected_residual_score})")
    
    def test_09_different_impact_units(self):
        """Test that calculation works regardless of impact unit"""
        print("\n=== Testing Different Impact Units ===")
        
        # Create risks with different units but same numeric values
        units = ["%", "amount", "days", "count", "score"]
        test_likelihood = 20
        test_impact = 4
        expected_score = test_likelihood * test_impact
        
        for i, unit in enumerate(units):
            risk_data = {
                "title": f"Test Risk - {unit} Unit",
                "description": f"Risk with impact_unit = {unit}",
                "category": "strategic",
                "owner_id": RiskCalculationTest.user_id,
                "owner_name": "Risk Tester",
                "owner_email": "risk.tester@company.com",
                "likelihood": test_likelihood,
                "impact": test_impact,
                "impact_unit": unit,
                "tags": ["test", f"unit-{unit}"]
            }
            
            headers = {"Authorization": f"Bearer {RiskCalculationTest.auth_token}"}
            response = requests.post(f"{BASE_URL}/risks", json=risk_data, headers=headers)
            
            self.assertEqual(response.status_code, 200, f"Risk creation with {unit} unit failed: {response.text}")
            risk = response.json()
            
            # Verify score calculation is the same regardless of unit: 20 × 4 = 80
            self.assertEqual(risk["inherent_score"], expected_score, 
                            f"Incorrect score for {unit} unit. Expected: {expected_score}, Got: {risk['inherent_score']}")
            
            print(f"Risk with {unit} unit created successfully, score: {risk['inherent_score']} (20 × 4 = {expected_score})")
    
    def test_10_api_response_verification(self):
        """Verify GET /api/risks returns risks with correct calculated scores"""
        print("\n=== Verifying API Response with Correct Scores ===")
        
        headers = {"Authorization": f"Bearer {RiskCalculationTest.auth_token}"}
        response = requests.get(f"{BASE_URL}/risks", headers=headers)
        
        self.assertEqual(response.status_code, 200, f"Get risks failed: {response.text}")
        risks = response.json()
        
        # Verify our test risks are in the list
        for risk_id in RiskCalculationTest.test_risks:
            risk = next((r for r in risks if r["id"] == risk_id), None)
            self.assertIsNotNone(risk, f"Test risk {risk_id} not found in risks list")
            
            # Verify score is calculated as likelihood × impact
            expected_score = risk["likelihood"] * risk["impact"]
            self.assertEqual(risk["inherent_score"], expected_score, 
                            f"Incorrect score for risk {risk_id}. Expected: {expected_score}, Got: {risk['inherent_score']}")
            
            # If residual values exist, verify residual score
            if risk["residual_likelihood"] is not None and risk["residual_impact"] is not None:
                expected_residual_score = risk["residual_likelihood"] * risk["residual_impact"]
                self.assertEqual(risk["residual_score"], expected_residual_score, 
                                f"Incorrect residual score for risk {risk_id}. Expected: {expected_residual_score}, Got: {risk['residual_score']}")
        
        print(f"Verified {len(RiskCalculationTest.test_risks)} test risks have correct scores in API response")
        print("All risks use the simple multiplication formula (impact × likelihood)")

if __name__ == "__main__":
    # Run tests in order
    unittest.main(verbosity=2)