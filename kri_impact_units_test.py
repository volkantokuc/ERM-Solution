import requests
import json
import unittest
import logging
from datetime import datetime, timedelta

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Base URL from frontend/.env
BASE_URL = "https://3ad7b7a4-c6c3-429c-bc9f-b327347e018e.preview.emergentagent.com/api"

class KRIImpactUnitsTest(unittest.TestCase):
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
        cls.risk_ids = {}  # Store risk IDs by category for later tests
    
    def test_01_register_and_login(self):
        """Test user registration and login to get authentication token"""
        print("\n=== Testing User Registration and Login ===")
        
        # First try to register the user
        print("Attempting to register user...")
        response = requests.post(f"{BASE_URL}/auth/register", json=self.admin_user)
        
        # If user already exists, this is fine for our test
        if response.status_code == 400 and "Email already registered" in response.text:
            print("User already exists, proceeding with login")
        elif response.status_code == 200:
            print("User registered successfully")
        else:
            print(f"Unexpected response during registration: {response.status_code} - {response.text}")
        
        # Now login with the credentials
        print("Attempting to login...")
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
        KRIImpactUnitsTest.auth_token = login_response["access_token"]
        KRIImpactUnitsTest.user_id = login_response["user"]["id"]
        
        print(f"Login successful, received token: {KRIImpactUnitsTest.auth_token[:10]}...")
        print(f"User ID: {KRIImpactUnitsTest.user_id}")
    
    def test_02_get_impact_units(self):
        """Test GET /api/categories/impact-units endpoint"""
        print("\n=== Testing KRI Impact Units API ===")
        
        headers = {"Authorization": f"Bearer {KRIImpactUnitsTest.auth_token}"}
        response = requests.get(f"{BASE_URL}/categories/impact-units", headers=headers)
        
        self.assertEqual(response.status_code, 200, f"Get impact units failed: {response.text}")
        impact_units_data = response.json()
        
        # Verify response structure
        self.assertIn("category_impact_units", impact_units_data, "Missing category_impact_units in response")
        categories = impact_units_data["category_impact_units"]
        
        # Verify all categories are present
        expected_categories = ["financial", "operational", "market", "compliance_reputational", "strategic", "external"]
        for category in expected_categories:
            self.assertIn(category, categories, f"Missing {category} category in impact units")
            
            # Verify category has primary_units and default_unit
            self.assertIn("primary_units", categories[category], f"Missing primary_units in {category} category")
            self.assertIn("default_unit", categories[category], f"Missing default_unit in {category} category")
            
            # Verify primary_units is a list with at least one unit
            self.assertIsInstance(categories[category]["primary_units"], list, f"primary_units in {category} is not a list")
            self.assertGreater(len(categories[category]["primary_units"]), 0, f"No units in {category} primary_units")
            
            # Verify each unit has required fields
            for unit in categories[category]["primary_units"]:
                self.assertIn("unit", unit, f"Missing unit field in {category} unit")
                self.assertIn("label", unit, f"Missing label field in {category} unit")
                self.assertIn("example", unit, f"Missing example field in {category} unit")
                self.assertIn("description", unit, f"Missing description field in {category} unit")
        
        # Verify specific units for each category
        self.assertIn("%", [u["unit"] for u in categories["financial"]["primary_units"]], "Missing % unit in financial category")
        self.assertIn("amount", [u["unit"] for u in categories["financial"]["primary_units"]], "Missing amount unit in financial category")
        self.assertIn("basis points", [u["unit"] for u in categories["financial"]["primary_units"]], "Missing basis points unit in financial category")
        
        self.assertIn("%", [u["unit"] for u in categories["operational"]["primary_units"]], "Missing % unit in operational category")
        self.assertIn("days", [u["unit"] for u in categories["operational"]["primary_units"]], "Missing days unit in operational category")
        self.assertIn("count", [u["unit"] for u in categories["operational"]["primary_units"]], "Missing count unit in operational category")
        
        self.assertIn("%", [u["unit"] for u in categories["market"]["primary_units"]], "Missing % unit in market category")
        self.assertIn("amount", [u["unit"] for u in categories["market"]["primary_units"]], "Missing amount unit in market category")
        self.assertIn("days", [u["unit"] for u in categories["market"]["primary_units"]], "Missing days unit in market category")
        
        self.assertIn("count", [u["unit"] for u in categories["compliance_reputational"]["primary_units"]], "Missing count unit in compliance_reputational category")
        self.assertIn("per 1000", [u["unit"] for u in categories["compliance_reputational"]["primary_units"]], "Missing per 1000 unit in compliance_reputational category")
        self.assertIn("score", [u["unit"] for u in categories["compliance_reputational"]["primary_units"]], "Missing score unit in compliance_reputational category")
        
        self.assertIn("%", [u["unit"] for u in categories["strategic"]["primary_units"]], "Missing % unit in strategic category")
        self.assertIn("% of revenue", [u["unit"] for u in categories["strategic"]["primary_units"]], "Missing % of revenue unit in strategic category")
        self.assertIn("score", [u["unit"] for u in categories["strategic"]["primary_units"]], "Missing score unit in strategic category")
        
        self.assertIn("days per year", [u["unit"] for u in categories["external"]["primary_units"]], "Missing days per year unit in external category")
        self.assertIn("score", [u["unit"] for u in categories["external"]["primary_units"]], "Missing score unit in external category")
        self.assertIn("%", [u["unit"] for u in categories["external"]["primary_units"]], "Missing % unit in external category")
        
        print("Impact units API returned correct category configurations")
        
    def test_03_create_financial_risk_with_percentage_unit(self):
        """Test creating a financial risk with percentage impact unit"""
        print("\n=== Testing Financial Risk Creation with Percentage Unit ===")
        
        # Create a financial risk with % unit
        risk_data = {
            "title": "Revenue Decline Risk",
            "description": "Risk of declining revenue due to market conditions",
            "category": "financial",
            "owner_id": KRIImpactUnitsTest.user_id,
            "owner_name": "Test Admin",
            "owner_email": "test@admin.com",
            "likelihood": 60.0,  # 60% likelihood
            "impact": 25.0,      # 25% impact
            "impact_unit": "%",  # Percentage unit
            "tags": ["financial", "revenue"]
        }
        
        headers = {"Authorization": f"Bearer {KRIImpactUnitsTest.auth_token}"}
        response = requests.post(f"{BASE_URL}/risks", json=risk_data, headers=headers)
        
        self.assertEqual(response.status_code, 200, f"Risk creation failed: {response.text}")
        risk = response.json()
        
        # Verify risk data and impact_unit field
        self.assertEqual(risk["title"], risk_data["title"])
        self.assertEqual(risk["category"], risk_data["category"])
        self.assertEqual(risk["likelihood"], risk_data["likelihood"])
        self.assertEqual(risk["impact"], risk_data["impact"])
        self.assertEqual(risk["impact_unit"], risk_data["impact_unit"])
        
        # Verify score calculation with % unit normalization
        # % unit: 0-100% maps to 1-5 scale, so 25% should be 1.25
        # Score = (likelihood * normalized_impact) / 20 = (60 * 1.25) / 20 = 3.75
        expected_score = (60 * min(5, max(1, 25 / 20))) / 20
        self.assertAlmostEqual(risk["inherent_score"], expected_score, places=2, 
                              msg=f"Incorrect inherent risk score calculation. Expected ~{expected_score}, got {risk['inherent_score']}")
        
        # Save risk ID for subsequent tests
        KRIImpactUnitsTest.risk_ids["financial"] = risk["id"]
        
        print(f"Financial risk created successfully with ID: {risk['id']}")
        print(f"Impact unit: {risk['impact_unit']}, Impact: {risk['impact']}, Score: {risk['inherent_score']}")
    
    def test_04_create_operational_risk_with_days_unit(self):
        """Test creating an operational risk with days impact unit"""
        print("\n=== Testing Operational Risk Creation with Days Unit ===")
        
        # Create an operational risk with days unit
        risk_data = {
            "title": "System Downtime Risk",
            "description": "Risk of extended system downtime affecting operations",
            "category": "operational",
            "owner_id": KRIImpactUnitsTest.user_id,
            "owner_name": "Test Admin",
            "owner_email": "test@admin.com",
            "likelihood": 40.0,  # 40% likelihood
            "impact": 5.0,       # 5 days impact
            "impact_unit": "days",  # Days unit
            "tags": ["operational", "downtime"]
        }
        
        headers = {"Authorization": f"Bearer {KRIImpactUnitsTest.auth_token}"}
        response = requests.post(f"{BASE_URL}/risks", json=risk_data, headers=headers)
        
        self.assertEqual(response.status_code, 200, f"Risk creation failed: {response.text}")
        risk = response.json()
        
        # Verify risk data and impact_unit field
        self.assertEqual(risk["title"], risk_data["title"])
        self.assertEqual(risk["category"], risk_data["category"])
        self.assertEqual(risk["likelihood"], risk_data["likelihood"])
        self.assertEqual(risk["impact"], risk_data["impact"])
        self.assertEqual(risk["impact_unit"], risk_data["impact_unit"])
        
        # Verify score calculation with days unit normalization
        # days unit: 0-50 days maps to 1-5 scale, so 5 days should be 1.5
        # Score = (likelihood * normalized_impact) / 20 = (40 * 1.5) / 20 = 3.0
        expected_score = (40 * min(5, max(1, 5 / 10))) / 20
        self.assertAlmostEqual(risk["inherent_score"], expected_score, places=2, 
                              msg=f"Incorrect inherent risk score calculation. Expected ~{expected_score}, got {risk['inherent_score']}")
        
        # Save risk ID for subsequent tests
        KRIImpactUnitsTest.risk_ids["operational"] = risk["id"]
        
        print(f"Operational risk created successfully with ID: {risk['id']}")
        print(f"Impact unit: {risk['impact_unit']}, Impact: {risk['impact']}, Score: {risk['inherent_score']}")
    
    def test_05_create_market_risk_with_amount_unit(self):
        """Test creating a market risk with amount impact unit"""
        print("\n=== Testing Market Risk Creation with Amount Unit ===")
        
        # Create a market risk with amount unit
        risk_data = {
            "title": "Market Share Loss Risk",
            "description": "Risk of losing market share to competitors",
            "category": "market",
            "owner_id": KRIImpactUnitsTest.user_id,
            "owner_name": "Test Admin",
            "owner_email": "test@admin.com",
            "likelihood": 50.0,     # 50% likelihood
            "impact": 2000000.0,    # $2M impact
            "impact_unit": "amount",  # Amount unit
            "tags": ["market", "competition"]
        }
        
        headers = {"Authorization": f"Bearer {KRIImpactUnitsTest.auth_token}"}
        response = requests.post(f"{BASE_URL}/risks", json=risk_data, headers=headers)
        
        self.assertEqual(response.status_code, 200, f"Risk creation failed: {response.text}")
        risk = response.json()
        
        # Verify risk data and impact_unit field
        self.assertEqual(risk["title"], risk_data["title"])
        self.assertEqual(risk["category"], risk_data["category"])
        self.assertEqual(risk["likelihood"], risk_data["likelihood"])
        self.assertEqual(risk["impact"], risk_data["impact"])
        self.assertEqual(risk["impact_unit"], risk_data["impact_unit"])
        
        # Verify score calculation with amount unit normalization
        # amount unit: $0-5M maps to 1-5 scale, so $2M should be 3
        # Score = (likelihood * normalized_impact) / 20 = (50 * 3) / 20 = 7.5
        expected_score = (50 * min(5, max(1, 2000000 / 1000000))) / 20
        self.assertAlmostEqual(risk["inherent_score"], expected_score, places=2, 
                              msg=f"Incorrect inherent risk score calculation. Expected ~{expected_score}, got {risk['inherent_score']}")
        
        # Save risk ID for subsequent tests
        KRIImpactUnitsTest.risk_ids["market"] = risk["id"]
        
        print(f"Market risk created successfully with ID: {risk['id']}")
        print(f"Impact unit: {risk['impact_unit']}, Impact: {risk['impact']}, Score: {risk['inherent_score']}")
    
    def test_06_create_compliance_risk_with_count_unit(self):
        """Test creating a compliance risk with count impact unit"""
        print("\n=== Testing Compliance Risk Creation with Count Unit ===")
        
        # Create a compliance risk with count unit
        risk_data = {
            "title": "Regulatory Violation Risk",
            "description": "Risk of regulatory violations and penalties",
            "category": "compliance_reputational",
            "owner_id": KRIImpactUnitsTest.user_id,
            "owner_name": "Test Admin",
            "owner_email": "test@admin.com",
            "likelihood": 30.0,  # 30% likelihood
            "impact": 15.0,      # 15 violations
            "impact_unit": "count",  # Count unit
            "tags": ["compliance", "regulatory"]
        }
        
        headers = {"Authorization": f"Bearer {KRIImpactUnitsTest.auth_token}"}
        response = requests.post(f"{BASE_URL}/risks", json=risk_data, headers=headers)
        
        self.assertEqual(response.status_code, 200, f"Risk creation failed: {response.text}")
        risk = response.json()
        
        # Verify risk data and impact_unit field
        self.assertEqual(risk["title"], risk_data["title"])
        self.assertEqual(risk["category"], risk_data["category"])
        self.assertEqual(risk["likelihood"], risk_data["likelihood"])
        self.assertEqual(risk["impact"], risk_data["impact"])
        self.assertEqual(risk["impact_unit"], risk_data["impact_unit"])
        
        # Verify score calculation with count unit normalization
        # count unit: 0-50 count maps to 1-5 scale, so 15 count should be 2.5
        # Score = (likelihood * normalized_impact) / 20 = (30 * 2.5) / 20 = 3.75
        expected_score = (30 * min(5, max(1, 15 / 10))) / 20
        self.assertAlmostEqual(risk["inherent_score"], expected_score, places=2, 
                              msg=f"Incorrect inherent risk score calculation. Expected ~{expected_score}, got {risk['inherent_score']}")
        
        # Save risk ID for subsequent tests
        KRIImpactUnitsTest.risk_ids["compliance_reputational"] = risk["id"]
        
        print(f"Compliance risk created successfully with ID: {risk['id']}")
        print(f"Impact unit: {risk['impact_unit']}, Impact: {risk['impact']}, Score: {risk['inherent_score']}")
    
    def test_07_update_risk_with_different_impact_unit(self):
        """Test updating a risk with a different impact unit"""
        print("\n=== Testing Risk Update with Different Impact Unit ===")
        
        # Use the financial risk we created earlier
        if "financial" not in KRIImpactUnitsTest.risk_ids:
            self.skipTest("No financial risk available for update test")
        
        risk_id = KRIImpactUnitsTest.risk_ids["financial"]
        
        # Update risk with a different impact unit (basis points)
        update_data = {
            "impact": 75.0,  # 75 basis points
            "impact_unit": "basis points"
        }
        
        headers = {"Authorization": f"Bearer {KRIImpactUnitsTest.auth_token}"}
        response = requests.put(f"{BASE_URL}/risks/{risk_id}", json=update_data, headers=headers)
        
        self.assertEqual(response.status_code, 200, f"Risk update failed: {response.text}")
        updated_risk = response.json()
        
        # Verify risk updated
        self.assertEqual(updated_risk["impact"], update_data["impact"])
        self.assertEqual(updated_risk["impact_unit"], update_data["impact_unit"])
        
        # Verify score recalculation with basis points unit normalization
        # basis points unit: 0-1000 bp maps to 1-5 scale, so 75 bp should be 1.375
        # Score = (likelihood * normalized_impact) / 20 = (60 * 1.375) / 20 = 4.125
        expected_score = (60 * min(5, max(1, 75 / 200))) / 20
        self.assertAlmostEqual(updated_risk["inherent_score"], expected_score, places=2, 
                              msg=f"Incorrect inherent risk score calculation after update. Expected ~{expected_score}, got {updated_risk['inherent_score']}")
        
        print(f"Risk updated successfully with new impact unit: {updated_risk['impact_unit']}")
        print(f"New impact: {updated_risk['impact']}, New score: {updated_risk['inherent_score']}")
    
    def test_08_update_risk_with_residual_impact(self):
        """Test updating a risk with residual impact values"""
        print("\n=== Testing Risk Update with Residual Impact ===")
        
        # Use the operational risk we created earlier
        if "operational" not in KRIImpactUnitsTest.risk_ids:
            self.skipTest("No operational risk available for update test")
        
        risk_id = KRIImpactUnitsTest.risk_ids["operational"]
        
        # Update risk with residual likelihood and impact
        update_data = {
            "residual_likelihood": 20.0,  # 20% residual likelihood
            "residual_impact": 2.0        # 2 days residual impact
        }
        
        headers = {"Authorization": f"Bearer {KRIImpactUnitsTest.auth_token}"}
        response = requests.put(f"{BASE_URL}/risks/{risk_id}", json=update_data, headers=headers)
        
        self.assertEqual(response.status_code, 200, f"Risk update failed: {response.text}")
        updated_risk = response.json()
        
        # Verify risk updated with residual values
        self.assertEqual(updated_risk["residual_likelihood"], update_data["residual_likelihood"])
        self.assertEqual(updated_risk["residual_impact"], update_data["residual_impact"])
        
        # Verify residual score calculation with days unit normalization
        # days unit: 0-50 days maps to 1-5 scale, so 2 days should be 1.2
        # Residual Score = (residual_likelihood * normalized_residual_impact) / 20 = (20 * 1.2) / 20 = 1.2
        expected_residual_score = (20 * min(5, max(1, 2 / 10))) / 20
        self.assertAlmostEqual(updated_risk["residual_score"], expected_residual_score, places=2, 
                              msg=f"Incorrect residual risk score calculation. Expected ~{expected_residual_score}, got {updated_risk['residual_score']}")
        
        print(f"Risk updated successfully with residual impact values")
        print(f"Residual likelihood: {updated_risk['residual_likelihood']}, Residual impact: {updated_risk['residual_impact']}")
        print(f"Residual score: {updated_risk['residual_score']}")
    
    def test_09_verify_risk_details(self):
        """Test retrieving a risk to verify all impact unit details are preserved"""
        print("\n=== Testing Risk Details Verification ===")
        
        # Use the market risk we created earlier
        if "market" not in KRIImpactUnitsTest.risk_ids:
            self.skipTest("No market risk available for verification")
        
        risk_id = KRIImpactUnitsTest.risk_ids["market"]
        
        headers = {"Authorization": f"Bearer {KRIImpactUnitsTest.auth_token}"}
        response = requests.get(f"{BASE_URL}/risks/{risk_id}", headers=headers)
        
        self.assertEqual(response.status_code, 200, f"Get risk failed: {response.text}")
        risk = response.json()
        
        # Verify all risk details including impact unit
        self.assertEqual(risk["category"], "market")
        self.assertEqual(risk["impact_unit"], "amount")
        self.assertEqual(risk["impact"], 2000000.0)
        
        # Verify score calculation is preserved
        expected_score = (50 * min(5, max(1, 2000000 / 1000000))) / 20
        self.assertAlmostEqual(risk["inherent_score"], expected_score, places=2, 
                              msg=f"Incorrect inherent risk score in retrieved risk. Expected ~{expected_score}, got {risk['inherent_score']}")
        
        print(f"Risk details verified successfully")
        print(f"Category: {risk['category']}, Impact unit: {risk['impact_unit']}, Impact: {risk['impact']}")
        print(f"Score: {risk['inherent_score']}")

if __name__ == "__main__":
    # Run tests in order
    unittest.main(verbosity=2)