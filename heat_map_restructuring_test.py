#!/usr/bin/env python3
"""
Heat Map Restructuring Backend Test
Test the current ERM backend system to verify all existing endpoints are working properly 
before continuing with heat map restructuring.

Focus Areas:
1. Risk Appetite System: Test GET /api/risk-appetite/kri-thresholds to ensure 6-level classification data is available
2. Risk Data: Test GET /api/risks-with-appetite-status to verify risks return with proper 6-level appetite status
3. Heat Map Data: Test GET /api/dashboard/heatmap to verify heat map data structure  
4. Enterprise Support: Check if risks have enterprise_id field for filtering
"""

import requests
import json
import time
from datetime import datetime, timedelta
import logging

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Base URL from frontend/.env
BASE_URL = "https://d6f8092f-8d05-471f-92e9-56be2560b059.preview.emergentagent.com/api"

class HeatMapRestructuringTest:
    """Test suite for Heat Map Restructuring Backend Verification"""
    
    def __init__(self):
        self.passed = 0
        self.failed = 0
        self.errors = []
        self.token = None
        self.test_results = {}
        
    def assert_test(self, condition, test_name, error_msg=""):
        if condition:
            print(f"✅ {test_name}")
            self.passed += 1
            self.test_results[test_name] = {"status": "PASS", "message": ""}
        else:
            print(f"❌ {test_name}: {error_msg}")
            self.failed += 1
            self.errors.append(f"{test_name}: {error_msg}")
            self.test_results[test_name] = {"status": "FAIL", "message": error_msg}
            
    def print_summary(self):
        total = self.passed + self.failed
        print(f"\n{'='*80}")
        print(f"HEAT MAP RESTRUCTURING BACKEND TEST SUMMARY: {self.passed}/{total} tests passed")
        print(f"{'='*80}")
        
        if self.failed > 0:
            print(f"\n❌ FAILED TESTS ({self.failed}):")
            for error in self.errors:
                print(f"  - {error}")
        
        if self.passed > 0:
            print(f"\n✅ PASSED TESTS ({self.passed}):")
            for test_name, result in self.test_results.items():
                if result["status"] == "PASS":
                    print(f"  - {test_name}")
        
        print(f"\n{'='*80}")
        return self.failed == 0
        
    def authenticate(self):
        """Get authentication token using test@company.com/password123"""
        try:
            response = requests.post(f"{BASE_URL}/auth/login", json={
                "email": "test@company.com",
                "password": "password123"
            })
            
            if response.status_code == 200:
                self.token = response.json().get("access_token")
                print(f"✅ Authentication successful with test@company.com")
                return True
            else:
                print(f"❌ Authentication failed: {response.status_code} - {response.text}")
                return False
        except Exception as e:
            print(f"❌ Authentication error: {str(e)}")
            return False
    
    def test_risk_appetite_kri_thresholds(self):
        """Test GET /api/risk-appetite/kri-thresholds for 6-level classification data"""
        print(f"\n🔍 Testing Risk Appetite KRI Thresholds Endpoint...")
        
        headers = {"Authorization": f"Bearer {self.token}"}
        
        try:
            response = requests.get(f"{BASE_URL}/risk-appetite/kri-thresholds", headers=headers)
            
            self.assert_test(
                response.status_code == 200,
                "KRI Thresholds endpoint accessible",
                f"Got {response.status_code}: {response.text[:200]}"
            )
            
            if response.status_code == 200:
                data = response.json()
                
                # Check main structure
                self.assert_test(
                    "kri_thresholds" in data,
                    "Response contains kri_thresholds key"
                )
                
                kri_thresholds = data.get("kri_thresholds", {})
                
                # Check all 6 categories exist
                expected_categories = ["financial", "operational", "market", "compliance_reputational", "strategic", "external"]
                categories_found = 0
                for category in expected_categories:
                    if category in kri_thresholds:
                        categories_found += 1
                
                self.assert_test(
                    categories_found == 6,
                    "All 6 risk categories present in KRI thresholds",
                    f"Found {categories_found}/6 categories: {list(kri_thresholds.keys())}"
                )
                
                # Verify KRI structure for each category
                valid_kri_structure = True
                kri_count = 0
                for category, cat_data in kri_thresholds.items():
                    if "kris" in cat_data:
                        for kri in cat_data["kris"]:
                            kri_count += 1
                            required_fields = ["reference", "in_tolerance", "out_of_tolerance", "logic"]
                            for field in required_fields:
                                if field not in kri:
                                    valid_kri_structure = False
                                    break
                
                self.assert_test(
                    valid_kri_structure,
                    "All KRIs have proper Reference/In-Tolerance/Out-of-Tolerance structure with logic field",
                    f"Checked {kri_count} KRIs across all categories"
                )
                
                # Test specific KRI examples
                if "financial" in kri_thresholds:
                    financial_kris = kri_thresholds["financial"].get("kris", [])
                    ebitda_kri = next((kri for kri in financial_kris if kri.get("name") == "EBITDA"), None)
                    
                    if ebitda_kri:
                        self.assert_test(
                            ebitda_kri.get("logic") == "ascending" and 
                            ebitda_kri.get("reference") == 100000,
                            "EBITDA KRI has correct ascending logic and reference value"
                        )
                
                if "market" in kri_thresholds:
                    market_kris = kri_thresholds["market"].get("kris", [])
                    market_share_kri = next((kri for kri in market_kris if kri.get("name") == "Market Share"), None)
                    
                    if market_share_kri:
                        self.assert_test(
                            market_share_kri.get("logic") == "descending" and 
                            market_share_kri.get("reference") == 15,
                            "Market Share KRI has correct descending logic and reference value"
                        )
                
                print(f"📊 Found {kri_count} KRIs across {len(kri_thresholds)} categories")
                
        except Exception as e:
            self.assert_test(False, "KRI Thresholds endpoint test", f"Exception: {str(e)}")
    
    def test_risks_with_appetite_status(self):
        """Test GET /api/risks-with-appetite-status for 6-level appetite status"""
        print(f"\n🔍 Testing Risks with Appetite Status Endpoint...")
        
        headers = {"Authorization": f"Bearer {self.token}"}
        
        try:
            response = requests.get(f"{BASE_URL}/risks-with-appetite-status", headers=headers)
            
            self.assert_test(
                response.status_code == 200,
                "Risks with appetite status endpoint accessible",
                f"Got {response.status_code}: {response.text[:200]}"
            )
            
            if response.status_code == 200:
                data = response.json()
                
                self.assert_test(
                    "risks" in data,
                    "Response contains risks array"
                )
                
                risks = data.get("risks", [])
                
                if len(risks) > 0:
                    # Check first risk for required structure
                    first_risk = risks[0]
                    
                    # Check for inherent appetite status
                    self.assert_test(
                        "inherent_appetite_status" in first_risk,
                        "Risks contain inherent_appetite_status field"
                    )
                    
                    # Check for residual appetite status (if residual values exist)
                    has_residual = any(risk.get("residual_likelihood") is not None for risk in risks)
                    if has_residual:
                        residual_risks = [risk for risk in risks if risk.get("residual_likelihood") is not None]
                        if residual_risks:
                            self.assert_test(
                                "residual_appetite_status" in residual_risks[0],
                                "Risks with residual values contain residual_appetite_status field"
                            )
                    
                    # Check for priority appetite status
                    self.assert_test(
                        "priority_appetite_status" in first_risk,
                        "Risks contain priority_appetite_status field"
                    )
                    
                    # Validate 6-level classification structure
                    if "inherent_appetite_status" in first_risk:
                        inherent_status = first_risk["inherent_appetite_status"]
                        
                        # Check required fields
                        required_fields = ["level", "label", "color_rgb", "description"]
                        fields_present = all(field in inherent_status for field in required_fields)
                        
                        self.assert_test(
                            fields_present,
                            "Appetite status contains all required fields (level, label, color_rgb, description)"
                        )
                        
                        # Validate 6-level classification
                        valid_levels = ["very_low", "low", "medium", "high", "very_high", "critical"]
                        level = inherent_status.get("level")
                        
                        self.assert_test(
                            level in valid_levels,
                            "Appetite status uses 6-level classification system",
                            f"Got level: {level}, Expected one of: {valid_levels}"
                        )
                        
                        # Validate RGB color format
                        color_rgb = inherent_status.get("color_rgb", "")
                        self.assert_test(
                            color_rgb.startswith("rgb(") and color_rgb.endswith(")"),
                            "Color RGB has correct format",
                            f"Got color: {color_rgb}"
                        )
                        
                        # Check specific RGB values match 6-level specification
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
                                f"Color RGB matches 6-level specification for {level}",
                                f"Expected: {expected_colors[level]}, Got: {color_rgb}"
                            )
                    
                    # Check for enterprise support fields
                    enterprise_fields_present = 0
                    for risk in risks[:5]:  # Check first 5 risks
                        if "enterprise_id" in risk:
                            enterprise_fields_present += 1
                    
                    # Note: enterprise_id might not be present in all risks, but we check if the field exists
                    print(f"📊 Found {len(risks)} risks with 6-level appetite status")
                    print(f"📊 Enterprise ID field present in {enterprise_fields_present}/{min(5, len(risks))} checked risks")
                    
                    # Check for department information (for heat map filtering)
                    dept_risks = [risk for risk in risks if risk.get("related_department")]
                    self.assert_test(
                        len(dept_risks) > 0,
                        "Some risks have department information for filtering",
                        f"Found {len(dept_risks)} risks with department info out of {len(risks)} total"
                    )
                    
                else:
                    print("ℹ️ No risks found in system - this may be expected for a fresh system")
                    
        except Exception as e:
            self.assert_test(False, "Risks with appetite status endpoint test", f"Exception: {str(e)}")
    
    def test_heat_map_data_structure(self):
        """Test GET /api/dashboard/heatmap for proper heat map data structure"""
        print(f"\n🔍 Testing Heat Map Data Structure...")
        
        headers = {"Authorization": f"Bearer {self.token}"}
        
        try:
            response = requests.get(f"{BASE_URL}/dashboard/heatmap", headers=headers)
            
            self.assert_test(
                response.status_code == 200,
                "Heat map endpoint accessible",
                f"Got {response.status_code}: {response.text[:200]}"
            )
            
            if response.status_code == 200:
                data = response.json()
                
                # Check main structure
                self.assert_test(
                    "risks" in data,
                    "Heat map response contains risks array"
                )
                
                risks = data.get("risks", [])
                
                if len(risks) > 0:
                    first_risk = risks[0]
                    
                    # Check required heat map fields
                    required_fields = ["id", "title", "likelihood", "impact", "score", "level", "type"]
                    fields_present = all(field in first_risk for field in required_fields)
                    
                    self.assert_test(
                        fields_present,
                        "Heat map risks contain all required fields",
                        f"Missing fields: {[f for f in required_fields if f not in first_risk]}"
                    )
                    
                    # Check for both inherent and residual risk types
                    risk_types = set(risk.get("type") for risk in risks)
                    
                    self.assert_test(
                        "inherent" in risk_types,
                        "Heat map contains inherent risk data"
                    )
                    
                    if "residual" in risk_types:
                        self.assert_test(
                            True,
                            "Heat map contains residual risk data (when available)"
                        )
                        
                        # Check residual risk structure
                        residual_risks = [risk for risk in risks if risk.get("type") == "residual"]
                        if residual_risks:
                            residual_risk = residual_risks[0]
                            self.assert_test(
                                "original_id" in residual_risk,
                                "Residual risks contain original_id reference"
                            )
                            
                            self.assert_test(
                                residual_risk["id"].endswith("_residual"),
                                "Residual risks have proper ID suffix"
                            )
                    
                    # Check for department information (for enterprise filtering)
                    dept_risks = [risk for risk in risks if risk.get("department")]
                    if dept_risks:
                        self.assert_test(
                            True,
                            "Heat map risks include department information for filtering"
                        )
                    
                    # Check risk level values
                    risk_levels = set(risk.get("level") for risk in risks)
                    valid_levels = {"low", "medium", "high"}
                    
                    self.assert_test(
                        risk_levels.issubset(valid_levels),
                        "Heat map risk levels are valid",
                        f"Found levels: {risk_levels}"
                    )
                    
                    # Check score calculation consistency
                    score_consistent = True
                    for risk in risks[:5]:  # Check first 5 risks
                        likelihood = risk.get("likelihood", 0)
                        impact = risk.get("impact", 0)
                        score = risk.get("score", 0)
                        expected_score = impact * (likelihood / 100)
                        
                        if abs(score - expected_score) > 0.01:  # Allow small floating point differences
                            score_consistent = False
                            break
                    
                    self.assert_test(
                        score_consistent,
                        "Heat map risk scores are calculated correctly (impact × likelihood%/100)"
                    )
                    
                    print(f"📊 Found {len(risks)} risks in heat map data")
                    print(f"📊 Risk types: {list(risk_types)}")
                    print(f"📊 Risk levels: {list(risk_levels)}")
                    
                else:
                    print("ℹ️ No risks found in heat map - this may be expected for a fresh system")
                    
        except Exception as e:
            self.assert_test(False, "Heat map data structure test", f"Exception: {str(e)}")
    
    def test_enterprise_support_features(self):
        """Test enterprise-specific features for multi-tenant support"""
        print(f"\n🔍 Testing Enterprise Support Features...")
        
        headers = {"Authorization": f"Bearer {self.token}"}
        
        try:
            # Test risks endpoint for enterprise filtering capability
            response = requests.get(f"{BASE_URL}/risks", headers=headers)
            
            self.assert_test(
                response.status_code == 200,
                "Risks endpoint accessible for enterprise filtering test"
            )
            
            if response.status_code == 200:
                risks = response.json()
                
                if len(risks) > 0:
                    # Check for enterprise-related fields
                    enterprise_fields = ["enterprise_id", "related_department"]
                    enterprise_support = {}
                    
                    for field in enterprise_fields:
                        field_count = sum(1 for risk in risks if field in risk and risk[field] is not None)
                        enterprise_support[field] = field_count
                        
                        if field_count > 0:
                            self.assert_test(
                                True,
                                f"Risks support {field} field for enterprise filtering",
                                f"Found in {field_count}/{len(risks)} risks"
                            )
                    
                    # Check for European number formatting support (amount-based risks)
                    amount_risks = [risk for risk in risks if risk.get("impact_unit", "").startswith("amount")]
                    
                    if amount_risks:
                        self.assert_test(
                            True,
                            "System supports amount-based risks for European number formatting",
                            f"Found {len(amount_risks)} amount-based risks"
                        )
                        
                        # Check for multi-currency support
                        currency_units = set()
                        for risk in amount_risks:
                            unit = risk.get("impact_unit", "")
                            if unit.startswith("amount"):
                                currency_units.add(unit)
                        
                        if len(currency_units) > 1:
                            self.assert_test(
                                True,
                                "Multi-currency support available",
                                f"Found currency units: {list(currency_units)}"
                            )
                    
                    print(f"📊 Enterprise support analysis:")
                    for field, count in enterprise_support.items():
                        print(f"   - {field}: {count}/{len(risks)} risks")
                    
                else:
                    print("ℹ️ No risks available for enterprise support testing")
            
            # Test department breakdown endpoint (enterprise feature)
            response = requests.get(f"{BASE_URL}/dashboard/department-breakdown", headers=headers)
            
            if response.status_code == 200:
                self.assert_test(
                    True,
                    "Department breakdown endpoint available for enterprise filtering"
                )
                
                dept_data = response.json()
                if "departments" in dept_data:
                    departments = dept_data["departments"]
                    print(f"📊 Found {len(departments)} departments for enterprise filtering")
            else:
                self.assert_test(
                    False,
                    "Department breakdown endpoint accessible",
                    f"Got {response.status_code}: {response.text[:200]}"
                )
                
        except Exception as e:
            self.assert_test(False, "Enterprise support features test", f"Exception: {str(e)}")
    
    def test_european_number_formatting_data(self):
        """Test data availability for European number formatting"""
        print(f"\n🔍 Testing European Number Formatting Data Availability...")
        
        headers = {"Authorization": f"Bearer {self.token}"}
        
        try:
            # Get dashboard stats to check aggregate data
            response = requests.get(f"{BASE_URL}/dashboard/stats", headers=headers)
            
            self.assert_test(
                response.status_code == 200,
                "Dashboard stats endpoint accessible for formatting data"
            )
            
            if response.status_code == 200:
                stats = response.json()
                
                # Check for aggregate risk score (numeric data for formatting)
                self.assert_test(
                    "aggregate_risk_score" in stats,
                    "Aggregate risk score available for European formatting"
                )
                
                # Check for currency-specific aggregates
                if "aggregate_by_currency" in stats:
                    self.assert_test(
                        True,
                        "Currency-specific aggregates available for European formatting"
                    )
                    
                    currencies = stats["aggregate_by_currency"]
                    print(f"📊 Available currencies for formatting: {list(currencies.keys())}")
            
            # Test risks with amount-based impact units
            response = requests.get(f"{BASE_URL}/risks", headers=headers)
            
            if response.status_code == 200:
                risks = response.json()
                
                # Find risks with European currency units
                european_currencies = ["amount_eur", "amount_tl", "amount_rub"]
                european_risks = []
                
                for risk in risks:
                    impact_unit = risk.get("impact_unit", "")
                    if impact_unit in european_currencies:
                        european_risks.append(risk)
                
                if european_risks:
                    self.assert_test(
                        True,
                        "European currency risks available for number formatting",
                        f"Found {len(european_risks)} risks with European currencies"
                    )
                    
                    # Check numeric fields that need formatting
                    numeric_fields = ["likelihood", "impact", "inherent_score", "residual_impact", "residual_score"]
                    formatting_data_available = True
                    
                    for risk in european_risks[:3]:  # Check first 3 European risks
                        for field in numeric_fields:
                            if field in risk and risk[field] is not None:
                                if not isinstance(risk[field], (int, float)):
                                    formatting_data_available = False
                                    break
                    
                    self.assert_test(
                        formatting_data_available,
                        "Numeric fields properly typed for European formatting"
                    )
                
                else:
                    print("ℹ️ No European currency risks found - may be expected")
            
        except Exception as e:
            self.assert_test(False, "European number formatting data test", f"Exception: {str(e)}")
    
    def run_all_tests(self):
        """Run all heat map restructuring backend tests"""
        print("🚀 Starting Heat Map Restructuring Backend Verification Tests")
        print(f"Backend URL: {BASE_URL}")
        print(f"Authentication: test@company.com/password123")
        print("="*80)
        
        if not self.authenticate():
            print("❌ Cannot proceed without authentication")
            return False
        
        # Run all test methods
        self.test_risk_appetite_kri_thresholds()
        self.test_risks_with_appetite_status()
        self.test_heat_map_data_structure()
        self.test_enterprise_support_features()
        self.test_european_number_formatting_data()
        
        # Print final summary
        success = self.print_summary()
        
        if success:
            print("\n🎉 All backend endpoints are ready for heat map restructuring!")
        else:
            print("\n⚠️  Some issues found - please review before proceeding with restructuring")
        
        return success

def main():
    """Main test execution"""
    test_suite = HeatMapRestructuringTest()
    success = test_suite.run_all_tests()
    
    if success:
        print("\n✅ BACKEND VERIFICATION COMPLETE - Ready for Phase C: Heat Map Dashboard Restructuring")
        exit(0)
    else:
        print("\n❌ BACKEND VERIFICATION FAILED - Issues need to be resolved")
        exit(1)

if __name__ == "__main__":
    main()