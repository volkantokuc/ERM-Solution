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

class ValidationFixTest:
    """Test suite for Risk Form Validation Error Fix"""
    
    def __init__(self):
        self.passed = 0
        self.failed = 0
        self.errors = []
        self.token = None
        self.user_id = None
        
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
        print(f"\n{'='*60}")
        print(f"VALIDATION FIX TEST SUMMARY: {self.passed}/{total} tests passed")
        if self.failed > 0:
            print(f"FAILED TESTS:")
            for error in self.errors:
                print(f"  - {error}")
        print(f"{'='*60}")
        
    def authenticate(self):
        """Get authentication token"""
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
                print(f"❌ Authentication failed: {response.status_code}")
                return False
        except Exception as e:
            print(f"❌ Authentication error: {str(e)}")
            return False
    
    def test_valid_risk_creation(self):
        """Test 1: Valid Risk Creation - Test with all required fields properly populated"""
        print(f"\n🔍 Test 1: Valid Risk Creation with All Required Fields...")
        
        headers = {"Authorization": f"Bearer {self.token}"}
        
        # Complete risk data with all required fields including owner_id
        risk_data = {
            # Basic required fields
            "title": "Test Risk - Validation Fix",
            "description": "Testing the validation error fix for risk creation",
            "category": "operational",
            
            # Owner fields (including the fixed owner_id field)
            "owner_id": self.user_id,  # This was the missing field that caused the validation error
            "owner_name": "Test User",
            "owner_email": "test@company.com",
            
            # Risk calculation fields
            "likelihood": 25.0,
            "impact": 50000.0,
            "impact_unit": "amount",
            
            # New required strategic fields
            "strategic_goals": "Improve operational efficiency and reduce costs",
            "control_description": "Monthly monitoring and quarterly reviews implemented",
            "opportunity_description": "Process optimization could lead to cost savings",
            
            # New numeric fields
            "opportunity_impact": 15000.0,
            "opportunity_likelihood": 20.0,
            
            # Optional fields
            "tags": ["test", "validation", "fix"],
            "related_department": "Information Technology"
        }
        
        try:
            response = requests.post(f"{BASE_URL}/risks", headers=headers, json=risk_data)
            
            self.assert_test(
                response.status_code == 200,
                "Risk creation with all required fields succeeds",
                f"Got {response.status_code}: {response.text}"
            )
            
            if response.status_code == 200:
                risk = response.json()
                
                # Verify all required fields are present in response
                self.assert_test(
                    risk.get("owner_id") == self.user_id,
                    "owner_id field is properly stored and returned"
                )
                
                self.assert_test(
                    risk.get("owner_name") == "Test User",
                    "owner_name field is properly stored and returned"
                )
                
                self.assert_test(
                    risk.get("owner_email") == "test@company.com",
                    "owner_email field is properly stored and returned"
                )
                
                # Verify score calculation works correctly
                expected_score = 50000.0 * (25.0 / 100)  # impact * (likelihood/100)
                self.assert_test(
                    risk.get("inherent_score") == expected_score,
                    f"Risk score calculation is correct (expected: {expected_score})",
                    f"Got score: {risk.get('inherent_score')}"
                )
                
                # Verify strategic fields are stored
                self.assert_test(
                    risk.get("strategic_goals") == risk_data["strategic_goals"],
                    "strategic_goals field is properly stored"
                )
                
                self.assert_test(
                    risk.get("control_description") == risk_data["control_description"],
                    "control_description field is properly stored"
                )
                
                self.assert_test(
                    risk.get("opportunity_description") == risk_data["opportunity_description"],
                    "opportunity_description field is properly stored"
                )
                
                # Store risk ID for cleanup
                self.created_risk_id = risk.get("id")
                
                print(f"✅ Risk created successfully with ID: {self.created_risk_id}")
                
        except Exception as e:
            self.assert_test(False, "Valid risk creation test", f"Exception: {str(e)}")
    
    def test_missing_owner_id_field(self):
        """Test 2: Missing owner_id Field - Test validation error for missing owner_id"""
        print(f"\n🔍 Test 2: Missing owner_id Field Validation...")
        
        headers = {"Authorization": f"Bearer {self.token}"}
        
        # Risk data missing the owner_id field (the original issue)
        risk_data = {
            "title": "Test Risk - Missing owner_id",
            "description": "Testing validation when owner_id is missing",
            "category": "operational",
            # "owner_id": self.user_id,  # MISSING - this should cause validation error
            "owner_name": "Test User",
            "owner_email": "test@company.com",
            "likelihood": 25.0,
            "impact": 50000.0,
            "impact_unit": "amount",
            "strategic_goals": "Test goals",
            "control_description": "Test controls",
            "opportunity_description": "Test opportunities",
            "opportunity_impact": 15000.0,
            "opportunity_likelihood": 20.0
        }
        
        try:
            response = requests.post(f"{BASE_URL}/risks", headers=headers, json=risk_data)
            
            self.assert_test(
                response.status_code == 422,  # Validation error
                "Missing owner_id field returns validation error (422)",
                f"Got {response.status_code}: {response.text}"
            )
            
            if response.status_code == 422:
                error_data = response.json()
                
                # Check that error message mentions owner_id field specifically
                error_text = str(error_data).lower()
                self.assert_test(
                    "owner_id" in error_text,
                    "Error message specifically mentions missing owner_id field",
                    f"Error response: {error_data}"
                )
                
                # Verify it's not showing "[object Object]" error
                self.assert_test(
                    "[object object]" not in str(error_data).lower(),
                    "Error message is not showing '[object Object]'",
                    f"Error response: {error_data}"
                )
                
        except Exception as e:
            self.assert_test(False, "Missing owner_id validation test", f"Exception: {str(e)}")
    
    def test_missing_required_fields(self):
        """Test 3: Missing Required Fields - Test validation for other missing required fields"""
        print(f"\n🔍 Test 3: Missing Required Fields Validation...")
        
        headers = {"Authorization": f"Bearer {self.token}"}
        
        # Test missing title
        risk_data_no_title = {
            # "title": "Test Risk",  # MISSING
            "description": "Testing validation",
            "category": "operational",
            "owner_id": self.user_id,
            "owner_name": "Test User",
            "owner_email": "test@company.com",
            "likelihood": 25.0,
            "impact": 50000.0
        }
        
        try:
            response = requests.post(f"{BASE_URL}/risks", headers=headers, json=risk_data_no_title)
            
            self.assert_test(
                response.status_code == 422,
                "Missing title field returns validation error",
                f"Got {response.status_code}: {response.text}"
            )
            
        except Exception as e:
            self.assert_test(False, "Missing title validation test", f"Exception: {str(e)}")
        
        # Test missing owner_name (required field)
        risk_data_no_owner_name = {
            "title": "Test Risk",
            "description": "Testing validation",
            "category": "operational",
            "owner_id": self.user_id,
            # "owner_name": "Test User",  # MISSING
            "owner_email": "test@company.com",
            "likelihood": 25.0,
            "impact": 50000.0
        }
        
        try:
            response = requests.post(f"{BASE_URL}/risks", headers=headers, json=risk_data_no_owner_name)
            
            self.assert_test(
                response.status_code == 422,
                "Missing owner_name field returns validation error",
                f"Got {response.status_code}: {response.text}"
            )
            
        except Exception as e:
            self.assert_test(False, "Missing owner_name validation test", f"Exception: {str(e)}")
    
    def test_invalid_numeric_values(self):
        """Test 4: Invalid Data - Test validation with invalid numeric values"""
        print(f"\n🔍 Test 4: Invalid Numeric Values Validation...")
        
        headers = {"Authorization": f"Bearer {self.token}"}
        
        # Test invalid likelihood (over 100%)
        risk_data_invalid_likelihood = {
            "title": "Test Risk - Invalid Likelihood",
            "description": "Testing validation",
            "category": "operational",
            "owner_id": self.user_id,
            "owner_name": "Test User",
            "owner_email": "test@company.com",
            "likelihood": 150.0,  # INVALID - over 100%
            "impact": 50000.0,
            "strategic_goals": "Test goals",
            "control_description": "Test controls",
            "opportunity_description": "Test opportunities",
            "opportunity_impact": 15000.0,
            "opportunity_likelihood": 20.0
        }
        
        try:
            response = requests.post(f"{BASE_URL}/risks", headers=headers, json=risk_data_invalid_likelihood)
            
            self.assert_test(
                response.status_code == 422,
                "Invalid likelihood (>100%) returns validation error",
                f"Got {response.status_code}: {response.text}"
            )
            
        except Exception as e:
            self.assert_test(False, "Invalid likelihood validation test", f"Exception: {str(e)}")
        
        # Test invalid opportunity_impact (negative)
        risk_data_invalid_opportunity = {
            "title": "Test Risk - Invalid Opportunity",
            "description": "Testing validation",
            "category": "operational",
            "owner_id": self.user_id,
            "owner_name": "Test User",
            "owner_email": "test@company.com",
            "likelihood": 25.0,
            "impact": 50000.0,
            "strategic_goals": "Test goals",
            "control_description": "Test controls",
            "opportunity_description": "Test opportunities",
            "opportunity_impact": -5000.0,  # INVALID - negative
            "opportunity_likelihood": 20.0
        }
        
        try:
            response = requests.post(f"{BASE_URL}/risks", headers=headers, json=risk_data_invalid_opportunity)
            
            self.assert_test(
                response.status_code == 422,
                "Invalid opportunity_impact (negative) returns validation error",
                f"Got {response.status_code}: {response.text}"
            )
            
        except Exception as e:
            self.assert_test(False, "Invalid opportunity_impact validation test", f"Exception: {str(e)}")
    
    def test_complete_crud_operations(self):
        """Test 5: Complete CRUD - Create, read, update, and verify the risk"""
        print(f"\n🔍 Test 5: Complete CRUD Operations...")
        
        headers = {"Authorization": f"Bearer {self.token}"}
        
        # Step 1: Create a risk (already tested above, but let's create another one)
        risk_data = {
            "title": "CRUD Test Risk",
            "description": "Testing complete CRUD operations",
            "category": "financial",
            "owner_id": self.user_id,
            "owner_name": "Test User",
            "owner_email": "test@company.com",
            "likelihood": 30.0,
            "impact": 75000.0,
            "impact_unit": "amount",
            "strategic_goals": "Improve financial controls",
            "control_description": "Enhanced monitoring procedures",
            "opportunity_description": "Better financial oversight",
            "opportunity_impact": 25000.0,
            "opportunity_likelihood": 15.0,
            "related_department": "Finance"
        }
        
        try:
            # CREATE
            response = requests.post(f"{BASE_URL}/risks", headers=headers, json=risk_data)
            self.assert_test(
                response.status_code == 200,
                "CRUD - Risk creation succeeds",
                f"Got {response.status_code}: {response.text}"
            )
            
            if response.status_code != 200:
                return
                
            created_risk = response.json()
            risk_id = created_risk["id"]
            
            # READ (via list endpoint since individual GET doesn't exist)
            response = requests.get(f"{BASE_URL}/risks", headers=headers)
            self.assert_test(
                response.status_code == 200,
                "CRUD - Risk list retrieval succeeds",
                f"Got {response.status_code}: {response.text}"
            )
            
            if response.status_code == 200:
                risks = response.json()
                retrieved_risk = next((r for r in risks if r["id"] == risk_id), None)
                self.assert_test(
                    retrieved_risk is not None,
                    "CRUD - Created risk found in list"
                )
                
                if retrieved_risk:
                    self.assert_test(
                        retrieved_risk["title"] == risk_data["title"],
                        "CRUD - Retrieved risk has correct title"
                    )
                    
                    self.assert_test(
                        retrieved_risk["owner_id"] == self.user_id,
                        "CRUD - Retrieved risk has correct owner_id"
                    )
            
            # UPDATE
            update_data = {
                "title": "Updated CRUD Test Risk",
                "likelihood": 40.0,
                "strategic_goals": "Updated strategic goals"
            }
            
            response = requests.put(f"{BASE_URL}/risks/{risk_id}", headers=headers, json=update_data)
            self.assert_test(
                response.status_code == 200,
                "CRUD - Risk update succeeds",
                f"Got {response.status_code}: {response.text}"
            )
            
            if response.status_code == 200:
                updated_risk = response.json()
                self.assert_test(
                    updated_risk["title"] == update_data["title"],
                    "CRUD - Updated risk has new title"
                )
                
                self.assert_test(
                    updated_risk["likelihood"] == update_data["likelihood"],
                    "CRUD - Updated risk has new likelihood"
                )
                
                # Verify score recalculation
                expected_score = 75000.0 * (40.0 / 100)
                self.assert_test(
                    updated_risk["inherent_score"] == expected_score,
                    f"CRUD - Risk score recalculated correctly after update (expected: {expected_score})"
                )
            
            # VERIFY in list again
            response = requests.get(f"{BASE_URL}/risks", headers=headers)
            self.assert_test(
                response.status_code == 200,
                "CRUD - Risk list retrieval after update succeeds"
            )
            
            if response.status_code == 200:
                risks = response.json()
                our_risk = next((r for r in risks if r["id"] == risk_id), None)
                self.assert_test(
                    our_risk is not None,
                    "CRUD - Updated risk appears in risk list"
                )
                
                if our_risk:
                    self.assert_test(
                        our_risk["title"] == "Updated CRUD Test Risk",
                        "CRUD - Risk in list has updated title"
                    )
            
            # Clean up
            self.crud_risk_id = risk_id
            
        except Exception as e:
            self.assert_test(False, "Complete CRUD operations test", f"Exception: {str(e)}")
    
    def test_error_message_format(self):
        """Test 6: Error Handling - Verify that validation errors show proper field-specific messages"""
        print(f"\n🔍 Test 6: Error Message Format Validation...")
        
        headers = {"Authorization": f"Bearer {self.token}"}
        
        # Send completely invalid data to test error message format
        invalid_data = {
            "title": "",  # Empty title
            "description": "",  # Empty description
            "category": "invalid_category",  # Invalid category
            # Missing owner_id, owner_name, owner_email
            "likelihood": -5.0,  # Invalid likelihood
            "impact": -1000.0,  # Invalid impact
            # Missing required strategic fields
        }
        
        try:
            response = requests.post(f"{BASE_URL}/risks", headers=headers, json=invalid_data)
            
            self.assert_test(
                response.status_code == 422,
                "Invalid data returns 422 validation error",
                f"Got {response.status_code}: {response.text}"
            )
            
            if response.status_code == 422:
                error_data = response.json()
                error_text = str(error_data).lower()
                
                # Verify no "[object Object]" errors
                self.assert_test(
                    "[object object]" not in error_text,
                    "Error response does not contain '[object Object]'",
                    f"Error response: {error_data}"
                )
                
                # Verify error response is structured (has 'detail' field for FastAPI)
                self.assert_test(
                    isinstance(error_data, dict),
                    "Error response is properly structured as JSON object"
                )
                
                # Check for specific field mentions in error
                if "detail" in error_data:
                    detail_text = str(error_data["detail"]).lower()
                    
                    # Should mention specific field names
                    field_mentions = any(field in detail_text for field in ["title", "owner_id", "likelihood", "impact"])
                    self.assert_test(
                        field_mentions,
                        "Error details mention specific field names",
                        f"Error details: {error_data['detail']}"
                    )
                
        except Exception as e:
            self.assert_test(False, "Error message format test", f"Exception: {str(e)}")
    
    def cleanup_test_data(self):
        """Clean up any test data created during tests"""
        print(f"\n🧹 Cleaning up test data...")
        
        headers = {"Authorization": f"Bearer {self.token}"}
        
        # Clean up created risks
        for risk_id in [getattr(self, 'created_risk_id', None), getattr(self, 'crud_risk_id', None)]:
            if risk_id:
                try:
                    response = requests.delete(f"{BASE_URL}/risks/{risk_id}", headers=headers)
                    if response.status_code == 200:
                        print(f"✅ Cleaned up risk {risk_id}")
                    else:
                        print(f"⚠️ Could not clean up risk {risk_id}: {response.status_code}")
                except Exception as e:
                    print(f"⚠️ Error cleaning up risk {risk_id}: {str(e)}")
    
    def run_all_tests(self):
        """Run all validation fix tests"""
        print("🚀 Starting Risk Form Validation Error Fix Tests")
        print(f"Backend URL: {BASE_URL}")
        print("=" * 60)
        
        if not self.authenticate():
            print("❌ Cannot proceed without authentication")
            return False
        
        # Run all test scenarios
        self.test_valid_risk_creation()
        self.test_missing_owner_id_field()
        self.test_missing_required_fields()
        self.test_invalid_numeric_values()
        self.test_complete_crud_operations()
        self.test_error_message_format()
        
        # Clean up test data
        self.cleanup_test_data()
        
        # Print summary
        self.print_summary()
        
        return self.failed == 0

if __name__ == "__main__":
    test_suite = ValidationFixTest()
    success = test_suite.run_all_tests()
    
    if success:
        print("\n🎉 All validation fix tests passed!")
        exit(0)
    else:
        print(f"\n💥 {test_suite.failed} test(s) failed!")
        exit(1)