import requests
import json
import unittest
import logging

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Base URL from frontend/.env
BASE_URL = "https://d6f8092f-8d05-471f-92e9-56be2560b059.preview.emergentagent.com/api"

class RiskAppetiteKRIThresholdsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.admin_user = {
            "email": "test@admin.com",
            "password": "password123",
            "full_name": "Test Admin",
            "role": "admin"
        }
        cls.auth_token = None
    
    def test_01_register_user(self):
        """Test user registration endpoint"""
        print("\n=== Testing User Registration ===")
        
        # Register a new admin user
        response = requests.post(f"{BASE_URL}/auth/register", json=self.admin_user)
        
        # If user already exists, this is fine for our test
        if response.status_code == 400 and "Email already registered" in response.text:
            print("User already exists, proceeding with login")
            return
        
        self.assertEqual(response.status_code, 200, f"Registration failed: {response.text}")
        user_data = response.json()
        self.assertEqual(user_data["email"], self.admin_user["email"])
        self.assertEqual(user_data["full_name"], self.admin_user["full_name"])
        self.assertEqual(user_data["role"], self.admin_user["role"])
        print("User registration successful")
    
    def test_02_login_user(self):
        """Test user login endpoint"""
        print("\n=== Testing User Login ===")
        
        # Login with created credentials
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
        
        # Save token for subsequent tests
        RiskAppetiteKRIThresholdsTest.auth_token = login_response["access_token"]
        
        print(f"Login successful, received token: {RiskAppetiteKRIThresholdsTest.auth_token[:10]}...")
    
    def test_03_risk_appetite_kri_thresholds_for_heatmap(self):
        """Test the risk appetite KRI thresholds endpoint for heat map overlay"""
        print("\n=== Testing Risk Appetite KRI Thresholds for Heat Map Overlay ===")
        
        headers = {"Authorization": f"Bearer {RiskAppetiteKRIThresholdsTest.auth_token}"}
        response = requests.get(f"{BASE_URL}/risk-appetite/kri-thresholds", headers=headers)
        
        self.assertEqual(response.status_code, 200, f"Risk appetite KRI thresholds failed: {response.text}")
        thresholds_data = response.json()
        
        # Verify structure
        self.assertIn("kri_thresholds", thresholds_data, "Missing kri_thresholds in response")
        kri_thresholds = thresholds_data["kri_thresholds"]
        
        # Verify all required categories are present for heat map overlay
        expected_categories = ["financial", "operational", "market", "compliance_reputational", "strategic", "external"]
        for category in expected_categories:
            self.assertIn(category, kri_thresholds, f"Missing {category} category in KRI thresholds")
            
            # Verify each category has score_thresholds for heat map overlay
            category_data = kri_thresholds[category]
            self.assertIn("score_thresholds", category_data, f"Missing score_thresholds for {category}")
            
            # Verify score thresholds structure
            score_thresholds = category_data["score_thresholds"]
            self.assertIn("low", score_thresholds, f"Missing low threshold for {category}")
            self.assertIn("medium", score_thresholds, f"Missing medium threshold for {category}")
            self.assertIn("high", score_thresholds, f"Missing high threshold for {category}")
            
            # Verify score thresholds are numeric values
            self.assertIsInstance(score_thresholds["low"], (int, float), f"Low threshold for {category} is not a number")
            self.assertIsInstance(score_thresholds["medium"], (int, float), f"Medium threshold for {category} is not a number")
            self.assertIsInstance(score_thresholds["high"], (int, float), f"High threshold for {category} is not a number")
            
            # Verify score thresholds are in ascending order
            self.assertLess(score_thresholds["low"], score_thresholds["medium"], 
                           f"Low threshold should be less than medium threshold for {category}")
            self.assertLess(score_thresholds["medium"], score_thresholds["high"], 
                           f"Medium threshold should be less than high threshold for {category}")
        
        # Print the score thresholds for each category for verification
        print("\nScore thresholds for each risk category:")
        for category in expected_categories:
            thresholds = kri_thresholds[category]["score_thresholds"]
            print(f"{category.capitalize()}: Low={thresholds['low']}, Medium={thresholds['medium']}, High={thresholds['high']}")
        
        # Verify specific thresholds for a few categories
        financial_thresholds = kri_thresholds["financial"]["score_thresholds"]
        self.assertEqual(financial_thresholds["low"], 9, "Financial low threshold incorrect")
        self.assertEqual(financial_thresholds["medium"], 15, "Financial medium threshold incorrect")
        self.assertEqual(financial_thresholds["high"], 25, "Financial high threshold incorrect")
        
        operational_thresholds = kri_thresholds["operational"]["score_thresholds"]
        self.assertEqual(operational_thresholds["low"], 6, "Operational low threshold incorrect")
        self.assertEqual(operational_thresholds["medium"], 10, "Operational medium threshold incorrect")
        self.assertEqual(operational_thresholds["high"], 16, "Operational high threshold incorrect")
        
        # Verify KRIs are present for each category
        for category in expected_categories:
            category_data = kri_thresholds[category]
            self.assertIn("kris", category_data, f"Missing KRIs for {category}")
            self.assertIsInstance(category_data["kris"], list, f"KRIs for {category} is not a list")
            self.assertGreater(len(category_data["kris"]), 0, f"No KRIs defined for {category}")
            
            # Verify KRI structure for the first KRI in each category
            first_kri = category_data["kris"][0]
            self.assertIn("id", first_kri, f"Missing id in KRI for {category}")
            self.assertIn("name", first_kri, f"Missing name in KRI for {category}")
            self.assertIn("target", first_kri, f"Missing target in KRI for {category}")
            self.assertIn("unit", first_kri, f"Missing unit in KRI for {category}")
            self.assertIn("threshold_green", first_kri, f"Missing threshold_green in KRI for {category}")
            self.assertIn("threshold_amber", first_kri, f"Missing threshold_amber in KRI for {category}")
            self.assertIn("threshold_red", first_kri, f"Missing threshold_red in KRI for {category}")
        
        print("\nRisk appetite KRI thresholds endpoint verified successfully for heat map overlay")
        print(f"Verified {len(expected_categories)} risk categories with score thresholds and KRIs")

if __name__ == '__main__':
    unittest.main()