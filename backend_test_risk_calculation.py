import requests
import json
import unittest
import logging

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Base URL from frontend/.env
BASE_URL = "https://296fe896-dbab-4643-9cef-30486580cbb2.preview.emergentagent.com/api"

class RiskCalculationTest(unittest.TestCase):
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
        cls.risk_ids = []
    
    def test_01_login_user(self):
        """Test user login to get authentication token"""
        print("\n=== Testing User Login ===")
        
        # Login with credentials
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
        RiskCalculationTest.auth_token = login_response["access_token"]
        RiskCalculationTest.user_id = login_response["user"]["id"]
        
        print(f"Login successful, received token: {RiskCalculationTest.auth_token[:10]}...")
        print(f"User ID: {RiskCalculationTest.user_id}")
    
    def test_02_user_example_risk_calculation(self):
        """Test the user's specific example: likelihood 25%, impact 100,000"""
        print("\n=== Testing User Example Risk Calculation ===")
        
        # Create a risk with the user's example values
        risk_data = {
            "title": "User Example Risk",
            "description": "Testing with likelihood 25% and impact 100,000",
            "category": "financial",
            "owner_id": RiskCalculationTest.user_id,
            "owner_name": "Test Admin",
            "owner_email": "test@admin.com",
            "likelihood": 25,  # 25%
            "impact": 100000,  # 100,000
            "impact_unit": "amount",
            "tags": ["test", "user_example"]
        }
        
        headers = {"Authorization": f"Bearer {RiskCalculationTest.auth_token}"}
        response = requests.post(f"{BASE_URL}/risks", json=risk_data, headers=headers)
        
        self.assertEqual(response.status_code, 200, f"Risk creation failed: {response.text}")
        risk = response.json()
        
        # Save risk ID for cleanup
        RiskCalculationTest.risk_ids.append(risk["id"])
        
        # Verify risk data
        self.assertEqual(risk["title"], risk_data["title"])
        self.assertEqual(risk["likelihood"], risk_data["likelihood"])
        self.assertEqual(risk["impact"], risk_data["impact"])
        
        # Verify score calculation: 25% (0.25) × 100,000 = 25,000
        expected_score = 25000  # 0.25 * 100000
        self.assertEqual(risk["inherent_score"], expected_score, 
                         f"Incorrect inherent risk score calculation. Expected: {expected_score}, Got: {risk['inherent_score']}")
        
        print(f"Risk created successfully with ID: {risk['id']}")
        print(f"Likelihood: {risk['likelihood']}%, Impact: {risk['impact']}")
        print(f"Calculated Score: {risk['inherent_score']} (Expected: {expected_score})")
    
    def test_03_additional_test_case_1(self):
        """Test case 1: likelihood 50%, impact 200,000"""
        print("\n=== Testing Additional Case 1 ===")
        
        # Create a risk with test case 1 values
        risk_data = {
            "title": "Test Case 1 Risk",
            "description": "Testing with likelihood 50% and impact 200,000",
            "category": "financial",
            "owner_id": RiskCalculationTest.user_id,
            "owner_name": "Test Admin",
            "owner_email": "test@admin.com",
            "likelihood": 50,  # 50%
            "impact": 200000,  # 200,000
            "impact_unit": "amount",
            "tags": ["test", "case1"]
        }
        
        headers = {"Authorization": f"Bearer {RiskCalculationTest.auth_token}"}
        response = requests.post(f"{BASE_URL}/risks", json=risk_data, headers=headers)
        
        self.assertEqual(response.status_code, 200, f"Risk creation failed: {response.text}")
        risk = response.json()
        
        # Save risk ID for cleanup
        RiskCalculationTest.risk_ids.append(risk["id"])
        
        # Verify score calculation: 50% (0.50) × 200,000 = 100,000
        expected_score = 100000  # 0.50 * 200000
        self.assertEqual(risk["inherent_score"], expected_score, 
                         f"Incorrect inherent risk score calculation. Expected: {expected_score}, Got: {risk['inherent_score']}")
        
        print(f"Risk created successfully with ID: {risk['id']}")
        print(f"Likelihood: {risk['likelihood']}%, Impact: {risk['impact']}")
        print(f"Calculated Score: {risk['inherent_score']} (Expected: {expected_score})")
    
    def test_04_additional_test_case_2(self):
        """Test case 2: likelihood 10%, impact 50,000"""
        print("\n=== Testing Additional Case 2 ===")
        
        # Create a risk with test case 2 values
        risk_data = {
            "title": "Test Case 2 Risk",
            "description": "Testing with likelihood 10% and impact 50,000",
            "category": "financial",
            "owner_id": RiskCalculationTest.user_id,
            "owner_name": "Test Admin",
            "owner_email": "test@admin.com",
            "likelihood": 10,  # 10%
            "impact": 50000,  # 50,000
            "impact_unit": "amount",
            "tags": ["test", "case2"]
        }
        
        headers = {"Authorization": f"Bearer {RiskCalculationTest.auth_token}"}
        response = requests.post(f"{BASE_URL}/risks", json=risk_data, headers=headers)
        
        self.assertEqual(response.status_code, 200, f"Risk creation failed: {response.text}")
        risk = response.json()
        
        # Save risk ID for cleanup
        RiskCalculationTest.risk_ids.append(risk["id"])
        
        # Verify score calculation: 10% (0.10) × 50,000 = 5,000
        expected_score = 5000  # 0.10 * 50000
        self.assertEqual(risk["inherent_score"], expected_score, 
                         f"Incorrect inherent risk score calculation. Expected: {expected_score}, Got: {risk['inherent_score']}")
        
        print(f"Risk created successfully with ID: {risk['id']}")
        print(f"Likelihood: {risk['likelihood']}%, Impact: {risk['impact']}")
        print(f"Calculated Score: {risk['inherent_score']} (Expected: {expected_score})")
    
    def test_05_additional_test_case_3(self):
        """Test case 3: likelihood 75.5%, impact 1,000"""
        print("\n=== Testing Additional Case 3 ===")
        
        # Create a risk with test case 3 values
        risk_data = {
            "title": "Test Case 3 Risk",
            "description": "Testing with likelihood 75.5% and impact 1,000",
            "category": "financial",
            "owner_id": RiskCalculationTest.user_id,
            "owner_name": "Test Admin",
            "owner_email": "test@admin.com",
            "likelihood": 75.5,  # 75.5%
            "impact": 1000,  # 1,000
            "impact_unit": "amount",
            "tags": ["test", "case3"]
        }
        
        headers = {"Authorization": f"Bearer {RiskCalculationTest.auth_token}"}
        response = requests.post(f"{BASE_URL}/risks", json=risk_data, headers=headers)
        
        self.assertEqual(response.status_code, 200, f"Risk creation failed: {response.text}")
        risk = response.json()
        
        # Save risk ID for cleanup
        RiskCalculationTest.risk_ids.append(risk["id"])
        
        # Verify score calculation: 75.5% (0.755) × 1,000 = 755
        expected_score = 755  # 0.755 * 1000
        self.assertEqual(risk["inherent_score"], expected_score, 
                         f"Incorrect inherent risk score calculation. Expected: {expected_score}, Got: {risk['inherent_score']}")
        
        print(f"Risk created successfully with ID: {risk['id']}")
        print(f"Likelihood: {risk['likelihood']}%, Impact: {risk['impact']}")
        print(f"Calculated Score: {risk['inherent_score']} (Expected: {expected_score})")
    
    def test_06_update_risk_likelihood(self):
        """Test updating risk likelihood and verifying score recalculation"""
        print("\n=== Testing Risk Likelihood Update ===")
        
        # Use the first risk we created
        if not RiskCalculationTest.risk_ids:
            self.skipTest("No risk available for update test")
        
        risk_id = RiskCalculationTest.risk_ids[0]
        
        # Update risk likelihood from 25% to 40%
        update_data = {
            "likelihood": 40  # 40%
        }
        
        headers = {"Authorization": f"Bearer {RiskCalculationTest.auth_token}"}
        response = requests.put(f"{BASE_URL}/risks/{risk_id}", json=update_data, headers=headers)
        
        self.assertEqual(response.status_code, 200, f"Risk update failed: {response.text}")
        updated_risk = response.json()
        
        # Verify likelihood updated
        self.assertEqual(updated_risk["likelihood"], 40, "Likelihood not updated correctly")
        
        # Verify score recalculated: 40% (0.40) × 100,000 = 40,000
        expected_score = 40000  # 0.40 * 100000
        self.assertEqual(updated_risk["inherent_score"], expected_score, 
                         f"Score not recalculated correctly after likelihood update. Expected: {expected_score}, Got: {updated_risk['inherent_score']}")
        
        print(f"Risk likelihood updated successfully to {updated_risk['likelihood']}%")
        print(f"Recalculated Score: {updated_risk['inherent_score']} (Expected: {expected_score})")
    
    def test_07_update_risk_impact(self):
        """Test updating risk impact and verifying score recalculation"""
        print("\n=== Testing Risk Impact Update ===")
        
        # Use the first risk we created
        if not RiskCalculationTest.risk_ids:
            self.skipTest("No risk available for update test")
        
        risk_id = RiskCalculationTest.risk_ids[0]
        
        # Update risk impact from 100,000 to 150,000
        update_data = {
            "impact": 150000  # 150,000
        }
        
        headers = {"Authorization": f"Bearer {RiskCalculationTest.auth_token}"}
        response = requests.put(f"{BASE_URL}/risks/{risk_id}", json=update_data, headers=headers)
        
        self.assertEqual(response.status_code, 200, f"Risk update failed: {response.text}")
        updated_risk = response.json()
        
        # Verify impact updated
        self.assertEqual(updated_risk["impact"], 150000, "Impact not updated correctly")
        
        # Verify score recalculated: 40% (0.40) × 150,000 = 60,000
        expected_score = 60000  # 0.40 * 150000
        self.assertEqual(updated_risk["inherent_score"], expected_score, 
                         f"Score not recalculated correctly after impact update. Expected: {expected_score}, Got: {updated_risk['inherent_score']}")
        
        print(f"Risk impact updated successfully to {updated_risk['impact']}")
        print(f"Recalculated Score: {updated_risk['inherent_score']} (Expected: {expected_score})")
    
    def test_08_residual_risk_calculation(self):
        """Test residual risk calculation"""
        print("\n=== Testing Residual Risk Calculation ===")
        
        # Create a risk with residual values
        risk_data = {
            "title": "Residual Risk Test",
            "description": "Testing residual risk calculation",
            "category": "financial",
            "owner_id": RiskCalculationTest.user_id,
            "owner_name": "Test Admin",
            "owner_email": "test@admin.com",
            "likelihood": 60,  # 60%
            "impact": 200000,  # 200,000
            "impact_unit": "amount",
            "residual_likelihood": 15,  # 15%
            "residual_impact": 80000,  # 80,000
            "tags": ["test", "residual"]
        }
        
        headers = {"Authorization": f"Bearer {RiskCalculationTest.auth_token}"}
        response = requests.post(f"{BASE_URL}/risks", json=risk_data, headers=headers)
        
        self.assertEqual(response.status_code, 200, f"Risk creation failed: {response.text}")
        risk = response.json()
        
        # Save risk ID for cleanup
        RiskCalculationTest.risk_ids.append(risk["id"])
        
        # Verify inherent score calculation: 60% (0.60) × 200,000 = 120,000
        expected_inherent_score = 120000  # 0.60 * 200000
        self.assertEqual(risk["inherent_score"], expected_inherent_score, 
                         f"Incorrect inherent risk score calculation. Expected: {expected_inherent_score}, Got: {risk['inherent_score']}")
        
        # Verify residual score calculation: 15% (0.15) × 80,000 = 12,000
        expected_residual_score = 12000  # 0.15 * 80000
        self.assertEqual(risk["residual_score"], expected_residual_score, 
                         f"Incorrect residual risk score calculation. Expected: {expected_residual_score}, Got: {risk['residual_score']}")
        
        print(f"Risk created successfully with ID: {risk['id']}")
        print(f"Inherent - Likelihood: {risk['likelihood']}%, Impact: {risk['impact']}, Score: {risk['inherent_score']}")
        print(f"Residual - Likelihood: {risk['residual_likelihood']}%, Impact: {risk['residual_impact']}, Score: {risk['residual_score']}")
    
    def test_09_different_impact_units(self):
        """Test calculation with different impact units"""
        print("\n=== Testing Different Impact Units ===")
        
        # Test with different impact units
        test_cases = [
            {
                "title": "Percentage Unit Risk",
                "category": "operational",
                "likelihood": 20,  # 20%
                "impact": 75,  # 75%
                "impact_unit": "%",
                "expected_score": 15  # 0.20 * 75 = 15
            },
            {
                "title": "Days Unit Risk",
                "category": "operational",
                "likelihood": 30,  # 30%
                "impact": 10,  # 10 days
                "impact_unit": "days",
                "expected_score": 3  # 0.30 * 10 = 3
            },
            {
                "title": "Count Unit Risk",
                "category": "compliance_reputational",
                "likelihood": 40,  # 40%
                "impact": 25,  # 25 count
                "impact_unit": "count",
                "expected_score": 10  # 0.40 * 25 = 10
            },
            {
                "title": "Score Unit Risk",
                "category": "strategic",
                "likelihood": 60,  # 60%
                "impact": 4.5,  # 4.5 score
                "impact_unit": "score",
                "expected_score": 2.7  # 0.60 * 4.5 = 2.7
            }
        ]
        
        headers = {"Authorization": f"Bearer {RiskCalculationTest.auth_token}"}
        
        for test_case in test_cases:
            # Create risk data
            risk_data = {
                "title": test_case["title"],
                "description": f"Testing with {test_case['impact_unit']} impact unit",
                "category": test_case["category"],
                "owner_id": RiskCalculationTest.user_id,
                "owner_name": "Test Admin",
                "owner_email": "test@admin.com",
                "likelihood": test_case["likelihood"],
                "impact": test_case["impact"],
                "impact_unit": test_case["impact_unit"],
                "tags": ["test", "impact_units"]
            }
            
            response = requests.post(f"{BASE_URL}/risks", json=risk_data, headers=headers)
            
            self.assertEqual(response.status_code, 200, f"Risk creation failed: {response.text}")
            risk = response.json()
            
            # Save risk ID for cleanup
            RiskCalculationTest.risk_ids.append(risk["id"])
            
            # Verify score calculation
            expected_score = test_case["expected_score"]
            # Use assertAlmostEqual for floating point comparisons to handle precision issues
            if isinstance(expected_score, float):
                self.assertAlmostEqual(risk["inherent_score"], expected_score, places=5,
                                     msg=f"Incorrect score calculation for {test_case['impact_unit']} unit. Expected: {expected_score}, Got: {risk['inherent_score']}")
            else:
                self.assertEqual(risk["inherent_score"], expected_score, 
                                 f"Incorrect score calculation for {test_case['impact_unit']} unit. Expected: {expected_score}, Got: {risk['inherent_score']}")
            
            print(f"Risk with {test_case['impact_unit']} unit created successfully")
            print(f"Likelihood: {risk['likelihood']}%, Impact: {risk['impact']} {test_case['impact_unit']}")
            print(f"Calculated Score: {risk['inherent_score']} (Expected: {expected_score})")
    
    @classmethod
    def tearDownClass(cls):
        """Clean up created risks"""
        if cls.auth_token and cls.risk_ids:
            headers = {"Authorization": f"Bearer {cls.auth_token}"}
            for risk_id in cls.risk_ids:
                try:
                    requests.delete(f"{BASE_URL}/risks/{risk_id}", headers=headers)
                    print(f"Deleted test risk with ID: {risk_id}")
                except Exception as e:
                    print(f"Error deleting risk {risk_id}: {str(e)}")

if __name__ == "__main__":
    # Run tests in order
    unittest.main(verbosity=2)