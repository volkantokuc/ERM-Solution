import requests
import json
from datetime import datetime, timedelta
import logging

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Base URL from frontend/.env
BASE_URL = "https://296fe896-dbab-4643-9cef-30486580cbb2.preview.emergentagent.com/api"

class OverdueActionsEdgeCaseTest:
    """Additional edge case tests for Overdue Actions functionality"""
    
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
        print(f"OVERDUE ACTIONS EDGE CASE TEST SUMMARY: {self.passed}/{total} tests passed")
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
        headers = {"Authorization": f"Bearer {self.token}"}
        
        risk_data = {
            "title": "Edge Case Test Risk",
            "description": "Test risk for edge case testing",
            "category": "operational",
            "owner_id": "test_user_id",
            "owner_name": "Test User",
            "owner_email": "test@company.com",
            "likelihood": 50.0,
            "impact": 10.0,
            "impact_unit": "score",
            "tags": ["test", "edge_case"]
        }
        
        try:
            response = requests.post(f"{BASE_URL}/risks", json=risk_data, headers=headers)
            
            if response.status_code == 200:
                risk = response.json()
                self.test_risk_id = risk["id"]
                return True
            return False
                
        except Exception as e:
            return False
    
    def test_completed_actions_not_counted(self):
        """Test that completed actions with past due dates are NOT counted as overdue"""
        print(f"\n🔍 Testing Completed Actions Are Not Counted As Overdue...")
        
        headers = {"Authorization": f"Bearer {self.token}"}
        current_time = datetime.utcnow()
        
        # Get initial overdue count
        response = requests.get(f"{BASE_URL}/dashboard/stats", headers=headers)
        initial_count = 0
        if response.status_code == 200:
            initial_count = response.json().get("overdue_actions", 0)
        
        # Create a completed action with past due date
        action_data = {
            "risk_id": self.test_risk_id,
            "title": "Completed Overdue Action Test",
            "description": "This action is completed but has past due date",
            "owner_id": "test_user_id",
            "owner_name": "Test User",
            "owner_email": "test@company.com",
            "due_date": (current_time - timedelta(days=10)).isoformat() + "Z"
        }
        
        try:
            # Create action
            response = requests.post(f"{BASE_URL}/actions", json=action_data, headers=headers)
            
            if response.status_code == 200:
                action = response.json()
                action_id = action["id"]
                self.test_action_ids.append(action_id)
                
                # Mark as completed
                update_response = requests.put(
                    f"{BASE_URL}/actions/{action_id}", 
                    json={"status": "completed"}, 
                    headers=headers
                )
                
                if update_response.status_code == 200:
                    # Check overdue count hasn't increased
                    stats_response = requests.get(f"{BASE_URL}/dashboard/stats", headers=headers)
                    
                    if stats_response.status_code == 200:
                        new_count = stats_response.json().get("overdue_actions", 0)
                        
                        self.assert_test(
                            new_count == initial_count,
                            "Completed actions with past due dates are NOT counted as overdue",
                            f"Expected count to remain {initial_count}, but got {new_count}"
                        )
                    else:
                        self.assert_test(False, "Get dashboard stats after creating completed action", f"Status: {stats_response.status_code}")
                else:
                    self.assert_test(False, "Update action to completed status", f"Status: {update_response.status_code}")
            else:
                self.assert_test(False, "Create completed action test", f"Status: {response.status_code}")
                
        except Exception as e:
            self.assert_test(False, "Completed actions not counted test", f"Exception: {str(e)}")
    
    def test_future_actions_not_counted(self):
        """Test that actions with future due dates are NOT counted as overdue"""
        print(f"\n🔍 Testing Future Actions Are Not Counted As Overdue...")
        
        headers = {"Authorization": f"Bearer {self.token}"}
        current_time = datetime.utcnow()
        
        # Get initial overdue count
        response = requests.get(f"{BASE_URL}/dashboard/stats", headers=headers)
        initial_count = 0
        if response.status_code == 200:
            initial_count = response.json().get("overdue_actions", 0)
        
        # Create actions with future due dates
        future_actions = [
            {
                "title": "Future Action 1",
                "due_date": (current_time + timedelta(days=1)).isoformat() + "Z",
                "status": "not_started"
            },
            {
                "title": "Future Action 2", 
                "due_date": (current_time + timedelta(days=30)).isoformat() + "Z",
                "status": "in_progress"
            }
        ]
        
        created_count = 0
        
        for action_data in future_actions:
            try:
                full_action_data = {
                    "risk_id": self.test_risk_id,
                    "owner_id": "test_user_id",
                    "owner_name": "Test User",
                    "owner_email": "test@company.com",
                    "description": "Future action test",
                    **action_data
                }
                
                response = requests.post(f"{BASE_URL}/actions", json=full_action_data, headers=headers)
                
                if response.status_code == 200:
                    action = response.json()
                    self.test_action_ids.append(action["id"])
                    created_count += 1
                    
                    # Update status if needed
                    if action_data["status"] != "not_started":
                        requests.put(
                            f"{BASE_URL}/actions/{action['id']}", 
                            json={"status": action_data["status"]}, 
                            headers=headers
                        )
                        
            except Exception as e:
                print(f"⚠️ Error creating future action: {str(e)}")
        
        # Check overdue count hasn't increased
        stats_response = requests.get(f"{BASE_URL}/dashboard/stats", headers=headers)
        
        if stats_response.status_code == 200:
            new_count = stats_response.json().get("overdue_actions", 0)
            
            self.assert_test(
                new_count == initial_count,
                "Future actions are NOT counted as overdue",
                f"Expected count to remain {initial_count}, but got {new_count} after creating {created_count} future actions"
            )
        else:
            self.assert_test(False, "Get dashboard stats after creating future actions", f"Status: {stats_response.status_code}")
    
    def test_boundary_conditions(self):
        """Test boundary conditions for overdue actions"""
        print(f"\n🔍 Testing Boundary Conditions...")
        
        headers = {"Authorization": f"Bearer {self.token}"}
        current_time = datetime.utcnow()
        
        # Get initial overdue count
        response = requests.get(f"{BASE_URL}/dashboard/stats", headers=headers)
        initial_count = 0
        if response.status_code == 200:
            initial_count = response.json().get("overdue_actions", 0)
        
        # Test action due exactly now (should be considered overdue)
        action_data = {
            "risk_id": self.test_risk_id,
            "title": "Boundary Test - Due Now",
            "description": "Action due exactly at current time",
            "owner_id": "test_user_id",
            "owner_name": "Test User",
            "owner_email": "test@company.com",
            "due_date": (current_time - timedelta(seconds=1)).isoformat() + "Z"  # 1 second ago
        }
        
        try:
            response = requests.post(f"{BASE_URL}/actions", json=action_data, headers=headers)
            
            if response.status_code == 200:
                action = response.json()
                self.test_action_ids.append(action["id"])
                
                # Check overdue count increased
                stats_response = requests.get(f"{BASE_URL}/dashboard/stats", headers=headers)
                
                if stats_response.status_code == 200:
                    new_count = stats_response.json().get("overdue_actions", 0)
                    
                    self.assert_test(
                        new_count == initial_count + 1,
                        "Action due 1 second ago is counted as overdue",
                        f"Expected count to increase from {initial_count} to {initial_count + 1}, but got {new_count}"
                    )
                else:
                    self.assert_test(False, "Get dashboard stats for boundary test", f"Status: {stats_response.status_code}")
            else:
                self.assert_test(False, "Create boundary test action", f"Status: {response.status_code}")
                
        except Exception as e:
            self.assert_test(False, "Boundary conditions test", f"Exception: {str(e)}")
    
    def test_mixed_status_scenarios(self):
        """Test mixed scenarios with different action statuses"""
        print(f"\n🔍 Testing Mixed Status Scenarios...")
        
        headers = {"Authorization": f"Bearer {self.token}"}
        current_time = datetime.utcnow()
        
        # Get initial overdue count
        response = requests.get(f"{BASE_URL}/dashboard/stats", headers=headers)
        initial_count = 0
        if response.status_code == 200:
            initial_count = response.json().get("overdue_actions", 0)
        
        # Create actions with different statuses, all overdue
        mixed_actions = [
            {"title": "Mixed Test 1", "status": "not_started"},
            {"title": "Mixed Test 2", "status": "in_progress"},
            {"title": "Mixed Test 3", "status": "overdue"},  # If this status exists
            {"title": "Mixed Test 4", "status": "completed"}  # Should NOT be counted
        ]
        
        expected_increase = 0
        created_actions = []
        
        for action_data in mixed_actions:
            try:
                full_action_data = {
                    "risk_id": self.test_risk_id,
                    "owner_id": "test_user_id",
                    "owner_name": "Test User",
                    "owner_email": "test@company.com",
                    "description": "Mixed status test",
                    "due_date": (current_time - timedelta(days=2)).isoformat() + "Z",
                    **action_data
                }
                
                response = requests.post(f"{BASE_URL}/actions", json=full_action_data, headers=headers)
                
                if response.status_code == 200:
                    action = response.json()
                    self.test_action_ids.append(action["id"])
                    created_actions.append(action)
                    
                    # Update status
                    update_response = requests.put(
                        f"{BASE_URL}/actions/{action['id']}", 
                        json={"status": action_data["status"]}, 
                        headers=headers
                    )
                    
                    # Count expected increase (all except completed)
                    if action_data["status"] != "completed":
                        expected_increase += 1
                        
            except Exception as e:
                print(f"⚠️ Error creating mixed status action: {str(e)}")
        
        # Check final overdue count
        stats_response = requests.get(f"{BASE_URL}/dashboard/stats", headers=headers)
        
        if stats_response.status_code == 200:
            final_count = stats_response.json().get("overdue_actions", 0)
            expected_final_count = initial_count + expected_increase
            
            self.assert_test(
                final_count == expected_final_count,
                f"Mixed status scenario: only non-completed overdue actions counted",
                f"Expected {expected_final_count}, got {final_count} (created {len(created_actions)} actions, {expected_increase} should be overdue)"
            )
        else:
            self.assert_test(False, "Get dashboard stats for mixed status test", f"Status: {stats_response.status_code}")
    
    def test_no_actions_scenario(self):
        """Test dashboard behavior when no actions exist"""
        print(f"\n🔍 Testing No Actions Scenario...")
        
        headers = {"Authorization": f"Bearer {self.token}"}
        
        # Delete all test actions first
        for action_id in self.test_action_ids:
            try:
                requests.delete(f"{BASE_URL}/actions/{action_id}", headers=headers)
            except:
                pass
        
        # Get dashboard stats
        response = requests.get(f"{BASE_URL}/dashboard/stats", headers=headers)
        
        if response.status_code == 200:
            data = response.json()
            overdue_count = data.get("overdue_actions", -1)
            
            self.assert_test(
                overdue_count >= 0,
                "Dashboard handles no actions scenario gracefully",
                f"Expected non-negative count, got {overdue_count}"
            )
            
            self.assert_test(
                isinstance(overdue_count, (int, float)),
                "Dashboard returns numeric overdue count even with no actions",
                f"Got type: {type(overdue_count)}"
            )
        else:
            self.assert_test(False, "Dashboard stats with no actions", f"Status: {response.status_code}")
    
    def cleanup_test_data(self):
        """Clean up test data created during testing"""
        if not self.test_action_ids and not self.test_risk_id:
            return
            
        print(f"\n🧹 Cleaning up edge case test data...")
        headers = {"Authorization": f"Bearer {self.token}"}
        
        # Delete test actions
        for action_id in self.test_action_ids:
            try:
                response = requests.delete(f"{BASE_URL}/actions/{action_id}", headers=headers)
                if response.status_code == 200:
                    print(f"✅ Deleted test action: {action_id}")
            except Exception as e:
                print(f"⚠️ Error deleting test action {action_id}: {str(e)}")
        
        # Delete test risk
        if self.test_risk_id:
            try:
                response = requests.delete(f"{BASE_URL}/risks/{self.test_risk_id}", headers=headers)
                if response.status_code == 200:
                    print(f"✅ Deleted test risk: {self.test_risk_id}")
            except Exception as e:
                print(f"⚠️ Error deleting test risk {self.test_risk_id}: {str(e)}")
    
    def run_all_tests(self):
        """Run all edge case tests"""
        print("🚀 Starting Overdue Actions Edge Case Tests")
        print(f"Backend URL: {BASE_URL}")
        
        if not self.authenticate():
            print("❌ Cannot proceed without authentication")
            return False
        
        if not self.create_test_risk():
            print("❌ Cannot proceed without test risk")
            return False
        
        try:
            # Run edge case tests
            self.test_completed_actions_not_counted()
            self.test_future_actions_not_counted()
            self.test_boundary_conditions()
            self.test_mixed_status_scenarios()
            self.test_no_actions_scenario()
            
        finally:
            # Always cleanup test data
            self.cleanup_test_data()
        
        self.print_summary()
        
        return self.failed == 0

if __name__ == "__main__":
    test_suite = OverdueActionsEdgeCaseTest()
    success = test_suite.run_all_tests()
    
    if success:
        print("\n🎉 All edge case tests passed!")
    else:
        print(f"\n💥 {test_suite.failed} edge case test(s) failed!")
        exit(1)