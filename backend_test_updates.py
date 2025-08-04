import requests
import json
import time
from datetime import datetime, timedelta
import unittest
import logging

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Base URL from frontend/.env
BASE_URL = "https://6b372d52-87b2-4986-a9d1-9a7219989a5c.preview.emergentagent.com/api"

class ERMBackendUpdatesTest(unittest.TestCase):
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
        cls.test_risks = []
    
    def test_01_login_user(self):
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
        
        # Save token and user ID for subsequent tests
        ERMBackendUpdatesTest.auth_token = login_response["access_token"]
        ERMBackendUpdatesTest.user_id = login_response["user"]["id"]
        
        print(f"Login successful, received token: {ERMBackendUpdatesTest.auth_token[:10]}...")
        print(f"User ID: {ERMBackendUpdatesTest.user_id}")
    
    def test_02_create_test_risks(self):
        """Create test risks with different currencies and both inherent/residual scores"""
        print("\n=== Creating Test Risks with Different Currencies and Scores ===")
        
        headers = {"Authorization": f"Bearer {ERMBackendUpdatesTest.auth_token}"}
        
        # Risk 1: USD currency with both inherent and residual scores
        risk1_data = {
            "title": "USD Currency Risk",
            "description": "Risk with USD currency and both inherent and residual scores",
            "category": "financial",
            "owner_id": ERMBackendUpdatesTest.user_id,
            "owner_name": "Test Admin",
            "owner_email": "test@admin.com",
            "likelihood": 25,
            "impact": 100000,
            "impact_unit": "amount_usd",
            "residual_likelihood": 15,
            "residual_impact": 50000,
            "tags": ["test", "currency", "usd"]
        }
        
        # Risk 2: EUR currency with both inherent and residual scores
        risk2_data = {
            "title": "EUR Currency Risk",
            "description": "Risk with EUR currency and both inherent and residual scores",
            "category": "financial",
            "owner_id": ERMBackendUpdatesTest.user_id,
            "owner_name": "Test Admin",
            "owner_email": "test@admin.com",
            "likelihood": 30,
            "impact": 80000,
            "impact_unit": "amount_eur",
            "residual_likelihood": 20,
            "residual_impact": 40000,
            "tags": ["test", "currency", "eur"]
        }
        
        # Risk 3: TL currency with only inherent score
        risk3_data = {
            "title": "TL Currency Risk",
            "description": "Risk with TL currency and only inherent score",
            "category": "financial",
            "owner_id": ERMBackendUpdatesTest.user_id,
            "owner_name": "Test Admin",
            "owner_email": "test@admin.com",
            "likelihood": 40,
            "impact": 500000,
            "impact_unit": "amount_tl",
            "tags": ["test", "currency", "tl"]
        }
        
        # Risk 4: RUB currency with only inherent score
        risk4_data = {
            "title": "RUB Currency Risk",
            "description": "Risk with RUB currency and only inherent score",
            "category": "financial",
            "owner_id": ERMBackendUpdatesTest.user_id,
            "owner_name": "Test Admin",
            "owner_email": "test@admin.com",
            "likelihood": 35,
            "impact": 1000000,
            "impact_unit": "amount_rub",
            "tags": ["test", "currency", "rub"]
        }
        
        # Risk 5: Generic amount currency with both inherent and residual scores
        risk5_data = {
            "title": "Generic Amount Risk",
            "description": "Risk with generic amount currency and both inherent and residual scores",
            "category": "financial",
            "owner_id": ERMBackendUpdatesTest.user_id,
            "owner_name": "Test Admin",
            "owner_email": "test@admin.com",
            "likelihood": 45,
            "impact": 200000,
            "impact_unit": "amount",
            "residual_likelihood": 25,
            "residual_impact": 100000,
            "tags": ["test", "currency", "generic"]
        }
        
        # Risk 6: Non-amount unit (percentage) - should not be included in currency aggregation
        risk6_data = {
            "title": "Percentage Risk",
            "description": "Risk with percentage unit - should not be included in currency aggregation",
            "category": "financial",
            "owner_id": ERMBackendUpdatesTest.user_id,
            "owner_name": "Test Admin",
            "owner_email": "test@admin.com",
            "likelihood": 50,
            "impact": 75,
            "impact_unit": "%",
            "tags": ["test", "non-currency", "percentage"]
        }
        
        # Create the test risks
        test_risks_data = [risk1_data, risk2_data, risk3_data, risk4_data, risk5_data, risk6_data]
        created_risks = []
        
        for i, risk_data in enumerate(test_risks_data):
            response = requests.post(f"{BASE_URL}/risks", json=risk_data, headers=headers)
            self.assertEqual(response.status_code, 200, f"Risk {i+1} creation failed: {response.text}")
            risk = response.json()
            created_risks.append(risk)
            print(f"Created risk {i+1}: {risk['title']} with ID: {risk['id']}")
            
            # Verify score calculations
            expected_inherent_score = risk_data["impact"] * (risk_data["likelihood"] / 100)
            self.assertEqual(risk["inherent_score"], expected_inherent_score, 
                            f"Incorrect inherent score for {risk['title']}")
            
            if "residual_likelihood" in risk_data and "residual_impact" in risk_data:
                expected_residual_score = risk_data["residual_impact"] * (risk_data["residual_likelihood"] / 100)
                self.assertEqual(risk["residual_score"], expected_residual_score, 
                                f"Incorrect residual score for {risk['title']}")
        
        # Save created risks for subsequent tests
        ERMBackendUpdatesTest.test_risks = created_risks
        print(f"Created {len(created_risks)} test risks successfully")
    
    def test_03_priority_appetite_status(self):
        """Test priority appetite status calculation"""
        print("\n=== Testing Priority Appetite Status Calculation ===")
        
        headers = {"Authorization": f"Bearer {ERMBackendUpdatesTest.auth_token}"}
        
        # Get risks with appetite status
        response = requests.get(f"{BASE_URL}/risks-with-appetite-status", headers=headers)
        self.assertEqual(response.status_code, 200, f"Risks with appetite status failed: {response.text}")
        risks_data = response.json()
        
        # Verify structure
        self.assertIn("risks", risks_data, "Missing risks in response")
        risks = risks_data["risks"]
        
        # Find our test risks
        for created_risk in ERMBackendUpdatesTest.test_risks:
            risk_result = next((r for r in risks if r["id"] == created_risk["id"]), None)
            self.assertIsNotNone(risk_result, f"Risk {created_risk['title']} not found in results")
            
            # Verify priority_appetite_status field exists
            self.assertIn("priority_appetite_status", risk_result, 
                         f"Missing priority_appetite_status for {risk_result['title']}")
            
            # Verify priority_appetite_status structure
            priority_status = risk_result["priority_appetite_status"]
            self.assertIn("status", priority_status, "Missing status in priority_appetite_status")
            self.assertIn("label", priority_status, "Missing label in priority_appetite_status")
            self.assertIn("color", priority_status, "Missing color in priority_appetite_status")
            self.assertIn("description", priority_status, "Missing description in priority_appetite_status")
            
            # Verify priority logic - should use residual if available, otherwise inherent
            if created_risk.get("residual_score") is not None:
                # For risks with residual scores, priority status should match residual status
                self.assertEqual(priority_status, risk_result["residual_appetite_status"], 
                                f"Priority status should match residual status for {risk_result['title']}")
            else:
                # For risks without residual scores, priority status should match inherent status
                self.assertEqual(priority_status, risk_result["inherent_appetite_status"], 
                                f"Priority status should match inherent status for {risk_result['title']}")
        
        print("Priority appetite status calculation verified successfully")
        print("Confirmed that residual scores are prioritized over inherent scores when available")
    
    def test_04_aggregate_by_currency(self):
        """Test aggregate risk score by currency"""
        print("\n=== Testing Aggregate Risk Score by Currency ===")
        
        headers = {"Authorization": f"Bearer {ERMBackendUpdatesTest.auth_token}"}
        
        # Get dashboard stats
        response = requests.get(f"{BASE_URL}/dashboard/stats", headers=headers)
        self.assertEqual(response.status_code, 200, f"Dashboard stats failed: {response.text}")
        stats = response.json()
        
        # Verify aggregate_by_currency field exists
        self.assertIn("aggregate_by_currency", stats, "Missing aggregate_by_currency in dashboard stats")
        aggregate_by_currency = stats["aggregate_by_currency"]
        
        # Verify all currency types are present
        self.assertIn("amount_usd", aggregate_by_currency, "Missing amount_usd in aggregate_by_currency")
        self.assertIn("amount_eur", aggregate_by_currency, "Missing amount_eur in aggregate_by_currency")
        self.assertIn("amount_tl", aggregate_by_currency, "Missing amount_tl in aggregate_by_currency")
        self.assertIn("amount_rub", aggregate_by_currency, "Missing amount_rub in aggregate_by_currency")
        self.assertIn("amount", aggregate_by_currency, "Missing amount in aggregate_by_currency")
        
        # Calculate expected values based on our test risks
        expected_aggregates = {
            "amount_usd": 0.0,
            "amount_eur": 0.0,
            "amount_tl": 0.0,
            "amount_rub": 0.0,
            "amount": 0.0
        }
        
        for risk in ERMBackendUpdatesTest.test_risks:
            impact_unit = risk.get("impact_unit", "")
            if impact_unit in expected_aggregates:
                # Prioritize residual score if available, otherwise use inherent score
                if risk.get("residual_score") is not None:
                    expected_aggregates[impact_unit] += float(risk.get("residual_score", 0))
                else:
                    expected_aggregates[impact_unit] += float(risk.get("inherent_score", 0))
        
        # Verify each currency aggregate is correct
        # Note: We can't do exact comparison because there might be other risks in the system
        # So we'll verify that our test risks' scores are included in the aggregates
        for currency, expected_value in expected_aggregates.items():
            if expected_value > 0:
                self.assertGreaterEqual(aggregate_by_currency[currency], expected_value, 
                                      f"{currency} aggregate should include our test risks' scores")
        
        # Verify total aggregate matches sum of currency aggregates
        self.assertEqual(stats["aggregate_risk_score"], sum(aggregate_by_currency.values()), 
                        "Total aggregate should equal sum of currency aggregates")
        
        print("Aggregate risk score by currency verified successfully")
        print(f"Currency aggregates: {aggregate_by_currency}")
    
    def test_05_cleanup(self):
        """Clean up created test risks"""
        print("\n=== Cleaning Up Test Risks ===")
        
        headers = {"Authorization": f"Bearer {ERMBackendUpdatesTest.auth_token}"}
        
        # Delete the risks we created
        for risk in ERMBackendUpdatesTest.test_risks:
            response = requests.delete(f"{BASE_URL}/risks/{risk['id']}", headers=headers)
            self.assertEqual(response.status_code, 200, f"Risk deletion failed: {response.text}")
            print(f"Risk with ID {risk['id']} deleted successfully")
        
        print(f"Cleaned up {len(ERMBackendUpdatesTest.test_risks)} test risks")

if __name__ == "__main__":
    unittest.main()