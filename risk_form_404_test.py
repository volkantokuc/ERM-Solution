#!/usr/bin/env python3
"""
Risk Form Fields and 404 Error Fix Test Suite

This test suite specifically tests the Risk Form fields and 404 error fix that was just implemented.
The user reported a "Server error (404): Not Found" when updating risks, and wanted the following 
fields added back to the risk form.

Test Focus:
1. 404 Error Fix - PUT /api/risks/{risk_id} endpoint
2. Required Risk Form Fields validation and handling
3. Score recalculation with European number formatting
4. Field validation for new required fields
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
BASE_URL = "https://bb77c3c0-3390-4ca2-9b46-b191537626c0.preview.emergentagent.com/api"

class RiskForm404Test:
    """Test suite for Risk Form fields and 404 error fix"""
    
    def __init__(self):
        self.passed = 0
        self.failed = 0
        self.errors = []
        self.token = None
        self.user_id = None
        self.test_risk_id = None
        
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
        print(f"RISK FORM 404 FIX TEST SUMMARY: {self.passed}/{total} tests passed")
        if self.failed > 0:
            print(f"FAILED TESTS:")
            for error in self.errors:
                print(f"  - {error}")
        print(f"{'='*80}")
        
    def authenticate(self):
        """Get authentication token using the provided credentials"""
        try:
            response = requests.post(f"{BASE_URL}/auth/login", json={
                "email": "test@company.com",
                "password": "password123"
            })
            
            if response.status_code == 200:
                data = response.json()
                self.token = data.get("access_token")
                self.user_id = data.get("user", {}).get("id")
                print(f"✅ Authentication successful")
                return True
            else:
                print(f"❌ Authentication failed: {response.status_code} - {response.text}")
                return False
        except Exception as e:
            print(f"❌ Authentication error: {str(e)}")
            return False
    
    def test_create_risk_with_all_fields(self):
        """Test POST /api/risks - Create risk with all required fields"""
        print(f"\n🔍 Testing Risk Creation with All Required Fields...")
        
        headers = {"Authorization": f"Bearer {self.token}"}
        
        # Test data with all the required fields mentioned in the review request
        risk_data = {
            "title": "Test Risk Updated",
            "description": "Updated risk description for comprehensive testing",
            "category": "financial",
            "owner_id": self.user_id,
            "owner_name": "John Doe",
            "owner_email": "john.doe@company.com",
            "likelihood": 15.5,  # European decimal format
            "impact": 1000000,
            "impact_unit": "amount_tl",
            "residual_likelihood": 8.5,  # European decimal format
            "residual_impact": 500000,
            "status": "active",
            "tags": ["financial", "high-priority"],
            # Required Risk Form Fields from review request
            "strategic_goals": "Align with strategic objectives to minimize financial exposure",
            "control_description": "Implement enhanced financial controls and monitoring systems",
            "opportunity_description": "Potential to improve financial reporting and risk awareness",
            "opportunity_impact": 250000,
            "opportunity_likelihood": 25.5,  # European decimal format
            "related_department": "Finance"
        }
        
        try:
            response = requests.post(f"{BASE_URL}/risks", json=risk_data, headers=headers)
            
            self.assert_test(
                response.status_code == 200,
                "POST /api/risks returns 200",
                f"Got {response.status_code}: {response.text}"
            )
            
            if response.status_code == 200:
                risk = response.json()
                self.test_risk_id = risk.get("id")
                
                # Verify all required fields are present and correct
                self.assert_test(
                    risk.get("title") == risk_data["title"],
                    "Risk title field stored correctly"
                )
                
                self.assert_test(
                    risk.get("owner_name") == risk_data["owner_name"],
                    "Risk owner_name field stored correctly"
                )
                
                self.assert_test(
                    risk.get("owner_email") == risk_data["owner_email"],
                    "Risk owner_email field stored correctly"
                )
                
                self.assert_test(
                    risk.get("strategic_goals") == risk_data["strategic_goals"],
                    "Strategic Goals field stored correctly"
                )
                
                self.assert_test(
                    risk.get("control_description") == risk_data["control_description"],
                    "Control Description field stored correctly"
                )
                
                self.assert_test(
                    risk.get("opportunity_description") == risk_data["opportunity_description"],
                    "Opportunity Description field stored correctly"
                )
                
                self.assert_test(
                    risk.get("opportunity_impact") == risk_data["opportunity_impact"],
                    "Opportunity Impact field stored correctly"
                )
                
                self.assert_test(
                    risk.get("opportunity_likelihood") == risk_data["opportunity_likelihood"],
                    "Opportunity Likelihood field stored correctly"
                )
                
                self.assert_test(
                    risk.get("related_department") == risk_data["related_department"],
                    "Related Department field stored correctly"
                )
                
                # Verify score calculation with European decimal format
                expected_inherent_score = risk_data["impact"] * (risk_data["likelihood"] / 100)
                self.assert_test(
                    risk.get("inherent_score") == expected_inherent_score,
                    f"Inherent score calculated correctly ({expected_inherent_score})",
                    f"Expected: {expected_inherent_score}, Got: {risk.get('inherent_score')}"
                )
                
                expected_residual_score = risk_data["residual_impact"] * (risk_data["residual_likelihood"] / 100)
                self.assert_test(
                    risk.get("residual_score") == expected_residual_score,
                    f"Residual score calculated correctly ({expected_residual_score})",
                    f"Expected: {expected_residual_score}, Got: {risk.get('residual_score')}"
                )
                
                print(f"📊 Risk created with ID: {self.test_risk_id}")
                print(f"📊 Inherent Score: {risk.get('inherent_score')}")
                print(f"📊 Residual Score: {risk.get('residual_score')}")
                
        except Exception as e:
            self.assert_test(False, "Risk creation with all fields", f"Exception: {str(e)}")
    
    def test_404_fix_put_endpoint(self):
        """Test PUT /api/risks/{risk_id} - Update existing risk (this was causing 404 before)"""
        print(f"\n🔍 Testing 404 Fix - PUT /api/risks/{{risk_id}} endpoint...")
        
        if not self.test_risk_id:
            self.assert_test(False, "PUT endpoint test", "No test risk available")
            return
        
        headers = {"Authorization": f"Bearer {self.token}"}
        
        # Test data for updating the risk
        update_data = {
            "title": "Test Risk Updated - 404 Fix Verified",
            "description": "Updated risk description to verify 404 fix",
            "likelihood": 20.0,  # Changed from 15.5
            "impact": 1200000,   # Changed from 1000000
            "residual_likelihood": 10.0,  # Changed from 8.5
            "residual_impact": 600000,    # Changed from 500000
            "strategic_goals": "Updated strategic goals to verify field updates",
            "control_description": "Updated control description",
            "opportunity_description": "Updated opportunity description",
            "opportunity_impact": 300000,  # Changed from 250000
            "opportunity_likelihood": 30.0,  # Changed from 25.5
            "related_department": "Finance & Risk Management"  # Updated
        }
        
        try:
            response = requests.put(f"{BASE_URL}/risks/{self.test_risk_id}", json=update_data, headers=headers)
            
            self.assert_test(
                response.status_code == 200,
                "PUT /api/risks/{risk_id} returns 200 (404 error fixed)",
                f"Got {response.status_code}: {response.text}"
            )
            
            if response.status_code == 200:
                updated_risk = response.json()
                
                # Verify all updated fields
                self.assert_test(
                    updated_risk.get("title") == update_data["title"],
                    "Risk title updated correctly"
                )
                
                self.assert_test(
                    updated_risk.get("likelihood") == update_data["likelihood"],
                    "Risk likelihood updated correctly"
                )
                
                self.assert_test(
                    updated_risk.get("impact") == update_data["impact"],
                    "Risk impact updated correctly"
                )
                
                self.assert_test(
                    updated_risk.get("strategic_goals") == update_data["strategic_goals"],
                    "Strategic Goals updated correctly"
                )
                
                self.assert_test(
                    updated_risk.get("control_description") == update_data["control_description"],
                    "Control Description updated correctly"
                )
                
                self.assert_test(
                    updated_risk.get("opportunity_description") == update_data["opportunity_description"],
                    "Opportunity Description updated correctly"
                )
                
                self.assert_test(
                    updated_risk.get("opportunity_impact") == update_data["opportunity_impact"],
                    "Opportunity Impact updated correctly"
                )
                
                self.assert_test(
                    updated_risk.get("opportunity_likelihood") == update_data["opportunity_likelihood"],
                    "Opportunity Likelihood updated correctly"
                )
                
                self.assert_test(
                    updated_risk.get("related_department") == update_data["related_department"],
                    "Related Department updated correctly"
                )
                
                # Verify score recalculation after update
                expected_inherent_score = update_data["impact"] * (update_data["likelihood"] / 100)
                self.assert_test(
                    updated_risk.get("inherent_score") == expected_inherent_score,
                    f"Inherent score recalculated correctly after update ({expected_inherent_score})",
                    f"Expected: {expected_inherent_score}, Got: {updated_risk.get('inherent_score')}"
                )
                
                expected_residual_score = update_data["residual_impact"] * (update_data["residual_likelihood"] / 100)
                self.assert_test(
                    updated_risk.get("residual_score") == expected_residual_score,
                    f"Residual score recalculated correctly after update ({expected_residual_score})",
                    f"Expected: {expected_residual_score}, Got: {updated_risk.get('residual_score')}"
                )
                
                print(f"📊 Risk updated successfully")
                print(f"📊 New Inherent Score: {updated_risk.get('inherent_score')}")
                print(f"📊 New Residual Score: {updated_risk.get('residual_score')}")
                
        except Exception as e:
            self.assert_test(False, "PUT endpoint 404 fix test", f"Exception: {str(e)}")
    
    def test_get_risks_with_all_fields(self):
        """Test GET /api/risks - Verify risks return with all fields"""
        print(f"\n🔍 Testing GET /api/risks - Verify all fields returned...")
        
        headers = {"Authorization": f"Bearer {self.token}"}
        
        try:
            response = requests.get(f"{BASE_URL}/risks", headers=headers)
            
            self.assert_test(
                response.status_code == 200,
                "GET /api/risks returns 200",
                f"Got {response.status_code}: {response.text}"
            )
            
            if response.status_code == 200:
                risks = response.json()
                
                self.assert_test(
                    len(risks) > 0,
                    "GET /api/risks returns risk data"
                )
                
                if self.test_risk_id:
                    # Find our test risk
                    test_risk = next((r for r in risks if r.get("id") == self.test_risk_id), None)
                    
                    if test_risk:
                        # Verify all required fields are present in the response
                        required_fields = [
                            "strategic_goals", "control_description", "opportunity_description",
                            "opportunity_impact", "opportunity_likelihood", "owner_name", "owner_email"
                        ]
                        
                        for field in required_fields:
                            self.assert_test(
                                field in test_risk,
                                f"Field '{field}' present in GET /api/risks response"
                            )
                        
                        print(f"📊 All required fields present in risk list response")
                    else:
                        self.assert_test(False, "Test risk found in list", "Test risk not found in response")
                
        except Exception as e:
            self.assert_test(False, "GET risks with all fields test", f"Exception: {str(e)}")
    
    def test_field_validation(self):
        """Test field validation for new required fields"""
        print(f"\n🔍 Testing Field Validation for Required Fields...")
        
        if not self.test_risk_id:
            self.assert_test(False, "Field validation test", "No test risk available")
            return
        
        headers = {"Authorization": f"Bearer {self.token}"}
        
        # Test opportunity_likelihood validation (must be between 0.1 and 100%)
        print("Testing opportunity_likelihood validation...")
        
        # Test invalid value > 100%
        invalid_data = {"opportunity_likelihood": 150.0}
        response = requests.put(f"{BASE_URL}/risks/{self.test_risk_id}", json=invalid_data, headers=headers)
        self.assert_test(
            response.status_code != 200,
            "Opportunity likelihood > 100% rejected",
            f"Expected validation error, got {response.status_code}"
        )
        
        # Test invalid value < 0.1%
        invalid_data = {"opportunity_likelihood": 0.05}
        response = requests.put(f"{BASE_URL}/risks/{self.test_risk_id}", json=invalid_data, headers=headers)
        self.assert_test(
            response.status_code != 200,
            "Opportunity likelihood < 0.1% rejected",
            f"Expected validation error, got {response.status_code}"
        )
        
        # Test opportunity_impact validation (must be >= 0)
        print("Testing opportunity_impact validation...")
        
        invalid_data = {"opportunity_impact": -1000}
        response = requests.put(f"{BASE_URL}/risks/{self.test_risk_id}", json=invalid_data, headers=headers)
        self.assert_test(
            response.status_code != 200,
            "Negative opportunity impact rejected",
            f"Expected validation error, got {response.status_code}"
        )
        
        # Test valid values
        valid_data = {
            "opportunity_likelihood": 45.5,
            "opportunity_impact": 150000
        }
        response = requests.put(f"{BASE_URL}/risks/{self.test_risk_id}", json=valid_data, headers=headers)
        self.assert_test(
            response.status_code == 200,
            "Valid opportunity values accepted",
            f"Expected 200, got {response.status_code}: {response.text}"
        )
        
        print(f"📊 Field validation tests completed")
    
    def test_european_number_formatting(self):
        """Test European number formatting compatibility"""
        print(f"\n🔍 Testing European Number Formatting Compatibility...")
        
        headers = {"Authorization": f"Bearer {self.token}"}
        
        # Test with European decimal format numbers
        european_risk_data = {
            "title": "European Format Test Risk",
            "description": "Testing European decimal format compatibility",
            "category": "operational",
            "owner_id": self.user_id,
            "owner_name": "European Test User",
            "owner_email": "european.test@company.com",
            "likelihood": 12.75,  # European decimal
            "impact": 850000.50,  # European decimal
            "impact_unit": "amount_eur",
            "residual_likelihood": 7.25,  # European decimal
            "residual_impact": 425000.25,  # European decimal
            "opportunity_likelihood": 18.33,  # European decimal
            "opportunity_impact": 125000.75,  # European decimal
            "strategic_goals": "European formatting test",
            "control_description": "Testing decimal compatibility",
            "opportunity_description": "European number format opportunity",
            "related_department": "European Operations"
        }
        
        try:
            response = requests.post(f"{BASE_URL}/risks", json=european_risk_data, headers=headers)
            
            self.assert_test(
                response.status_code == 200,
                "European decimal format numbers accepted",
                f"Got {response.status_code}: {response.text}"
            )
            
            if response.status_code == 200:
                risk = response.json()
                european_risk_id = risk.get("id")
                
                # Verify calculations work with European decimals
                expected_inherent = european_risk_data["impact"] * (european_risk_data["likelihood"] / 100)
                self.assert_test(
                    abs(risk.get("inherent_score", 0) - expected_inherent) < 0.01,
                    f"European decimal calculation correct for inherent score",
                    f"Expected: {expected_inherent}, Got: {risk.get('inherent_score')}"
                )
                
                expected_residual = european_risk_data["residual_impact"] * (european_risk_data["residual_likelihood"] / 100)
                self.assert_test(
                    abs(risk.get("residual_score", 0) - expected_residual) < 0.01,
                    f"European decimal calculation correct for residual score",
                    f"Expected: {expected_residual}, Got: {risk.get('residual_score')}"
                )
                
                print(f"📊 European format risk created with ID: {european_risk_id}")
                print(f"📊 Inherent Score: {risk.get('inherent_score')}")
                print(f"📊 Residual Score: {risk.get('residual_score')}")
                
                # Clean up
                if european_risk_id:
                    requests.delete(f"{BASE_URL}/risks/{european_risk_id}", headers=headers)
                
        except Exception as e:
            self.assert_test(False, "European number formatting test", f"Exception: {str(e)}")
    
    def test_delete_risk(self):
        """Test DELETE /api/risks/{risk_id} - Test risk deletion"""
        print(f"\n🔍 Testing DELETE /api/risks/{{risk_id}} - Risk deletion...")
        
        if not self.test_risk_id:
            self.assert_test(False, "Risk deletion test", "No test risk available")
            return
        
        headers = {"Authorization": f"Bearer {self.token}"}
        
        try:
            response = requests.delete(f"{BASE_URL}/risks/{self.test_risk_id}", headers=headers)
            
            self.assert_test(
                response.status_code == 200,
                "DELETE /api/risks/{risk_id} returns 200",
                f"Got {response.status_code}: {response.text}"
            )
            
            if response.status_code == 200:
                result = response.json()
                self.assert_test(
                    "message" in result,
                    "Delete response contains success message"
                )
                
                # Verify risk is actually deleted
                get_response = requests.get(f"{BASE_URL}/risks/{self.test_risk_id}", headers=headers)
                self.assert_test(
                    get_response.status_code == 404,
                    "Deleted risk returns 404 when accessed",
                    f"Expected 404, got {get_response.status_code}"
                )
                
                print(f"📊 Risk {self.test_risk_id} deleted successfully")
                
        except Exception as e:
            self.assert_test(False, "Risk deletion test", f"Exception: {str(e)}")
    
    def run_all_tests(self):
        """Run all Risk Form 404 fix tests"""
        print("🚀 Starting Risk Form Fields and 404 Error Fix Tests")
        print(f"Backend URL: {BASE_URL}")
        print(f"Login: test@company.com / password123")
        
        if not self.authenticate():
            print("❌ Cannot proceed without authentication")
            return False
        
        # Run all tests in sequence
        self.test_create_risk_with_all_fields()
        self.test_404_fix_put_endpoint()
        self.test_get_risks_with_all_fields()
        self.test_field_validation()
        self.test_european_number_formatting()
        self.test_delete_risk()
        
        self.print_summary()
        
        return self.failed == 0

def main():
    """Main test execution"""
    test_suite = RiskForm404Test()
    success = test_suite.run_all_tests()
    
    if success:
        print("\n🎉 All tests passed! Risk Form fields and 404 error fix are working correctly.")
    else:
        print(f"\n⚠️ {test_suite.failed} test(s) failed. Please review the issues above.")
    
    return success

if __name__ == "__main__":
    main()