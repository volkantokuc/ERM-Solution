import requests
import json
import time
from datetime import datetime, timedelta
import logging

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Base URL from frontend/.env
BASE_URL = "https://296fe896-dbab-4643-9cef-30486580cbb2.preview.emergentagent.com/api"

class KRIIntegrationTest:
    """Test suite for KRI Integration functionality as requested in review"""
    
    def __init__(self):
        self.passed = 0
        self.failed = 0
        self.errors = []
        self.token = None
        self.test_risk_ids = []
        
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
        print(f"KRI INTEGRATION TEST SUMMARY: {self.passed}/{total} tests passed")
        if self.failed > 0:
            print(f"FAILED TESTS:")
            for error in self.errors:
                print(f"  - {error}")
        print(f"{'='*80}")
        
    def authenticate(self):
        """Get authentication token using test credentials"""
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
    
    def test_kri_data_consistency(self):
        """Test 1: KRI Data Consistency between endpoints"""
        print(f"\n🔍 Testing KRI Data Consistency...")
        
        headers = {"Authorization": f"Bearer {self.token}"}
        
        try:
            # Get KRI thresholds
            response1 = requests.get(f"{BASE_URL}/risk-appetite/kri-thresholds", headers=headers)
            self.assert_test(
                response1.status_code == 200,
                "KRI thresholds endpoint accessible",
                f"Got {response1.status_code}: {response1.text}"
            )
            
            if response1.status_code != 200:
                return
                
            kri_thresholds = response1.json()
            
            # Test financial category KRIs
            response2 = requests.get(f"{BASE_URL}/kris/by-category/financial", headers=headers)
            self.assert_test(
                response2.status_code == 200,
                "KRIs by category endpoint accessible",
                f"Got {response2.status_code}: {response2.text}"
            )
            
            if response2.status_code != 200:
                return
                
            financial_kris = response2.json()
            
            # Check data structure consistency
            self.assert_test(
                "kri_thresholds" in kri_thresholds,
                "KRI thresholds has proper structure"
            )
            
            self.assert_test(
                "financial" in kri_thresholds.get("kri_thresholds", {}),
                "Financial category exists in KRI thresholds"
            )
            
            # Verify EBITDA KRI exists in both endpoints
            financial_thresholds = kri_thresholds.get("kri_thresholds", {}).get("financial", {})
            threshold_kris = financial_thresholds.get("kris", [])
            
            ebitda_in_thresholds = any(kri.get("name") == "EBITDA" for kri in threshold_kris)
            self.assert_test(
                ebitda_in_thresholds,
                "EBITDA KRI exists in thresholds endpoint"
            )
            
            # Check if by-category endpoint has consistent structure
            if "kris" in financial_kris:
                category_kris = financial_kris.get("kris", [])
                ebitda_in_category = any(kri.get("name") == "EBITDA" for kri in category_kris)
                self.assert_test(
                    ebitda_in_category,
                    "EBITDA KRI exists in by-category endpoint"
                )
                
                # Verify data consistency for EBITDA
                if ebitda_in_thresholds and ebitda_in_category:
                    threshold_ebitda = next((kri for kri in threshold_kris if kri.get("name") == "EBITDA"), None)
                    category_ebitda = next((kri for kri in category_kris if kri.get("name") == "EBITDA"), None)
                    
                    if threshold_ebitda and category_ebitda:
                        self.assert_test(
                            threshold_ebitda.get("reference") == category_ebitda.get("reference"),
                            "EBITDA reference values consistent between endpoints",
                            f"Threshold: {threshold_ebitda.get('reference')}, Category: {category_ebitda.get('reference')}"
                        )
            
            print(f"📊 KRI Data Consistency Test completed")
            
        except Exception as e:
            self.assert_test(False, "KRI data consistency test", f"Exception: {str(e)}")
    
    def test_kri_based_risk_status_calculation(self):
        """Test 2: KRI-Based Risk Status Calculation"""
        print(f"\n🔍 Testing KRI-Based Risk Status Calculation...")
        
        headers = {"Authorization": f"Bearer {self.token}"}
        
        try:
            # Create test risk with Financial category and KRI ID
            financial_risk_data = {
                "title": "Test Financial Risk with KRI",
                "description": "Testing KRI-based status calculation for EBITDA",
                "category": "financial",
                "owner_id": "test-user-id",
                "owner_name": "Test User",
                "owner_email": "test@company.com",
                "likelihood": 30.0,
                "impact": 150000,
                "impact_unit": "amount_tl",
                "kri_id": "fin_001",  # EBITDA KRI
                "kri_current_value": 150000,  # Test value for EBITDA
                "tags": ["test", "kri"]
            }
            
            response = requests.post(f"{BASE_URL}/risks", json=financial_risk_data, headers=headers)
            self.assert_test(
                response.status_code == 200,
                "Financial risk with KRI created successfully",
                f"Got {response.status_code}: {response.text}"
            )
            
            if response.status_code == 200:
                financial_risk = response.json()
                self.test_risk_ids.append(financial_risk["id"])
                
                # Verify KRI fields are stored
                self.assert_test(
                    financial_risk.get("kri_id") == "fin_001",
                    "KRI ID stored correctly in financial risk"
                )
                
                self.assert_test(
                    financial_risk.get("kri_current_value") == 150000,
                    "KRI current value stored correctly"
                )
            
            # Create test risk with Operational category and KRI ID
            operational_risk_data = {
                "title": "Test Operational Risk with KRI",
                "description": "Testing KRI-based status calculation for System Uptime",
                "category": "operational",
                "owner_id": "test-user-id",
                "owner_name": "Test User",
                "owner_email": "test@company.com",
                "likelihood": 25.0,
                "impact": 95.5,
                "impact_unit": "%",
                "kri_id": "op_001",  # System Uptime KRI
                "kri_current_value": 95.5,  # Test value for System Uptime
                "tags": ["test", "kri"]
            }
            
            response = requests.post(f"{BASE_URL}/risks", json=operational_risk_data, headers=headers)
            self.assert_test(
                response.status_code == 200,
                "Operational risk with KRI created successfully",
                f"Got {response.status_code}: {response.text}"
            )
            
            if response.status_code == 200:
                operational_risk = response.json()
                self.test_risk_ids.append(operational_risk["id"])
                
                # Verify KRI fields are stored
                self.assert_test(
                    operational_risk.get("kri_id") == "op_001",
                    "KRI ID stored correctly in operational risk"
                )
                
                self.assert_test(
                    operational_risk.get("kri_current_value") == 95.5,
                    "KRI current value stored correctly"
                )
            
            # Test risks with appetite status to verify KRI-based calculations
            response = requests.get(f"{BASE_URL}/risks-with-appetite-status", headers=headers)
            self.assert_test(
                response.status_code == 200,
                "Risks with appetite status endpoint accessible",
                f"Got {response.status_code}: {response.text}"
            )
            
            if response.status_code == 200:
                risks_data = response.json()
                risks = risks_data.get("risks", [])
                
                # Find our test risks
                financial_test_risk = None
                operational_test_risk = None
                
                for risk in risks:
                    if risk.get("id") in self.test_risk_ids:
                        if risk.get("category") == "financial":
                            financial_test_risk = risk
                        elif risk.get("category") == "operational":
                            operational_test_risk = risk
                
                # Test financial risk KRI-based status
                if financial_test_risk:
                    appetite_status = financial_test_risk.get("inherent_appetite_status", {})
                    self.assert_test(
                        appetite_status.get("kri_based") == True,
                        "Financial risk shows kri_based=true in status",
                        f"Got kri_based: {appetite_status.get('kri_based')}"
                    )
                    
                    self.assert_test(
                        "level" in appetite_status,
                        "Financial risk has appetite level calculated"
                    )
                    
                    print(f"📊 Financial risk KRI status: {appetite_status.get('level')} (kri_based: {appetite_status.get('kri_based')})")
                
                # Test operational risk KRI-based status
                if operational_test_risk:
                    appetite_status = operational_test_risk.get("inherent_appetite_status", {})
                    self.assert_test(
                        appetite_status.get("kri_based") == True,
                        "Operational risk shows kri_based=true in status",
                        f"Got kri_based: {appetite_status.get('kri_based')}"
                    )
                    
                    self.assert_test(
                        "level" in appetite_status,
                        "Operational risk has appetite level calculated"
                    )
                    
                    print(f"📊 Operational risk KRI status: {appetite_status.get('level')} (kri_based: {appetite_status.get('kri_based')})")
            
        except Exception as e:
            self.assert_test(False, "KRI-based risk status calculation test", f"Exception: {str(e)}")
    
    def test_heat_map_kri_integration(self):
        """Test 3: Heat Map KRI Integration"""
        print(f"\n🔍 Testing Heat Map KRI Integration...")
        
        headers = {"Authorization": f"Bearer {self.token}"}
        
        try:
            response = requests.get(f"{BASE_URL}/dashboard/heatmap", headers=headers)
            self.assert_test(
                response.status_code == 200,
                "Heat map endpoint accessible",
                f"Got {response.status_code}: {response.text}"
            )
            
            if response.status_code == 200:
                heatmap_data = response.json()
                risks = heatmap_data.get("risks", [])
                
                self.assert_test(
                    len(risks) > 0,
                    "Heat map contains risk data"
                )
                
                # Look for risks with KRI-based priority status
                kri_based_risks = []
                for risk in risks:
                    priority_status = risk.get("priority_appetite_status", {})
                    if priority_status.get("kri_based") == True:
                        kri_based_risks.append(risk)
                
                self.assert_test(
                    len(kri_based_risks) > 0,
                    "Heat map includes risks with KRI-based priority status",
                    f"Found {len(kri_based_risks)} KRI-based risks out of {len(risks)} total"
                )
                
                # Verify KRI-based risks have proper structure
                if len(kri_based_risks) > 0:
                    sample_risk = kri_based_risks[0]
                    priority_status = sample_risk.get("priority_appetite_status", {})
                    
                    required_fields = ["level", "label", "color_rgb", "kri_based"]
                    for field in required_fields:
                        self.assert_test(
                            field in priority_status,
                            f"KRI-based risk has {field} in priority status"
                        )
                    
                    self.assert_test(
                        priority_status.get("kri_based") == True,
                        "KRI-based risk correctly marked as kri_based=true"
                    )
                    
                    print(f"📊 Sample KRI-based risk priority status: {priority_status.get('level')} (color: {priority_status.get('color_rgb')})")
                
                # Check if our test risks appear in heat map
                test_risks_in_heatmap = [r for r in risks if r.get("id") in self.test_risk_ids]
                self.assert_test(
                    len(test_risks_in_heatmap) > 0,
                    "Test risks with KRI appear in heat map",
                    f"Found {len(test_risks_in_heatmap)} test risks in heat map"
                )
                
        except Exception as e:
            self.assert_test(False, "Heat map KRI integration test", f"Exception: {str(e)}")
    
    def test_kri_thresholds_logic(self):
        """Test 4: KRI Thresholds Logic (Ascending and Descending)"""
        print(f"\n🔍 Testing KRI Thresholds Logic...")
        
        headers = {"Authorization": f"Bearer {self.token}"}
        
        try:
            # Test ascending KRI logic (EBITDA)
            print("Testing ascending KRI logic (EBITDA)...")
            
            ebitda_config = {
                "id": "fin_001",
                "name": "EBITDA",
                "unit": "TL",
                "logic": "ascending",
                "reference": 100000,
                "in_tolerance": 200000,
                "out_of_tolerance": 300000
            }
            
            # Test cases for ascending logic
            ascending_test_cases = [
                {"value": 50000, "expected_level": "very_low", "description": "Below reference (good)"},
                {"value": 150000, "expected_level": "medium", "description": "Between reference and in_tolerance"},
                {"value": 350000, "expected_level": "critical", "description": "Above out_of_tolerance (bad)"}
            ]
            
            for test_case in ascending_test_cases:
                test_data = {
                    "risk_value": test_case["value"],
                    "kri_config": ebitda_config
                }
                
                response = requests.post(f"{BASE_URL}/risk-appetite/test-classification", 
                                       headers=headers, json=test_data)
                
                if response.status_code == 200:
                    data = response.json()
                    classification = data.get("classification", {})
                    
                    self.assert_test(
                        classification.get("level") == test_case["expected_level"],
                        f"EBITDA ascending logic: {test_case['value']} → {test_case['expected_level']}",
                        f"Expected: {test_case['expected_level']}, Got: {classification.get('level')}"
                    )
                else:
                    self.assert_test(False, f"EBITDA test for {test_case['value']}", f"HTTP {response.status_code}")
            
            # Test descending KRI logic (System Uptime)
            print("Testing descending KRI logic (System Uptime)...")
            
            uptime_config = {
                "id": "op_001",
                "name": "System Uptime",
                "unit": "%",
                "logic": "descending",
                "reference": 99.0,
                "in_tolerance": 95.0,
                "out_of_tolerance": 90.0
            }
            
            # Test cases for descending logic
            descending_test_cases = [
                {"value": 99.5, "expected_level": "very_low", "description": "Above reference (good)"},
                {"value": 97.0, "expected_level": "medium", "description": "Between reference and in_tolerance"},
                {"value": 85.0, "expected_level": "critical", "description": "Below out_of_tolerance (bad)"}
            ]
            
            for test_case in descending_test_cases:
                test_data = {
                    "risk_value": test_case["value"],
                    "kri_config": uptime_config
                }
                
                response = requests.post(f"{BASE_URL}/risk-appetite/test-classification", 
                                       headers=headers, json=test_data)
                
                if response.status_code == 200:
                    data = response.json()
                    classification = data.get("classification", {})
                    
                    self.assert_test(
                        classification.get("level") == test_case["expected_level"],
                        f"System Uptime descending logic: {test_case['value']}% → {test_case['expected_level']}",
                        f"Expected: {test_case['expected_level']}, Got: {classification.get('level')}"
                    )
                else:
                    self.assert_test(False, f"System Uptime test for {test_case['value']}", f"HTTP {response.status_code}")
            
        except Exception as e:
            self.assert_test(False, "KRI thresholds logic test", f"Exception: {str(e)}")
    
    def cleanup_test_data(self):
        """Clean up test risks created during testing"""
        print(f"\n🧹 Cleaning up test data...")
        
        headers = {"Authorization": f"Bearer {self.token}"}
        
        for risk_id in self.test_risk_ids:
            try:
                response = requests.delete(f"{BASE_URL}/risks/{risk_id}", headers=headers)
                if response.status_code == 200:
                    print(f"✅ Cleaned up test risk: {risk_id}")
                else:
                    print(f"⚠️ Could not clean up test risk {risk_id}: {response.status_code}")
            except Exception as e:
                print(f"⚠️ Error cleaning up test risk {risk_id}: {str(e)}")
    
    def run_all_tests(self):
        """Run all KRI integration tests"""
        print("🚀 Starting KRI Integration Functionality Tests")
        print(f"Backend URL: {BASE_URL}")
        print("Test Credentials: test@company.com / password123")
        print("\nFocus Areas:")
        print("1. KRI Data Consistency between endpoints")
        print("2. KRI-Based Risk Status Calculation (kri_based=true)")
        print("3. Heat Map KRI Integration")
        print("4. KRI Thresholds Logic (Ascending & Descending)")
        
        if not self.authenticate():
            print("❌ Cannot proceed without authentication")
            return False
        
        try:
            self.test_kri_data_consistency()
            self.test_kri_based_risk_status_calculation()
            self.test_heat_map_kri_integration()
            self.test_kri_thresholds_logic()
        finally:
            self.cleanup_test_data()
        
        self.print_summary()
        
        return self.failed == 0

def main():
    """Main function to run KRI integration tests"""
    test_suite = KRIIntegrationTest()
    success = test_suite.run_all_tests()
    
    if success:
        print("\n🎉 All KRI integration tests passed!")
        return 0
    else:
        print(f"\n💥 {test_suite.failed} KRI integration tests failed!")
        return 1

if __name__ == "__main__":
    exit(main())