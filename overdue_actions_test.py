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

class OverdueActionsTest:
    """Test suite for Overdue Actions Dashboard Card functionality"""
    
    def __init__(self):
        self.passed = 0
        self.failed = 0
        self.errors = []
        self.token = None
        self.test_risk_id = None
        self.test_action_ids = []
        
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
        print(f"OVERDUE ACTIONS TEST SUMMARY: {self.passed}/{total} tests passed")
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
    
    def create_test_risk(self):
        """Create a test risk for actions"""
        print(f"\n🔍 Creating Test Risk for Actions...")
        
        headers = {"Authorization": f"Bearer {self.token}"}
        
        risk_data = {
            "title": "Overdue Actions Test Risk",
            "description": "Test risk for overdue actions functionality testing",
            "category": "operational",
            "owner_id": "test_user_id",
            "owner_name": "Test User",
            "owner_email": "test@company.com",
            "likelihood": 50.0,
            "impact": 10.0,
            "impact_unit": "score",
            "tags": ["test", "overdue_actions"]
        }
        
        try:
            response = requests.post(f"{BASE_URL}/risks", json=risk_data, headers=headers)
            
            self.assert_test(
                response.status_code == 200,
                "Create test risk for actions",
                f"Got {response.status_code}: {response.text}"
            )
            
            if response.status_code == 200:
                risk = response.json()
                self.test_risk_id = risk["id"]
                print(f"📊 Created test risk with ID: {self.test_risk_id}")
                return True
            return False
                
        except Exception as e:
            self.assert_test(False, "Create test risk", f"Exception: {str(e)}")
            return False
    
    def test_dashboard_stats_overdue_actions_field(self):
        """Test that dashboard stats endpoint returns overdue_actions field"""
        print(f"\n🔍 Testing Dashboard Stats Overdue Actions Field...")
        
        headers = {"Authorization": f"Bearer {self.token}"}
        
        try:
            response = requests.get(f"{BASE_URL}/dashboard/stats", headers=headers)
            
            self.assert_test(
                response.status_code == 200,
                "Dashboard stats endpoint returns 200",
                f"Got {response.status_code}: {response.text}"
            )
            
            if response.status_code == 200:
                data = response.json()
                
                # Check that overdue_actions field exists
                self.assert_test(
                    "overdue_actions" in data,
                    "Dashboard stats contains overdue_actions field",
                    "Missing overdue_actions field"
                )
                
                # Check that overdue_actions is not null/undefined
                self.assert_test(
                    data.get("overdue_actions") is not None,
                    "Dashboard stats overdue_actions is not null",
                    "overdue_actions field is null/undefined"
                )
                
                # Check that overdue_actions is numeric
                self.assert_test(
                    isinstance(data.get("overdue_actions"), (int, float)),
                    "Dashboard stats overdue_actions is numeric",
                    f"overdue_actions is {type(data.get('overdue_actions'))}"
                )
                
                print(f"📊 Current overdue_actions count: {data.get('overdue_actions')}")
                return data.get("overdue_actions", 0)
            
            return None
                
        except Exception as e:
            self.assert_test(False, "Dashboard stats overdue actions field test", f"Exception: {str(e)}")
            return None
    
    def test_actions_api_structure(self):
        """Test that Actions API returns proper data structure with due_date fields"""
        print(f"\n🔍 Testing Actions API Data Structure...")
        
        headers = {"Authorization": f"Bearer {self.token}"}
        
        try:
            response = requests.get(f"{BASE_URL}/actions", headers=headers)
            
            self.assert_test(
                response.status_code == 200,
                "Actions API endpoint returns 200",
                f"Got {response.status_code}: {response.text}"
            )
            
            if response.status_code == 200:
                actions = response.json()
                
                self.assert_test(
                    isinstance(actions, list),
                    "Actions API returns array",
                    f"Actions API returned {type(actions)}"
                )
                
                print(f"📊 Found {len(actions)} actions in system")
                
                # If actions exist, check structure
                if len(actions) > 0:
                    first_action = actions[0]
                    
                    # Check required fields
                    required_fields = ["id", "title", "due_date", "status", "risk_id"]
                    for field in required_fields:
                        self.assert_test(
                            field in first_action,
                            f"Action contains {field} field",
                            f"Missing field: {field}"
                        )
                    
                    # Check due_date format
                    if "due_date" in first_action:
                        due_date = first_action["due_date"]
                        self.assert_test(
                            due_date is not None,
                            "Action due_date is not null",
                            "due_date is null"
                        )
                        
                        # Try to parse due_date
                        try:
                            if isinstance(due_date, str):
                                datetime.fromisoformat(due_date.replace('Z', '+00:00'))
                            elif isinstance(due_date, dict) and "$date" in due_date:
                                # MongoDB date format
                                pass
                            self.assert_test(True, "Action due_date is parseable", "")
                        except:
                            self.assert_test(False, "Action due_date is parseable", f"Cannot parse: {due_date}")
                
                return actions
            
            return []
                
        except Exception as e:
            self.assert_test(False, "Actions API structure test", f"Exception: {str(e)}")
            return []
    
    def create_test_actions_with_different_due_dates(self):
        """Create test actions with different due dates and statuses"""
        print(f"\n🔍 Creating Test Actions with Different Due Dates...")
        
        if not self.test_risk_id:
            print("❌ No test risk available, skipping action creation")
            return False
        
        headers = {"Authorization": f"Bearer {self.token}"}
        current_time = datetime.utcnow()
        
        # Test actions to create
        test_actions = [
            {
                "title": "Overdue Action 1 - Not Started",
                "description": "Action that is overdue and not started",
                "due_date": (current_time - timedelta(days=5)).isoformat() + "Z",
                "status": "not_started"
            },
            {
                "title": "Overdue Action 2 - In Progress", 
                "description": "Action that is overdue but in progress",
                "due_date": (current_time - timedelta(days=3)).isoformat() + "Z",
                "status": "in_progress"
            },
            {
                "title": "Overdue Action 3 - Completed (Should NOT count)",
                "description": "Action that is overdue but completed",
                "due_date": (current_time - timedelta(days=7)).isoformat() + "Z",
                "status": "completed"
            },
            {
                "title": "Future Action - Not Started",
                "description": "Action with future due date",
                "due_date": (current_time + timedelta(days=10)).isoformat() + "Z",
                "status": "not_started"
            },
            {
                "title": "Future Action - In Progress",
                "description": "Action with future due date in progress",
                "due_date": (current_time + timedelta(days=15)).isoformat() + "Z",
                "status": "in_progress"
            }
        ]
        
        created_actions = []
        
        for action_data in test_actions:
            try:
                full_action_data = {
                    "risk_id": self.test_risk_id,
                    "owner_id": "test_user_id",
                    "owner_name": "Test User",
                    "owner_email": "test@company.com",
                    **action_data
                }
                
                response = requests.post(f"{BASE_URL}/actions", json=full_action_data, headers=headers)
                
                if response.status_code == 200:
                    action = response.json()
                    self.test_action_ids.append(action["id"])
                    created_actions.append(action)
                    
                    # Update status if needed (since creation might default to not_started)
                    if action_data["status"] != "not_started":
                        update_response = requests.put(
                            f"{BASE_URL}/actions/{action['id']}", 
                            json={"status": action_data["status"]}, 
                            headers=headers
                        )
                        if update_response.status_code == 200:
                            print(f"✅ Created and updated action: {action_data['title']} (Status: {action_data['status']})")
                        else:
                            print(f"⚠️ Created action but failed to update status: {action_data['title']}")
                    else:
                        print(f"✅ Created action: {action_data['title']} (Status: {action_data['status']})")
                else:
                    print(f"❌ Failed to create action: {action_data['title']} - {response.status_code}")
                    
            except Exception as e:
                print(f"❌ Exception creating action {action_data['title']}: {str(e)}")
        
        self.assert_test(
            len(created_actions) >= 3,
            f"Created test actions with different due dates and statuses",
            f"Only created {len(created_actions)} out of {len(test_actions)} actions"
        )
        
        print(f"📊 Created {len(created_actions)} test actions")
        return len(created_actions) >= 3
    
    def test_overdue_count_logic(self):
        """Test that overdue_actions count includes only actions with due_date < current_time AND status != completed"""
        print(f"\n🔍 Testing Overdue Count Logic...")
        
        headers = {"Authorization": f"Bearer {self.token}"}
        current_time = datetime.utcnow()
        
        try:
            # Get all actions
            response = requests.get(f"{BASE_URL}/actions", headers=headers)
            
            if response.status_code == 200:
                actions = response.json()
                
                # Count overdue actions manually based on expected logic
                expected_overdue_count = 0
                overdue_actions_found = []
                
                for action in actions:
                    try:
                        # Parse due_date
                        due_date_str = action.get("due_date")
                        if isinstance(due_date_str, str):
                            due_date = datetime.fromisoformat(due_date_str.replace('Z', '+00:00'))
                        elif isinstance(due_date_str, dict) and "$date" in due_date_str:
                            # MongoDB date format
                            due_date = datetime.fromisoformat(due_date_str["$date"].replace('Z', '+00:00'))
                        else:
                            continue
                        
                        # Check if overdue and not completed
                        status = action.get("status", "")
                        if due_date < current_time and status != "completed":
                            expected_overdue_count += 1
                            overdue_actions_found.append({
                                "title": action.get("title"),
                                "due_date": due_date_str,
                                "status": status,
                                "days_overdue": (current_time - due_date).days
                            })
                            
                    except Exception as e:
                        print(f"⚠️ Error processing action {action.get('id', 'unknown')}: {str(e)}")
                        continue
                
                print(f"📊 Manual count of overdue actions: {expected_overdue_count}")
                if overdue_actions_found:
                    print("📋 Overdue actions found:")
                    for action in overdue_actions_found:
                        print(f"  - {action['title']} (Status: {action['status']}, Days overdue: {action['days_overdue']})")
                
                # Get dashboard stats
                stats_response = requests.get(f"{BASE_URL}/dashboard/stats", headers=headers)
                
                if stats_response.status_code == 200:
                    stats = stats_response.json()
                    dashboard_overdue_count = stats.get("overdue_actions", 0)
                    
                    print(f"📊 Dashboard overdue_actions count: {dashboard_overdue_count}")
                    
                    self.assert_test(
                        dashboard_overdue_count == expected_overdue_count,
                        f"Dashboard overdue_actions count matches expected count",
                        f"Expected {expected_overdue_count}, got {dashboard_overdue_count}"
                    )
                    
                    # Verify count is not hardcoded to 0
                    if expected_overdue_count > 0:
                        self.assert_test(
                            dashboard_overdue_count > 0,
                            "Dashboard overdue_actions count is not hardcoded to 0",
                            f"Expected > 0, got {dashboard_overdue_count}"
                        )
                    
                    return True
                else:
                    self.assert_test(False, "Get dashboard stats for overdue count verification", f"Status: {stats_response.status_code}")
                    return False
            else:
                self.assert_test(False, "Get actions for overdue count logic test", f"Status: {response.status_code}")
                return False
                
        except Exception as e:
            self.assert_test(False, "Overdue count logic test", f"Exception: {str(e)}")
            return False
    
    def test_edge_cases(self):
        """Test edge cases for overdue actions functionality"""
        print(f"\n🔍 Testing Edge Cases...")
        
        headers = {"Authorization": f"Bearer {self.token}"}
        
        # Test 1: Dashboard stats with no actions
        print("Testing dashboard behavior...")
        try:
            response = requests.get(f"{BASE_URL}/dashboard/stats", headers=headers)
            
            if response.status_code == 200:
                data = response.json()
                overdue_count = data.get("overdue_actions", -1)
                
                self.assert_test(
                    overdue_count >= 0,
                    "Dashboard overdue_actions count is non-negative",
                    f"Got negative count: {overdue_count}"
                )
                
                self.assert_test(
                    isinstance(overdue_count, (int, float)),
                    "Dashboard overdue_actions count is numeric",
                    f"Got type: {type(overdue_count)}"
                )
            else:
                self.assert_test(False, "Dashboard stats edge case test", f"Status: {response.status_code}")
                
        except Exception as e:
            self.assert_test(False, "Dashboard stats edge case test", f"Exception: {str(e)}")
        
        # Test 2: Actions API handles empty results
        print("Testing actions API behavior...")
        try:
            response = requests.get(f"{BASE_URL}/actions", headers=headers)
            
            if response.status_code == 200:
                actions = response.json()
                
                self.assert_test(
                    isinstance(actions, list),
                    "Actions API returns array even when empty",
                    f"Got type: {type(actions)}"
                )
            else:
                self.assert_test(False, "Actions API edge case test", f"Status: {response.status_code}")
                
        except Exception as e:
            self.assert_test(False, "Actions API edge case test", f"Exception: {str(e)}")
    
    def test_data_structure_completeness(self):
        """Test that Action objects contain all required fields"""
        print(f"\n🔍 Testing Action Data Structure Completeness...")
        
        headers = {"Authorization": f"Bearer {self.token}"}
        
        try:
            response = requests.get(f"{BASE_URL}/actions", headers=headers)
            
            if response.status_code == 200:
                actions = response.json()
                
                if len(actions) > 0:
                    # Check first action for required fields
                    first_action = actions[0]
                    
                    required_fields = [
                        "id", "title", "description", "risk_id", "owner_id", 
                        "owner_name", "owner_email", "due_date", "status", 
                        "progress_percentage", "created_at", "updated_at"
                    ]
                    
                    for field in required_fields:
                        self.assert_test(
                            field in first_action,
                            f"Action object contains required field: {field}",
                            f"Missing required field: {field}"
                        )
                    
                    # Check status values are valid
                    valid_statuses = ["not_started", "in_progress", "completed", "overdue"]
                    status = first_action.get("status")
                    self.assert_test(
                        status in valid_statuses,
                        f"Action status is valid",
                        f"Invalid status: {status}, expected one of {valid_statuses}"
                    )
                    
                    # Check progress_percentage is valid
                    progress = first_action.get("progress_percentage")
                    if progress is not None:
                        self.assert_test(
                            0 <= progress <= 100,
                            f"Action progress_percentage is valid (0-100)",
                            f"Invalid progress: {progress}"
                        )
                    
                    print(f"📊 Action data structure validation completed for {len(actions)} actions")
                else:
                    print("ℹ️ No actions found for data structure validation")
                    
        except Exception as e:
            self.assert_test(False, "Action data structure test", f"Exception: {str(e)}")
    
    def cleanup_test_data(self):
        """Clean up test data created during testing"""
        if not self.test_action_ids and not self.test_risk_id:
            return
            
        print(f"\n🧹 Cleaning up test data...")
        headers = {"Authorization": f"Bearer {self.token}"}
        
        # Delete test actions
        for action_id in self.test_action_ids:
            try:
                response = requests.delete(f"{BASE_URL}/actions/{action_id}", headers=headers)
                if response.status_code == 200:
                    print(f"✅ Deleted test action: {action_id}")
                else:
                    print(f"⚠️ Could not delete test action {action_id}: {response.status_code}")
            except Exception as e:
                print(f"⚠️ Error deleting test action {action_id}: {str(e)}")
        
        # Delete test risk
        if self.test_risk_id:
            try:
                response = requests.delete(f"{BASE_URL}/risks/{self.test_risk_id}", headers=headers)
                if response.status_code == 200:
                    print(f"✅ Deleted test risk: {self.test_risk_id}")
                else:
                    print(f"⚠️ Could not delete test risk {self.test_risk_id}: {response.status_code}")
            except Exception as e:
                print(f"⚠️ Error deleting test risk {self.test_risk_id}: {str(e)}")
    
    def run_all_tests(self):
        """Run all overdue actions tests"""
        print("🚀 Starting Overdue Actions Dashboard Card Functionality Tests")
        print(f"Backend URL: {BASE_URL}")
        
        if not self.authenticate():
            print("❌ Cannot proceed without authentication")
            return False
        
        try:
            # Test 1: Dashboard Stats API - overdue_actions field
            initial_overdue_count = self.test_dashboard_stats_overdue_actions_field()
            
            # Test 2: Actions API structure
            self.test_actions_api_structure()
            
            # Test 3: Create test risk for actions
            if self.create_test_risk():
                # Test 4: Create test actions with different due dates
                if self.create_test_actions_with_different_due_dates():
                    # Test 5: Verify overdue count logic
                    self.test_overdue_count_logic()
            
            # Test 6: Data structure completeness
            self.test_data_structure_completeness()
            
            # Test 7: Edge cases
            self.test_edge_cases()
            
        finally:
            # Always cleanup test data
            self.cleanup_test_data()
        
        self.print_summary()
        
        return self.failed == 0

if __name__ == "__main__":
    test_suite = OverdueActionsTest()
    success = test_suite.run_all_tests()
    
    if success:
        print("\n🎉 All overdue actions tests passed!")
    else:
        print(f"\n💥 {test_suite.failed} test(s) failed!")
        exit(1)