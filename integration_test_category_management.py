import requests
import json
import time
from datetime import datetime, timedelta
import logging

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Base URL from frontend/.env
BASE_URL = "https://6b372d52-87b2-4986-a9d1-9a7219989a5c.preview.emergentagent.com/api"

class IntegrationTestCategoryManagement:
    """Integration test for complete Risk Category Management workflow"""
    
    def __init__(self):
        self.passed = 0
        self.failed = 0
        self.errors = []
        self.admin_token = None
        self.test_category_key = f"integration_test_category"
        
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
        print(f"INTEGRATION TEST SUMMARY: {self.passed}/{total} tests passed")
        if self.failed > 0:
            print(f"FAILED TESTS:")
            for error in self.errors:
                print(f"  - {error}")
        print(f"{'='*80}")
        
    def authenticate_admin(self):
        """Get admin authentication token"""
        try:
            response = requests.post(f"{BASE_URL}/auth/login", json={
                "email": "test@company.com",
                "password": "password123"
            })
            
            if response.status_code == 200:
                self.admin_token = response.json().get("access_token")
                print(f"✅ Admin authentication successful")
                return True
            else:
                print(f"❌ Admin authentication failed: {response.status_code}")
                return False
        except Exception as e:
            print(f"❌ Admin authentication error: {str(e)}")
            return False

    def run_integration_test(self):
        """Run complete integration test scenario"""
        print("🚀 Starting Integration Test for Risk Category Management...")
        
        if not self.authenticate_admin():
            print("❌ Authentication failed. Cannot proceed with integration test.")
            return
        
        headers = {"Authorization": f"Bearer {self.admin_token}"}
        
        # Step 1: Create a new custom category
        print(f"\n📝 Step 1: Creating custom category '{self.test_category_key}'...")
        category_data = {
            "key": self.test_category_key,
            "name": "Integration Test Category",
            "description": "A category created for integration testing",
            "statement": "This category is used to test the complete workflow of category management",
            "score_thresholds": {
                "low": 3,
                "medium": 7,
                "high": 12
            },
            "kris": [
                {
                    "id": "int_test_001",
                    "name": "Integration Test KRI",
                    "description": "A test KRI for integration testing"
                }
            ]
        }
        
        try:
            create_response = requests.post(f"{BASE_URL}/risk-appetite/categories", json=category_data, headers=headers)
            
            self.assert_test(
                create_response.status_code == 200,
                "Step 1: Custom category created successfully",
                f"Got {create_response.status_code}: {create_response.text}"
            )
            
            if create_response.status_code != 200:
                print("❌ Integration test failed at Step 1. Aborting.")
                return
                
        except Exception as e:
            self.assert_test(False, "Step 1: Category creation", f"Exception: {str(e)}")
            return
        
        # Step 2: Verify category appears in KRI thresholds
        print(f"\n🔍 Step 2: Verifying category appears in KRI thresholds...")
        try:
            kri_response = requests.get(f"{BASE_URL}/risk-appetite/kri-thresholds", headers=headers)
            
            self.assert_test(
                kri_response.status_code == 200,
                "Step 2: KRI thresholds endpoint accessible",
                f"Got {kri_response.status_code}: {kri_response.text}"
            )
            
            if kri_response.status_code == 200:
                kri_data = kri_response.json()
                kri_thresholds = kri_data.get("kri_thresholds", {})
                
                self.assert_test(
                    self.test_category_key in kri_thresholds,
                    "Step 2: New category appears in KRI thresholds",
                    f"Category not found in KRI thresholds"
                )
                
                if self.test_category_key in kri_thresholds:
                    category_in_kri = kri_thresholds[self.test_category_key]
                    
                    self.assert_test(
                        category_in_kri.get("statement") == category_data["statement"],
                        "Step 2: Category statement matches in KRI thresholds",
                        f"Statement mismatch"
                    )
                    
                    self.assert_test(
                        "score_thresholds" in category_in_kri,
                        "Step 2: Category has score_thresholds in KRI thresholds",
                        "Missing score_thresholds"
                    )
                    
        except Exception as e:
            self.assert_test(False, "Step 2: KRI thresholds verification", f"Exception: {str(e)}")
        
        # Step 3: Check category usage statistics
        print(f"\n📊 Step 3: Checking category usage statistics...")
        try:
            usage_response = requests.get(f"{BASE_URL}/risk-appetite/categories/usage", headers=headers)
            
            self.assert_test(
                usage_response.status_code == 200,
                "Step 3: Category usage statistics accessible",
                f"Got {usage_response.status_code}: {usage_response.text}"
            )
            
            if usage_response.status_code == 200:
                usage_data = usage_response.json()
                categories = usage_data.get("categories", {})
                
                self.assert_test(
                    self.test_category_key in categories,
                    "Step 3: New category appears in usage statistics",
                    f"Category not found in usage statistics"
                )
                
                if self.test_category_key in categories:
                    category_stats = categories[self.test_category_key]
                    
                    self.assert_test(
                        category_stats.get("risk_count") == 0,
                        "Step 3: New category has zero risks initially",
                        f"Expected 0 risks, got {category_stats.get('risk_count')}"
                    )
                    
                    self.assert_test(
                        category_stats.get("can_delete") == True,
                        "Step 3: New category can be deleted (no risks assigned)",
                        f"can_delete is {category_stats.get('can_delete')}"
                    )
                    
        except Exception as e:
            self.assert_test(False, "Step 3: Usage statistics check", f"Exception: {str(e)}")
        
        # Step 4: Test error handling - try to create duplicate
        print(f"\n🚫 Step 4: Testing duplicate prevention...")
        try:
            duplicate_response = requests.post(f"{BASE_URL}/risk-appetite/categories", json=category_data, headers=headers)
            
            self.assert_test(
                duplicate_response.status_code == 409,
                "Step 4: Duplicate category creation prevented",
                f"Got {duplicate_response.status_code}: {duplicate_response.text}"
            )
            
        except Exception as e:
            self.assert_test(False, "Step 4: Duplicate prevention test", f"Exception: {str(e)}")
        
        # Step 5: Test core category protection
        print(f"\n🛡️ Step 5: Testing core category protection...")
        try:
            core_delete_response = requests.delete(f"{BASE_URL}/risk-appetite/categories/financial", headers=headers)
            
            self.assert_test(
                core_delete_response.status_code == 400,
                "Step 5: Core category deletion prevented",
                f"Got {core_delete_response.status_code}: {core_delete_response.text}"
            )
            
        except Exception as e:
            self.assert_test(False, "Step 5: Core category protection test", f"Exception: {str(e)}")
        
        # Step 6: Successfully delete the custom category
        print(f"\n🗑️ Step 6: Deleting custom category...")
        try:
            delete_response = requests.delete(f"{BASE_URL}/risk-appetite/categories/{self.test_category_key}", headers=headers)
            
            self.assert_test(
                delete_response.status_code == 200,
                "Step 6: Custom category deleted successfully",
                f"Got {delete_response.status_code}: {delete_response.text}"
            )
            
            if delete_response.status_code == 200:
                delete_data = delete_response.json()
                
                self.assert_test(
                    "message" in delete_data,
                    "Step 6: Deletion response contains message",
                    "Missing message field"
                )
                
                self.assert_test(
                    "deleted_category" in delete_data,
                    "Step 6: Deletion response contains deleted_category",
                    "Missing deleted_category field"
                )
                
        except Exception as e:
            self.assert_test(False, "Step 6: Category deletion", f"Exception: {str(e)}")
        
        # Step 7: Verify category removed from KRI thresholds
        print(f"\n🔍 Step 7: Verifying category removed from KRI thresholds...")
        try:
            final_kri_response = requests.get(f"{BASE_URL}/risk-appetite/kri-thresholds", headers=headers)
            
            self.assert_test(
                final_kri_response.status_code == 200,
                "Step 7: KRI thresholds endpoint accessible after deletion",
                f"Got {final_kri_response.status_code}: {final_kri_response.text}"
            )
            
            if final_kri_response.status_code == 200:
                final_kri_data = final_kri_response.json()
                final_kri_thresholds = final_kri_data.get("kri_thresholds", {})
                
                self.assert_test(
                    self.test_category_key not in final_kri_thresholds,
                    "Step 7: Deleted category removed from KRI thresholds",
                    f"Category still found in KRI thresholds"
                )
                
        except Exception as e:
            self.assert_test(False, "Step 7: KRI thresholds cleanup verification", f"Exception: {str(e)}")
        
        # Step 8: Verify category removed from usage statistics
        print(f"\n📊 Step 8: Verifying category removed from usage statistics...")
        try:
            final_usage_response = requests.get(f"{BASE_URL}/risk-appetite/categories/usage", headers=headers)
            
            self.assert_test(
                final_usage_response.status_code == 200,
                "Step 8: Usage statistics endpoint accessible after deletion",
                f"Got {final_usage_response.status_code}: {final_usage_response.text}"
            )
            
            if final_usage_response.status_code == 200:
                final_usage_data = final_usage_response.json()
                final_categories = final_usage_data.get("categories", {})
                
                self.assert_test(
                    self.test_category_key not in final_categories,
                    "Step 8: Deleted category removed from usage statistics",
                    f"Category still found in usage statistics"
                )
                
        except Exception as e:
            self.assert_test(False, "Step 8: Usage statistics cleanup verification", f"Exception: {str(e)}")
        
        # Print final summary
        self.print_summary()
        
        if self.failed == 0:
            print("\n🎉 INTEGRATION TEST PASSED: All steps completed successfully!")
            print("✅ Risk Category Management functionality is working correctly.")
        else:
            print(f"\n⚠️ INTEGRATION TEST ISSUES: {self.failed} steps failed.")
            print("❌ Some aspects of Risk Category Management need attention.")

if __name__ == "__main__":
    integration_test = IntegrationTestCategoryManagement()
    integration_test.run_integration_test()