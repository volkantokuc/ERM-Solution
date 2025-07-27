import requests
import json
import time
from datetime import datetime, timedelta
import logging
import uuid

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Base URL from frontend/.env
BASE_URL = "https://1457f621-b33d-4297-bd92-7c4ce6a2eb43.preview.emergentagent.com/api"

class Risk404FixTest:
    """Test suite for the 404 error fix in risk update operations"""
    
    def __init__(self):
        self.passed = 0
        self.failed = 0
        self.errors = []
        self.token = None
        self.user_id = None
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
        print(f"RISK 404 FIX TEST SUMMARY: {self.passed}/{total} tests passed")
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
    
    def test_id_format_consistency(self):
        """Test that /api/risks-with-appetite-status returns proper UUID format IDs"""
        print(f"\n🔍 Testing ID Format Consistency...")
        
        headers = {"Authorization": f"Bearer {self.token}"}
        
        try:
            response = requests.get(f"{BASE_URL}/risks-with-appetite-status", headers=headers)
            
            self.assert_test(
                response.status_code == 200,
                "Risks with appetite status endpoint returns 200",
                f"Got {response.status_code}: {response.text}"
            )
            
            if response.status_code == 200:
                data = response.json()
                
                self.assert_test(
                    "risks" in data,
                    "Response contains risks array"
                )
                
                risks = data.get("risks", [])
                
                if len(risks) > 0:
                    # Check first few risks for proper UUID format
                    for i, risk in enumerate(risks[:5]):  # Check first 5 risks
                        risk_id = risk.get("id", "")
                        
                        # UUID format validation: should be 36 characters with 4 hyphens
                        # Example: 2a8c06b6-709e-46a1-b5cf-7c641e6191f6
                        is_uuid_format = (
                            len(risk_id) == 36 and
                            risk_id.count('-') == 4 and
                            len(risk_id.split('-')) == 5 and
                            all(len(part) in [8, 4, 4, 4, 12] for part in risk_id.split('-'))
                        )
                        
                        self.assert_test(
                            is_uuid_format,
                            f"Risk {i+1} ID is in proper UUID format",
                            f"Got ID: {risk_id} (length: {len(risk_id)})"
                        )
                        
                        # Check that it's NOT a MongoDB ObjectID format (24 hex characters)
                        is_mongo_objectid = (
                            len(risk_id) == 24 and
                            all(c in '0123456789abcdef' for c in risk_id.lower())
                        )
                        
                        self.assert_test(
                            not is_mongo_objectid,
                            f"Risk {i+1} ID is NOT MongoDB ObjectID format",
                            f"Got MongoDB ObjectID format: {risk_id}"
                        )
                    
                    print(f"📊 Found {len(risks)} risks with proper UUID format IDs")
                    
                    # Store some risk IDs for further testing
                    self.test_risk_ids = [risk["id"] for risk in risks[:3]]
                    
                else:
                    print("ℹ️ No risks found in system")
                    
        except Exception as e:
            self.assert_test(False, "ID format consistency test", f"Exception: {str(e)}")
    
    def test_crud_flow_with_risk_ids(self):
        """Test complete CRUD flow using IDs from risks-with-appetite-status"""
        print(f"\n🔍 Testing Complete CRUD Flow with Risk IDs...")
        
        if not self.test_risk_ids:
            print("⚠️ No risk IDs available for CRUD testing")
            return
        
        headers = {"Authorization": f"Bearer {self.token}"}
        
        for i, risk_id in enumerate(self.test_risk_ids):
            try:
                print(f"\n  Testing CRUD flow for Risk {i+1} (ID: {risk_id})")
                
                # Step 1: GET the risk to verify it exists
                response = requests.get(f"{BASE_URL}/risks/{risk_id}", headers=headers)
                
                self.assert_test(
                    response.status_code == 200,
                    f"Risk {i+1} GET request successful",
                    f"Got {response.status_code}: {response.text}"
                )
                
                if response.status_code == 200:
                    original_risk = response.json()
                    
                    # Step 2: PUT update the risk with new field data
                    update_data = {
                        "strategic_goals": f"Updated strategic goals for risk {i+1} - {datetime.utcnow().isoformat()}",
                        "control_description": f"Updated control description for risk {i+1}",
                        "opportunity_description": f"Updated opportunity description for risk {i+1}",
                        "opportunity_impact": 25000.0 + (i * 5000),
                        "opportunity_likelihood": 15.5 + (i * 2.5),
                        "owner_name": f"Updated Owner {i+1}",
                        "owner_email": f"updated.owner{i+1}@company.com"
                    }
                    
                    response = requests.put(f"{BASE_URL}/risks/{risk_id}", json=update_data, headers=headers)
                    
                    self.assert_test(
                        response.status_code == 200,
                        f"Risk {i+1} PUT update successful (NO 404 ERROR)",
                        f"Got {response.status_code}: {response.text}"
                    )
                    
                    if response.status_code == 200:
                        updated_risk = response.json()
                        
                        # Verify the update was successful
                        self.assert_test(
                            updated_risk["strategic_goals"] == update_data["strategic_goals"],
                            f"Risk {i+1} strategic_goals updated correctly"
                        )
                        
                        self.assert_test(
                            updated_risk["control_description"] == update_data["control_description"],
                            f"Risk {i+1} control_description updated correctly"
                        )
                        
                        self.assert_test(
                            updated_risk["opportunity_description"] == update_data["opportunity_description"],
                            f"Risk {i+1} opportunity_description updated correctly"
                        )
                        
                        self.assert_test(
                            updated_risk["opportunity_impact"] == update_data["opportunity_impact"],
                            f"Risk {i+1} opportunity_impact updated correctly"
                        )
                        
                        self.assert_test(
                            updated_risk["opportunity_likelihood"] == update_data["opportunity_likelihood"],
                            f"Risk {i+1} opportunity_likelihood updated correctly"
                        )
                        
                        self.assert_test(
                            updated_risk["owner_name"] == update_data["owner_name"],
                            f"Risk {i+1} owner_name updated correctly"
                        )
                        
                        self.assert_test(
                            updated_risk["owner_email"] == update_data["owner_email"],
                            f"Risk {i+1} owner_email updated correctly"
                        )
                        
                        # Step 3: Verify score recalculation if likelihood/impact changed
                        if "likelihood" in update_data or "impact" in update_data:
                            expected_score = updated_risk["impact"] * (updated_risk["likelihood"] / 100)
                            self.assert_test(
                                abs(updated_risk["inherent_score"] - expected_score) < 0.01,
                                f"Risk {i+1} score recalculated correctly",
                                f"Expected: {expected_score}, Got: {updated_risk['inherent_score']}"
                            )
                        
                        print(f"    ✅ Risk {i+1} CRUD flow completed successfully")
                    
                else:
                    print(f"    ❌ Risk {i+1} GET failed, skipping PUT test")
                    
            except Exception as e:
                self.assert_test(False, f"Risk {i+1} CRUD flow test", f"Exception: {str(e)}")
    
    def test_risk_form_fields_integration(self):
        """Test updating risks with all required Risk Form fields"""
        print(f"\n🔍 Testing Risk Form Fields Integration...")
        
        if not self.test_risk_ids:
            print("⚠️ No risk IDs available for Risk Form testing")
            return
        
        headers = {"Authorization": f"Bearer {self.token}"}
        
        # Use the first available risk ID
        risk_id = self.test_risk_ids[0]
        
        try:
            print(f"  Testing Risk Form fields update for Risk ID: {risk_id}")
            
            # Comprehensive Risk Form update with all fields
            comprehensive_update = {
                "title": f"Updated Risk Title - {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')}",
                "description": "Updated comprehensive risk description with detailed analysis",
                "category": "strategic",
                "likelihood": 45.5,
                "impact": 150000.0,
                "impact_unit": "amount_usd",
                "residual_likelihood": 25.0,
                "residual_impact": 75000.0,
                "status": "active",
                "tags": ["updated", "comprehensive", "test"],
                # Enhanced Risk Form fields
                "strategic_goals": "Comprehensive strategic goals update - improve market position and operational efficiency",
                "control_description": "Enhanced control measures including automated monitoring, quarterly reviews, and risk assessment protocols",
                "opportunity_description": "Significant opportunity for market expansion and revenue growth through strategic partnerships",
                "opportunity_impact": 200000.0,
                "opportunity_likelihood": 65.0,
                "owner_name": "Comprehensive Test Owner",
                "owner_email": "comprehensive.owner@company.com",
                "related_department": "Strategic Planning & Risk Management"
            }
            
            response = requests.put(f"{BASE_URL}/risks/{risk_id}", json=comprehensive_update, headers=headers)
            
            self.assert_test(
                response.status_code == 200,
                "Comprehensive Risk Form update successful (NO 404 ERROR)",
                f"Got {response.status_code}: {response.text}"
            )
            
            if response.status_code == 200:
                updated_risk = response.json()
                
                # Verify all Risk Form fields were updated correctly
                form_fields = [
                    "title", "description", "category", "likelihood", "impact", "impact_unit",
                    "residual_likelihood", "residual_impact", "status", "tags",
                    "strategic_goals", "control_description", "opportunity_description",
                    "opportunity_impact", "opportunity_likelihood", "owner_name", "owner_email",
                    "related_department"
                ]
                
                for field in form_fields:
                    if field in comprehensive_update:
                        expected_value = comprehensive_update[field]
                        actual_value = updated_risk.get(field)
                        
                        self.assert_test(
                            actual_value == expected_value,
                            f"Risk Form field '{field}' updated correctly",
                            f"Expected: {expected_value}, Got: {actual_value}"
                        )
                
                # Verify score recalculation
                expected_inherent_score = comprehensive_update["impact"] * (comprehensive_update["likelihood"] / 100)
                expected_residual_score = comprehensive_update["residual_impact"] * (comprehensive_update["residual_likelihood"] / 100)
                
                self.assert_test(
                    abs(updated_risk["inherent_score"] - expected_inherent_score) < 0.01,
                    "Inherent score recalculated correctly",
                    f"Expected: {expected_inherent_score}, Got: {updated_risk['inherent_score']}"
                )
                
                self.assert_test(
                    abs(updated_risk["residual_score"] - expected_residual_score) < 0.01,
                    "Residual score recalculated correctly",
                    f"Expected: {expected_residual_score}, Got: {updated_risk['residual_score']}"
                )
                
                print(f"    ✅ All Risk Form fields updated successfully")
                print(f"    ✅ Score recalculation working correctly")
                print(f"    ✅ Inherent Score: {updated_risk['inherent_score']}")
                print(f"    ✅ Residual Score: {updated_risk['residual_score']}")
                
        except Exception as e:
            self.assert_test(False, "Risk Form fields integration test", f"Exception: {str(e)}")
    
    def test_edge_cases_and_validation(self):
        """Test edge cases and validation scenarios"""
        print(f"\n🔍 Testing Edge Cases and Validation...")
        
        if not self.test_risk_ids:
            print("⚠️ No risk IDs available for edge case testing")
            return
        
        headers = {"Authorization": f"Bearer {self.token}"}
        risk_id = self.test_risk_ids[0]
        
        try:
            # Test 1: Empty update (should succeed)
            response = requests.put(f"{BASE_URL}/risks/{risk_id}", json={}, headers=headers)
            self.assert_test(
                response.status_code == 200,
                "Empty update request succeeds",
                f"Got {response.status_code}: {response.text}"
            )
            
            # Test 2: Partial update with only one field
            partial_update = {"strategic_goals": "Single field update test"}
            response = requests.put(f"{BASE_URL}/risks/{risk_id}", json=partial_update, headers=headers)
            self.assert_test(
                response.status_code == 200,
                "Partial update with single field succeeds",
                f"Got {response.status_code}: {response.text}"
            )
            
            # Test 3: Update with invalid risk ID (should return 404)
            fake_uuid = str(uuid.uuid4())
            response = requests.put(f"{BASE_URL}/risks/{fake_uuid}", json={"title": "Test"}, headers=headers)
            self.assert_test(
                response.status_code == 404,
                "Invalid risk ID returns 404 (as expected)",
                f"Got {response.status_code}: {response.text}"
            )
            
            # Test 4: Update with malformed UUID (should return 422 or 404)
            malformed_id = "not-a-valid-uuid"
            response = requests.put(f"{BASE_URL}/risks/{malformed_id}", json={"title": "Test"}, headers=headers)
            self.assert_test(
                response.status_code in [404, 422],
                "Malformed UUID returns appropriate error",
                f"Got {response.status_code}: {response.text}"
            )
            
            print(f"    ✅ Edge cases and validation tests completed")
            
        except Exception as e:
            self.assert_test(False, "Edge cases and validation test", f"Exception: {str(e)}")
    
    def run_all_tests(self):
        """Run all 404 fix tests"""
        print("🚀 Starting Risk 404 Error Fix Tests")
        print(f"Backend URL: {BASE_URL}")
        print("="*80)
        print("TESTING THE CRITICAL FIX:")
        print("- Issue: /api/risks-with-appetite-status returned MongoDB ObjectID format")
        print("- Fix: Changed to proper UUID format by removing _id and keeping document id")
        print("- Expected: No more 404 errors when updating risks from Risk Form")
        print("="*80)
        
        if not self.authenticate():
            print("❌ Cannot proceed without authentication")
            return False
        
        # Run the specific tests for the 404 fix
        self.test_id_format_consistency()
        self.test_crud_flow_with_risk_ids()
        self.test_risk_form_fields_integration()
        self.test_edge_cases_and_validation()
        
        self.print_summary()
        
        # Final assessment
        if self.failed == 0:
            print("\n🎉 SUCCESS: The 404 error fix is working correctly!")
            print("✅ Risk IDs are in proper UUID format")
            print("✅ Risk updates work without 404 errors")
            print("✅ All Risk Form fields can be updated successfully")
            print("✅ Score recalculation is working properly")
        else:
            print("\n⚠️ ISSUES FOUND: The 404 error fix may need additional work")
            print("❌ Some tests failed - check the details above")
        
        return self.failed == 0

if __name__ == "__main__":
    test_suite = Risk404FixTest()
    success = test_suite.run_all_tests()
    exit(0 if success else 1)