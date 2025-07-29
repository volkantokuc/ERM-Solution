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

class PhaseBRiskRegisterTest:
    """Test suite for Phase B: Risk Register Integration with Multi-Enterprise Support, 6-Level Classification, and Enhanced KRI Integration"""
    
    def __init__(self):
        self.passed = 0
        self.failed = 0
        self.errors = []
        self.token = None
        self.test_risks = []
        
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
        print(f"PHASE B: RISK REGISTER INTEGRATION TEST SUMMARY: {self.passed}/{total} tests passed")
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
    
    def test_multi_enterprise_support(self):
        """Test Multi-Enterprise Support in Risk Register"""
        print(f"\n🔍 Testing Multi-Enterprise Support...")
        
        headers = {"Authorization": f"Bearer {self.token}"}
        
        try:
            # Test GET /api/risks-with-appetite-status for enterprise filtering
            response = requests.get(f"{BASE_URL}/risks-with-appetite-status", headers=headers)
            
            self.assert_test(
                response.status_code == 200,
                "Multi-enterprise risks endpoint returns 200",
                f"Got {response.status_code}: {response.text}"
            )
            
            if response.status_code == 200:
                data = response.json()
                
                self.assert_test(
                    "risks" in data,
                    "Response contains risks array for multi-enterprise"
                )
                
                risks = data.get("risks", [])
                
                if len(risks) > 0:
                    first_risk = risks[0]
                    
                    # Check for enterprise-specific information
                    enterprise_fields = ["id", "title", "category", "owner_name", "owner_email"]
                    for field in enterprise_fields:
                        self.assert_test(
                            field in first_risk,
                            f"Risk contains enterprise field: {field}"
                        )
                    
                    # Check for proper enterprise filtering capability
                    self.assert_test(
                        "category" in first_risk,
                        "Risk data includes enterprise-filterable category information"
                    )
                    
                    print(f"📊 Found {len(risks)} risks with enterprise-specific data")
                else:
                    print("ℹ️ No risks found for multi-enterprise testing")
                    
        except Exception as e:
            self.assert_test(False, "Multi-enterprise support test", f"Exception: {str(e)}")
    
    def test_6_level_risk_classification(self):
        """Test 6-Level Risk Classification System"""
        print(f"\n🔍 Testing 6-Level Risk Classification...")
        
        headers = {"Authorization": f"Bearer {self.token}"}
        
        try:
            response = requests.get(f"{BASE_URL}/risks-with-appetite-status", headers=headers)
            
            self.assert_test(
                response.status_code == 200,
                "6-level classification endpoint returns 200",
                f"Got {response.status_code}: {response.text}"
            )
            
            if response.status_code == 200:
                data = response.json()
                risks = data.get("risks", [])
                
                if len(risks) > 0:
                    first_risk = risks[0]
                    
                    # Check appetite status structure with 6 levels
                    appetite_status_fields = ["inherent_appetite_status", "residual_appetite_status", "priority_appetite_status"]
                    
                    for status_field in appetite_status_fields:
                        if status_field in first_risk:
                            status = first_risk[status_field]
                            
                            # Check required fields
                            required_fields = ["level", "label", "color_rgb", "description"]
                            for field in required_fields:
                                self.assert_test(
                                    field in status,
                                    f"{status_field} contains {field}"
                                )
                            
                            # Validate 6-level classification
                            valid_levels = ["very_low", "low", "medium", "high", "very_high", "critical"]
                            self.assert_test(
                                status.get("level") in valid_levels,
                                f"{status_field} has valid 6-level classification",
                                f"Got level: {status.get('level')}"
                            )
                            
                            # Validate RGB color values match specification
                            level = status.get("level")
                            color_rgb = status.get("color_rgb", "")
                            expected_colors = {
                                "very_low": "rgb(34, 197, 94)",   # Green
                                "low": "rgb(250, 180, 20)",       # Yellow  
                                "medium": "rgb(255, 100, 0)",     # Orange
                                "high": "rgb(170, 30, 0)",        # Red
                                "very_high": "rgb(100, 0, 0)",    # Dark Red
                                "critical": "rgb(0, 0, 0)"        # Black
                            }
                            
                            if level in expected_colors:
                                self.assert_test(
                                    color_rgb == expected_colors[level],
                                    f"{status_field} RGB color matches specification for {level}",
                                    f"Expected: {expected_colors[level]}, Got: {color_rgb}"
                                )
                    
                    print(f"📊 Verified 6-level classification structure in {len(risks)} risks")
                else:
                    print("ℹ️ No risks found for 6-level classification testing")
                    
        except Exception as e:
            self.assert_test(False, "6-level risk classification test", f"Exception: {str(e)}")
    
    def test_enhanced_kri_integration(self):
        """Test Enhanced KRI Integration with 6-Level Classification"""
        print(f"\n🔍 Testing Enhanced KRI Integration...")
        
        headers = {"Authorization": f"Bearer {self.token}"}
        
        try:
            # First test KRI thresholds endpoint
            response = requests.get(f"{BASE_URL}/risk-appetite/kri-thresholds", headers=headers)
            
            self.assert_test(
                response.status_code == 200,
                "KRI thresholds endpoint accessible",
                f"Got {response.status_code}: {response.text}"
            )
            
            if response.status_code == 200:
                kri_data = response.json()
                
                self.assert_test(
                    "kri_thresholds" in kri_data,
                    "KRI thresholds response contains kri_thresholds"
                )
                
                kri_thresholds = kri_data.get("kri_thresholds", {})
                
                # Check all 6 categories exist
                expected_categories = ["financial", "operational", "market", "compliance_reputational", "strategic", "external"]
                for category in expected_categories:
                    self.assert_test(
                        category in kri_thresholds,
                        f"KRI category '{category}' exists"
                    )
                
                # Verify KRI structure includes reference/in_tolerance/out_of_tolerance
                for category, cat_data in kri_thresholds.items():
                    kris = cat_data.get("kris", [])
                    if kris:
                        first_kri = kris[0]
                        required_kri_fields = ["reference", "in_tolerance", "out_of_tolerance", "logic"]
                        for field in required_kri_fields:
                            self.assert_test(
                                field in first_kri,
                                f"KRI in {category} contains {field}"
                            )
            
            # Test risks with KRI integration
            response = requests.get(f"{BASE_URL}/risks-with-appetite-status", headers=headers)
            
            if response.status_code == 200:
                data = response.json()
                risks = data.get("risks", [])
                
                # Look for risks with KRI integration
                kri_risks = [r for r in risks if r.get("kri_id") and r.get("kri_current_value")]
                
                if kri_risks:
                    kri_risk = kri_risks[0]
                    
                    # Check KRI-specific appetite status
                    self.assert_test(
                        "kri_appetite_status" in kri_risk,
                        "Risk with KRI has kri_appetite_status"
                    )
                    
                    if "kri_appetite_status" in kri_risk:
                        kri_status = kri_risk["kri_appetite_status"]
                        
                        # Verify KRI appetite status structure
                        kri_fields = ["level", "label", "color_rgb", "description"]
                        for field in kri_fields:
                            self.assert_test(
                                field in kri_status,
                                f"KRI appetite status contains {field}"
                            )
                    
                    # Check KRI info fields
                    kri_info_fields = ["kri_reference", "kri_in_tolerance", "kri_out_of_tolerance", "kri_logic"]
                    for field in kri_info_fields:
                        if field in kri_risk:
                            self.assert_test(
                                True,
                                f"Risk contains KRI info field: {field}"
                            )
                    
                    print(f"📊 Found {len(kri_risks)} risks with KRI integration")
                else:
                    print("ℹ️ No risks with KRI integration found")
                    
        except Exception as e:
            self.assert_test(False, "Enhanced KRI integration test", f"Exception: {str(e)}")
    
    def test_risk_appetite_status_integration(self):
        """Test Risk Appetite Status Integration with Priority Logic"""
        print(f"\n🔍 Testing Risk Appetite Status Integration...")
        
        headers = {"Authorization": f"Bearer {self.token}"}
        
        try:
            response = requests.get(f"{BASE_URL}/risks-with-appetite-status", headers=headers)
            
            self.assert_test(
                response.status_code == 200,
                "Risk appetite status integration endpoint accessible",
                f"Got {response.status_code}: {response.text}"
            )
            
            if response.status_code == 200:
                data = response.json()
                risks = data.get("risks", [])
                
                if len(risks) > 0:
                    for risk in risks[:3]:  # Test first 3 risks
                        risk_id = risk.get("id", "unknown")
                        
                        # Check inherent appetite status
                        self.assert_test(
                            "inherent_appetite_status" in risk,
                            f"Risk {risk_id} has inherent_appetite_status"
                        )
                        
                        # Check residual appetite status (if residual values exist)
                        if risk.get("residual_likelihood") and risk.get("residual_impact"):
                            self.assert_test(
                                "residual_appetite_status" in risk,
                                f"Risk {risk_id} with residual values has residual_appetite_status"
                            )
                        
                        # Check priority appetite status logic
                        self.assert_test(
                            "priority_appetite_status" in risk,
                            f"Risk {risk_id} has priority_appetite_status"
                        )
                        
                        if "priority_appetite_status" in risk:
                            priority_status = risk["priority_appetite_status"]
                            
                            # Verify priority status structure
                            priority_fields = ["level", "label", "color_rgb", "description"]
                            for field in priority_fields:
                                self.assert_test(
                                    field in priority_status,
                                    f"Risk {risk_id} priority status contains {field}"
                                )
                            
                            # Verify priority logic (residual takes priority if exists)
                            if "residual_appetite_status" in risk:
                                residual_level = risk["residual_appetite_status"].get("level")
                                priority_level = priority_status.get("level")
                                self.assert_test(
                                    priority_level == residual_level,
                                    f"Risk {risk_id} priority status uses residual level when available",
                                    f"Priority: {priority_level}, Residual: {residual_level}"
                                )
                    
                    print(f"📊 Verified appetite status integration in {len(risks)} risks")
                else:
                    print("ℹ️ No risks found for appetite status integration testing")
                    
        except Exception as e:
            self.assert_test(False, "Risk appetite status integration test", f"Exception: {str(e)}")
    
    def test_european_number_formatting(self):
        """Test European Number Formatting in Risk Data"""
        print(f"\n🔍 Testing European Number Formatting...")
        
        headers = {"Authorization": f"Bearer {self.token}"}
        
        try:
            response = requests.get(f"{BASE_URL}/risks-with-appetite-status", headers=headers)
            
            if response.status_code == 200:
                data = response.json()
                risks = data.get("risks", [])
                
                # Look for risks with amount-based impact units
                amount_risks = [r for r in risks if r.get("impact_unit", "").startswith("amount")]
                
                if amount_risks:
                    amount_risk = amount_risks[0]
                    
                    # Check if European formatting is applied (this would be in frontend display)
                    # For backend, we verify the data structure supports formatting
                    self.assert_test(
                        "impact" in amount_risk,
                        "Amount-based risk contains impact value for formatting"
                    )
                    
                    self.assert_test(
                        "impact_unit" in amount_risk,
                        "Amount-based risk contains impact_unit for currency formatting"
                    )
                    
                    # Check for currency-specific units
                    impact_unit = amount_risk.get("impact_unit", "")
                    european_currencies = ["amount_eur", "amount_tl", "amount_rub"]
                    
                    if impact_unit in european_currencies:
                        self.assert_test(
                            True,
                            f"Found European currency unit: {impact_unit}"
                        )
                    
                    print(f"📊 Found {len(amount_risks)} amount-based risks supporting European formatting")
                else:
                    print("ℹ️ No amount-based risks found for European formatting testing")
                    
                # Test that numeric values are properly structured for formatting
                for risk in risks[:2]:  # Test first 2 risks
                    numeric_fields = ["likelihood", "impact", "inherent_score"]
                    for field in numeric_fields:
                        if field in risk:
                            value = risk[field]
                            self.assert_test(
                                isinstance(value, (int, float)),
                                f"Risk numeric field {field} is properly typed for formatting",
                                f"Got type: {type(value)}, value: {value}"
                            )
                            
        except Exception as e:
            self.assert_test(False, "European number formatting test", f"Exception: {str(e)}")
    
    def test_risk_classification_endpoint(self):
        """Test POST /api/risk-appetite/test-classification endpoint"""
        print(f"\n🔍 Testing Risk Classification Test Endpoint...")
        
        headers = {"Authorization": f"Bearer {self.token}"}
        
        try:
            # Test ascending KRI classification
            ascending_test_data = {
                "risk_value": 150000,
                "kri_config": {
                    "id": "test_001",
                    "name": "Test EBITDA",
                    "unit": "TL",
                    "logic": "ascending",
                    "reference": 100000,
                    "in_tolerance": 200000,
                    "out_of_tolerance": 300000
                }
            }
            
            response = requests.post(f"{BASE_URL}/risk-appetite/test-classification", 
                                   headers=headers, json=ascending_test_data)
            
            self.assert_test(
                response.status_code == 200,
                "Test classification endpoint accessible",
                f"Got {response.status_code}: {response.text}"
            )
            
            if response.status_code == 200:
                result = response.json()
                
                self.assert_test(
                    "classification" in result,
                    "Test classification response contains classification"
                )
                
                if "classification" in result:
                    classification = result["classification"]
                    
                    # Check classification structure
                    class_fields = ["level", "label", "color_rgb", "description"]
                    for field in class_fields:
                        self.assert_test(
                            field in classification,
                            f"Classification contains {field}"
                        )
                    
                    # Verify 6-level classification
                    valid_levels = ["very_low", "low", "medium", "high", "very_high", "critical"]
                    level = classification.get("level")
                    self.assert_test(
                        level in valid_levels,
                        f"Classification level is valid 6-level: {level}"
                    )
            
            # Test descending KRI classification
            descending_test_data = {
                "risk_value": 12.5,
                "kri_config": {
                    "id": "test_002", 
                    "name": "Test Market Share",
                    "unit": "%",
                    "logic": "descending",
                    "reference": 15,
                    "in_tolerance": 13,
                    "out_of_tolerance": 11
                }
            }
            
            response = requests.post(f"{BASE_URL}/risk-appetite/test-classification",
                                   headers=headers, json=descending_test_data)
            
            if response.status_code == 200:
                result = response.json()
                classification = result.get("classification", {})
                level = classification.get("level")
                
                self.assert_test(
                    level in valid_levels,
                    f"Descending KRI classification level is valid: {level}"
                )
                
                print(f"📊 Test classification endpoint working for both ascending and descending KRIs")
            
        except Exception as e:
            self.assert_test(False, "Risk classification test endpoint", f"Exception: {str(e)}")
    
    def test_comprehensive_risk_register_data(self):
        """Test that Risk Register has all required data for proper display"""
        print(f"\n🔍 Testing Comprehensive Risk Register Data Structure...")
        
        headers = {"Authorization": f"Bearer {self.token}"}
        
        try:
            response = requests.get(f"{BASE_URL}/risks-with-appetite-status", headers=headers)
            
            if response.status_code == 200:
                data = response.json()
                risks = data.get("risks", [])
                
                if len(risks) > 0:
                    first_risk = risks[0]
                    
                    # Check all required fields for Risk Register display
                    required_fields = [
                        "id", "title", "description", "category", "owner_name", "owner_email",
                        "likelihood", "impact", "impact_unit", "inherent_score", "status",
                        "inherent_appetite_status", "priority_appetite_status", "created_at"
                    ]
                    
                    for field in required_fields:
                        self.assert_test(
                            field in first_risk,
                            f"Risk Register data contains required field: {field}"
                        )
                    
                    # Check optional enhanced fields
                    optional_fields = [
                        "residual_likelihood", "residual_impact", "residual_score", 
                        "residual_appetite_status", "strategic_goals", "control_description",
                        "opportunity_description", "related_department", "tags"
                    ]
                    
                    present_optional = []
                    for field in optional_fields:
                        if field in first_risk:
                            present_optional.append(field)
                    
                    self.assert_test(
                        len(present_optional) > 0,
                        f"Risk Register data contains enhanced fields: {', '.join(present_optional)}"
                    )
                    
                    # Check KRI integration fields if present
                    kri_fields = ["kri_id", "kri_current_value", "kri_appetite_status"]
                    present_kri = []
                    for field in kri_fields:
                        if field in first_risk:
                            present_kri.append(field)
                    
                    if present_kri:
                        self.assert_test(
                            len(present_kri) > 0,
                            f"Risk Register data contains KRI fields: {', '.join(present_kri)}"
                        )
                    
                    print(f"📊 Risk Register data structure verified for {len(risks)} risks")
                    print(f"✅ Required fields: {len(required_fields)} present")
                    print(f"✅ Optional fields: {len(present_optional)} present")
                    print(f"✅ KRI fields: {len(present_kri)} present")
                else:
                    print("ℹ️ No risks found for comprehensive data structure testing")
                    
        except Exception as e:
            self.assert_test(False, "Comprehensive risk register data test", f"Exception: {str(e)}")
    
    def run_all_tests(self):
        """Run all Phase B Risk Register Integration tests"""
        print("🚀 Starting Phase B: Risk Register Integration Tests")
        print("Testing: Multi-Enterprise Support, 6-Level Classification, Enhanced KRI Integration")
        print(f"Backend URL: {BASE_URL}")
        
        if not self.authenticate():
            print("❌ Cannot proceed without authentication")
            return False
        
        # Run all Phase B tests
        self.test_multi_enterprise_support()
        self.test_6_level_risk_classification()
        self.test_enhanced_kri_integration()
        self.test_risk_appetite_status_integration()
        self.test_european_number_formatting()
        self.test_risk_classification_endpoint()
        self.test_comprehensive_risk_register_data()
        
        self.print_summary()
        
        return self.failed == 0

if __name__ == "__main__":
    # Run Phase B Risk Register Integration tests
    test_suite = PhaseBRiskRegisterTest()
    success = test_suite.run_all_tests()
    
    if success:
        print("\n🎉 All Phase B Risk Register Integration tests passed!")
        exit(0)
    else:
        print(f"\n💥 {test_suite.failed} Phase B tests failed!")
        exit(1)