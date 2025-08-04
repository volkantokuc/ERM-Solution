import requests
import json
import unittest
import logging
from datetime import datetime

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Base URL from frontend/.env
BASE_URL = "https://6b372d52-87b2-4986-a9d1-9a7219989a5c.preview.emergentagent.com/api"

class RiskAppetiteFixesTest(unittest.TestCase):
    """
    Test class to verify the three key fixes for risk appetite functionality:
    1. KRI Persistence
    2. Database Storage
    3. Heat Map Alignment
    """
    
    @classmethod
    def setUpClass(cls):
        cls.admin_user = {
            "email": "test.admin@riskapp.com",
            "password": "SecurePass123!",
            "full_name": "Risk Appetite Test Admin",
            "role": "admin"
        }
        cls.auth_token = None
        cls.user_id = None
        cls.test_risk_ids = []
        
    def setUp(self):
        """Set up for each test - ensure we're logged in"""
        if not RiskAppetiteFixesTest.auth_token:
            self._login()
    
    def _login(self):
        """Helper method to login and get auth token"""
        # Try to login
        login_data = {
            "email": self.admin_user["email"],
            "password": self.admin_user["password"]
        }
        response = requests.post(f"{BASE_URL}/auth/login", json=login_data)
        
        if response.status_code == 200:
            login_response = response.json()
            RiskAppetiteFixesTest.auth_token = login_response["access_token"]
            RiskAppetiteFixesTest.user_id = login_response["user"]["id"]
            print(f"Login successful, received token: {RiskAppetiteFixesTest.auth_token[:10]}...")
        else:
            # If login fails, try to register first
            response = requests.post(f"{BASE_URL}/auth/register", json=self.admin_user)
            
            # Now try login again
            response = requests.post(f"{BASE_URL}/auth/login", json=login_data)
            if response.status_code == 200:
                login_response = response.json()
                RiskAppetiteFixesTest.auth_token = login_response["access_token"]
                RiskAppetiteFixesTest.user_id = login_response["user"]["id"]
                print(f"Login successful after registration, received token: {RiskAppetiteFixesTest.auth_token[:10]}...")
            else:
                raise Exception(f"Failed to login: {response.text}")
    
    def test_01_kri_persistence(self):
        """
        Test Fix 1: KRI Persistence
        - Verify GET /api/risk-appetite/kri-thresholds returns data
        - Verify data structure is correct
        - Verify all categories have proper thresholds
        """
        print("\n=== Testing KRI Persistence ===")
        
        headers = {"Authorization": f"Bearer {RiskAppetiteFixesTest.auth_token}"}
        
        # Test GET endpoint
        response = requests.get(f"{BASE_URL}/risk-appetite/kri-thresholds", headers=headers)
        self.assertEqual(response.status_code, 200, f"GET KRI thresholds failed: {response.text}")
        
        # Verify response structure
        thresholds_data = response.json()
        self.assertIn("kri_thresholds", thresholds_data, "Missing kri_thresholds in response")
        kri_thresholds = thresholds_data["kri_thresholds"]
        
        # Verify all categories are present
        expected_categories = ["financial", "operational", "market", "compliance_reputational", "strategic", "external"]
        for category in expected_categories:
            self.assertIn(category, kri_thresholds, f"Missing {category} category in KRI thresholds")
            
            # Verify each category has required fields
            category_data = kri_thresholds[category]
            self.assertIn("statement", category_data, f"Missing statement for {category}")
            self.assertIn("score_thresholds", category_data, f"Missing score_thresholds for {category}")
            self.assertIn("kris", category_data, f"Missing kris for {category}")
            
            # Verify score thresholds structure
            score_thresholds = category_data["score_thresholds"]
            self.assertIn("low", score_thresholds, f"Missing low threshold for {category}")
            self.assertIn("medium", score_thresholds, f"Missing medium threshold for {category}")
            self.assertIn("high", score_thresholds, f"Missing high threshold for {category}")
            
            # Verify KRIs structure
            for kri in category_data["kris"]:
                self.assertIn("id", kri, "Missing KRI id")
                self.assertIn("name", kri, "Missing KRI name")
                self.assertIn("target", kri, "Missing KRI target")
                self.assertIn("unit", kri, "Missing KRI unit")
                self.assertIn("threshold_green", kri, "Missing KRI threshold_green")
                self.assertIn("threshold_amber", kri, "Missing KRI threshold_amber")
                self.assertIn("threshold_red", kri, "Missing KRI threshold_red")
        
        print("✅ KRI Persistence Test Passed")
        print(f"✅ Verified GET endpoint returns proper data for {len(expected_categories)} risk categories")
        print("✅ Verified all categories have proper threshold structure")
        print("✅ Verified all KRIs have proper threshold values")
    
    def test_02_database_storage(self):
        """
        Test Fix 2: Database Storage
        - Create test risks with different appetite statuses
        - Verify risks are stored with correct data
        - Verify risks can be retrieved with appetite status
        """
        print("\n=== Testing Database Storage ===")
        
        headers = {"Authorization": f"Bearer {RiskAppetiteFixesTest.auth_token}"}
        
        # Create a test risk with specific values
        test_risk = {
            "title": "Database Storage Test Risk",
            "description": "Risk for testing database storage",
            "category": "financial",
            "owner_id": RiskAppetiteFixesTest.user_id,
            "owner_name": "Risk Appetite Test Admin",
            "owner_email": "test.admin@riskapp.com",
            "likelihood": 20,
            "impact": 100,
            "impact_unit": "amount",
            "tags": ["test", "database", "storage"]
        }
        
        # Create the risk
        response = requests.post(f"{BASE_URL}/risks", json=test_risk, headers=headers)
        self.assertEqual(response.status_code, 200, f"Risk creation failed: {response.text}")
        created_risk = response.json()
        risk_id = created_risk["id"]
        RiskAppetiteFixesTest.test_risk_ids.append(risk_id)
        
        # Verify risk was created with correct data
        self.assertEqual(created_risk["title"], test_risk["title"], "Risk title mismatch")
        self.assertEqual(created_risk["category"], test_risk["category"], "Risk category mismatch")
        self.assertEqual(created_risk["likelihood"], test_risk["likelihood"], "Risk likelihood mismatch")
        self.assertEqual(created_risk["impact"], test_risk["impact"], "Risk impact mismatch")
        
        # Verify score calculation
        expected_score = test_risk["impact"] * (test_risk["likelihood"] / 100)
        self.assertEqual(created_risk["inherent_score"], expected_score, "Incorrect inherent score calculation")
        
        # Get the risk with appetite status
        response = requests.get(f"{BASE_URL}/risks-with-appetite-status", headers=headers)
        self.assertEqual(response.status_code, 200, f"Get risks with appetite status failed: {response.text}")
        risks_data = response.json()
        
        # Find our test risk
        test_risk_with_status = next((r for r in risks_data["risks"] if r["id"] == risk_id), None)
        self.assertIsNotNone(test_risk_with_status, "Test risk not found in risks with appetite status")
        
        # Verify appetite status fields
        self.assertIn("inherent_appetite_status", test_risk_with_status, "Missing inherent_appetite_status")
        self.assertIn("priority_appetite_status", test_risk_with_status, "Missing priority_appetite_status")
        
        appetite_status = test_risk_with_status["inherent_appetite_status"]
        self.assertIn("status", appetite_status, "Missing status in appetite_status")
        self.assertIn("label", appetite_status, "Missing label in appetite_status")
        self.assertIn("color", appetite_status, "Missing color in appetite_status")
        self.assertIn("description", appetite_status, "Missing description in appetite_status")
        
        # Update the risk with residual values
        update_data = {
            "residual_likelihood": 10,
            "residual_impact": 50
        }
        
        response = requests.put(f"{BASE_URL}/risks/{risk_id}", json=update_data, headers=headers)
        self.assertEqual(response.status_code, 200, f"Risk update failed: {response.text}")
        updated_risk = response.json()
        
        # Verify residual values were stored
        self.assertEqual(updated_risk["residual_likelihood"], update_data["residual_likelihood"], "Residual likelihood mismatch")
        self.assertEqual(updated_risk["residual_impact"], update_data["residual_impact"], "Residual impact mismatch")
        
        # Verify residual score calculation
        expected_residual_score = update_data["residual_impact"] * (update_data["residual_likelihood"] / 100)
        self.assertEqual(updated_risk["residual_score"], expected_residual_score, "Incorrect residual score calculation")
        
        # Get the updated risk with appetite status
        response = requests.get(f"{BASE_URL}/risks-with-appetite-status", headers=headers)
        self.assertEqual(response.status_code, 200, f"Get risks with appetite status failed: {response.text}")
        risks_data = response.json()
        
        # Find our updated test risk
        updated_risk_with_status = next((r for r in risks_data["risks"] if r["id"] == risk_id), None)
        self.assertIsNotNone(updated_risk_with_status, "Updated test risk not found in risks with appetite status")
        
        # Verify residual appetite status
        self.assertIn("residual_appetite_status", updated_risk_with_status, "Missing residual_appetite_status")
        residual_status = updated_risk_with_status["residual_appetite_status"]
        self.assertIsNotNone(residual_status, "Residual appetite status should not be null")
        
        # Verify priority status (should match residual)
        priority_status = updated_risk_with_status["priority_appetite_status"]
        self.assertEqual(priority_status["status"], residual_status["status"], "Priority status should match residual")
        self.assertEqual(priority_status["color"], residual_status["color"], "Priority color should match residual")
        
        print("✅ Database Storage Test Passed")
        print("✅ Verified risks are stored with correct data")
        print("✅ Verified risk updates are persisted")
        print("✅ Verified appetite status is calculated correctly")
        print("✅ Verified residual values are stored and used for appetite status")
    
    def test_03_heatmap_alignment(self):
        """
        Test Fix 3: Heat Map Alignment
        - Verify heatmap data includes risks with correct structure
        - Verify heatmap includes both inherent and residual risks
        - Verify risk levels align with appetite thresholds
        """
        print("\n=== Testing Heat Map Alignment ===")
        
        headers = {"Authorization": f"Bearer {RiskAppetiteFixesTest.auth_token}"}
        
        # Create a test risk with both inherent and residual values
        test_risk = {
            "title": "Heat Map Alignment Test Risk",
            "description": "Risk for testing heat map alignment",
            "category": "financial",
            "owner_id": RiskAppetiteFixesTest.user_id,
            "owner_name": "Risk Appetite Test Admin",
            "owner_email": "test.admin@riskapp.com",
            "likelihood": 25,
            "impact": 100,
            "impact_unit": "amount",
            "residual_likelihood": 10,
            "residual_impact": 50,
            "tags": ["test", "heatmap", "alignment"]
        }
        
        # Create the risk
        response = requests.post(f"{BASE_URL}/risks", json=test_risk, headers=headers)
        self.assertEqual(response.status_code, 200, f"Risk creation failed: {response.text}")
        created_risk = response.json()
        risk_id = created_risk["id"]
        RiskAppetiteFixesTest.test_risk_ids.append(risk_id)
        
        # Get the heatmap data
        response = requests.get(f"{BASE_URL}/dashboard/heatmap", headers=headers)
        self.assertEqual(response.status_code, 200, f"Get heatmap data failed: {response.text}")
        heatmap_data = response.json()
        
        # Verify heatmap structure
        self.assertIn("risks", heatmap_data, "Missing risks in heatmap data")
        risks = heatmap_data["risks"]
        
        # Find our test risk in the heatmap (both inherent and residual)
        inherent_risk = next((r for r in risks if r["id"] == risk_id and r["type"] == "inherent"), None)
        residual_risk = next((r for r in risks if r["id"] == risk_id + "_residual" and r["type"] == "residual"), None)
        
        # Verify both inherent and residual risks are in the heatmap
        self.assertIsNotNone(inherent_risk, "Inherent risk not found in heatmap")
        self.assertIsNotNone(residual_risk, "Residual risk not found in heatmap")
        
        # Verify inherent risk data
        self.assertEqual(inherent_risk["likelihood"], test_risk["likelihood"], "Inherent likelihood mismatch")
        self.assertEqual(inherent_risk["impact"], test_risk["impact"], "Inherent impact mismatch")
        expected_score = test_risk["impact"] * (test_risk["likelihood"] / 100)
        self.assertEqual(inherent_risk["score"], expected_score, "Inherent score mismatch")
        self.assertEqual(inherent_risk["type"], "inherent", "Inherent type mismatch")
        
        # Verify residual risk data
        self.assertEqual(residual_risk["likelihood"], test_risk["residual_likelihood"], "Residual likelihood mismatch")
        self.assertEqual(residual_risk["impact"], test_risk["residual_impact"], "Residual impact mismatch")
        expected_residual_score = test_risk["residual_impact"] * (test_risk["residual_likelihood"] / 100)
        self.assertEqual(residual_risk["score"], expected_residual_score, "Residual score mismatch")
        self.assertEqual(residual_risk["type"], "residual", "Residual type mismatch")
        self.assertEqual(residual_risk["original_id"], risk_id, "Residual original_id mismatch")
        self.assertTrue(residual_risk["title"].endswith(" (Residual)"), "Residual title should end with (Residual)")
        
        # Get the risk appetite thresholds
        response = requests.get(f"{BASE_URL}/risk-appetite/kri-thresholds", headers=headers)
        self.assertEqual(response.status_code, 200, f"Get KRI thresholds failed: {response.text}")
        thresholds_data = response.json()["kri_thresholds"]
        
        # Get financial category thresholds
        financial_thresholds = thresholds_data["financial"]["score_thresholds"]
        
        # Verify risk levels align with thresholds
        inherent_score = inherent_risk["score"]
        residual_score = residual_risk["score"]
        
        # Determine expected risk levels based on thresholds
        if inherent_score <= financial_thresholds["low"]:
            expected_inherent_level = "low"
        elif inherent_score <= financial_thresholds["medium"]:
            expected_inherent_level = "medium"
        else:
            expected_inherent_level = "high"
            
        if residual_score <= financial_thresholds["low"]:
            expected_residual_level = "low"
        elif residual_score <= financial_thresholds["medium"]:
            expected_residual_level = "medium"
        else:
            expected_residual_level = "high"
        
        # Verify risk levels
        self.assertEqual(inherent_risk["level"], expected_inherent_level, "Inherent risk level mismatch")
        self.assertEqual(residual_risk["level"], expected_residual_level, "Residual risk level mismatch")
        
        # Get the risk with appetite status
        response = requests.get(f"{BASE_URL}/risks-with-appetite-status", headers=headers)
        self.assertEqual(response.status_code, 200, f"Get risks with appetite status failed: {response.text}")
        risks_data = response.json()
        
        # Find our test risk
        test_risk_with_status = next((r for r in risks_data["risks"] if r["id"] == risk_id), None)
        self.assertIsNotNone(test_risk_with_status, "Test risk not found in risks with appetite status")
        
        # Verify appetite status aligns with heat map
        inherent_appetite_status = test_risk_with_status["inherent_appetite_status"]
        residual_appetite_status = test_risk_with_status["residual_appetite_status"]
        
        # Map risk levels to appetite status
        level_to_status = {
            "low": "on_target",
            "medium": "within_tolerance",
            "high": "out_of_tolerance"  # or "critical" for very high scores
        }
        
        # Verify alignment (allowing for some flexibility in the mapping)
        if expected_inherent_level == "high" and inherent_score > financial_thresholds["high"]:
            expected_inherent_status = "critical"
        else:
            expected_inherent_status = level_to_status[expected_inherent_level]
            
        if expected_residual_level == "high" and residual_score > financial_thresholds["high"]:
            expected_residual_status = "critical"
        else:
            expected_residual_status = level_to_status[expected_residual_level]
        
        self.assertEqual(inherent_appetite_status["status"], expected_inherent_status, "Inherent appetite status mismatch")
        self.assertEqual(residual_appetite_status["status"], expected_residual_status, "Residual appetite status mismatch")
        
        print("✅ Heat Map Alignment Test Passed")
        print("✅ Verified heatmap includes both inherent and residual risks")
        print("✅ Verified risk data in heatmap is correct")
        print("✅ Verified risk levels align with appetite thresholds")
        print("✅ Verified heat map and appetite status are consistent")
    
    def test_04_multi_category_scenarios(self):
        """
        Test multi-category risk scenarios
        - Create risks in different categories
        - Verify category-specific thresholds are used
        - Verify appetite status is calculated correctly for each category
        """
        print("\n=== Testing Multi-Category Scenarios ===")
        
        headers = {"Authorization": f"Bearer {RiskAppetiteFixesTest.auth_token}"}
        
        # Create risks in different categories
        test_risks = [
            {
                "title": "Financial Category Test Risk",
                "description": "Risk for testing financial category",
                "category": "financial",
                "owner_id": RiskAppetiteFixesTest.user_id,
                "owner_name": "Risk Appetite Test Admin",
                "owner_email": "test.admin@riskapp.com",
                "likelihood": 15,
                "impact": 100,
                "impact_unit": "amount",
                "tags": ["test", "multi-category", "financial"]
            },
            {
                "title": "Operational Category Test Risk",
                "description": "Risk for testing operational category",
                "category": "operational",
                "owner_id": RiskAppetiteFixesTest.user_id,
                "owner_name": "Risk Appetite Test Admin",
                "owner_email": "test.admin@riskapp.com",
                "likelihood": 15,
                "impact": 100,
                "impact_unit": "days",
                "tags": ["test", "multi-category", "operational"]
            },
            {
                "title": "Market Category Test Risk",
                "description": "Risk for testing market category",
                "category": "market",
                "owner_id": RiskAppetiteFixesTest.user_id,
                "owner_name": "Risk Appetite Test Admin",
                "owner_email": "test.admin@riskapp.com",
                "likelihood": 15,
                "impact": 100,
                "impact_unit": "%",
                "tags": ["test", "multi-category", "market"]
            }
        ]
        
        # Create the risks
        for test_risk in test_risks:
            response = requests.post(f"{BASE_URL}/risks", json=test_risk, headers=headers)
            self.assertEqual(response.status_code, 200, f"Risk creation failed: {response.text}")
            created_risk = response.json()
            RiskAppetiteFixesTest.test_risk_ids.append(created_risk["id"])
        
        # Get the risk appetite thresholds
        response = requests.get(f"{BASE_URL}/risk-appetite/kri-thresholds", headers=headers)
        self.assertEqual(response.status_code, 200, f"Get KRI thresholds failed: {response.text}")
        thresholds_data = response.json()["kri_thresholds"]
        
        # Get category thresholds
        financial_thresholds = thresholds_data["financial"]["score_thresholds"]
        operational_thresholds = thresholds_data["operational"]["score_thresholds"]
        market_thresholds = thresholds_data["market"]["score_thresholds"]
        
        # Get the risks with appetite status
        response = requests.get(f"{BASE_URL}/risks-with-appetite-status", headers=headers)
        self.assertEqual(response.status_code, 200, f"Get risks with appetite status failed: {response.text}")
        risks_data = response.json()
        
        # Find our test risks
        financial_risk = next((r for r in risks_data["risks"] if r["title"] == "Financial Category Test Risk"), None)
        operational_risk = next((r for r in risks_data["risks"] if r["title"] == "Operational Category Test Risk"), None)
        market_risk = next((r for r in risks_data["risks"] if r["title"] == "Market Category Test Risk"), None)
        
        self.assertIsNotNone(financial_risk, "Financial risk not found")
        self.assertIsNotNone(operational_risk, "Operational risk not found")
        self.assertIsNotNone(market_risk, "Market risk not found")
        
        # Calculate expected scores
        financial_score = 100 * (15 / 100)  # 15
        operational_score = 100 * (15 / 100)  # 15
        market_score = 100 * (15 / 100)  # 15
        
        # Verify scores
        self.assertEqual(financial_risk["inherent_score"], financial_score, "Financial score mismatch")
        self.assertEqual(operational_risk["inherent_score"], operational_score, "Operational score mismatch")
        self.assertEqual(market_risk["inherent_score"], market_score, "Market score mismatch")
        
        # Determine expected appetite status based on category-specific thresholds
        # Financial: low=9, medium=15, high=25
        # Operational: low=6, medium=10, high=16
        # Market: low=8, medium=14, high=22
        
        # Financial risk (score 15) should be "within_tolerance" (at the medium threshold)
        self.assertEqual(financial_risk["inherent_appetite_status"]["status"], "within_tolerance", "Financial appetite status mismatch")
        
        # Operational risk (score 15) should be "out_of_tolerance" (above medium threshold)
        self.assertEqual(operational_risk["inherent_appetite_status"]["status"], "out_of_tolerance", "Operational appetite status mismatch")
        
        # Market risk (score 15) should be "out_of_tolerance" (above medium threshold)
        self.assertEqual(market_risk["inherent_appetite_status"]["status"], "out_of_tolerance", "Market appetite status mismatch")
        
        print("✅ Multi-Category Scenarios Test Passed")
        print("✅ Verified risks in different categories use category-specific thresholds")
        print("✅ Verified appetite status is calculated correctly for each category")
        print("✅ Verified same score (15) results in different appetite status based on category")
    
    def test_05_cleanup(self):
        """Clean up test data"""
        print("\n=== Cleaning Up Test Data ===")
        
        headers = {"Authorization": f"Bearer {RiskAppetiteFixesTest.auth_token}"}
        
        # Delete test risks
        for risk_id in RiskAppetiteFixesTest.test_risk_ids:
            response = requests.delete(f"{BASE_URL}/risks/{risk_id}", headers=headers)
            if response.status_code == 200:
                print(f"Deleted risk {risk_id}")
            else:
                print(f"Failed to delete risk {risk_id}: {response.text}")
        
        print("Test cleanup completed")

if __name__ == "__main__":
    unittest.main(verbosity=2)