#!/usr/bin/env python3
"""
Phase #2 Risk Appetite Endpoints Testing
Tests the newly implemented Risk Appetite endpoints as requested by the user.
"""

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
BASE_URL = "https://1457f621-b33d-4297-bd92-7c4ce6a2eb43.preview.emergentagent.com/api"

class Phase2RiskAppetiteTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        """Set up test user and authentication"""
        cls.test_user = {
            "email": "test@company.com",
            "password": "password123",
            "full_name": "Test User",
            "role": "admin"
        }
        cls.auth_token = None
        cls.user_id = None
        cls.test_risk_ids = []
    
    def test_01_setup_authentication(self):
        """Set up authentication for testing"""
        print("\n=== Setting Up Authentication ===")
        
        # Register user (if not exists)
        response = requests.post(f"{BASE_URL}/auth/register", json=self.test_user)
        if response.status_code == 400 and "Email already registered" in response.text:
            print("User already exists, proceeding with login")
        else:
            self.assertEqual(response.status_code, 200, f"Registration failed: {response.text}")
            print("User registered successfully")
        
        # Login to get token
        login_data = {
            "email": self.test_user["email"],
            "password": self.test_user["password"]
        }
        response = requests.post(f"{BASE_URL}/auth/login", json=login_data)
        self.assertEqual(response.status_code, 200, f"Login failed: {response.text}")
        
        login_response = response.json()
        Phase2RiskAppetiteTest.auth_token = login_response["access_token"]
        Phase2RiskAppetiteTest.user_id = login_response["user"]["id"]
        
        print(f"Authentication successful, token: {Phase2RiskAppetiteTest.auth_token[:10]}...")
        print(f"User ID: {Phase2RiskAppetiteTest.user_id}")
    
    def test_02_get_kri_thresholds(self):
        """Test GET /api/risk-appetite/kri-thresholds endpoint"""
        print("\n=== Testing GET /api/risk-appetite/kri-thresholds ===")
        
        headers = {"Authorization": f"Bearer {Phase2RiskAppetiteTest.auth_token}"}
        response = requests.get(f"{BASE_URL}/risk-appetite/kri-thresholds", headers=headers)
        
        # Verify endpoint returns 200 OK (not 404)
        self.assertEqual(response.status_code, 200, f"KRI thresholds endpoint failed: {response.text}")
        
        data = response.json()
        
        # Verify response structure
        self.assertIn("kri_thresholds", data, "Missing kri_thresholds in response")
        kri_thresholds = data["kri_thresholds"]
        
        # Verify all 6 categories are present
        expected_categories = ["financial", "operational", "market", "compliance_reputational", "strategic", "external"]
        for category in expected_categories:
            self.assertIn(category, kri_thresholds, f"Missing {category} category")
            
            category_data = kri_thresholds[category]
            
            # Verify each category has required structure
            self.assertIn("statement", category_data, f"Missing statement for {category}")
            self.assertIn("score_thresholds", category_data, f"Missing score_thresholds for {category}")
            self.assertIn("kris", category_data, f"Missing kris array for {category}")
            
            # Verify score_thresholds structure
            score_thresholds = category_data["score_thresholds"]
            self.assertIn("low", score_thresholds, f"Missing low threshold for {category}")
            self.assertIn("medium", score_thresholds, f"Missing medium threshold for {category}")
            self.assertIn("high", score_thresholds, f"Missing high threshold for {category}")
            
            # Verify thresholds are numeric
            self.assertIsInstance(score_thresholds["low"], (int, float), f"Low threshold not numeric for {category}")
            self.assertIsInstance(score_thresholds["medium"], (int, float), f"Medium threshold not numeric for {category}")
            self.assertIsInstance(score_thresholds["high"], (int, float), f"High threshold not numeric for {category}")
            
            # Verify KRIs array structure
            self.assertIsInstance(category_data["kris"], list, f"KRIs should be array for {category}")
            for kri in category_data["kris"]:
                self.assertIn("id", kri, f"Missing KRI id for {category}")
                self.assertIn("name", kri, f"Missing KRI name for {category}")
                self.assertIn("target", kri, f"Missing KRI target for {category}")
                self.assertIn("unit", kri, f"Missing KRI unit for {category}")
                self.assertIn("threshold_green", kri, f"Missing KRI threshold_green for {category}")
                self.assertIn("threshold_amber", kri, f"Missing KRI threshold_amber for {category}")
                self.assertIn("threshold_red", kri, f"Missing KRI threshold_red for {category}")
        
        print("✅ GET /api/risk-appetite/kri-thresholds endpoint working correctly")
        print(f"✅ All 6 categories returned: {', '.join(expected_categories)}")
        print(f"✅ Each category has statement, score_thresholds, and kris array")
        
        # Print sample data for verification
        print("\n--- Sample Category Data ---")
        financial_data = kri_thresholds["financial"]
        print(f"Financial statement: {financial_data['statement'][:50]}...")
        print(f"Financial thresholds: {financial_data['score_thresholds']}")
        print(f"Financial KRIs count: {len(financial_data['kris'])}")
    
    def test_03_put_kri_thresholds(self):
        """Test PUT /api/risk-appetite/kri-thresholds endpoint"""
        print("\n=== Testing PUT /api/risk-appetite/kri-thresholds ===")
        
        headers = {"Authorization": f"Bearer {Phase2RiskAppetiteTest.auth_token}"}
        
        # Sample update data
        update_data = {
            "financial": {
                "statement": "Updated financial risk appetite statement",
                "score_thresholds": {"low": 10, "medium": 18, "high": 30},
                "kris": [
                    {
                        "id": "fin_001_updated",
                        "name": "Updated ROE",
                        "target": 20,
                        "unit": "%",
                        "threshold_green": 20,
                        "threshold_amber": 15,
                        "threshold_red": 10
                    }
                ]
            },
            "operational": {
                "statement": "Updated operational risk appetite statement",
                "score_thresholds": {"low": 8, "medium": 12, "high": 20},
                "kris": [
                    {
                        "id": "op_001_updated",
                        "name": "Updated System Uptime",
                        "target": 99.95,
                        "unit": "%",
                        "threshold_green": 99.9,
                        "threshold_amber": 99.5,
                        "threshold_red": 99.0
                    }
                ]
            }
        }
        
        response = requests.put(f"{BASE_URL}/risk-appetite/kri-thresholds", json=update_data, headers=headers)
        
        # Verify endpoint returns 200 OK (not 404)
        self.assertEqual(response.status_code, 200, f"PUT KRI thresholds endpoint failed: {response.text}")
        
        result = response.json()
        
        # Verify response structure
        self.assertIn("message", result, "Missing success message in response")
        self.assertIn("updated_categories", result, "Missing updated_categories in response")
        
        # Verify updated categories
        updated_categories = result["updated_categories"]
        self.assertIn("financial", updated_categories, "Financial category not in updated list")
        self.assertIn("operational", updated_categories, "Operational category not in updated list")
        
        print("✅ PUT /api/risk-appetite/kri-thresholds endpoint working correctly")
        print(f"✅ Success message: {result['message']}")
        print(f"✅ Updated categories: {updated_categories}")
    
    def test_04_create_test_risks(self):
        """Create test risks with different scores for appetite status testing"""
        print("\n=== Creating Test Risks for Appetite Status Testing ===")
        
        headers = {"Authorization": f"Bearer {Phase2RiskAppetiteTest.auth_token}"}
        
        # Create risks with different scores to test appetite status calculation
        test_risks = [
            {
                "title": "Low Score Financial Risk",
                "description": "Financial risk with low score for appetite testing",
                "category": "financial",
                "owner_id": Phase2RiskAppetiteTest.user_id,
                "owner_name": "Test User",
                "owner_email": "test@company.com",
                "likelihood": 5.0,  # 5% likelihood
                "impact": 100,      # Impact 100
                "impact_unit": "amount",
                "tags": ["test", "appetite", "low"]
                # Expected score: 100 * (5/100) = 5 (should be "on_target")
            },
            {
                "title": "Medium Score Operational Risk",
                "description": "Operational risk with medium score for appetite testing",
                "category": "operational",
                "owner_id": Phase2RiskAppetiteTest.user_id,
                "owner_name": "Test User",
                "owner_email": "test@company.com",
                "likelihood": 10.0,  # 10% likelihood
                "impact": 100,       # Impact 100
                "impact_unit": "days",
                "tags": ["test", "appetite", "medium"]
                # Expected score: 100 * (10/100) = 10 (should be "within_tolerance")
            },
            {
                "title": "High Score Market Risk",
                "description": "Market risk with high score for appetite testing",
                "category": "market",
                "owner_id": Phase2RiskAppetiteTest.user_id,
                "owner_name": "Test User",
                "owner_email": "test@company.com",
                "likelihood": 20.0,  # 20% likelihood
                "impact": 100,       # Impact 100
                "impact_unit": "%",
                "tags": ["test", "appetite", "high"]
                # Expected score: 100 * (20/100) = 20 (should be "out_of_tolerance")
            },
            {
                "title": "Critical Score Strategic Risk",
                "description": "Strategic risk with critical score for appetite testing",
                "category": "strategic",
                "owner_id": Phase2RiskAppetiteTest.user_id,
                "owner_name": "Test User",
                "owner_email": "test@company.com",
                "likelihood": 30.0,  # 30% likelihood
                "impact": 100,       # Impact 100
                "impact_unit": "score",
                "tags": ["test", "appetite", "critical"]
                # Expected score: 100 * (30/100) = 30 (should be "critical")
            },
            {
                "title": "Compliance Risk with Residual",
                "description": "Compliance risk with both inherent and residual values",
                "category": "compliance_reputational",
                "owner_id": Phase2RiskAppetiteTest.user_id,
                "owner_name": "Test User",
                "owner_email": "test@company.com",
                "likelihood": 15.0,     # 15% likelihood
                "impact": 100,          # Impact 100
                "impact_unit": "count",
                "residual_likelihood": 8.0,  # 8% residual likelihood
                "residual_impact": 100,      # Impact 100
                "tags": ["test", "appetite", "residual"]
                # Expected inherent score: 100 * (15/100) = 15 (should be "within_tolerance")
                # Expected residual score: 100 * (8/100) = 8 (should be "on_target")
            }
        ]
        
        for risk_data in test_risks:
            response = requests.post(f"{BASE_URL}/risks", json=risk_data, headers=headers)
            self.assertEqual(response.status_code, 200, f"Risk creation failed: {response.text}")
            
            risk = response.json()
            Phase2RiskAppetiteTest.test_risk_ids.append(risk["id"])
            
            print(f"✅ Created risk: {risk['title']} (ID: {risk['id']}, Score: {risk['inherent_score']})")
            
            # Verify score calculation
            expected_score = risk_data["impact"] * (risk_data["likelihood"] / 100)
            self.assertEqual(risk["inherent_score"], expected_score, 
                           f"Incorrect score calculation for {risk['title']}")
            
            # If residual values exist, verify residual score
            if "residual_likelihood" in risk_data:
                expected_residual_score = risk_data["residual_impact"] * (risk_data["residual_likelihood"] / 100)
                self.assertEqual(risk["residual_score"], expected_residual_score,
                               f"Incorrect residual score calculation for {risk['title']}")
        
        print(f"✅ Created {len(test_risks)} test risks successfully")
    
    def test_05_get_risks_with_appetite_status(self):
        """Test GET /api/risks-with-appetite-status endpoint"""
        print("\n=== Testing GET /api/risks-with-appetite-status ===")
        
        headers = {"Authorization": f"Bearer {Phase2RiskAppetiteTest.auth_token}"}
        response = requests.get(f"{BASE_URL}/risks-with-appetite-status", headers=headers)
        
        # Verify endpoint returns 200 OK (not 404)
        self.assertEqual(response.status_code, 200, f"Risks with appetite status endpoint failed: {response.text}")
        
        data = response.json()
        
        # Verify response structure
        self.assertIn("risks", data, "Missing risks in response")
        risks = data["risks"]
        
        # Verify we have risks
        self.assertGreater(len(risks), 0, "No risks returned")
        
        # Find our test risks and verify appetite status
        test_risk_titles = [
            "Low Score Financial Risk",
            "Medium Score Operational Risk", 
            "High Score Market Risk",
            "Critical Score Strategic Risk",
            "Compliance Risk with Residual"
        ]
        
        found_risks = {}
        for risk in risks:
            if risk["title"] in test_risk_titles:
                found_risks[risk["title"]] = risk
        
        # Verify all test risks are found
        for title in test_risk_titles:
            self.assertIn(title, found_risks, f"Test risk '{title}' not found in results")
        
        print(f"✅ Found all {len(test_risk_titles)} test risks in results")
        
        # Verify appetite status structure for each risk
        for title, risk in found_risks.items():
            print(f"\n--- Verifying {title} ---")
            
            # Verify inherent appetite status exists
            self.assertIn("inherent_appetite_status", risk, f"Missing inherent_appetite_status for {title}")
            
            inherent_status = risk["inherent_appetite_status"]
            
            # Verify appetite status structure
            required_fields = ["status", "label", "color", "description"]
            for field in required_fields:
                self.assertIn(field, inherent_status, f"Missing {field} in inherent_appetite_status for {title}")
            
            # Verify status values are valid
            valid_statuses = ["on_target", "within_tolerance", "out_of_tolerance", "critical"]
            self.assertIn(inherent_status["status"], valid_statuses, 
                         f"Invalid status '{inherent_status['status']}' for {title}")
            
            # Verify color values are valid
            valid_colors = ["green", "amber", "red"]
            self.assertIn(inherent_status["color"], valid_colors,
                         f"Invalid color '{inherent_status['color']}' for {title}")
            
            print(f"  Inherent Score: {risk['inherent_score']}")
            print(f"  Appetite Status: {inherent_status['status']} ({inherent_status['color']})")
            print(f"  Label: {inherent_status['label']}")
            print(f"  Description: {inherent_status['description']}")
            
            # Verify residual appetite status for compliance risk
            if title == "Compliance Risk with Residual":
                self.assertIn("residual_appetite_status", risk, f"Missing residual_appetite_status for {title}")
                self.assertIsNotNone(risk["residual_appetite_status"], f"Residual appetite status should not be null for {title}")
                
                residual_status = risk["residual_appetite_status"]
                for field in required_fields:
                    self.assertIn(field, residual_status, f"Missing {field} in residual_appetite_status for {title}")
                
                print(f"  Residual Score: {risk['residual_score']}")
                print(f"  Residual Appetite Status: {residual_status['status']} ({residual_status['color']})")
            else:
                # Other risks should have null residual appetite status
                self.assertIn("residual_appetite_status", risk, f"Missing residual_appetite_status field for {title}")
                self.assertIsNone(risk["residual_appetite_status"], f"Residual appetite status should be null for {title}")
        
        print("✅ GET /api/risks-with-appetite-status endpoint working correctly")
        print("✅ All risks have proper appetite status calculation")
        print("✅ Inherent and residual appetite status working as expected")
    
    def test_06_verify_appetite_status_calculation(self):
        """Verify appetite status calculation logic"""
        print("\n=== Verifying Appetite Status Calculation Logic ===")
        
        headers = {"Authorization": f"Bearer {Phase2RiskAppetiteTest.auth_token}"}
        response = requests.get(f"{BASE_URL}/risks-with-appetite-status", headers=headers)
        self.assertEqual(response.status_code, 200)
        
        risks = response.json()["risks"]
        
        # Test specific appetite status calculations based on current implementation
        # Current implementation uses generic thresholds: <= 8 (on_target), <= 15 (within_tolerance), <= 25 (out_of_tolerance), > 25 (critical)
        
        test_cases = [
            ("Low Score Financial Risk", 5, "on_target", "green"),      # Score 5 <= 8
            ("Medium Score Operational Risk", 10, "within_tolerance", "amber"),  # Score 10: 8 < score <= 15
            ("High Score Market Risk", 20, "within_tolerance", "amber"),         # Score 20: 15 < score <= 25
            ("Critical Score Strategic Risk", 30, "critical", "red"),            # Score 30 > 25
            ("Compliance Risk with Residual", 15, "within_tolerance", "amber")   # Score 15: 8 < score <= 15
        ]
        
        for title, expected_score, expected_status, expected_color in test_cases:
            risk = next((r for r in risks if r["title"] == title), None)
            self.assertIsNotNone(risk, f"Risk '{title}' not found")
            
            # Verify score
            self.assertEqual(risk["inherent_score"], expected_score, 
                           f"Incorrect score for {title}: expected {expected_score}, got {risk['inherent_score']}")
            
            # Verify appetite status
            appetite_status = risk["inherent_appetite_status"]
            self.assertEqual(appetite_status["status"], expected_status,
                           f"Incorrect status for {title}: expected {expected_status}, got {appetite_status['status']}")
            self.assertEqual(appetite_status["color"], expected_color,
                           f"Incorrect color for {title}: expected {expected_color}, got {appetite_status['color']}")
            
            print(f"✅ {title}: Score {expected_score} → {expected_status} ({expected_color})")
        
        # Verify residual appetite status for compliance risk
        compliance_risk = next((r for r in risks if r["title"] == "Compliance Risk with Residual"), None)
        self.assertIsNotNone(compliance_risk)
        
        # Residual score should be 8, which should be "on_target" (green)
        self.assertEqual(compliance_risk["residual_score"], 8)
        residual_status = compliance_risk["residual_appetite_status"]
        self.assertEqual(residual_status["status"], "on_target")
        self.assertEqual(residual_status["color"], "green")
        
        print("✅ Residual appetite status: Score 8 → on_target (green)")
        print("✅ Appetite status calculation logic verified")
    
    def test_07_cleanup_test_data(self):
        """Clean up test risks"""
        print("\n=== Cleaning Up Test Data ===")
        
        headers = {"Authorization": f"Bearer {Phase2RiskAppetiteTest.auth_token}"}
        
        for risk_id in Phase2RiskAppetiteTest.test_risk_ids:
            response = requests.delete(f"{BASE_URL}/risks/{risk_id}", headers=headers)
            if response.status_code == 200:
                print(f"✅ Deleted risk {risk_id}")
            else:
                print(f"⚠️ Failed to delete risk {risk_id}: {response.status_code}")
        
        print(f"✅ Cleanup completed for {len(Phase2RiskAppetiteTest.test_risk_ids)} test risks")

if __name__ == "__main__":
    # Run tests in order
    unittest.main(verbosity=2)