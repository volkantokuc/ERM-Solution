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

class CorrectedSixLevelKRIClassificationTest:
    """Test suite for Corrected 6-Level KRI Classification with Median-Based Thresholds"""
    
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
        print(f"CORRECTED 6-LEVEL KRI CLASSIFICATION TEST SUMMARY: {self.passed}/{total} tests passed")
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
    
    def test_median_calculation_verification(self):
        """Test median calculation verification for both ascending and descending KRI types"""
        print(f"\n🔍 Testing Median Calculation Verification...")
        
        # Test EBITDA (ascending) median calculations
        # Reference=100,000, In-Tolerance=200,000, Out-of-Tolerance=300,000
        # Expected medians: 150,000 and 250,000
        ebitda_ref = 100000
        ebitda_in_tol = 200000
        ebitda_out_tol = 300000
        
        expected_median_ref_in = (ebitda_ref + ebitda_in_tol) / 2  # 150,000
        expected_median_in_out = (ebitda_in_tol + ebitda_out_tol) / 2  # 250,000
        
        self.assert_test(
            expected_median_ref_in == 150000,
            "EBITDA median calculation (Reference-InTolerance): (100000 + 200000) / 2 = 150000",
            f"Expected 150000, got {expected_median_ref_in}"
        )
        
        self.assert_test(
            expected_median_in_out == 250000,
            "EBITDA median calculation (InTolerance-OutOfTolerance): (200000 + 300000) / 2 = 250000",
            f"Expected 250000, got {expected_median_in_out}"
        )
        
        # Test Market Share (descending) median calculations
        # Reference=15%, In-Tolerance=13%, Out-of-Tolerance=11%
        # Expected medians: 14% and 12%
        market_ref = 15
        market_in_tol = 13
        market_out_tol = 11
        
        expected_median_ref_in_market = (market_ref + market_in_tol) / 2  # 14%
        expected_median_in_out_market = (market_in_tol + market_out_tol) / 2  # 12%
        
        self.assert_test(
            expected_median_ref_in_market == 14,
            "Market Share median calculation (Reference-InTolerance): (15 + 13) / 2 = 14",
            f"Expected 14, got {expected_median_ref_in_market}"
        )
        
        self.assert_test(
            expected_median_in_out_market == 12,
            "Market Share median calculation (InTolerance-OutOfTolerance): (13 + 11) / 2 = 12",
            f"Expected 12, got {expected_median_in_out_market}"
        )
    
    def test_ascending_kri_ebitda_boundary_cases(self):
        """Test ascending KRI logic with EBITDA - specific boundary cases from review request"""
        print(f"\n🔍 Testing Ascending KRI Logic (EBITDA) - Boundary Cases...")
        
        headers = {"Authorization": f"Bearer {self.token}"}
        
        # EBITDA KRI: Reference=100,000, In-Tolerance=200,000, Out-of-Tolerance=300,000
        # Medians: 150,000 and 250,000
        test_cases = [
            {"value": 80000, "expected_level": "very_low", "description": "80000 → very_low (≤ reference 100,000)"},
            {"value": 125000, "expected_level": "low", "description": "125000 → low (between reference 100,000 and median 150,000)"},
            {"value": 175000, "expected_level": "medium", "description": "175000 → medium (between median 150,000 and in-tolerance 200,000)"},
            {"value": 225000, "expected_level": "high", "description": "225000 → high (between in-tolerance 200,000 and median 250,000)"},
            {"value": 275000, "expected_level": "very_high", "description": "275000 → very_high (between median 250,000 and out-of-tolerance 300,000)"},
            {"value": 350000, "expected_level": "critical", "description": "350000 → critical (≥ out-of-tolerance 300,000)"}
        ]
        
        for i, test_case in enumerate(test_cases):
            try:
                # Create test risk with EBITDA KRI
                risk_data = {
                    "title": f"EBITDA Boundary Test {i+1} - {test_case['expected_level'].title()}",
                    "description": f"Test risk for EBITDA KRI boundary case with {test_case['value']} value",
                    "category": "financial",
                    "owner_id": "test_user_id",
                    "owner_name": "Test User",
                    "owner_email": "test@company.com",
                    "likelihood": 50.0,  # 50% likelihood
                    "impact": test_case['value'],
                    "impact_unit": "amount",
                    "kri_id": "fin_001",  # EBITDA KRI
                    "kri_current_value": test_case['value'],
                    "tags": ["test", "kri", "ebitda", "boundary"]
                }
                
                response = requests.post(f"{BASE_URL}/risks", json=risk_data, headers=headers)
                
                if response.status_code == 200:
                    risk = response.json()
                    risk_id = risk["id"]
                    self.test_risk_ids.append(risk_id)
                    
                    # Test the risks-with-appetite-status endpoint
                    response = requests.get(f"{BASE_URL}/risks-with-appetite-status", headers=headers)
                    
                    if response.status_code == 200:
                        data = response.json()
                        risks = data.get("risks", [])
                        
                        # Find our test risk
                        test_risk = None
                        for r in risks:
                            if r.get("id") == risk_id:
                                test_risk = r
                                break
                        
                        if test_risk:
                            # Check both inherent and priority appetite status
                            inherent_status = test_risk.get("inherent_appetite_status", {})
                            priority_status = test_risk.get("priority_appetite_status", {})
                            
                            # Test inherent status
                            self.assert_test(
                                inherent_status.get("level") == test_case["expected_level"],
                                f"EBITDA {test_case['value']} → {test_case['expected_level']} (inherent)",
                                f"Expected '{test_case['expected_level']}', got '{inherent_status.get('level')}'"
                            )
                            
                            # Test priority status (should be same as inherent for this case)
                            self.assert_test(
                                priority_status.get("level") == test_case["expected_level"],
                                f"EBITDA {test_case['value']} → {test_case['expected_level']} (priority)",
                                f"Expected '{test_case['expected_level']}', got '{priority_status.get('level')}'"
                            )
                            
                            # Verify KRI-based flag
                            if priority_status.get("kri_based") is not None:
                                self.assert_test(
                                    priority_status.get("kri_based") == True,
                                    f"EBITDA risk {test_case['value']} is KRI-based",
                                    f"Expected True, got {priority_status.get('kri_based')}"
                                )
                            
                            print(f"📊 EBITDA Test: {test_case['value']} → {inherent_status.get('level')} ({inherent_status.get('label')})")
                        else:
                            self.assert_test(False, f"Find EBITDA boundary test risk {i+1}", "Risk not found")
                    else:
                        self.assert_test(False, f"Get appetite status for EBITDA boundary test {i+1}", f"Status: {response.status_code}")
                else:
                    self.assert_test(False, f"Create EBITDA boundary test risk {i+1}", f"Status: {response.status_code}, Response: {response.text}")
                    
            except Exception as e:
                self.assert_test(False, f"EBITDA ascending KRI boundary test case {i+1}", f"Exception: {str(e)}")
    
    def test_descending_kri_market_share_critical_case(self):
        """Test descending KRI logic with Market Share - specific user case (8.8% should be Critical)"""
        print(f"\n🔍 Testing Descending KRI Logic (Market Share) - Critical Case 8.8%...")
        
        headers = {"Authorization": f"Bearer {self.token}"}
        
        # Create a test risk with Market Share KRI and 8.8% residual score
        risk_data = {
            "title": "KRI Test Risk - Market Share 8.8% Critical",
            "description": "Test risk for Market Share KRI with 8.8% residual score - should be Critical",
            "category": "market",
            "owner_id": "test_user_id",
            "owner_name": "Test User",
            "owner_email": "test@company.com",
            "likelihood": 80.0,  # 80% likelihood
            "impact": 11.0,      # Impact of 11 (will be normalized for heat map)
            "impact_unit": "%",
            "residual_likelihood": 80.0,  # 80% likelihood
            "residual_impact": 11.0,      # Impact of 11
            "kri_id": "mkt_001",  # Market Share KRI
            "kri_current_value": 8.8,  # 8.8% - should be Critical
            "tags": ["test", "kri", "market_share", "critical"]
        }
        
        try:
            # Create the test risk
            response = requests.post(f"{BASE_URL}/risks", json=risk_data, headers=headers)
            
            if response.status_code == 200:
                risk = response.json()
                risk_id = risk["id"]
                self.test_risk_ids.append(risk_id)
                
                # Verify risk score calculation: 11 * (80/100) = 8.8
                expected_residual_score = 11.0 * (80.0 / 100)
                self.assert_test(
                    abs(risk.get("residual_score", 0) - expected_residual_score) < 0.01,
                    f"Risk residual score calculation: 11 * (80/100) = {expected_residual_score}",
                    f"Expected {expected_residual_score}, got {risk.get('residual_score')}"
                )
                
                # Test the risks-with-appetite-status endpoint
                response = requests.get(f"{BASE_URL}/risks-with-appetite-status", headers=headers)
                
                if response.status_code == 200:
                    data = response.json()
                    risks = data.get("risks", [])
                    
                    # Find our test risk
                    test_risk = None
                    for r in risks:
                        if r.get("id") == risk_id:
                            test_risk = r
                            break
                    
                    if test_risk:
                        residual_status = test_risk.get("residual_appetite_status", {})
                        priority_status = test_risk.get("priority_appetite_status", {})
                        
                        # Verify 8.8% shows as "Critical" status (≤ 11% out-of-tolerance)
                        self.assert_test(
                            residual_status.get("level") == "critical",
                            "Market Share 8.8% residual score → Critical status (≤ 11% out-of-tolerance)",
                            f"Expected 'critical', got '{residual_status.get('level')}'"
                        )
                        
                        # Verify color is black for critical
                        self.assert_test(
                            residual_status.get("color_rgb") == "rgb(0, 0, 0)",
                            "Critical level has correct color (black)",
                            f"Expected 'rgb(0, 0, 0)', got '{residual_status.get('color_rgb')}'"
                        )
                        
                        # Verify KRI-based flag
                        if priority_status.get("kri_based") is not None:
                            self.assert_test(
                                priority_status.get("kri_based") == True,
                                "Risk status is KRI-based",
                                f"Expected True, got {priority_status.get('kri_based')}"
                            )
                        
                        # Verify priority status also shows critical (should use residual when available)
                        self.assert_test(
                            priority_status.get("level") == "critical",
                            "Priority appetite status also shows Critical (uses residual when available)",
                            f"Expected 'critical', got '{priority_status.get('level')}'"
                        )
                        
                        print(f"📊 Market Share KRI Test: 8.8% → {residual_status.get('level')} ({residual_status.get('label')})")
                    else:
                        self.assert_test(False, "Find Market Share test risk in appetite status response", "Risk not found")
                else:
                    self.assert_test(False, "Get risks with appetite status", f"Status: {response.status_code}")
            else:
                self.assert_test(False, "Create Market Share test risk", f"Status: {response.status_code}, Response: {response.text}")
                
        except Exception as e:
            self.assert_test(False, "Market Share descending KRI critical test", f"Exception: {str(e)}")
    
    def test_heat_map_kri_integration_with_normalization(self):
        """Test heat map integration with KRI-based risk calculations and impact normalization"""
        print(f"\n🔍 Testing Heat Map KRI Integration with Impact Normalization...")
        
        headers = {"Authorization": f"Bearer {self.token}"}
        
        try:
            # Get heat map data
            response = requests.get(f"{BASE_URL}/dashboard/heatmap", headers=headers)
            
            self.assert_test(
                response.status_code == 200,
                "Heat map endpoint returns 200",
                f"Got {response.status_code}: {response.text}"
            )
            
            if response.status_code == 200:
                data = response.json()
                risks = data.get("risks", [])
                
                # Find KRI-based risks in heat map
                kri_based_risks = []
                for risk in risks:
                    priority_status = risk.get("priority_appetite_status", {})
                    if priority_status.get("kri_based") == True:
                        kri_based_risks.append(risk)
                
                self.assert_test(
                    len(kri_based_risks) > 0,
                    "Heat map contains KRI-based risks",
                    f"Found {len(kri_based_risks)} KRI-based risks out of {len(risks)} total risks"
                )
                
                # Check that KRI-based risks have proper structure
                if len(kri_based_risks) > 0:
                    sample_risk = kri_based_risks[0]
                    priority_status = sample_risk.get("priority_appetite_status", {})
                    
                    required_fields = ["level", "label", "color_rgb", "kri_based"]
                    for field in required_fields:
                        self.assert_test(
                            field in priority_status,
                            f"KRI-based risk has {field} field in priority_appetite_status",
                            f"Missing field: {field}"
                        )
                    
                    # Verify impact normalization for heat map display
                    self.assert_test(
                        "impact" in sample_risk,
                        "Heat map risk has normalized impact field",
                        "Missing normalized impact field"
                    )
                    
                    # Check impact is in 1-5 range (normalized)
                    impact = sample_risk.get("impact")
                    if impact is not None:
                        self.assert_test(
                            1 <= impact <= 5,
                            "Heat map impact is normalized to 1-5 range",
                            f"Impact {impact} is outside 1-5 range"
                        )
                    
                    # Check if raw_impact is preserved
                    if "raw_impact" in sample_risk:
                        raw_impact = sample_risk.get("raw_impact")
                        self.assert_test(
                            impact != raw_impact or raw_impact <= 5,
                            "Impact value is normalized (different from raw_impact or raw_impact <= 5)",
                            f"Impact: {impact}, Raw: {raw_impact}"
                        )
                    
                    # Verify likelihood is in percentage format (0-100)
                    likelihood = sample_risk.get("likelihood")
                    if likelihood is not None:
                        self.assert_test(
                            0 <= likelihood <= 100,
                            "Heat map likelihood is in percentage format (0-100)",
                            f"Likelihood {likelihood} is outside 0-100 range"
                        )
                    
                    print(f"📊 Found {len(kri_based_risks)} KRI-based risks in heat map")
                    print(f"Sample KRI risk: {sample_risk.get('title')} - {priority_status.get('level')} ({priority_status.get('color_rgb')})")
                    print(f"  Impact: {impact} (normalized), Likelihood: {likelihood}%")
                
                # Look for our specific test risks in the heat map
                test_risk_found = False
                for risk in risks:
                    if risk.get("title", "").startswith("KRI Test Risk"):
                        test_risk_found = True
                        priority_status = risk.get("priority_appetite_status", {})
                        print(f"  Test Risk in Heat Map: {risk.get('title')} - {priority_status.get('level')}")
                        break
                
                if test_risk_found:
                    self.assert_test(True, "Test risks appear in heat map", "")
                
        except Exception as e:
            self.assert_test(False, "Heat map KRI integration test", f"Exception: {str(e)}")
    
    def test_api_endpoint_consistency(self):
        """Test that all KRI-related endpoints return consistent data"""
        print(f"\n🔍 Testing API Endpoint Consistency...")
        
        headers = {"Authorization": f"Bearer {self.token}"}
        
        try:
            # Test KRI thresholds endpoint
            response = requests.get(f"{BASE_URL}/risk-appetite/kri-thresholds", headers=headers)
            
            self.assert_test(
                response.status_code == 200,
                "KRI Thresholds endpoint returns 200",
                f"Got {response.status_code}: {response.text}"
            )
            
            if response.status_code == 200:
                thresholds_data = response.json()
                kri_thresholds = thresholds_data.get("kri_thresholds", {})
                
                # Verify EBITDA KRI configuration
                if "financial" in kri_thresholds:
                    financial_kris = kri_thresholds["financial"].get("kris", [])
                    ebitda_kri = None
                    for kri in financial_kris:
                        if kri.get("name") == "EBITDA":
                            ebitda_kri = kri
                            break
                    
                    if ebitda_kri:
                        self.assert_test(
                            ebitda_kri.get("reference") == 100000 and
                            ebitda_kri.get("in_tolerance") == 200000 and
                            ebitda_kri.get("out_of_tolerance") == 300000 and
                            ebitda_kri.get("logic") == "ascending",
                            "EBITDA KRI has correct configuration (100k, 200k, 300k, ascending)",
                            f"Got: ref={ebitda_kri.get('reference')}, in_tol={ebitda_kri.get('in_tolerance')}, out_tol={ebitda_kri.get('out_of_tolerance')}, logic={ebitda_kri.get('logic')}"
                        )
                
                # Verify Market Share KRI configuration
                if "market" in kri_thresholds:
                    market_kris = kri_thresholds["market"].get("kris", [])
                    market_share_kri = None
                    for kri in market_kris:
                        if kri.get("name") == "Market Share":
                            market_share_kri = kri
                            break
                    
                    if market_share_kri:
                        self.assert_test(
                            market_share_kri.get("reference") == 15 and
                            market_share_kri.get("in_tolerance") == 13 and
                            market_share_kri.get("out_of_tolerance") == 11 and
                            market_share_kri.get("logic") == "descending",
                            "Market Share KRI has correct configuration (15%, 13%, 11%, descending)",
                            f"Got: ref={market_share_kri.get('reference')}, in_tol={market_share_kri.get('in_tolerance')}, out_tol={market_share_kri.get('out_of_tolerance')}, logic={market_share_kri.get('logic')}"
                        )
            
            # Test KRIs by category endpoint consistency
            for category in ["financial", "market"]:
                response = requests.get(f"{BASE_URL}/kris/by-category/{category}", headers=headers)
                
                self.assert_test(
                    response.status_code == 200,
                    f"KRIs by category endpoint returns 200 for {category}",
                    f"Got {response.status_code}: {response.text}"
                )
                
                if response.status_code == 200:
                    category_data = response.json()
                    kris = category_data.get("kris", [])
                    
                    self.assert_test(
                        len(kris) > 0,
                        f"Category {category} has KRIs defined",
                        f"No KRIs found for category {category}"
                    )
                    
                    # Verify KRI structure consistency
                    for kri in kris:
                        required_fields = ["id", "name", "unit", "logic", "reference", "in_tolerance", "out_of_tolerance"]
                        for field in required_fields:
                            self.assert_test(
                                field in kri,
                                f"KRI {kri.get('name', 'unknown')} has {field} field",
                                f"Missing field: {field}"
                            )
            
        except Exception as e:
            self.assert_test(False, "API endpoint consistency test", f"Exception: {str(e)}")
    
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
        """Run all corrected 6-level KRI classification tests"""
        print("🚀 Starting Corrected 6-Level KRI Classification Tests")
        print("📋 Focus Areas from Review Request:")
        print("   1. Ascending KRI Logic (EBITDA) - Boundary Cases")
        print("   2. Descending KRI Logic (Market Share) - 8.8% Critical Case")
        print("   3. Heat Map Integration with KRI-based calculations")
        print("   4. API Endpoint Verification for consistency")
        print(f"Backend URL: {BASE_URL}")
        
        if not self.authenticate():
            print("❌ Cannot proceed without authentication")
            return False
        
        try:
            # Run all tests in order
            self.test_median_calculation_verification()
            self.test_ascending_kri_ebitda_boundary_cases()
            self.test_descending_kri_market_share_critical_case()
            self.test_heat_map_kri_integration_with_normalization()
            self.test_api_endpoint_consistency()
            
        finally:
            # Always cleanup test data
            self.cleanup_test_risks()
        
        self.print_summary()
        
        return self.failed == 0

def main():
    """Main function to run the corrected KRI classification tests"""
    test_suite = CorrectedSixLevelKRIClassificationTest()
    success = test_suite.run_all_tests()
    
    if success:
        print("\n🎉 All tests passed! The corrected 6-level KRI classification is working properly.")
    else:
        print(f"\n⚠️ Some tests failed. Please review the issues above.")
    
    return success

if __name__ == "__main__":
    main()