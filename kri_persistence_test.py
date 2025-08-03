#!/usr/bin/env python3
"""
KRI Persistence Testing for Risk Appetite Page
Tests the KRI persistence functionality to verify that:
1. KRI Thresholds Backend API returns proper KRI configuration data
2. KRI Update Backend API properly saves updated KRI configurations and persists them
3. KRI by Category Backend API returns consistent KRI data structure
4. Data Persistence Verification between endpoints
5. KRI Data Structure Consistency
"""

import requests
import json
import time
from datetime import datetime
import logging

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Base URL from frontend/.env
BASE_URL = "https://d6b9f6b2-42cd-4353-8bf6-2b56e9ffaafc.preview.emergentagent.com/api"

class KRIPersistenceTest:
    """Test suite for KRI Persistence functionality on Risk Appetite page"""
    
    def __init__(self):
        self.passed = 0
        self.failed = 0
        self.errors = []
        self.token = None
        self.original_config = None  # Store original config to restore later
        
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
        print(f"KRI PERSISTENCE TEST SUMMARY: {self.passed}/{total} tests passed")
        if self.failed > 0:
            print(f"FAILED TESTS:")
            for error in self.errors:
                print(f"  - {error}")
        print(f"{'='*80}")
        
    def authenticate(self):
        """Get authentication token"""
        try:
            # Try to register a test user first
            register_response = requests.post(f"{BASE_URL}/auth/register", json={
                "email": "kri_test@company.com",
                "password": "password123",
                "full_name": "KRI Test User",
                "role": "admin"
            })
            
            # Login to get token
            response = requests.post(f"{BASE_URL}/auth/login", json={
                "email": "kri_test@company.com",
                "password": "password123"
            })
            
            if response.status_code == 200:
                data = response.json()
                self.token = data.get("access_token")
                print(f"✅ Authentication successful")
                return True
            else:
                print(f"❌ Authentication failed: {response.status_code} - {response.text}")
                return False
                
        except Exception as e:
            print(f"❌ Authentication error: {str(e)}")
            return False
    
    def get_headers(self):
        """Get headers with authentication token"""
        return {"Authorization": f"Bearer {self.token}"}
    
    def test_1_kri_thresholds_get_api(self):
        """Test 1: GET /api/risk-appetite/kri-thresholds endpoint returns proper KRI configuration data"""
        print(f"\n🔍 Test 1: Testing KRI Thresholds GET API...")
        
        try:
            headers = self.get_headers()
            response = requests.get(f"{BASE_URL}/risk-appetite/kri-thresholds", headers=headers)
            
            self.assert_test(
                response.status_code == 200,
                "KRI Thresholds GET endpoint returns 200",
                f"Got status {response.status_code}: {response.text}"
            )
            
            if response.status_code == 200:
                data = response.json()
                
                # Store original config for restoration later
                self.original_config = data.copy()
                
                # Test response structure
                self.assert_test(
                    "kri_thresholds" in data,
                    "Response contains kri_thresholds key"
                )
                
                kri_thresholds = data.get("kri_thresholds", {})
                
                # Test all required categories exist
                required_categories = ["financial", "operational", "market", "compliance_reputational", "external"]
                for category in required_categories:
                    self.assert_test(
                        category in kri_thresholds,
                        f"Category '{category}' exists in kri_thresholds"
                    )
                    
                    if category in kri_thresholds:
                        category_data = kri_thresholds[category]
                        
                        # Test required fields in each category
                        self.assert_test(
                            "statement" in category_data,
                            f"Category '{category}' has statement field"
                        )
                        
                        self.assert_test(
                            "score_thresholds" in category_data,
                            f"Category '{category}' has score_thresholds field"
                        )
                        
                        self.assert_test(
                            "kris" in category_data,
                            f"Category '{category}' has kris array field"
                        )
                        
                        # Test KRI structure
                        if "kris" in category_data:
                            for kri in category_data["kris"]:
                                required_kri_fields = ["id", "name", "description", "unit", "logic", "reference", "in_tolerance", "out_of_tolerance"]
                                for field in required_kri_fields:
                                    self.assert_test(
                                        field in kri,
                                        f"KRI '{kri.get('name', 'unknown')}' in '{category}' has '{field}' field"
                                    )
                
                print(f"✅ Test 1 completed: KRI Thresholds GET API structure verified")
                return True
            else:
                return False
                
        except Exception as e:
            self.assert_test(False, "KRI Thresholds GET API test", f"Exception: {str(e)}")
            return False
    
    def test_2_kri_thresholds_update_api(self):
        """Test 2: PUT /api/risk-appetite/kri-thresholds endpoint properly saves updated KRI configurations"""
        print(f"\n🔍 Test 2: Testing KRI Thresholds UPDATE API...")
        
        try:
            headers = self.get_headers()
            
            # First get current config
            get_response = requests.get(f"{BASE_URL}/risk-appetite/kri-thresholds", headers=headers)
            if get_response.status_code != 200:
                self.assert_test(False, "Get current config for update test", "Failed to get current config")
                return False
            
            current_data = get_response.json()
            updated_config = current_data["kri_thresholds"].copy()
            
            # Modify the financial category KRI for testing
            if "financial" in updated_config and "kris" in updated_config["financial"]:
                for kri in updated_config["financial"]["kris"]:
                    if kri.get("name") == "EBITDA":
                        # Update EBITDA KRI values for testing
                        kri["reference"] = 150000  # Changed from 100000
                        kri["in_tolerance"] = 250000  # Changed from 200000
                        kri["out_of_tolerance"] = 350000  # Changed from 300000
                        kri["description"] = "Updated EBITDA for persistence test"
                        break
            
            # Also add a test statement modification
            if "financial" in updated_config:
                updated_config["financial"]["statement"] = "Updated financial risk appetite statement for persistence testing."
            
            # Send PUT request to update
            put_response = requests.put(
                f"{BASE_URL}/risk-appetite/kri-thresholds", 
                headers=headers,
                json=updated_config
            )
            
            self.assert_test(
                put_response.status_code == 200,
                "KRI Thresholds PUT endpoint returns 200",
                f"Got status {put_response.status_code}: {put_response.text}"
            )
            
            if put_response.status_code == 200:
                put_data = put_response.json()
                
                # Test response structure
                self.assert_test(
                    "message" in put_data,
                    "PUT response contains success message"
                )
                
                self.assert_test(
                    "updated_categories" in put_data,
                    "PUT response contains updated_categories"
                )
                
                # Verify the update was saved by getting the data again
                verify_response = requests.get(f"{BASE_URL}/risk-appetite/kri-thresholds", headers=headers)
                
                self.assert_test(
                    verify_response.status_code == 200,
                    "Verification GET after PUT returns 200"
                )
                
                if verify_response.status_code == 200:
                    verify_data = verify_response.json()
                    verify_config = verify_data["kri_thresholds"]
                    
                    # Check if our updates were persisted
                    if "financial" in verify_config and "kris" in verify_config["financial"]:
                        ebitda_found = False
                        for kri in verify_config["financial"]["kris"]:
                            if kri.get("name") == "EBITDA":
                                ebitda_found = True
                                self.assert_test(
                                    kri.get("reference") == 150000,
                                    "EBITDA reference value persisted correctly",
                                    f"Expected 150000, got {kri.get('reference')}"
                                )
                                
                                self.assert_test(
                                    kri.get("in_tolerance") == 250000,
                                    "EBITDA in_tolerance value persisted correctly",
                                    f"Expected 250000, got {kri.get('in_tolerance')}"
                                )
                                
                                self.assert_test(
                                    kri.get("out_of_tolerance") == 350000,
                                    "EBITDA out_of_tolerance value persisted correctly",
                                    f"Expected 350000, got {kri.get('out_of_tolerance')}"
                                )
                                
                                self.assert_test(
                                    kri.get("description") == "Updated EBITDA for persistence test",
                                    "EBITDA description persisted correctly"
                                )
                                break
                        
                        self.assert_test(ebitda_found, "EBITDA KRI found in persisted data")
                    
                    # Check statement update
                    if "financial" in verify_config:
                        self.assert_test(
                            verify_config["financial"].get("statement") == "Updated financial risk appetite statement for persistence testing.",
                            "Financial statement persisted correctly"
                        )
                
                print(f"✅ Test 2 completed: KRI Thresholds UPDATE API persistence verified")
                return True
            else:
                return False
                
        except Exception as e:
            self.assert_test(False, "KRI Thresholds UPDATE API test", f"Exception: {str(e)}")
            return False
    
    def test_3_kri_by_category_api(self):
        """Test 3: GET /api/kris/by-category/{category} endpoint returns consistent KRI data structure"""
        print(f"\n🔍 Test 3: Testing KRI by Category API...")
        
        try:
            headers = self.get_headers()
            
            # Test each category
            categories = ["financial", "operational", "market", "compliance_reputational", "external"]
            
            for category in categories:
                response = requests.get(f"{BASE_URL}/kris/by-category/{category}", headers=headers)
                
                self.assert_test(
                    response.status_code == 200,
                    f"KRI by category '{category}' returns 200",
                    f"Got status {response.status_code}: {response.text}"
                )
                
                if response.status_code == 200:
                    data = response.json()
                    
                    # Test response structure
                    self.assert_test(
                        "kris" in data,
                        f"Category '{category}' response contains kris array"
                    )
                    
                    if "kris" in data:
                        kris = data["kris"]
                        
                        # Test each KRI structure
                        for kri in kris:
                            required_fields = ["id", "name", "description", "unit", "logic", "reference", "in_tolerance", "out_of_tolerance", "category"]
                            for field in required_fields:
                                self.assert_test(
                                    field in kri,
                                    f"KRI '{kri.get('name', 'unknown')}' in category '{category}' has '{field}' field"
                                )
                            
                            # Verify category field matches requested category
                            self.assert_test(
                                kri.get("category") == category,
                                f"KRI '{kri.get('name', 'unknown')}' has correct category field"
                            )
            
            print(f"✅ Test 3 completed: KRI by Category API structure verified")
            return True
                
        except Exception as e:
            self.assert_test(False, "KRI by Category API test", f"Exception: {str(e)}")
            return False
    
    def test_4_data_persistence_verification(self):
        """Test 4: Verify data persistence between GET /api/risk-appetite/kri-thresholds and GET /api/kris/by-category/{category}"""
        print(f"\n🔍 Test 4: Testing Data Persistence Verification between endpoints...")
        
        try:
            headers = self.get_headers()
            
            # Get data from risk-appetite endpoint
            appetite_response = requests.get(f"{BASE_URL}/risk-appetite/kri-thresholds", headers=headers)
            
            self.assert_test(
                appetite_response.status_code == 200,
                "Risk appetite endpoint accessible for persistence test"
            )
            
            if appetite_response.status_code != 200:
                return False
            
            appetite_data = appetite_response.json()
            appetite_thresholds = appetite_data["kri_thresholds"]
            
            # Compare with kris/by-category endpoint for each category
            categories = ["financial", "operational", "market", "compliance_reputational", "external"]
            
            for category in categories:
                category_response = requests.get(f"{BASE_URL}/kris/by-category/{category}", headers=headers)
                
                self.assert_test(
                    category_response.status_code == 200,
                    f"Category '{category}' endpoint accessible for persistence test"
                )
                
                if category_response.status_code == 200:
                    category_data = category_response.json()
                    category_kris = category_data["kris"]
                    
                    # Get corresponding data from appetite endpoint
                    if category in appetite_thresholds and "kris" in appetite_thresholds[category]:
                        appetite_kris = appetite_thresholds[category]["kris"]
                        
                        # Compare KRI counts
                        self.assert_test(
                            len(category_kris) == len(appetite_kris),
                            f"Category '{category}' has same KRI count in both endpoints",
                            f"Category endpoint: {len(category_kris)}, Appetite endpoint: {len(appetite_kris)}"
                        )
                        
                        # Compare each KRI
                        for appetite_kri in appetite_kris:
                            kri_id = appetite_kri.get("id")
                            
                            # Find matching KRI in category endpoint
                            matching_kri = None
                            for cat_kri in category_kris:
                                if cat_kri.get("id") == kri_id:
                                    matching_kri = cat_kri
                                    break
                            
                            self.assert_test(
                                matching_kri is not None,
                                f"KRI '{kri_id}' found in both endpoints for category '{category}'"
                            )
                            
                            if matching_kri:
                                # Compare key fields
                                comparison_fields = ["name", "description", "unit", "logic", "reference", "in_tolerance", "out_of_tolerance"]
                                for field in comparison_fields:
                                    self.assert_test(
                                        appetite_kri.get(field) == matching_kri.get(field),
                                        f"KRI '{kri_id}' field '{field}' matches between endpoints",
                                        f"Appetite: {appetite_kri.get(field)}, Category: {matching_kri.get(field)}"
                                    )
            
            print(f"✅ Test 4 completed: Data persistence verification between endpoints")
            return True
                
        except Exception as e:
            self.assert_test(False, "Data persistence verification test", f"Exception: {str(e)}")
            return False
    
    def test_5_kri_data_structure_consistency(self):
        """Test 5: Verify KRI data structure consistency with all required fields"""
        print(f"\n🔍 Test 5: Testing KRI Data Structure Consistency...")
        
        try:
            headers = self.get_headers()
            
            # Get data from risk-appetite endpoint
            response = requests.get(f"{BASE_URL}/risk-appetite/kri-thresholds", headers=headers)
            
            self.assert_test(
                response.status_code == 200,
                "Risk appetite endpoint accessible for structure test"
            )
            
            if response.status_code != 200:
                return False
            
            data = response.json()
            kri_thresholds = data["kri_thresholds"]
            
            # Define expected KRI structure
            required_kri_fields = ["id", "name", "description", "unit", "logic", "reference", "in_tolerance", "out_of_tolerance"]
            
            total_kris_tested = 0
            
            for category, category_data in kri_thresholds.items():
                if "kris" in category_data:
                    for kri in category_data["kris"]:
                        total_kris_tested += 1
                        kri_name = kri.get("name", "unknown")
                        
                        # Test all required fields exist
                        for field in required_kri_fields:
                            self.assert_test(
                                field in kri,
                                f"KRI '{kri_name}' has required field '{field}'"
                            )
                        
                        # Test field types and values
                        if "id" in kri:
                            self.assert_test(
                                isinstance(kri["id"], str) and len(kri["id"]) > 0,
                                f"KRI '{kri_name}' has valid id (non-empty string)"
                            )
                        
                        if "name" in kri:
                            self.assert_test(
                                isinstance(kri["name"], str) and len(kri["name"]) > 0,
                                f"KRI '{kri_name}' has valid name (non-empty string)"
                            )
                        
                        if "description" in kri:
                            self.assert_test(
                                isinstance(kri["description"], str) and len(kri["description"]) > 0,
                                f"KRI '{kri_name}' has valid description (non-empty string)"
                            )
                        
                        if "unit" in kri:
                            self.assert_test(
                                isinstance(kri["unit"], str) and len(kri["unit"]) > 0,
                                f"KRI '{kri_name}' has valid unit (non-empty string)"
                            )
                        
                        if "logic" in kri:
                            valid_logic = kri["logic"] in ["ascending", "descending"]
                            self.assert_test(
                                valid_logic,
                                f"KRI '{kri_name}' has valid logic (ascending or descending)",
                                f"Got: {kri.get('logic')}"
                            )
                        
                        # Test numeric fields
                        numeric_fields = ["reference", "in_tolerance", "out_of_tolerance"]
                        for field in numeric_fields:
                            if field in kri:
                                self.assert_test(
                                    isinstance(kri[field], (int, float)),
                                    f"KRI '{kri_name}' has valid {field} (numeric value)",
                                    f"Got type: {type(kri[field])}, value: {kri[field]}"
                                )
            
            self.assert_test(
                total_kris_tested > 0,
                f"Found and tested KRI structures",
                f"Total KRIs tested: {total_kris_tested}"
            )
            
            print(f"✅ Test 5 completed: KRI Data Structure Consistency verified ({total_kris_tested} KRIs tested)")
            return True
                
        except Exception as e:
            self.assert_test(False, "KRI data structure consistency test", f"Exception: {str(e)}")
            return False
    
    def restore_original_config(self):
        """Restore original configuration after testing"""
        if self.original_config and self.token:
            try:
                headers = self.get_headers()
                restore_response = requests.put(
                    f"{BASE_URL}/risk-appetite/kri-thresholds", 
                    headers=headers,
                    json=self.original_config["kri_thresholds"]
                )
                if restore_response.status_code == 200:
                    print(f"✅ Original configuration restored successfully")
                else:
                    print(f"⚠️ Failed to restore original configuration: {restore_response.status_code}")
            except Exception as e:
                print(f"⚠️ Error restoring original configuration: {str(e)}")
    
    def run_all_tests(self):
        """Run all KRI persistence tests"""
        print(f"🚀 Starting KRI Persistence Testing for Risk Appetite Page")
        print(f"Testing Backend URL: {BASE_URL}")
        print(f"{'='*80}")
        
        # Authenticate first
        if not self.authenticate():
            print("❌ Authentication failed. Cannot proceed with tests.")
            return False
        
        # Run all tests in sequence
        test_results = []
        
        test_results.append(self.test_1_kri_thresholds_get_api())
        test_results.append(self.test_2_kri_thresholds_update_api())
        test_results.append(self.test_3_kri_by_category_api())
        test_results.append(self.test_4_data_persistence_verification())
        test_results.append(self.test_5_kri_data_structure_consistency())
        
        # Restore original configuration
        self.restore_original_config()
        
        # Print summary
        self.print_summary()
        
        # Return overall success
        return all(test_results) and self.failed == 0

def main():
    """Main function to run KRI persistence tests"""
    tester = KRIPersistenceTest()
    success = tester.run_all_tests()
    
    if success:
        print(f"\n🎉 All KRI persistence tests passed successfully!")
        return 0
    else:
        print(f"\n💥 Some KRI persistence tests failed. Check the summary above.")
        return 1

if __name__ == "__main__":
    exit(main())