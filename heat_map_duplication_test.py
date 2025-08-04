import requests
import json
import time
from datetime import datetime, timedelta
import logging

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Base URL from frontend/.env
BASE_URL = "https://d6b9f6b2-42cd-4353-8bf6-2b56e9ffaafc.preview.emergentagent.com/api"

class HeatMapDuplicationFixTest:
    """Test suite for Heat Map Duplication Fix"""
    
    def __init__(self):
        self.passed = 0
        self.failed = 0
        self.errors = []
        self.token = None
        self.test_risk_ids = []  # Track created test risks for cleanup
        
    def assert_test(self, condition, test_name, error_msg=""):
        if condition:
            print(f"✅ {test_name}")
            self.passed += 1
        else:
            print(f"❌ {test_name}: {error_msg}")
            self.failed += 1
            self.errors.append(f"{test_name}: {error_msg}")
            
    def print_summary(self):
        total = self.passed + self.failed
        print(f"\n{'='*80}")
        print(f"HEAT MAP DUPLICATION FIX TEST SUMMARY: {self.passed}/{total} tests passed")
        if self.failed > 0:
            print(f"FAILED TESTS:")
            for error in self.errors:
                print(f"  - {error}")
        print(f"{'='*80}")
        
    def authenticate(self):
        """Get authentication token"""
        try:
            response = requests.post(f"{BASE_URL}/auth/login", json={
                "email": "test@company.com",
                "password": "password123"
            })
            
            if response.status_code == 200:
                self.token = response.json().get("access_token")
                print(f"✅ Authentication successful")
                return True
            else:
                print(f"❌ Authentication failed: {response.status_code}")
                return False
        except Exception as e:
            print(f"❌ Authentication error: {str(e)}")
            return False
    
    def test_heat_map_includes_both_types(self):
        """Test that /api/dashboard/heatmap now returns both inherent and residual entries"""
        print(f"\n🔍 Testing Heat Map Data Includes Both Types...")
        
        headers = {"Authorization": f"Bearer {self.token}"}
        
        try:
            response = requests.get(f"{BASE_URL}/dashboard/heatmap", headers=headers)
            
            self.assert_test(
                response.status_code == 200,
                "Heat map endpoint returns 200",
                f"Got {response.status_code}: {response.text}"
            )
            
            if response.status_code == 200:
                data = response.json()
                risks = data.get("risks", [])
                
                # Separate inherent and residual risks
                inherent_risks = [r for r in risks if r.get("type") == "inherent"]
                residual_risks = [r for r in risks if r.get("type") == "residual"]
                
                self.assert_test(
                    len(inherent_risks) > 0,
                    "Heat map contains inherent risk entries",
                    f"Found {len(inherent_risks)} inherent risks"
                )
                
                self.assert_test(
                    len(residual_risks) > 0,
                    "Heat map contains residual risk entries",
                    f"Found {len(residual_risks)} residual risks"
                )
                
                # Check that we have both types for risks with complete data
                risks_with_both = 0
                for inherent_risk in inherent_risks:
                    original_id = inherent_risk.get("id")
                    # Look for corresponding residual risk
                    residual_counterpart = None
                    for residual_risk in residual_risks:
                        if residual_risk.get("original_id") == original_id:
                            residual_counterpart = residual_risk
                            break
                    
                    if residual_counterpart:
                        risks_with_both += 1
                
                self.assert_test(
                    risks_with_both > 0,
                    "Heat map includes both inherent and residual entries for risks with complete data",
                    f"Found {risks_with_both} risks with both inherent and residual entries"
                )
                
                print(f"📊 Heat map analysis: {len(inherent_risks)} inherent, {len(residual_risks)} residual, {risks_with_both} with both types")
                
        except Exception as e:
            self.assert_test(False, "Heat map both types test", f"Exception: {str(e)}")
    
    def test_system_uptime_risk_check(self):
        """Test that System Uptime risk appears as both inherent and residual entries"""
        print(f"\n🔍 Testing System Uptime Risk Check...")
        
        headers = {"Authorization": f"Bearer {self.token}"}
        
        try:
            # First, create a System Uptime risk with both inherent and residual data
            risk_data = {
                "title": "System Uptime Risk - Test",
                "description": "Test risk for System Uptime with both inherent and residual values",
                "category": "operational",
                "owner_id": "test_user_id",
                "owner_name": "Test User",
                "owner_email": "test@company.com",
                "likelihood": 75.0,  # 75% likelihood
                "impact": 95.0,      # 95% uptime impact
                "impact_unit": "%",
                "residual_likelihood": 45.0,  # 45% residual likelihood
                "residual_impact": 98.0,      # 98% residual uptime
                "kri_id": "op_001",  # System Uptime KRI
                "kri_current_value": 97.5,  # 97.5% uptime
                "tags": ["test", "system_uptime", "operational"]
            }
            
            response = requests.post(f"{BASE_URL}/risks", json=risk_data, headers=headers)
            
            if response.status_code == 200:
                risk = response.json()
                risk_id = risk["id"]
                self.test_risk_ids.append(risk_id)
                
                # Now check heat map for this risk
                response = requests.get(f"{BASE_URL}/dashboard/heatmap", headers=headers)
                
                if response.status_code == 200:
                    data = response.json()
                    risks = data.get("risks", [])
                    
                    # Find our test risk entries
                    inherent_entry = None
                    residual_entry = None
                    
                    for risk_entry in risks:
                        if risk_entry.get("id") == risk_id and risk_entry.get("type") == "inherent":
                            inherent_entry = risk_entry
                        elif risk_entry.get("original_id") == risk_id and risk_entry.get("type") == "residual":
                            residual_entry = risk_entry
                    
                    self.assert_test(
                        inherent_entry is not None,
                        "System Uptime risk appears as inherent entry in heat map",
                        "Inherent entry not found"
                    )
                    
                    self.assert_test(
                        residual_entry is not None,
                        "System Uptime risk appears as residual entry in heat map",
                        "Residual entry not found"
                    )
                    
                    if inherent_entry and residual_entry:
                        # Verify unique IDs
                        self.assert_test(
                            inherent_entry.get("id") != residual_entry.get("id"),
                            "Inherent and residual entries have different IDs",
                            f"Both have ID: {inherent_entry.get('id')}"
                        )
                        
                        # Verify original_id reference
                        self.assert_test(
                            residual_entry.get("original_id") == inherent_entry.get("id"),
                            "Residual entry references correct original_id",
                            f"Expected {inherent_entry.get('id')}, got {residual_entry.get('original_id')}"
                        )
                        
                        print(f"📊 System Uptime risk found: Inherent ID={inherent_entry.get('id')}, Residual ID={residual_entry.get('id')}")
                    
                else:
                    self.assert_test(False, "Get heat map for System Uptime test", f"Status: {response.status_code}")
            else:
                self.assert_test(False, "Create System Uptime test risk", f"Status: {response.status_code}")
                
        except Exception as e:
            self.assert_test(False, "System Uptime risk check test", f"Exception: {str(e)}")
    
    def test_id_structure_verification(self):
        """Test that inherent risks have IDs like '{original_id}_inherent' and residual risks have '{original_id}_residual'"""
        print(f"\n🔍 Testing ID Structure Verification...")
        
        headers = {"Authorization": f"Bearer {self.token}"}
        
        try:
            response = requests.get(f"{BASE_URL}/dashboard/heatmap", headers=headers)
            
            if response.status_code == 200:
                data = response.json()
                risks = data.get("risks", [])
                
                inherent_risks = [r for r in risks if r.get("type") == "inherent"]
                residual_risks = [r for r in risks if r.get("type") == "residual"]
                
                # Check inherent risk ID structure
                inherent_id_structure_correct = True
                for risk in inherent_risks:
                    risk_id = risk.get("id", "")
                    # For inherent risks, the ID should be the original risk ID (not modified)
                    # OR it could have _inherent suffix based on implementation
                    if "_inherent" in risk_id:
                        # If using _inherent suffix, verify structure
                        if not risk_id.endswith("_inherent"):
                            inherent_id_structure_correct = False
                            break
                
                self.assert_test(
                    inherent_id_structure_correct,
                    "Inherent risks have correct ID structure",
                    "Some inherent risks have incorrect ID structure"
                )
                
                # Check residual risk ID structure
                residual_id_structure_correct = True
                residual_original_id_correct = True
                
                for risk in residual_risks:
                    risk_id = risk.get("id", "")
                    original_id = risk.get("original_id", "")
                    
                    # Residual risks should have _residual suffix
                    if not risk_id.endswith("_residual"):
                        residual_id_structure_correct = False
                    
                    # Check that original_id is properly set
                    if not original_id:
                        residual_original_id_correct = False
                    
                    # Verify that residual ID is based on original ID
                    expected_residual_id = f"{original_id}_residual"
                    if risk_id != expected_residual_id:
                        residual_id_structure_correct = False
                
                self.assert_test(
                    residual_id_structure_correct,
                    "Residual risks have correct ID structure (original_id + '_residual')",
                    "Some residual risks have incorrect ID structure"
                )
                
                self.assert_test(
                    residual_original_id_correct,
                    "Residual risks have proper original_id references",
                    "Some residual risks missing original_id"
                )
                
                # Sample verification
                if len(residual_risks) > 0:
                    sample_residual = residual_risks[0]
                    print(f"📊 Sample residual risk: ID={sample_residual.get('id')}, Original_ID={sample_residual.get('original_id')}")
                
        except Exception as e:
            self.assert_test(False, "ID structure verification test", f"Exception: {str(e)}")
    
    def test_data_integrity(self):
        """Test that all original risk data is preserved correctly in both entries"""
        print(f"\n🔍 Testing Data Integrity...")
        
        headers = {"Authorization": f"Bearer {self.token}"}
        
        try:
            # Create a test risk with comprehensive data
            risk_data = {
                "title": "Data Integrity Test Risk",
                "description": "Test risk to verify data integrity in heat map entries",
                "category": "financial",
                "owner_id": "test_user_id",
                "owner_name": "Test User",
                "owner_email": "test@company.com",
                "likelihood": 65.0,
                "impact": 150000.0,
                "impact_unit": "amount_usd",
                "residual_likelihood": 35.0,
                "residual_impact": 75000.0,
                "strategic_goals": "Test Strategic Goal",
                "control_description": "Test Control Description",
                "related_department": "Test Department",
                "tags": ["test", "data_integrity"]
            }
            
            response = requests.post(f"{BASE_URL}/risks", json=risk_data, headers=headers)
            
            if response.status_code == 200:
                risk = response.json()
                risk_id = risk["id"]
                self.test_risk_ids.append(risk_id)
                
                # Get heat map data
                response = requests.get(f"{BASE_URL}/dashboard/heatmap", headers=headers)
                
                if response.status_code == 200:
                    data = response.json()
                    risks = data.get("risks", [])
                    
                    # Find our test risk entries
                    inherent_entry = None
                    residual_entry = None
                    
                    for risk_entry in risks:
                        if risk_entry.get("id") == risk_id and risk_entry.get("type") == "inherent":
                            inherent_entry = risk_entry
                        elif risk_entry.get("original_id") == risk_id and risk_entry.get("type") == "residual":
                            residual_entry = risk_entry
                    
                    if inherent_entry:
                        # Verify inherent data integrity
                        self.assert_test(
                            inherent_entry.get("title") == risk_data["title"],
                            "Inherent entry preserves title",
                            f"Expected '{risk_data['title']}', got '{inherent_entry.get('title')}'"
                        )
                        
                        self.assert_test(
                            inherent_entry.get("category") == risk_data["category"],
                            "Inherent entry preserves category",
                            f"Expected '{risk_data['category']}', got '{inherent_entry.get('category')}'"
                        )
                        
                        self.assert_test(
                            inherent_entry.get("likelihood") == risk_data["likelihood"],
                            "Inherent entry preserves likelihood",
                            f"Expected {risk_data['likelihood']}, got {inherent_entry.get('likelihood')}"
                        )
                        
                        # Check calculated score
                        expected_inherent_score = risk_data["impact"] * (risk_data["likelihood"] / 100)
                        self.assert_test(
                            abs(inherent_entry.get("score", 0) - expected_inherent_score) < 0.01,
                            "Inherent entry has correct calculated score",
                            f"Expected {expected_inherent_score}, got {inherent_entry.get('score')}"
                        )
                    
                    if residual_entry:
                        # Verify residual data integrity
                        self.assert_test(
                            residual_entry.get("title").endswith(" (Residual)"),
                            "Residual entry has correct title suffix",
                            f"Title: '{residual_entry.get('title')}'"
                        )
                        
                        self.assert_test(
                            residual_entry.get("category") == risk_data["category"],
                            "Residual entry preserves category",
                            f"Expected '{risk_data['category']}', got '{residual_entry.get('category')}'"
                        )
                        
                        self.assert_test(
                            residual_entry.get("likelihood") == risk_data["residual_likelihood"],
                            "Residual entry uses residual likelihood",
                            f"Expected {risk_data['residual_likelihood']}, got {residual_entry.get('likelihood')}"
                        )
                        
                        # Check calculated residual score
                        expected_residual_score = risk_data["residual_impact"] * (risk_data["residual_likelihood"] / 100)
                        self.assert_test(
                            abs(residual_entry.get("score", 0) - expected_residual_score) < 0.01,
                            "Residual entry has correct calculated score",
                            f"Expected {expected_residual_score}, got {residual_entry.get('score')}"
                        )
                    
                    self.assert_test(
                        inherent_entry is not None and residual_entry is not None,
                        "Both inherent and residual entries found for test risk",
                        f"Inherent: {inherent_entry is not None}, Residual: {residual_entry is not None}"
                    )
                    
                else:
                    self.assert_test(False, "Get heat map for data integrity test", f"Status: {response.status_code}")
            else:
                self.assert_test(False, "Create data integrity test risk", f"Status: {response.status_code}")
                
        except Exception as e:
            self.assert_test(False, "Data integrity test", f"Exception: {str(e)}")
    
    def test_count_verification(self):
        """Test that heat map shows more entries (both inherent and residual for complete risks)"""
        print(f"\n🔍 Testing Count Verification...")
        
        headers = {"Authorization": f"Bearer {self.token}"}
        
        try:
            # Get initial heat map count
            response = requests.get(f"{BASE_URL}/dashboard/heatmap", headers=headers)
            
            if response.status_code == 200:
                initial_data = response.json()
                initial_risks = initial_data.get("risks", [])
                initial_count = len(initial_risks)
                
                initial_inherent = len([r for r in initial_risks if r.get("type") == "inherent"])
                initial_residual = len([r for r in initial_risks if r.get("type") == "residual"])
                
                # Create a new risk with both inherent and residual data
                risk_data = {
                    "title": "Count Verification Test Risk",
                    "description": "Test risk to verify count increase in heat map",
                    "category": "operational",
                    "owner_id": "test_user_id",
                    "owner_name": "Test User",
                    "owner_email": "test@company.com",
                    "likelihood": 55.0,
                    "impact": 8.0,
                    "impact_unit": "score",
                    "residual_likelihood": 25.0,
                    "residual_impact": 4.0,
                    "tags": ["test", "count_verification"]
                }
                
                response = requests.post(f"{BASE_URL}/risks", json=risk_data, headers=headers)
                
                if response.status_code == 200:
                    risk = response.json()
                    risk_id = risk["id"]
                    self.test_risk_ids.append(risk_id)
                    
                    # Get updated heat map count
                    response = requests.get(f"{BASE_URL}/dashboard/heatmap", headers=headers)
                    
                    if response.status_code == 200:
                        updated_data = response.json()
                        updated_risks = updated_data.get("risks", [])
                        updated_count = len(updated_risks)
                        
                        updated_inherent = len([r for r in updated_risks if r.get("type") == "inherent"])
                        updated_residual = len([r for r in updated_risks if r.get("type") == "residual"])
                        
                        # Should have increased by 2 (one inherent + one residual)
                        expected_increase = 2
                        actual_increase = updated_count - initial_count
                        
                        self.assert_test(
                            actual_increase >= expected_increase,
                            f"Heat map count increased by at least {expected_increase} entries",
                            f"Expected increase >= {expected_increase}, got {actual_increase}"
                        )
                        
                        self.assert_test(
                            updated_inherent > initial_inherent,
                            "Inherent risk count increased",
                            f"Initial: {initial_inherent}, Updated: {updated_inherent}"
                        )
                        
                        self.assert_test(
                            updated_residual > initial_residual,
                            "Residual risk count increased",
                            f"Initial: {initial_residual}, Updated: {updated_residual}"
                        )
                        
                        # Verify the new risk appears in both forms
                        new_inherent = any(r.get("id") == risk_id and r.get("type") == "inherent" for r in updated_risks)
                        new_residual = any(r.get("original_id") == risk_id and r.get("type") == "residual" for r in updated_risks)
                        
                        self.assert_test(
                            new_inherent,
                            "New risk appears as inherent entry",
                            "Inherent entry not found"
                        )
                        
                        self.assert_test(
                            new_residual,
                            "New risk appears as residual entry",
                            "Residual entry not found"
                        )
                        
                        print(f"📊 Count verification: Initial={initial_count}, Updated={updated_count}, Increase={actual_increase}")
                        print(f"📊 Inherent: {initial_inherent} → {updated_inherent}, Residual: {initial_residual} → {updated_residual}")
                        
                    else:
                        self.assert_test(False, "Get updated heat map for count test", f"Status: {response.status_code}")
                else:
                    self.assert_test(False, "Create count verification test risk", f"Status: {response.status_code}")
            else:
                self.assert_test(False, "Get initial heat map for count test", f"Status: {response.status_code}")
                
        except Exception as e:
            self.assert_test(False, "Count verification test", f"Exception: {str(e)}")
    
    def cleanup_test_risks(self):
        """Clean up test risks created during testing"""
        if not self.test_risk_ids:
            return
            
        print(f"\n🧹 Cleaning up {len(self.test_risk_ids)} test risks...")
        headers = {"Authorization": f"Bearer {self.token}"}
        
        for risk_id in self.test_risk_ids:
            try:
                response = requests.delete(f"{BASE_URL}/risks/{risk_id}", headers=headers)
                if response.status_code == 200:
                    print(f"✅ Deleted test risk: {risk_id}")
                else:
                    print(f"⚠️ Could not delete test risk {risk_id}: {response.status_code}")
            except Exception as e:
                print(f"⚠️ Error deleting test risk {risk_id}: {str(e)}")
    
    def run_all_tests(self):
        """Run all heat map duplication fix tests"""
        print("🚀 Starting Heat Map Duplication Fix Tests")
        print(f"Backend URL: {BASE_URL}")
        
        if not self.authenticate():
            print("❌ Cannot proceed without authentication")
            return False
        
        try:
            # Run all tests
            self.test_heat_map_includes_both_types()
            self.test_system_uptime_risk_check()
            self.test_id_structure_verification()
            self.test_data_integrity()
            self.test_count_verification()
            
        finally:
            # Always cleanup test data
            self.cleanup_test_risks()
        
        self.print_summary()
        
        return self.failed == 0

if __name__ == "__main__":
    test_suite = HeatMapDuplicationFixTest()
    success = test_suite.run_all_tests()
    
    if success:
        print("\n🎉 All heat map duplication fix tests passed!")
    else:
        print(f"\n💥 {test_suite.failed} test(s) failed. Check the details above.")