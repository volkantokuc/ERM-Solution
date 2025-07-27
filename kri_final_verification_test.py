import requests
import json
import time
from datetime import datetime, timedelta
import logging

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Base URL from frontend/.env
BASE_URL = "https://aaccceb9-0d9d-4617-9545-273ebb254e10.preview.emergentagent.com/api"

class KRIFinalVerificationTest:
    """Final verification test for KRI persistence and risk status calculation"""
    
    def __init__(self):
        self.passed = 0
        self.failed = 0
        self.errors = []
        self.token = None
        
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
        print(f"KRI FINAL VERIFICATION SUMMARY: {self.passed}/{total} tests passed")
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
                print(f"❌ Authentication failed: {response.status_code} - {response.text}")
                return False
        except Exception as e:
            print(f"❌ Authentication error: {str(e)}")
            return False
    
    def test_kri_based_calculation_financial(self):
        """Test KRI-based calculation with Financial category and EBITDA KRI"""
        print(f"\n🔍 Testing KRI-Based Calculation - Financial Category (EBITDA)...")
        
        headers = {"Authorization": f"Bearer {self.token}"}
        
        # Create risk with Financial category and EBITDA KRI
        risk_data = {
            "title": "Financial KRI Test - EBITDA Impact",
            "description": "Testing EBITDA KRI-based calculation",
            "category": "financial",  # Financial category
            "owner_id": "test-user-id",
            "owner_name": "Test User",
            "owner_email": "test@company.com",
            "likelihood": 50.0,
            "impact": 250000.0,  # Above in_tolerance (200000) but below out_of_tolerance (300000)
            "impact_unit": "amount_tl",
            "kri_id": "fin_001",  # EBITDA KRI
            "tags": ["kri-test", "financial"]
        }
        
        try:
            # Create the risk
            response = requests.post(f"{BASE_URL}/risks", json=risk_data, headers=headers)
            
            self.assert_test(
                response.status_code == 200,
                "Financial KRI risk creation returns 200",
                f"Got {response.status_code}: {response.text}"
            )
            
            if response.status_code == 200:
                risk = response.json()
                risk_id = risk.get("id")
                
                # Get appetite status
                appetite_response = requests.get(f"{BASE_URL}/risks-with-appetite-status", headers=headers)
                
                if appetite_response.status_code == 200:
                    risks = appetite_response.json()["risks"]
                    test_risk = None
                    for r in risks:
                        if r.get("id") == risk_id:
                            test_risk = r
                            break
                    
                    if test_risk:
                        appetite_status = test_risk.get("inherent_appetite_status", {})
                        
                        # Verify KRI-based calculation
                        self.assert_test(
                            appetite_status.get("kri_based") == True,
                            "Financial risk has KRI-based appetite status",
                            f"kri_based flag is {appetite_status.get('kri_based')}"
                        )
                        
                        self.assert_test(
                            appetite_status.get("kri_name") == "EBITDA",
                            "Financial risk shows correct KRI name",
                            f"Expected: EBITDA, Got: {appetite_status.get('kri_name')}"
                        )
                        
                        # For EBITDA (ascending logic), 250000 should be "medium" level
                        # (between in_tolerance 200000 and out_of_tolerance 300000)
                        self.assert_test(
                            appetite_status.get("level") == "medium",
                            "Financial risk has correct KRI-based level (medium)",
                            f"Expected: medium, Got: {appetite_status.get('level')}"
                        )
                        
                        print(f"📊 Financial KRI appetite status: {json.dumps(appetite_status, indent=2)}")
                    else:
                        self.assert_test(False, "Financial KRI risk found in appetite response", "Risk not found")
                
        except Exception as e:
            self.assert_test(False, "Financial KRI-based calculation test", f"Exception: {str(e)}")
    
    def test_kri_based_calculation_market(self):
        """Test KRI-based calculation with Market category and Market Share KRI"""
        print(f"\n🔍 Testing KRI-Based Calculation - Market Category (Market Share)...")
        
        headers = {"Authorization": f"Bearer {self.token}"}
        
        # Create risk with Market category and Market Share KRI
        risk_data = {
            "title": "Market KRI Test - Market Share Impact",
            "description": "Testing Market Share KRI-based calculation",
            "category": "market",  # Market category
            "owner_id": "test-user-id",
            "owner_name": "Test User",
            "owner_email": "test@company.com",
            "likelihood": 60.0,
            "impact": 12.0,  # Between in_tolerance (13) and out_of_tolerance (11) for descending logic
            "impact_unit": "score",
            "kri_id": "mkt_001",  # Market Share KRI
            "tags": ["kri-test", "market"]
        }
        
        try:
            # Create the risk
            response = requests.post(f"{BASE_URL}/risks", json=risk_data, headers=headers)
            
            self.assert_test(
                response.status_code == 200,
                "Market KRI risk creation returns 200",
                f"Got {response.status_code}: {response.text}"
            )
            
            if response.status_code == 200:
                risk = response.json()
                risk_id = risk.get("id")
                
                # Get appetite status
                appetite_response = requests.get(f"{BASE_URL}/risks-with-appetite-status", headers=headers)
                
                if appetite_response.status_code == 200:
                    risks = appetite_response.json()["risks"]
                    test_risk = None
                    for r in risks:
                        if r.get("id") == risk_id:
                            test_risk = r
                            break
                    
                    if test_risk:
                        appetite_status = test_risk.get("inherent_appetite_status", {})
                        
                        # Verify KRI-based calculation
                        self.assert_test(
                            appetite_status.get("kri_based") == True,
                            "Market risk has KRI-based appetite status",
                            f"kri_based flag is {appetite_status.get('kri_based')}"
                        )
                        
                        self.assert_test(
                            appetite_status.get("kri_name") == "Market Share",
                            "Market risk shows correct KRI name",
                            f"Expected: Market Share, Got: {appetite_status.get('kri_name')}"
                        )
                        
                        # For Market Share (descending logic), 12.0 should be "medium" level
                        # (between in_tolerance 13 and out_of_tolerance 11)
                        self.assert_test(
                            appetite_status.get("level") == "medium",
                            "Market risk has correct KRI-based level (medium)",
                            f"Expected: medium, Got: {appetite_status.get('level')}"
                        )
                        
                        print(f"📊 Market KRI appetite status: {json.dumps(appetite_status, indent=2)}")
                    else:
                        self.assert_test(False, "Market KRI risk found in appetite response", "Risk not found")
                
        except Exception as e:
            self.assert_test(False, "Market KRI-based calculation test", f"Exception: {str(e)}")
    
    def test_non_kri_risk_fallback(self):
        """Test that risks without KRI ID fall back to score-based calculation"""
        print(f"\n🔍 Testing Non-KRI Risk Fallback to Score-Based Calculation...")
        
        headers = {"Authorization": f"Bearer {self.token}"}
        
        # Create risk without KRI ID
        risk_data = {
            "title": "Non-KRI Test Risk",
            "description": "Testing fallback to score-based calculation",
            "category": "operational",
            "owner_id": "test-user-id",
            "owner_name": "Test User",
            "owner_email": "test@company.com",
            "likelihood": 75.0,
            "impact": 20.0,
            "impact_unit": "score",
            # No kri_id field
            "tags": ["non-kri-test"]
        }
        
        try:
            # Create the risk
            response = requests.post(f"{BASE_URL}/risks", json=risk_data, headers=headers)
            
            self.assert_test(
                response.status_code == 200,
                "Non-KRI risk creation returns 200",
                f"Got {response.status_code}: {response.text}"
            )
            
            if response.status_code == 200:
                risk = response.json()
                risk_id = risk.get("id")
                
                # Get appetite status
                appetite_response = requests.get(f"{BASE_URL}/risks-with-appetite-status", headers=headers)
                
                if appetite_response.status_code == 200:
                    risks = appetite_response.json()["risks"]
                    test_risk = None
                    for r in risks:
                        if r.get("id") == risk_id:
                            test_risk = r
                            break
                    
                    if test_risk:
                        appetite_status = test_risk.get("inherent_appetite_status", {})
                        
                        # Verify score-based calculation (not KRI-based)
                        self.assert_test(
                            appetite_status.get("kri_based") == False,
                            "Non-KRI risk uses score-based calculation",
                            f"kri_based flag is {appetite_status.get('kri_based')}"
                        )
                        
                        self.assert_test(
                            "kri_name" not in appetite_status,
                            "Non-KRI risk does not have KRI name",
                            "kri_name field should not be present"
                        )
                        
                        # Score should be 75 * 20 / 100 = 15.0
                        expected_score = 15.0
                        actual_score = test_risk.get("inherent_score", 0)
                        self.assert_test(
                            actual_score == expected_score,
                            f"Non-KRI risk has correct calculated score ({expected_score})",
                            f"Expected: {expected_score}, Got: {actual_score}"
                        )
                        
                        print(f"📊 Non-KRI appetite status: {json.dumps(appetite_status, indent=2)}")
                    else:
                        self.assert_test(False, "Non-KRI risk found in appetite response", "Risk not found")
                
        except Exception as e:
            self.assert_test(False, "Non-KRI risk fallback test", f"Exception: {str(e)}")
    
    def test_heat_map_kri_integration(self):
        """Test heat map includes KRI-related fields correctly"""
        print(f"\n🔍 Testing Heat Map KRI Integration...")
        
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
                
                # Find risks with KRI IDs
                kri_risks = [r for r in risks if r.get("kri_id")]
                
                self.assert_test(
                    len(kri_risks) > 0,
                    "Heat map contains risks with KRI IDs",
                    f"Found {len(kri_risks)} KRI risks out of {len(risks)} total risks"
                )
                
                if len(kri_risks) > 0:
                    sample_kri_risk = kri_risks[0]
                    
                    # Check required fields
                    required_fields = ["id", "title", "likelihood", "impact", "score", "type", "kri_id", "has_kri", "priority_appetite_status"]
                    for field in required_fields:
                        self.assert_test(
                            field in sample_kri_risk,
                            f"KRI risk in heat map contains {field}",
                            f"Missing field: {field}"
                        )
                    
                    # Check KRI-specific fields
                    self.assert_test(
                        sample_kri_risk.get("has_kri") == True,
                        "KRI risk has has_kri flag set to true",
                        f"has_kri is {sample_kri_risk.get('has_kri')}"
                    )
                    
                    # Check if priority_appetite_status has KRI-based flag
                    priority_status = sample_kri_risk.get("priority_appetite_status", {})
                    if priority_status.get("kri_based"):
                        self.assert_test(
                            True,
                            "KRI risk in heat map has KRI-based priority appetite status",
                            ""
                        )
                        print(f"📊 KRI risk priority status: {json.dumps(priority_status, indent=2)}")
                    else:
                        print(f"⚠️ KRI risk priority status is not KRI-based: {json.dumps(priority_status, indent=2)}")
                
        except Exception as e:
            self.assert_test(False, "Heat map KRI integration test", f"Exception: {str(e)}")
    
    def run_all_tests(self):
        """Run all final verification tests"""
        print("🚀 Starting KRI Final Verification Tests")
        print(f"Backend URL: {BASE_URL}")
        print("="*80)
        
        if not self.authenticate():
            print("❌ Cannot proceed without authentication")
            return False
        
        # Run all verification tests
        self.test_kri_based_calculation_financial()
        self.test_kri_based_calculation_market()
        self.test_non_kri_risk_fallback()
        self.test_heat_map_kri_integration()
        
        self.print_summary()
        
        return self.failed == 0

if __name__ == "__main__":
    test_suite = KRIFinalVerificationTest()
    success = test_suite.run_all_tests()
    
    if success:
        print("\n🎉 All KRI final verification tests passed!")
        print("\n✅ CONCLUSION: KRI persistence and risk status calculation are working correctly!")
        print("✅ The system properly:")
        print("   - Saves and retrieves kri_id field from database")
        print("   - Calculates KRI-based appetite status when KRI ID matches category")
        print("   - Falls back to score-based calculation for non-KRI risks")
        print("   - Includes proper KRI fields in heat map data")
        print("   - Handles both ascending and descending KRI logic correctly")
    else:
        print(f"\n💥 {test_suite.failed} final verification tests failed!")
        print("\nISSUES FOUND:")
        for error in test_suite.errors:
            print(f"   - {error}")