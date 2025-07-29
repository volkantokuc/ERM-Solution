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

class ReviewRequestTest:
    """Test suite for the three specific issues mentioned in the review request"""
    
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
        print(f"REVIEW REQUEST TEST SUMMARY: {self.passed}/{total} tests passed")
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
    
    def test_department_risk_aggregation(self):
        """Test Department Risk Aggregation - Finance should show 200000, Marketing should show 8.8"""
        print(f"\n🔍 Testing Department Risk Aggregation...")
        
        headers = {"Authorization": f"Bearer {self.token}"}
        
        # First, let's create test risks to ensure we have the expected data
        # Finance department risk with amount_usd impact
        finance_risk_data = {
            "title": "Finance Department Test Risk",
            "description": "Test risk for Finance department aggregation",
            "category": "financial",
            "owner_id": "test_user_id",
            "owner_name": "Test User",
            "owner_email": "test@company.com",
            "likelihood": 100.0,  # 100% likelihood
            "impact": 200000.0,   # 200,000 impact
            "impact_unit": "amount_usd",
            "related_department": "Finance",
            "tags": ["test", "department", "finance"]
        }
        
        # Marketing department risk with percentage impact that results in 8.8 score
        marketing_risk_data = {
            "title": "Marketing Department Test Risk",
            "description": "Test risk for Marketing department aggregation",
            "category": "market",
            "owner_id": "test_user_id",
            "owner_name": "Test User",
            "owner_email": "test@company.com",
            "likelihood": 80.0,    # 80% likelihood
            "impact": 11.0,        # Impact of 11
            "impact_unit": "amount_usd",  # Use amount unit for aggregation
            "related_department": "Marketing",
            "tags": ["test", "department", "marketing"]
        }
        
        try:
            # Create Finance test risk
            response = requests.post(f"{BASE_URL}/risks", json=finance_risk_data, headers=headers)
            if response.status_code == 200:
                finance_risk = response.json()
                self.test_risk_ids.append(finance_risk["id"])
                
                # Verify Finance risk score calculation: 200000 * (100/100) = 200000
                expected_finance_score = 200000.0 * (100.0 / 100)
                self.assert_test(
                    abs(finance_risk.get("inherent_score", 0) - expected_finance_score) < 0.01,
                    f"Finance risk score calculation: 200000 * (100/100) = {expected_finance_score}",
                    f"Expected {expected_finance_score}, got {finance_risk.get('inherent_score')}"
                )
            
            # Create Marketing test risk
            response = requests.post(f"{BASE_URL}/risks", json=marketing_risk_data, headers=headers)
            if response.status_code == 200:
                marketing_risk = response.json()
                self.test_risk_ids.append(marketing_risk["id"])
                
                # Verify Marketing risk score calculation: 11 * (80/100) = 8.8
                expected_marketing_score = 11.0 * (80.0 / 100)
                self.assert_test(
                    abs(marketing_risk.get("inherent_score", 0) - expected_marketing_score) < 0.01,
                    f"Marketing risk score calculation: 11 * (80/100) = {expected_marketing_score}",
                    f"Expected {expected_marketing_score}, got {marketing_risk.get('inherent_score')}"
                )
            
            # Now test the department breakdown endpoint
            response = requests.get(f"{BASE_URL}/dashboard/department-breakdown", headers=headers)
            
            self.assert_test(
                response.status_code == 200,
                "Department breakdown endpoint returns 200",
                f"Got {response.status_code}: {response.text}"
            )
            
            if response.status_code == 200:
                data = response.json()
                
                # Check required structure
                self.assert_test(
                    "departments" in data and "total_aggregate_score" in data,
                    "Department breakdown has required structure (departments, total_aggregate_score)",
                    f"Missing required fields in response: {list(data.keys())}"
                )
                
                departments = data.get("departments", [])
                
                # Find Finance department
                finance_dept = None
                marketing_dept = None
                
                for dept in departments:
                    if dept.get("department") == "Finance":
                        finance_dept = dept
                    elif dept.get("department") == "Marketing":
                        marketing_dept = dept
                
                # Test Finance department aggregation
                if finance_dept:
                    finance_score = finance_dept.get("aggregate_score", 0)
                    self.assert_test(
                        abs(finance_score - 200000) < 0.01,
                        f"Finance department aggregate_score is 200000",
                        f"Expected 200000, got {finance_score}"
                    )
                    
                    self.assert_test(
                        finance_dept.get("risk_count", 0) >= 1,
                        "Finance department has at least 1 risk",
                        f"Expected >= 1, got {finance_dept.get('risk_count', 0)}"
                    )
                else:
                    self.assert_test(False, "Finance department found in breakdown", "Finance department not found")
                
                # Test Marketing department aggregation
                if marketing_dept:
                    marketing_score = marketing_dept.get("aggregate_score", 0)
                    self.assert_test(
                        abs(marketing_score - 8.8) < 0.01,
                        f"Marketing department aggregate_score is 8.8",
                        f"Expected 8.8, got {marketing_score}"
                    )
                    
                    self.assert_test(
                        marketing_dept.get("risk_count", 0) >= 1,
                        "Marketing department has at least 1 risk",
                        f"Expected >= 1, got {marketing_dept.get('risk_count', 0)}"
                    )
                else:
                    self.assert_test(False, "Marketing department found in breakdown", "Marketing department not found")
                
                # Test total calculation includes both departments
                total_score = data.get("total_aggregate_score", 0)
                expected_total = 200000 + 8.8
                self.assert_test(
                    abs(total_score - expected_total) < 1.0,  # Allow small rounding differences
                    f"Total aggregate score includes both departments (≈{expected_total})",
                    f"Expected ≈{expected_total}, got {total_score}"
                )
                
                print(f"📊 Department Breakdown Results:")
                print(f"   Finance: {finance_dept.get('aggregate_score', 'Not found') if finance_dept else 'Not found'}")
                print(f"   Marketing: {marketing_dept.get('aggregate_score', 'Not found') if marketing_dept else 'Not found'}")
                print(f"   Total: {total_score}")
                
        except Exception as e:
            self.assert_test(False, "Department risk aggregation test", f"Exception: {str(e)}")
    
    def test_action_management_endpoints(self):
        """Test Action Management Endpoints - GET /api/actions, POST /api/actions, GET /api/risks"""
        print(f"\n🔍 Testing Action Management Endpoints...")
        
        headers = {"Authorization": f"Bearer {self.token}"}
        
        try:
            # Test 1: GET /api/risks returns proper risk options for dropdown
            response = requests.get(f"{BASE_URL}/risks", headers=headers)
            
            self.assert_test(
                response.status_code == 200,
                "GET /api/risks returns 200 for dropdown data",
                f"Got {response.status_code}: {response.text}"
            )
            
            if response.status_code == 200:
                risks = response.json()
                self.assert_test(
                    isinstance(risks, list),
                    "GET /api/risks returns array of risks",
                    f"Expected list, got {type(risks)}"
                )
                
                if len(risks) > 0:
                    first_risk = risks[0]
                    required_fields = ["id", "title", "category", "owner_name"]
                    for field in required_fields:
                        self.assert_test(
                            field in first_risk,
                            f"Risk dropdown data contains {field}",
                            f"Missing field: {field}"
                        )
                
                print(f"📊 Found {len(risks)} risks available for action dropdown")
            
            # Test 2: GET /api/actions returns existing actions
            response = requests.get(f"{BASE_URL}/actions", headers=headers)
            
            self.assert_test(
                response.status_code == 200,
                "GET /api/actions returns 200",
                f"Got {response.status_code}: {response.text}"
            )
            
            if response.status_code == 200:
                actions = response.json()
                self.assert_test(
                    isinstance(actions, list),
                    "GET /api/actions returns array of actions",
                    f"Expected list, got {type(actions)}"
                )
                
                print(f"📊 Found {len(actions)} existing actions")
                
                # If actions exist, verify structure
                if len(actions) > 0:
                    first_action = actions[0]
                    required_fields = ["id", "title", "risk_id", "owner_name", "status", "due_date"]
                    for field in required_fields:
                        self.assert_test(
                            field in first_action,
                            f"Action data contains {field}",
                            f"Missing field: {field}"
                        )
            
            # Test 3: POST /api/actions can create new actions
            # First, get a risk ID to use for the action
            risks_response = requests.get(f"{BASE_URL}/risks", headers=headers)
            if risks_response.status_code == 200:
                risks = risks_response.json()
                if len(risks) > 0:
                    test_risk_id = risks[0]["id"]
                    
                    # Create a new action
                    due_date = (datetime.utcnow() + timedelta(days=30)).isoformat() + "Z"
                    action_data = {
                        "risk_id": test_risk_id,
                        "title": "Test Action - Review Request Verification",
                        "description": "Test action created to verify action management endpoints",
                        "owner_id": "test_user_id",
                        "owner_name": "Test User",
                        "owner_email": "test@company.com",
                        "due_date": due_date
                    }
                    
                    response = requests.post(f"{BASE_URL}/actions", json=action_data, headers=headers)
                    
                    self.assert_test(
                        response.status_code == 200,
                        "POST /api/actions can create new actions",
                        f"Got {response.status_code}: {response.text}"
                    )
                    
                    if response.status_code == 200:
                        new_action = response.json()
                        
                        # Verify action was created correctly
                        self.assert_test(
                            new_action.get("title") == action_data["title"],
                            "Created action has correct title",
                            f"Expected '{action_data['title']}', got '{new_action.get('title')}'"
                        )
                        
                        self.assert_test(
                            new_action.get("risk_id") == test_risk_id,
                            "Created action has correct risk_id",
                            f"Expected '{test_risk_id}', got '{new_action.get('risk_id')}'"
                        )
                        
                        self.assert_test(
                            new_action.get("status") == "not_started",
                            "Created action has default status 'not_started'",
                            f"Expected 'not_started', got '{new_action.get('status')}'"
                        )
                        
                        print(f"📊 Successfully created test action with ID: {new_action.get('id')}")
                        
                        # Clean up - delete the test action
                        try:
                            delete_response = requests.delete(f"{BASE_URL}/actions/{new_action.get('id')}", headers=headers)
                            if delete_response.status_code == 200:
                                print(f"✅ Cleaned up test action")
                        except:
                            pass  # Cleanup is best effort
                else:
                    self.assert_test(False, "POST /api/actions test", "No risks available to create action")
            else:
                self.assert_test(False, "POST /api/actions test", "Could not get risks for action creation")
                
        except Exception as e:
            self.assert_test(False, "Action management endpoints test", f"Exception: {str(e)}")
    
    def test_kri_persistence(self):
        """Test KRI Persistence - PUT saves to database, GET retrieves saved changes"""
        print(f"\n🔍 Testing KRI Persistence...")
        
        headers = {"Authorization": f"Bearer {self.token}"}
        
        try:
            # Test 1: GET /api/risk-appetite/kri-thresholds retrieves current configuration
            response = requests.get(f"{BASE_URL}/risk-appetite/kri-thresholds", headers=headers)
            
            self.assert_test(
                response.status_code == 200,
                "GET /api/risk-appetite/kri-thresholds returns 200",
                f"Got {response.status_code}: {response.text}"
            )
            
            if response.status_code != 200:
                return
            
            original_data = response.json()
            
            # Verify structure
            self.assert_test(
                "kri_thresholds" in original_data,
                "KRI thresholds response has correct structure",
                f"Missing kri_thresholds in response: {list(original_data.keys())}"
            )
            
            kri_thresholds = original_data.get("kri_thresholds", {})
            
            # Test 2: Modify KRI configuration and save via PUT
            # Let's modify the financial category EBITDA KRI
            if "financial" in kri_thresholds:
                financial_kris = kri_thresholds["financial"].get("kris", [])
                
                # Find EBITDA KRI
                ebitda_kri = None
                ebitda_index = -1
                for i, kri in enumerate(financial_kris):
                    if kri.get("name") == "EBITDA":
                        ebitda_kri = kri.copy()
                        ebitda_index = i
                        break
                
                if ebitda_kri:
                    # Store original values
                    original_reference = ebitda_kri.get("reference")
                    original_in_tolerance = ebitda_kri.get("in_tolerance")
                    original_out_of_tolerance = ebitda_kri.get("out_of_tolerance")
                    
                    # Create test configuration with modified values
                    test_reference = 150000  # Changed from 100000
                    test_in_tolerance = 250000  # Changed from 200000
                    test_out_of_tolerance = 350000  # Changed from 300000
                    
                    # Modify the KRI
                    modified_kri = ebitda_kri.copy()
                    modified_kri["reference"] = test_reference
                    modified_kri["in_tolerance"] = test_in_tolerance
                    modified_kri["out_of_tolerance"] = test_out_of_tolerance
                    
                    # Update the configuration
                    modified_thresholds = json.loads(json.dumps(kri_thresholds))  # Deep copy
                    modified_thresholds["financial"]["kris"][ebitda_index] = modified_kri
                    
                    update_data = {"kri_thresholds": modified_thresholds}
                    
                    # Test 3: PUT /api/risk-appetite/kri-thresholds saves changes
                    response = requests.put(f"{BASE_URL}/risk-appetite/kri-thresholds", 
                                          json=update_data, headers=headers)
                    
                    self.assert_test(
                        response.status_code == 200,
                        "PUT /api/risk-appetite/kri-thresholds saves changes to database",
                        f"Got {response.status_code}: {response.text}"
                    )
                    
                    if response.status_code == 200:
                        # Test 4: GET retrieves saved changes (not defaults)
                        time.sleep(1)  # Brief pause to ensure database write completes
                        
                        response = requests.get(f"{BASE_URL}/risk-appetite/kri-thresholds", headers=headers)
                        
                        self.assert_test(
                            response.status_code == 200,
                            "GET /api/risk-appetite/kri-thresholds retrieves updated data",
                            f"Got {response.status_code}: {response.text}"
                        )
                        
                        if response.status_code == 200:
                            updated_data = response.json()
                            updated_thresholds = updated_data.get("kri_thresholds", {})
                            
                            if "financial" in updated_thresholds:
                                updated_financial_kris = updated_thresholds["financial"].get("kris", [])
                                
                                # Find the updated EBITDA KRI
                                updated_ebitda_kri = None
                                for kri in updated_financial_kris:
                                    if kri.get("name") == "EBITDA":
                                        updated_ebitda_kri = kri
                                        break
                                
                                if updated_ebitda_kri:
                                    # Verify persistence - changes should be saved
                                    self.assert_test(
                                        updated_ebitda_kri.get("reference") == test_reference,
                                        f"KRI reference value persisted (saved: {test_reference})",
                                        f"Expected {test_reference}, got {updated_ebitda_kri.get('reference')}"
                                    )
                                    
                                    self.assert_test(
                                        updated_ebitda_kri.get("in_tolerance") == test_in_tolerance,
                                        f"KRI in_tolerance value persisted (saved: {test_in_tolerance})",
                                        f"Expected {test_in_tolerance}, got {updated_ebitda_kri.get('in_tolerance')}"
                                    )
                                    
                                    self.assert_test(
                                        updated_ebitda_kri.get("out_of_tolerance") == test_out_of_tolerance,
                                        f"KRI out_of_tolerance value persisted (saved: {test_out_of_tolerance})",
                                        f"Expected {test_out_of_tolerance}, got {updated_ebitda_kri.get('out_of_tolerance')}"
                                    )
                                    
                                    print(f"📊 KRI Persistence Test Results:")
                                    print(f"   Original Reference: {original_reference} → Saved: {updated_ebitda_kri.get('reference')}")
                                    print(f"   Original In-Tolerance: {original_in_tolerance} → Saved: {updated_ebitda_kri.get('in_tolerance')}")
                                    print(f"   Original Out-of-Tolerance: {original_out_of_tolerance} → Saved: {updated_ebitda_kri.get('out_of_tolerance')}")
                                    
                                    # Test 5: Restore original values to clean up
                                    restore_kri = ebitda_kri.copy()
                                    restore_kri["reference"] = original_reference
                                    restore_kri["in_tolerance"] = original_in_tolerance
                                    restore_kri["out_of_tolerance"] = original_out_of_tolerance
                                    
                                    restore_thresholds = json.loads(json.dumps(kri_thresholds))
                                    restore_thresholds["financial"]["kris"][ebitda_index] = restore_kri
                                    
                                    restore_data = {"kri_thresholds": restore_thresholds}
                                    
                                    restore_response = requests.put(f"{BASE_URL}/risk-appetite/kri-thresholds", 
                                                                  json=restore_data, headers=headers)
                                    
                                    if restore_response.status_code == 200:
                                        print(f"✅ Restored original KRI configuration")
                                    else:
                                        print(f"⚠️ Could not restore original KRI configuration: {restore_response.status_code}")
                                else:
                                    self.assert_test(False, "Find updated EBITDA KRI", "EBITDA KRI not found in updated data")
                            else:
                                self.assert_test(False, "Find financial category in updated data", "Financial category not found")
                    else:
                        self.assert_test(False, "PUT KRI thresholds", f"Failed to save: {response.text}")
                else:
                    self.assert_test(False, "Find EBITDA KRI for testing", "EBITDA KRI not found in financial category")
            else:
                self.assert_test(False, "Find financial category for KRI testing", "Financial category not found in KRI thresholds")
                
        except Exception as e:
            self.assert_test(False, "KRI persistence test", f"Exception: {str(e)}")
    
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
        """Run all review request tests"""
        print("🚀 Starting Review Request Tests")
        print("Testing the three issues that were recently fixed in the ERM system:")
        print("1. Department Risk Aggregation")
        print("2. Action Management Endpoints") 
        print("3. KRI Persistence")
        print(f"Backend URL: {BASE_URL}")
        
        if not self.authenticate():
            print("❌ Cannot proceed without authentication")
            return False
        
        try:
            # Run all tests
            self.test_department_risk_aggregation()
            self.test_action_management_endpoints()
            self.test_kri_persistence()
            
        finally:
            # Always cleanup test data
            self.cleanup_test_risks()
        
        self.print_summary()
        
        return self.failed == 0

if __name__ == "__main__":
    test_suite = ReviewRequestTest()
    success = test_suite.run_all_tests()
    
    if success:
        print("\n🎉 All review request tests passed!")
    else:
        print(f"\n💥 {test_suite.failed} test(s) failed. See details above.")