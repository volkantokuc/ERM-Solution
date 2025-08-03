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
BASE_URL = "https://d6b9f6b2-42cd-4353-8bf6-2b56e9ffaafc.preview.emergentagent.com/api"

class HeatmapDebugTest(unittest.TestCase):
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
        HeatmapDebugTest.auth_token = login_response["access_token"]
        HeatmapDebugTest.user_id = login_response["user"]["id"]
        
        print(f"Login successful, received token: {HeatmapDebugTest.auth_token[:10]}...")
        print(f"User ID: {HeatmapDebugTest.user_id}")
    
    def test_02_check_heatmap_data_structure(self):
        """Check the structure of the heatmap data returned by the API"""
        print("\n=== Checking Heatmap Data Structure ===")
        
        headers = {"Authorization": f"Bearer {HeatmapDebugTest.auth_token}"}
        response = requests.get(f"{BASE_URL}/dashboard/heatmap", headers=headers)
        
        self.assertEqual(response.status_code, 200, f"Heatmap data failed: {response.text}")
        heatmap_data = response.json()
        
        # Verify heatmap data structure
        self.assertIn("risks", heatmap_data, "Missing risks in heatmap data")
        risks = heatmap_data["risks"]
        
        # Print total number of risks in heatmap
        print(f"Total risks in heatmap: {len(risks)}")
        
        # Count inherent vs residual risks
        inherent_risks = [r for r in risks if r.get("type") == "inherent"]
        residual_risks = [r for r in risks if r.get("type") == "residual"]
        print(f"Inherent risks: {len(inherent_risks)}")
        print(f"Residual risks: {len(residual_risks)}")
        
        # Analyze risk data structure
        if len(risks) > 0:
            sample_risk = risks[0]
            print("\nSample risk data structure:")
            for key, value in sample_risk.items():
                print(f"  {key}: {value}")
        else:
            print("WARNING: No risks found in heatmap data")
        
        # Check for required fields in each risk
        required_fields = ["id", "title", "likelihood", "impact", "score", "level", "category", "type"]
        missing_fields = {}
        
        for risk in risks:
            for field in required_fields:
                if field not in risk:
                    if field not in missing_fields:
                        missing_fields[field] = []
                    missing_fields[field].append(risk.get("id", "unknown"))
        
        if missing_fields:
            print("\nWARNING: Some risks are missing required fields:")
            for field, risk_ids in missing_fields.items():
                print(f"  Field '{field}' missing in {len(risk_ids)} risks")
                if len(risk_ids) <= 3:  # Show up to 3 examples
                    print(f"    Example risk IDs: {', '.join(risk_ids)}")
        else:
            print("\nAll risks have the required fields for heatmap display")
    
    def test_03_create_test_risks(self):
        """Create test risks with various configurations for heatmap testing"""
        print("\n=== Creating Test Risks for Heatmap Testing ===")
        
        headers = {"Authorization": f"Bearer {HeatmapDebugTest.auth_token}"}
        
        # Create risks with different configurations
        risk_configs = [
            # Risk 1: Financial risk with both inherent and residual values
            {
                "title": "Debug Financial Risk with Residual",
                "description": "Risk with both inherent and residual values",
                "category": "financial",
                "owner_id": HeatmapDebugTest.user_id,
                "owner_name": "Test Admin",
                "owner_email": "test@admin.com",
                "likelihood": 25,
                "impact": 100000,
                "impact_unit": "amount_usd",
                "residual_likelihood": 15,
                "residual_impact": 50000,
                "tags": ["debug", "heatmap", "residual"]
            },
            # Risk 2: Operational risk with inherent only
            {
                "title": "Debug Operational Risk - Inherent Only",
                "description": "Risk with only inherent values",
                "category": "operational",
                "owner_id": HeatmapDebugTest.user_id,
                "owner_name": "Test Admin",
                "owner_email": "test@admin.com",
                "likelihood": 50,
                "impact": 30,
                "impact_unit": "days",
                "tags": ["debug", "heatmap", "inherent-only"]
            },
            # Risk 3: Market risk with percentage impact
            {
                "title": "Debug Market Risk with Percentage",
                "description": "Risk with percentage impact unit",
                "category": "market",
                "owner_id": HeatmapDebugTest.user_id,
                "owner_name": "Test Admin",
                "owner_email": "test@admin.com",
                "likelihood": 75,
                "impact": 15,
                "impact_unit": "%",
                "residual_likelihood": 40,
                "residual_impact": 8,
                "tags": ["debug", "heatmap", "percentage"]
            }
        ]
        
        # Create each risk and store IDs
        for i, risk_data in enumerate(risk_configs):
            response = requests.post(f"{BASE_URL}/risks", json=risk_data, headers=headers)
            self.assertEqual(response.status_code, 200, f"Risk {i+1} creation failed: {response.text}")
            risk = response.json()
            HeatmapDebugTest.test_risk_ids.append(risk["id"])
            
            # Verify risk was created with correct data
            self.assertEqual(risk["title"], risk_data["title"])
            self.assertEqual(risk["category"], risk_data["category"])
            self.assertEqual(risk["likelihood"], risk_data["likelihood"])
            self.assertEqual(risk["impact"], risk_data["impact"])
            self.assertEqual(risk["impact_unit"], risk_data["impact_unit"])
            
            # Verify score calculation
            expected_score = risk_data["impact"] * (risk_data["likelihood"] / 100)
            self.assertEqual(risk["inherent_score"], expected_score, f"Risk {i+1} inherent score calculation incorrect")
            
            # Verify residual score if provided
            if "residual_likelihood" in risk_data and "residual_impact" in risk_data:
                expected_residual_score = risk_data["residual_impact"] * (risk_data["residual_likelihood"] / 100)
                self.assertEqual(risk["residual_score"], expected_residual_score, f"Risk {i+1} residual score calculation incorrect")
            
            print(f"Created Risk {i+1}: {risk['title']} (ID: {risk['id']})")
        
        print(f"Successfully created {len(risk_configs)} test risks for heatmap testing")
    
    def test_04_verify_test_risks_in_heatmap(self):
        """Verify that the test risks appear in the heatmap data"""
        print("\n=== Verifying Test Risks in Heatmap Data ===")
        
        headers = {"Authorization": f"Bearer {HeatmapDebugTest.auth_token}"}
        response = requests.get(f"{BASE_URL}/dashboard/heatmap", headers=headers)
        
        self.assertEqual(response.status_code, 200, f"Heatmap data failed: {response.text}")
        heatmap_data = response.json()
        
        # Verify heatmap data structure
        self.assertIn("risks", heatmap_data, "Missing risks in heatmap data")
        risks = heatmap_data["risks"]
        
        # Check if our test risks are in the heatmap
        found_test_risks = 0
        for risk_id in HeatmapDebugTest.test_risk_ids:
            inherent_found = any(r["id"] == risk_id and r["type"] == "inherent" for r in risks)
            residual_found = any(r["id"] == risk_id + "_residual" and r["type"] == "residual" for r in risks)
            
            if inherent_found:
                found_test_risks += 1
                print(f"Found inherent risk for ID: {risk_id}")
            else:
                print(f"WARNING: Inherent risk not found for ID: {risk_id}")
            
            if residual_found:
                print(f"Found residual risk for ID: {risk_id}")
            
        print(f"Found {found_test_risks} out of {len(HeatmapDebugTest.test_risk_ids)} test risks in heatmap")
        
        # Verify all our test risks are in the heatmap
        for risk_id in HeatmapDebugTest.test_risk_ids:
            inherent_risk = next((r for r in risks if r["id"] == risk_id and r["type"] == "inherent"), None)
            self.assertIsNotNone(inherent_risk, f"Test risk with ID {risk_id} not found in heatmap")
            
            # Get the original risk data
            response = requests.get(f"{BASE_URL}/risks/{risk_id}", headers=headers)
            self.assertEqual(response.status_code, 200, f"Get risk failed: {response.text}")
            original_risk = response.json()
            
            # Verify the risk data in the heatmap matches the original risk
            self.assertEqual(inherent_risk["likelihood"], original_risk["likelihood"], 
                            f"Likelihood mismatch for risk {risk_id}")
            self.assertEqual(inherent_risk["impact"], original_risk["impact"], 
                            f"Impact mismatch for risk {risk_id}")
            self.assertEqual(inherent_risk["score"], original_risk["inherent_score"], 
                            f"Score mismatch for risk {risk_id}")
            self.assertEqual(inherent_risk["category"], original_risk["category"], 
                            f"Category mismatch for risk {risk_id}")
            
            # Check for residual risk if applicable
            if original_risk.get("residual_likelihood") and original_risk.get("residual_impact") and original_risk.get("residual_score"):
                residual_risk = next((r for r in risks if r["id"] == risk_id + "_residual" and r["type"] == "residual"), None)
                self.assertIsNotNone(residual_risk, f"Residual risk for test risk with ID {risk_id} not found in heatmap")
                
                # Verify residual risk data
                self.assertEqual(residual_risk["likelihood"], original_risk["residual_likelihood"], 
                                f"Residual likelihood mismatch for risk {risk_id}")
                self.assertEqual(residual_risk["impact"], original_risk["residual_impact"], 
                                f"Residual impact mismatch for risk {risk_id}")
                self.assertEqual(residual_risk["score"], original_risk["residual_score"], 
                                f"Residual score mismatch for risk {risk_id}")
                self.assertEqual(residual_risk["category"], original_risk["category"], 
                                f"Residual category mismatch for risk {risk_id}")
        
        print("All test risks verified in heatmap data")
    
    def test_05_analyze_existing_risks(self):
        """Analyze existing risks in the database to identify any issues"""
        print("\n=== Analyzing Existing Risks ===")
        
        headers = {"Authorization": f"Bearer {HeatmapDebugTest.auth_token}"}
        
        # Get all risks from the database
        response = requests.get(f"{BASE_URL}/risks", headers=headers)
        self.assertEqual(response.status_code, 200, f"Get risks failed: {response.text}")
        all_risks = response.json()
        
        # Get heatmap data
        response = requests.get(f"{BASE_URL}/dashboard/heatmap", headers=headers)
        self.assertEqual(response.status_code, 200, f"Heatmap data failed: {response.text}")
        heatmap_data = response.json()
        heatmap_risks = heatmap_data["risks"]
        
        # Get inherent risk IDs in heatmap
        heatmap_inherent_ids = set(r["id"] for r in heatmap_risks if r["type"] == "inherent")
        
        # Find risks that are in the database but not in the heatmap
        db_risk_ids = set(risk["id"] for risk in all_risks)
        missing_risks = db_risk_ids - heatmap_inherent_ids
        
        print(f"Total risks in database: {len(all_risks)}")
        print(f"Inherent risks in heatmap: {len(heatmap_inherent_ids)}")
        print(f"Risks missing from heatmap: {len(missing_risks)}")
        
        if missing_risks:
            print("\nAnalyzing missing risks:")
            for risk_id in list(missing_risks)[:5]:  # Analyze up to 5 missing risks
                risk = next((r for r in all_risks if r["id"] == risk_id), None)
                if risk:
                    print(f"\nMissing Risk ID: {risk_id}")
                    print(f"  Title: {risk.get('title', 'N/A')}")
                    print(f"  Category: {risk.get('category', 'N/A')}")
                    print(f"  Likelihood: {risk.get('likelihood', 'N/A')}")
                    print(f"  Impact: {risk.get('impact', 'N/A')}")
                    print(f"  Impact Unit: {risk.get('impact_unit', 'N/A')}")
                    print(f"  Inherent Score: {risk.get('inherent_score', 'N/A')}")
                    
                    # Check for potential issues
                    issues = []
                    if risk.get('likelihood') is None:
                        issues.append("Missing likelihood")
                    if risk.get('impact') is None:
                        issues.append("Missing impact")
                    if risk.get('inherent_score') is None:
                        issues.append("Missing inherent_score")
                    
                    if issues:
                        print(f"  Issues: {', '.join(issues)}")
                    else:
                        print("  No obvious issues found")
        
        # Analyze field types for all risks
        print("\nAnalyzing field types for all risks:")
        likelihood_types = set()
        impact_types = set()
        score_types = set()
        
        for risk in all_risks:
            if risk.get('likelihood') is not None:
                likelihood_types.add(type(risk['likelihood']).__name__)
            if risk.get('impact') is not None:
                impact_types.add(type(risk['impact']).__name__)
            if risk.get('inherent_score') is not None:
                score_types.add(type(risk['inherent_score']).__name__)
        
        print(f"  Likelihood field types: {likelihood_types}")
        print(f"  Impact field types: {impact_types}")
        print(f"  Inherent score field types: {score_types}")
        
        # Check for risks with unusual values
        unusual_risks = []
        for risk in all_risks:
            if (risk.get('likelihood') is not None and (risk['likelihood'] <= 0 or risk['likelihood'] > 100)) or \
               (risk.get('impact') is not None and risk['impact'] < 0) or \
               (risk.get('inherent_score') is not None and risk['inherent_score'] < 0):
                unusual_risks.append(risk)
        
        if unusual_risks:
            print(f"\nFound {len(unusual_risks)} risks with unusual values:")
            for risk in unusual_risks[:3]:  # Show up to 3 examples
                print(f"  Risk ID: {risk['id']}")
                print(f"    Title: {risk.get('title', 'N/A')}")
                print(f"    Likelihood: {risk.get('likelihood', 'N/A')}")
                print(f"    Impact: {risk.get('impact', 'N/A')}")
                print(f"    Inherent Score: {risk.get('inherent_score', 'N/A')}")
        
        print("\nRisk analysis completed")
    
    def test_06_cleanup(self):
        """Clean up test risks created for this test"""
        print("\n=== Cleaning Up Test Risks ===")
        
        headers = {"Authorization": f"Bearer {HeatmapDebugTest.auth_token}"}
        
        for risk_id in HeatmapDebugTest.test_risk_ids:
            response = requests.delete(f"{BASE_URL}/risks/{risk_id}", headers=headers)
            self.assertEqual(response.status_code, 200, f"Risk deletion failed for ID {risk_id}: {response.text}")
            print(f"Deleted risk with ID: {risk_id}")
        
        print(f"Successfully cleaned up {len(HeatmapDebugTest.test_risk_ids)} test risks")

if __name__ == "__main__":
    unittest.main()