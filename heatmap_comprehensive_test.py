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
BASE_URL = "https://e83c3fd5-48a3-4386-b27c-26d5cc29b487.preview.emergentagent.com/api"

def print_json(data):
    """Print JSON data in a readable format"""
    print(json.dumps(data, indent=2, default=str))

class HeatmapComprehensiveTest(unittest.TestCase):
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
        
        # Save token and user ID for subsequent tests
        HeatmapComprehensiveTest.auth_token = login_response["access_token"]
        HeatmapComprehensiveTest.user_id = login_response["user"]["id"]
        
        print(f"Login successful, received token: {HeatmapComprehensiveTest.auth_token[:10]}...")
        print(f"User ID: {HeatmapComprehensiveTest.user_id}")
    
    def test_02_analyze_all_risks(self):
        """Analyze all risks in the database"""
        print("\n=== Analyzing All Risks in Database ===")
        
        headers = {"Authorization": f"Bearer {HeatmapComprehensiveTest.auth_token}"}
        
        # Get all risks from the database
        response = requests.get(f"{BASE_URL}/risks", headers=headers)
        self.assertEqual(response.status_code, 200, f"Get risks failed: {response.text}")
        all_risks = response.json()
        
        print(f"Total risks in database: {len(all_risks)}")
        
        # Analyze risk fields
        print("\nRisk field statistics:")
        categories = {}
        impact_units = {}
        likelihood_range = {"min": float('inf'), "max": float('-inf')}
        impact_range = {"min": float('inf'), "max": float('-inf')}
        score_range = {"min": float('inf'), "max": float('-inf')}
        residual_count = 0
        
        for risk in all_risks:
            # Count categories
            category = risk.get("category", "unknown")
            categories[category] = categories.get(category, 0) + 1
            
            # Count impact units
            impact_unit = risk.get("impact_unit", "unknown")
            impact_units[impact_unit] = impact_units.get(impact_unit, 0) + 1
            
            # Track value ranges
            if risk.get("likelihood") is not None:
                likelihood_range["min"] = min(likelihood_range["min"], risk["likelihood"])
                likelihood_range["max"] = max(likelihood_range["max"], risk["likelihood"])
            
            if risk.get("impact") is not None:
                impact_range["min"] = min(impact_range["min"], risk["impact"])
                impact_range["max"] = max(impact_range["max"], risk["impact"])
            
            if risk.get("inherent_score") is not None:
                score_range["min"] = min(score_range["min"], risk["inherent_score"])
                score_range["max"] = max(score_range["max"], risk["inherent_score"])
            
            # Count risks with residual values
            if risk.get("residual_likelihood") is not None and risk.get("residual_impact") is not None:
                residual_count += 1
        
        print(f"  Categories: {categories}")
        print(f"  Impact Units: {impact_units}")
        print(f"  Likelihood Range: {likelihood_range}")
        print(f"  Impact Range: {impact_range}")
        print(f"  Score Range: {score_range}")
        print(f"  Risks with Residual Values: {residual_count}")
        
        # Print details of a few sample risks
        print("\nSample risks:")
        for i, risk in enumerate(all_risks[:3]):  # Show up to 3 risks
            print(f"\nRisk {i+1}:")
            print(f"  ID: {risk.get('id', 'N/A')}")
            print(f"  Title: {risk.get('title', 'N/A')}")
            print(f"  Category: {risk.get('category', 'N/A')}")
            print(f"  Likelihood: {risk.get('likelihood', 'N/A')}")
            print(f"  Impact: {risk.get('impact', 'N/A')}")
            print(f"  Impact Unit: {risk.get('impact_unit', 'N/A')}")
            print(f"  Inherent Score: {risk.get('inherent_score', 'N/A')}")
            print(f"  Residual Likelihood: {risk.get('residual_likelihood', 'N/A')}")
            print(f"  Residual Impact: {risk.get('residual_impact', 'N/A')}")
            print(f"  Residual Score: {risk.get('residual_score', 'N/A')}")
    
    def test_03_analyze_heatmap_data(self):
        """Analyze the heatmap data returned by the API"""
        print("\n=== Analyzing Heatmap Data ===")
        
        headers = {"Authorization": f"Bearer {HeatmapComprehensiveTest.auth_token}"}
        response = requests.get(f"{BASE_URL}/dashboard/heatmap", headers=headers)
        
        self.assertEqual(response.status_code, 200, f"Heatmap data failed: {response.text}")
        heatmap_data = response.json()
        
        # Verify heatmap data structure
        self.assertIn("risks", heatmap_data, "Missing risks in heatmap data")
        risks = heatmap_data["risks"]
        
        print(f"Total risks in heatmap: {len(risks)}")
        
        # Count inherent vs residual risks
        inherent_risks = [r for r in risks if r.get("type") == "inherent"]
        residual_risks = [r for r in risks if r.get("type") == "residual"]
        print(f"Inherent risks: {len(inherent_risks)}")
        print(f"Residual risks: {len(residual_risks)}")
        
        # Analyze risk fields in heatmap
        print("\nHeatmap risk field statistics:")
        categories = {}
        likelihood_range = {"min": float('inf'), "max": float('-inf')}
        impact_range = {"min": float('inf'), "max": float('-inf')}
        score_range = {"min": float('inf'), "max": float('-inf')}
        
        for risk in risks:
            # Count categories
            category = risk.get("category", "unknown")
            categories[category] = categories.get(category, 0) + 1
            
            # Track value ranges
            if risk.get("likelihood") is not None:
                likelihood_range["min"] = min(likelihood_range["min"], risk["likelihood"])
                likelihood_range["max"] = max(likelihood_range["max"], risk["likelihood"])
            
            if risk.get("impact") is not None:
                impact_range["min"] = min(impact_range["min"], risk["impact"])
                impact_range["max"] = max(impact_range["max"], risk["impact"])
            
            if risk.get("score") is not None:
                score_range["min"] = min(score_range["min"], risk["score"])
                score_range["max"] = max(score_range["max"], risk["score"])
        
        print(f"  Categories: {categories}")
        print(f"  Likelihood Range: {likelihood_range}")
        print(f"  Impact Range: {impact_range}")
        print(f"  Score Range: {score_range}")
        
        # Print details of a few sample risks from heatmap
        print("\nSample heatmap risks:")
        for i, risk in enumerate(risks[:3]):  # Show up to 3 risks
            print(f"\nHeatmap Risk {i+1}:")
            print(f"  ID: {risk.get('id', 'N/A')}")
            print(f"  Title: {risk.get('title', 'N/A')}")
            print(f"  Category: {risk.get('category', 'N/A')}")
            print(f"  Likelihood: {risk.get('likelihood', 'N/A')}")
            print(f"  Impact: {risk.get('impact', 'N/A')}")
            print(f"  Score: {risk.get('score', 'N/A')}")
            print(f"  Level: {risk.get('level', 'N/A')}")
            print(f"  Type: {risk.get('type', 'N/A')}")
    
    def test_04_compare_database_and_heatmap(self):
        """Compare risks in the database with those in the heatmap"""
        print("\n=== Comparing Database Risks with Heatmap Risks ===")
        
        headers = {"Authorization": f"Bearer {HeatmapComprehensiveTest.auth_token}"}
        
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
        
        # Get residual risk original IDs in heatmap
        heatmap_residual_original_ids = set(r.get("original_id") for r in heatmap_risks if r["type"] == "residual" and r.get("original_id"))
        
        # Find risks that are in the database but not in the heatmap
        db_risk_ids = set(risk["id"] for risk in all_risks)
        missing_inherent_risks = db_risk_ids - heatmap_inherent_ids
        
        print(f"Total risks in database: {len(all_risks)}")
        print(f"Inherent risks in heatmap: {len(heatmap_inherent_ids)}")
        print(f"Risks missing from heatmap: {len(missing_inherent_risks)}")
        
        # Count risks with residual values in database
        db_risks_with_residual = [r for r in all_risks if r.get("residual_likelihood") is not None and 
                                 r.get("residual_impact") is not None and 
                                 r.get("residual_score") is not None]
        
        print(f"Risks with residual values in database: {len(db_risks_with_residual)}")
        print(f"Residual risks in heatmap: {len(heatmap_residual_original_ids)}")
        
        # Find risks with residual values that are missing from heatmap
        db_risks_with_residual_ids = set(r["id"] for r in db_risks_with_residual)
        missing_residual_risks = db_risks_with_residual_ids - heatmap_residual_original_ids
        
        print(f"Risks with residual values missing from heatmap: {len(missing_residual_risks)}")
        
        # Analyze missing risks
        if missing_inherent_risks:
            print("\nAnalyzing missing inherent risks:")
            for risk_id in list(missing_inherent_risks)[:3]:  # Analyze up to 3 missing risks
                risk = next((r for r in all_risks if r["id"] == risk_id), None)
                if risk:
                    print(f"\nMissing Inherent Risk ID: {risk_id}")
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
        
        if missing_residual_risks:
            print("\nAnalyzing missing residual risks:")
            for risk_id in list(missing_residual_risks)[:3]:  # Analyze up to 3 missing risks
                risk = next((r for r in all_risks if r["id"] == risk_id), None)
                if risk:
                    print(f"\nMissing Residual Risk ID: {risk_id}")
                    print(f"  Title: {risk.get('title', 'N/A')}")
                    print(f"  Category: {risk.get('category', 'N/A')}")
                    print(f"  Residual Likelihood: {risk.get('residual_likelihood', 'N/A')}")
                    print(f"  Residual Impact: {risk.get('residual_impact', 'N/A')}")
                    print(f"  Residual Score: {risk.get('residual_score', 'N/A')}")
                    
                    # Check for potential issues
                    issues = []
                    if risk.get('residual_likelihood') is None:
                        issues.append("Missing residual_likelihood")
                    if risk.get('residual_impact') is None:
                        issues.append("Missing residual_impact")
                    if risk.get('residual_score') is None:
                        issues.append("Missing residual_score")
                    
                    if issues:
                        print(f"  Issues: {', '.join(issues)}")
                    else:
                        print("  No obvious issues found")
    
    def test_05_create_test_risks_with_various_units(self):
        """Create test risks with various impact units to test heatmap compatibility"""
        print("\n=== Creating Test Risks with Various Impact Units ===")
        
        headers = {"Authorization": f"Bearer {HeatmapComprehensiveTest.auth_token}"}
        
        # Create risks with different impact units
        risk_configs = [
            # Risk with amount_usd impact unit
            {
                "title": "Test Risk - USD Amount",
                "description": "Risk with USD amount impact unit",
                "category": "financial",
                "owner_id": HeatmapComprehensiveTest.user_id,
                "owner_name": "Test Admin",
                "owner_email": "test@admin.com",
                "likelihood": 25,
                "impact": 100000,
                "impact_unit": "amount_usd",
                "tags": ["test", "heatmap", "amount_usd"]
            },
            # Risk with percentage impact unit
            {
                "title": "Test Risk - Percentage",
                "description": "Risk with percentage impact unit",
                "category": "market",
                "owner_id": HeatmapComprehensiveTest.user_id,
                "owner_name": "Test Admin",
                "owner_email": "test@admin.com",
                "likelihood": 50,
                "impact": 15,
                "impact_unit": "%",
                "tags": ["test", "heatmap", "percentage"]
            },
            # Risk with days impact unit
            {
                "title": "Test Risk - Days",
                "description": "Risk with days impact unit",
                "category": "operational",
                "owner_id": HeatmapComprehensiveTest.user_id,
                "owner_name": "Test Admin",
                "owner_email": "test@admin.com",
                "likelihood": 75,
                "impact": 30,
                "impact_unit": "days",
                "tags": ["test", "heatmap", "days"]
            },
            # Risk with count impact unit
            {
                "title": "Test Risk - Count",
                "description": "Risk with count impact unit",
                "category": "compliance_reputational",
                "owner_id": HeatmapComprehensiveTest.user_id,
                "owner_name": "Test Admin",
                "owner_email": "test@admin.com",
                "likelihood": 60,
                "impact": 12,
                "impact_unit": "count",
                "tags": ["test", "heatmap", "count"]
            },
            # Risk with score impact unit
            {
                "title": "Test Risk - Score",
                "description": "Risk with score impact unit",
                "category": "strategic",
                "owner_id": HeatmapComprehensiveTest.user_id,
                "owner_name": "Test Admin",
                "owner_email": "test@admin.com",
                "likelihood": 35,
                "impact": 4,
                "impact_unit": "score",
                "tags": ["test", "heatmap", "score"]
            }
        ]
        
        # Create each risk and store IDs
        for i, risk_data in enumerate(risk_configs):
            response = requests.post(f"{BASE_URL}/risks", json=risk_data, headers=headers)
            self.assertEqual(response.status_code, 200, f"Risk {i+1} creation failed: {response.text}")
            risk = response.json()
            HeatmapComprehensiveTest.test_risk_ids.append(risk["id"])
            
            # Verify risk was created with correct data
            self.assertEqual(risk["title"], risk_data["title"])
            self.assertEqual(risk["category"], risk_data["category"])
            self.assertEqual(risk["likelihood"], risk_data["likelihood"])
            self.assertEqual(risk["impact"], risk_data["impact"])
            self.assertEqual(risk["impact_unit"], risk_data["impact_unit"])
            
            # Verify score calculation
            expected_score = risk_data["impact"] * (risk_data["likelihood"] / 100)
            self.assertEqual(risk["inherent_score"], expected_score, f"Risk {i+1} inherent score calculation incorrect")
            
            print(f"Created Risk {i+1}: {risk['title']} (ID: {risk['id']}) with impact_unit: {risk['impact_unit']}")
        
        print(f"Successfully created {len(risk_configs)} test risks with various impact units")
    
    def test_06_verify_test_risks_in_heatmap(self):
        """Verify that the test risks with various impact units appear in the heatmap"""
        print("\n=== Verifying Test Risks with Various Impact Units in Heatmap ===")
        
        headers = {"Authorization": f"Bearer {HeatmapComprehensiveTest.auth_token}"}
        response = requests.get(f"{BASE_URL}/dashboard/heatmap", headers=headers)
        
        self.assertEqual(response.status_code, 200, f"Heatmap data failed: {response.text}")
        heatmap_data = response.json()
        
        # Verify heatmap data structure
        self.assertIn("risks", heatmap_data, "Missing risks in heatmap data")
        risks = heatmap_data["risks"]
        
        # Check if our test risks are in the heatmap
        found_test_risks = 0
        for risk_id in HeatmapComprehensiveTest.test_risk_ids:
            inherent_found = any(r["id"] == risk_id and r["type"] == "inherent" for r in risks)
            
            if inherent_found:
                found_test_risks += 1
                print(f"Found risk with ID: {risk_id} in heatmap")
            else:
                print(f"WARNING: Risk with ID: {risk_id} not found in heatmap")
            
        print(f"Found {found_test_risks} out of {len(HeatmapComprehensiveTest.test_risk_ids)} test risks in heatmap")
        
        # Verify all our test risks are in the heatmap
        for risk_id in HeatmapComprehensiveTest.test_risk_ids:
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
            
            print(f"Verified risk: {original_risk['title']} with impact_unit: {original_risk['impact_unit']} appears correctly in heatmap")
        
        print("All test risks with various impact units verified in heatmap data")
    
    def test_07_cleanup(self):
        """Clean up test risks created for this test"""
        print("\n=== Cleaning Up Test Risks ===")
        
        headers = {"Authorization": f"Bearer {HeatmapComprehensiveTest.auth_token}"}
        
        for risk_id in HeatmapComprehensiveTest.test_risk_ids:
            response = requests.delete(f"{BASE_URL}/risks/{risk_id}", headers=headers)
            self.assertEqual(response.status_code, 200, f"Risk deletion failed for ID {risk_id}: {response.text}")
            print(f"Deleted risk with ID: {risk_id}")
        
        print(f"Successfully cleaned up {len(HeatmapComprehensiveTest.test_risk_ids)} test risks")

if __name__ == "__main__":
    unittest.main()