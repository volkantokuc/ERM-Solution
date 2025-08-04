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

class DynamicCommunicationTest:
    """Test suite for Dynamic Communication between Actions and Risk Register/Dashboard"""
    
    def __init__(self):
        self.passed = 0
        self.failed = 0
        self.errors = []
        self.token = None
        self.test_risk_ids = []  # Track created test risks for cleanup
        self.test_action_ids = []  # Track created test actions for cleanup
        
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
        print(f"DYNAMIC COMMUNICATION TEST SUMMARY: {self.passed}/{total} tests passed")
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
    
    def test_risk_dropdown_population(self):
        """Test 1: Risk Dropdown Population - verify GET /api/risks returns actual risks for action form dropdown"""
        print(f"\n🔍 Test 1: Risk Dropdown Population...")
        
        headers = {"Authorization": f"Bearer {self.token}"}
        
        try:
            # First, create a test risk to ensure we have data
            risk_data = {
                "title": "Test Risk for Action Dropdown",
                "description": "This risk will be used to test action dropdown population",
                "category": "operational",
                "owner_id": "test_user_id",
                "owner_name": "Test User",
                "owner_email": "test@company.com",
                "likelihood": 45.0,
                "impact": 8.0,
                "impact_unit": "score",
                "tags": ["test", "dropdown"]
            }
            
            response = requests.post(f"{BASE_URL}/risks", json=risk_data, headers=headers)
            
            if response.status_code == 200:
                risk = response.json()
                risk_id = risk["id"]
                self.test_risk_ids.append(risk_id)
                
                # Now test GET /api/risks endpoint
                response = requests.get(f"{BASE_URL}/risks", headers=headers)
                
                self.assert_test(
                    response.status_code == 200,
                    "GET /api/risks returns 200 status",
                    f"Got {response.status_code}: {response.text}"
                )
                
                if response.status_code == 200:
                    risks_data = response.json()
                    
                    # Check if response contains risks array
                    self.assert_test(
                        "risks" in risks_data or isinstance(risks_data, list),
                        "Response contains risks data",
                        "No risks array found in response"
                    )
                    
                    # Get risks array
                    risks = risks_data.get("risks", risks_data) if isinstance(risks_data, dict) else risks_data
                    
                    self.assert_test(
                        len(risks) > 0,
                        "Risks endpoint returns actual risk data (not empty)",
                        f"Found {len(risks)} risks"
                    )
                    
                    # Verify our test risk is in the list
                    test_risk_found = False
                    for risk in risks:
                        if risk.get("id") == risk_id:
                            test_risk_found = True
                            
                            # Verify required fields for dropdown
                            required_fields = ["id", "title", "description", "category", "owner_name"]
                            for field in required_fields:
                                self.assert_test(
                                    field in risk and risk[field] is not None,
                                    f"Risk has required field '{field}' for dropdown",
                                    f"Missing or null field: {field}"
                                )
                            break
                    
                    self.assert_test(
                        test_risk_found,
                        "Created test risk appears in risks list (dynamic data)",
                        "Test risk not found in risks endpoint"
                    )
                    
                    print(f"📊 Found {len(risks)} risks available for action dropdown")
                    
            else:
                self.assert_test(False, "Create test risk for dropdown test", f"Status: {response.status_code}")
                
        except Exception as e:
            self.assert_test(False, "Risk dropdown population test", f"Exception: {str(e)}")
    
    def test_action_risk_relationship(self):
        """Test 2: Action-Risk Relationship - test creating action with specific risk_id and verify it's properly linked"""
        print(f"\n🔍 Test 2: Action-Risk Relationship...")
        
        headers = {"Authorization": f"Bearer {self.token}"}
        
        try:
            # Create a test risk first
            risk_data = {
                "title": "Risk for Action Relationship Test",
                "description": "This risk will have an action linked to it",
                "category": "financial",
                "owner_id": "test_user_id",
                "owner_name": "Test User",
                "owner_email": "test@company.com",
                "likelihood": 60.0,
                "impact": 12.0,
                "impact_unit": "amount",
                "tags": ["test", "action-link"]
            }
            
            response = requests.post(f"{BASE_URL}/risks", json=risk_data, headers=headers)
            
            if response.status_code == 200:
                risk = response.json()
                risk_id = risk["id"]
                self.test_risk_ids.append(risk_id)
                
                # Create an action linked to this risk
                action_data = {
                    "risk_id": risk_id,
                    "title": "Mitigate Financial Risk",
                    "description": "Action to reduce the financial risk impact",
                    "owner_id": "test_user_id",
                    "owner_name": "Test User",
                    "owner_email": "test@company.com",
                    "due_date": (datetime.utcnow() + timedelta(days=30)).isoformat() + "Z"
                }
                
                response = requests.post(f"{BASE_URL}/actions", json=action_data, headers=headers)
                
                self.assert_test(
                    response.status_code == 200,
                    "Action creation with risk_id returns 200",
                    f"Got {response.status_code}: {response.text}"
                )
                
                if response.status_code == 200:
                    action = response.json()
                    action_id = action["id"]
                    self.test_action_ids.append(action_id)
                    
                    # Verify action is properly linked to risk
                    self.assert_test(
                        action.get("risk_id") == risk_id,
                        "Action is properly linked to risk (risk_id matches)",
                        f"Expected risk_id: {risk_id}, Got: {action.get('risk_id')}"
                    )
                    
                    # Get actions and verify the relationship
                    response = requests.get(f"{BASE_URL}/actions", headers=headers)
                    
                    if response.status_code == 200:
                        actions_data = response.json()
                        actions = actions_data.get("actions", actions_data) if isinstance(actions_data, dict) else actions_data
                        
                        # Find our test action
                        test_action_found = False
                        for act in actions:
                            if act.get("id") == action_id:
                                test_action_found = True
                                
                                self.assert_test(
                                    act.get("risk_id") == risk_id,
                                    "Action-Risk relationship persisted in database",
                                    f"Expected risk_id: {risk_id}, Got: {act.get('risk_id')}"
                                )
                                
                                # Verify action has all required fields
                                required_fields = ["id", "risk_id", "title", "description", "owner_name", "due_date", "status"]
                                for field in required_fields:
                                    self.assert_test(
                                        field in act and act[field] is not None,
                                        f"Action has required field '{field}'",
                                        f"Missing or null field: {field}"
                                    )
                                break
                        
                        self.assert_test(
                            test_action_found,
                            "Created action appears in actions list with proper risk link",
                            "Test action not found in actions endpoint"
                        )
                        
                        print(f"📊 Action {action_id} successfully linked to Risk {risk_id}")
                    
                else:
                    self.assert_test(False, "Create action with risk_id", f"Status: {response.status_code}")
            else:
                self.assert_test(False, "Create test risk for action relationship", f"Status: {response.status_code}")
                
        except Exception as e:
            self.assert_test(False, "Action-Risk relationship test", f"Exception: {str(e)}")
    
    def test_dashboard_overdue_actions_dynamic(self):
        """Test 3: Dashboard Updates - test GET /api/dashboard/stats dynamically calculates overdue_actions"""
        print(f"\n🔍 Test 3: Dashboard Overdue Actions Dynamic Calculation...")
        
        headers = {"Authorization": f"Bearer {self.token}"}
        
        try:
            # Get initial dashboard stats
            response = requests.get(f"{BASE_URL}/dashboard/stats", headers=headers)
            
            self.assert_test(
                response.status_code == 200,
                "Dashboard stats endpoint returns 200",
                f"Got {response.status_code}: {response.text}"
            )
            
            if response.status_code == 200:
                initial_stats = response.json()
                initial_overdue = initial_stats.get("overdue_actions", 0)
                
                self.assert_test(
                    "overdue_actions" in initial_stats,
                    "Dashboard stats contains overdue_actions field",
                    "Missing overdue_actions field"
                )
                
                self.assert_test(
                    isinstance(initial_overdue, (int, float)),
                    "overdue_actions is numeric",
                    f"overdue_actions is {type(initial_overdue)}"
                )
                
                # Create a risk for the overdue action
                risk_data = {
                    "title": "Risk for Overdue Action Test",
                    "description": "Risk to test overdue action counting",
                    "category": "compliance_reputational",
                    "owner_id": "test_user_id",
                    "owner_name": "Test User",
                    "owner_email": "test@company.com",
                    "likelihood": 30.0,
                    "impact": 5.0,
                    "impact_unit": "score",
                    "tags": ["test", "overdue"]
                }
                
                response = requests.post(f"{BASE_URL}/risks", json=risk_data, headers=headers)
                
                if response.status_code == 200:
                    risk = response.json()
                    risk_id = risk["id"]
                    self.test_risk_ids.append(risk_id)
                    
                    # Create an overdue action (due date in the past)
                    overdue_action_data = {
                        "risk_id": risk_id,
                        "title": "Overdue Compliance Action",
                        "description": "This action is overdue to test dashboard counting",
                        "owner_id": "test_user_id",
                        "owner_name": "Test User",
                        "owner_email": "test@company.com",
                        "due_date": (datetime.utcnow() - timedelta(days=5)).isoformat() + "Z"  # 5 days overdue
                    }
                    
                    response = requests.post(f"{BASE_URL}/actions", json=overdue_action_data, headers=headers)
                    
                    if response.status_code == 200:
                        action = response.json()
                        action_id = action["id"]
                        self.test_action_ids.append(action_id)
                        
                        # Wait a moment for database consistency
                        time.sleep(1)
                        
                        # Get updated dashboard stats
                        response = requests.get(f"{BASE_URL}/dashboard/stats", headers=headers)
                        
                        if response.status_code == 200:
                            updated_stats = response.json()
                            updated_overdue = updated_stats.get("overdue_actions", 0)
                            
                            self.assert_test(
                                updated_overdue > initial_overdue,
                                "Dashboard overdue_actions count increased after creating overdue action",
                                f"Initial: {initial_overdue}, Updated: {updated_overdue}"
                            )
                            
                            self.assert_test(
                                updated_overdue == initial_overdue + 1,
                                "Dashboard overdue_actions count increased by exactly 1",
                                f"Expected: {initial_overdue + 1}, Got: {updated_overdue}"
                            )
                            
                            print(f"📊 Dashboard overdue actions: {initial_overdue} → {updated_overdue} (dynamic calculation verified)")
                            
                        else:
                            self.assert_test(False, "Get updated dashboard stats", f"Status: {response.status_code}")
                    else:
                        self.assert_test(False, "Create overdue action", f"Status: {response.status_code}")
                else:
                    self.assert_test(False, "Create risk for overdue action test", f"Status: {response.status_code}")
            else:
                self.assert_test(False, "Get initial dashboard stats", f"Status: {response.status_code}")
                
        except Exception as e:
            self.assert_test(False, "Dashboard overdue actions dynamic test", f"Exception: {str(e)}")
    
    def test_cross_page_communication(self):
        """Test 4: Cross-Page Communication - create action, update status, verify dashboard updates"""
        print(f"\n🔍 Test 4: Cross-Page Communication...")
        
        headers = {"Authorization": f"Bearer {self.token}"}
        
        try:
            # Create a risk
            risk_data = {
                "title": "Risk for Cross-Page Communication Test",
                "description": "Risk to test cross-page communication between actions and dashboard",
                "category": "strategic",
                "owner_id": "test_user_id",
                "owner_name": "Test User",
                "owner_email": "test@company.com",
                "likelihood": 75.0,
                "impact": 15.0,
                "impact_unit": "score",
                "tags": ["test", "cross-page"]
            }
            
            response = requests.post(f"{BASE_URL}/risks", json=risk_data, headers=headers)
            
            if response.status_code == 200:
                risk = response.json()
                risk_id = risk["id"]
                self.test_risk_ids.append(risk_id)
                
                # Get initial dashboard stats
                response = requests.get(f"{BASE_URL}/dashboard/stats", headers=headers)
                initial_stats = response.json() if response.status_code == 200 else {}
                initial_overdue = initial_stats.get("overdue_actions", 0)
                
                # Create an overdue action
                action_data = {
                    "risk_id": risk_id,
                    "title": "Strategic Action for Cross-Page Test",
                    "description": "Action to test cross-page communication",
                    "owner_id": "test_user_id",
                    "owner_name": "Test User",
                    "owner_email": "test@company.com",
                    "due_date": (datetime.utcnow() - timedelta(days=2)).isoformat() + "Z"  # 2 days overdue
                }
                
                response = requests.post(f"{BASE_URL}/actions", json=action_data, headers=headers)
                
                if response.status_code == 200:
                    action = response.json()
                    action_id = action["id"]
                    self.test_action_ids.append(action_id)
                    
                    # Wait for database consistency
                    time.sleep(1)
                    
                    # Verify dashboard shows increased overdue count
                    response = requests.get(f"{BASE_URL}/dashboard/stats", headers=headers)
                    
                    if response.status_code == 200:
                        stats_after_create = response.json()
                        overdue_after_create = stats_after_create.get("overdue_actions", 0)
                        
                        self.assert_test(
                            overdue_after_create > initial_overdue,
                            "Dashboard shows increased overdue count after action creation",
                            f"Initial: {initial_overdue}, After create: {overdue_after_create}"
                        )
                        
                        # Now update the action status to completed
                        update_data = {
                            "status": "completed",
                            "progress_percentage": 100
                        }
                        
                        response = requests.put(f"{BASE_URL}/actions/{action_id}", json=update_data, headers=headers)
                        
                        self.assert_test(
                            response.status_code == 200,
                            "Action status update to completed returns 200",
                            f"Got {response.status_code}: {response.text}"
                        )
                        
                        if response.status_code == 200:
                            # Wait for database consistency
                            time.sleep(1)
                            
                            # Verify dashboard shows decreased overdue count
                            response = requests.get(f"{BASE_URL}/dashboard/stats", headers=headers)
                            
                            if response.status_code == 200:
                                stats_after_complete = response.json()
                                overdue_after_complete = stats_after_complete.get("overdue_actions", 0)
                                
                                self.assert_test(
                                    overdue_after_complete < overdue_after_create,
                                    "Dashboard shows decreased overdue count after action completion",
                                    f"After create: {overdue_after_create}, After complete: {overdue_after_complete}"
                                )
                                
                                self.assert_test(
                                    overdue_after_complete == initial_overdue,
                                    "Dashboard overdue count returns to initial value after completion",
                                    f"Initial: {initial_overdue}, Final: {overdue_after_complete}"
                                )
                                
                                print(f"📊 Cross-page communication verified: {initial_overdue} → {overdue_after_create} → {overdue_after_complete}")
                                
                            else:
                                self.assert_test(False, "Get dashboard stats after completion", f"Status: {response.status_code}")
                        else:
                            self.assert_test(False, "Update action status to completed", f"Status: {response.status_code}")
                    else:
                        self.assert_test(False, "Get dashboard stats after action creation", f"Status: {response.status_code}")
                else:
                    self.assert_test(False, "Create action for cross-page test", f"Status: {response.status_code}")
            else:
                self.assert_test(False, "Create risk for cross-page test", f"Status: {response.status_code}")
                
        except Exception as e:
            self.assert_test(False, "Cross-page communication test", f"Exception: {str(e)}")
    
    def test_data_consistency_risk_updates(self):
        """Test 5: Data Consistency - verify when risks are updated, action's related risk info reflects changes"""
        print(f"\n🔍 Test 5: Data Consistency - Risk Updates Reflection...")
        
        headers = {"Authorization": f"Bearer {self.token}"}
        
        try:
            # Create a risk
            risk_data = {
                "title": "Original Risk Title for Consistency Test",
                "description": "Original description for data consistency testing",
                "category": "external",
                "owner_id": "test_user_id",
                "owner_name": "Original Owner",
                "owner_email": "original@company.com",
                "likelihood": 40.0,
                "impact": 6.0,
                "impact_unit": "score",
                "tags": ["test", "consistency"]
            }
            
            response = requests.post(f"{BASE_URL}/risks", json=risk_data, headers=headers)
            
            if response.status_code == 200:
                risk = response.json()
                risk_id = risk["id"]
                self.test_risk_ids.append(risk_id)
                
                # Create an action linked to this risk
                action_data = {
                    "risk_id": risk_id,
                    "title": "Action for Data Consistency Test",
                    "description": "Action to test data consistency when risk is updated",
                    "owner_id": "test_user_id",
                    "owner_name": "Test User",
                    "owner_email": "test@company.com",
                    "due_date": (datetime.utcnow() + timedelta(days=15)).isoformat() + "Z"
                }
                
                response = requests.post(f"{BASE_URL}/actions", json=action_data, headers=headers)
                
                if response.status_code == 200:
                    action = response.json()
                    action_id = action["id"]
                    self.test_action_ids.append(action_id)
                    
                    # Verify initial action-risk relationship
                    self.assert_test(
                        action.get("risk_id") == risk_id,
                        "Action initially linked to correct risk",
                        f"Expected: {risk_id}, Got: {action.get('risk_id')}"
                    )
                    
                    # Update the risk
                    risk_update_data = {
                        "title": "Updated Risk Title for Consistency Test",
                        "description": "Updated description to test data consistency",
                        "likelihood": 80.0,
                        "impact": 10.0
                    }
                    
                    response = requests.put(f"{BASE_URL}/risks/{risk_id}", json=risk_update_data, headers=headers)
                    
                    self.assert_test(
                        response.status_code == 200,
                        "Risk update returns 200",
                        f"Got {response.status_code}: {response.text}"
                    )
                    
                    if response.status_code == 200:
                        updated_risk = response.json()
                        
                        # Verify risk was updated
                        self.assert_test(
                            updated_risk.get("title") == "Updated Risk Title for Consistency Test",
                            "Risk title was updated successfully",
                            f"Expected updated title, got: {updated_risk.get('title')}"
                        )
                        
                        # Wait for database consistency
                        time.sleep(1)
                        
                        # Get the action again and verify it still references the correct risk
                        response = requests.get(f"{BASE_URL}/actions/{action_id}", headers=headers)
                        
                        if response.status_code == 200:
                            updated_action = response.json()
                            
                            self.assert_test(
                                updated_action.get("risk_id") == risk_id,
                                "Action still references correct risk after risk update",
                                f"Expected: {risk_id}, Got: {updated_action.get('risk_id')}"
                            )
                            
                            # Get the updated risk to verify consistency
                            response = requests.get(f"{BASE_URL}/risks/{risk_id}", headers=headers)
                            
                            if response.status_code == 200:
                                current_risk = response.json()
                                
                                self.assert_test(
                                    current_risk.get("title") == "Updated Risk Title for Consistency Test",
                                    "Risk information is consistent and accessible",
                                    f"Risk title: {current_risk.get('title')}"
                                )
                                
                                # Verify risk score was recalculated
                                expected_score = 10.0 * (80.0 / 100)  # 8.0
                                self.assert_test(
                                    abs(current_risk.get("inherent_score", 0) - expected_score) < 0.01,
                                    "Risk score recalculated after update",
                                    f"Expected: {expected_score}, Got: {current_risk.get('inherent_score')}"
                                )
                                
                                print(f"📊 Data consistency verified: Risk {risk_id} updated, Action {action_id} maintains relationship")
                                
                            else:
                                self.assert_test(False, "Get updated risk for consistency check", f"Status: {response.status_code}")
                        else:
                            self.assert_test(False, "Get action after risk update", f"Status: {response.status_code}")
                    else:
                        self.assert_test(False, "Update risk for consistency test", f"Status: {response.status_code}")
                else:
                    self.assert_test(False, "Create action for consistency test", f"Status: {response.status_code}")
            else:
                self.assert_test(False, "Create risk for consistency test", f"Status: {response.status_code}")
                
        except Exception as e:
            self.assert_test(False, "Data consistency test", f"Exception: {str(e)}")
    
    def test_system_not_hardcoded(self):
        """Test 6: Verify system is NOT hardcoded by testing multiple dynamic scenarios"""
        print(f"\n🔍 Test 6: System NOT Hardcoded Verification...")
        
        headers = {"Authorization": f"Bearer {self.token}"}
        
        try:
            # Test multiple risks and actions to prove dynamic behavior
            test_scenarios = [
                {
                    "risk": {
                        "title": "Dynamic Test Risk 1",
                        "category": "financial",
                        "likelihood": 25.0,
                        "impact": 4.0
                    },
                    "action_count": 2
                },
                {
                    "risk": {
                        "title": "Dynamic Test Risk 2", 
                        "category": "operational",
                        "likelihood": 65.0,
                        "impact": 9.0
                    },
                    "action_count": 1
                },
                {
                    "risk": {
                        "title": "Dynamic Test Risk 3",
                        "category": "market",
                        "likelihood": 90.0,
                        "impact": 12.0
                    },
                    "action_count": 3
                }
            ]
            
            created_risks = []
            created_actions = []
            
            # Create multiple risks and actions
            for i, scenario in enumerate(test_scenarios):
                # Create risk
                risk_data = {
                    "title": scenario["risk"]["title"],
                    "description": f"Dynamic test risk {i+1} to prove system is not hardcoded",
                    "category": scenario["risk"]["category"],
                    "owner_id": "test_user_id",
                    "owner_name": "Test User",
                    "owner_email": "test@company.com",
                    "likelihood": scenario["risk"]["likelihood"],
                    "impact": scenario["risk"]["impact"],
                    "impact_unit": "score",
                    "tags": ["test", "dynamic", f"scenario_{i+1}"]
                }
                
                response = requests.post(f"{BASE_URL}/risks", json=risk_data, headers=headers)
                
                if response.status_code == 200:
                    risk = response.json()
                    risk_id = risk["id"]
                    self.test_risk_ids.append(risk_id)
                    created_risks.append(risk)
                    
                    # Create multiple actions for this risk
                    for j in range(scenario["action_count"]):
                        action_data = {
                            "risk_id": risk_id,
                            "title": f"Dynamic Action {j+1} for Risk {i+1}",
                            "description": f"Action {j+1} to prove dynamic behavior",
                            "owner_id": "test_user_id",
                            "owner_name": "Test User",
                            "owner_email": "test@company.com",
                            "due_date": (datetime.utcnow() + timedelta(days=10+j)).isoformat() + "Z"
                        }
                        
                        response = requests.post(f"{BASE_URL}/actions", json=action_data, headers=headers)
                        
                        if response.status_code == 200:
                            action = response.json()
                            self.test_action_ids.append(action["id"])
                            created_actions.append(action)
            
            # Verify all risks are accessible
            response = requests.get(f"{BASE_URL}/risks", headers=headers)
            
            if response.status_code == 200:
                risks_data = response.json()
                risks = risks_data.get("risks", risks_data) if isinstance(risks_data, dict) else risks_data
                
                # Check that all our created risks are present
                found_risks = 0
                for created_risk in created_risks:
                    for risk in risks:
                        if risk.get("id") == created_risk["id"]:
                            found_risks += 1
                            break
                
                self.assert_test(
                    found_risks == len(created_risks),
                    f"All {len(created_risks)} dynamically created risks are accessible",
                    f"Found {found_risks} out of {len(created_risks)} risks"
                )
            
            # Verify all actions are accessible
            response = requests.get(f"{BASE_URL}/actions", headers=headers)
            
            if response.status_code == 200:
                actions_data = response.json()
                actions = actions_data.get("actions", actions_data) if isinstance(actions_data, dict) else actions_data
                
                # Check that all our created actions are present
                found_actions = 0
                for created_action in created_actions:
                    for action in actions:
                        if action.get("id") == created_action["id"]:
                            found_actions += 1
                            break
                
                self.assert_test(
                    found_actions == len(created_actions),
                    f"All {len(created_actions)} dynamically created actions are accessible",
                    f"Found {found_actions} out of {len(created_actions)} actions"
                )
            
            # Verify dashboard reflects dynamic data
            response = requests.get(f"{BASE_URL}/dashboard/stats", headers=headers)
            
            if response.status_code == 200:
                stats = response.json()
                
                self.assert_test(
                    stats.get("total_risks", 0) >= len(created_risks),
                    "Dashboard total_risks reflects dynamically created risks",
                    f"Dashboard shows {stats.get('total_risks')} risks, expected at least {len(created_risks)}"
                )
                
                self.assert_test(
                    stats.get("total_actions", 0) >= len(created_actions),
                    "Dashboard total_actions reflects dynamically created actions",
                    f"Dashboard shows {stats.get('total_actions')} actions, expected at least {len(created_actions)}"
                )
            
            print(f"📊 Dynamic behavior verified: Created {len(created_risks)} risks and {len(created_actions)} actions")
            
        except Exception as e:
            self.assert_test(False, "System not hardcoded verification", f"Exception: {str(e)}")
    
    def cleanup_test_data(self):
        """Clean up test data created during testing"""
        if not self.test_action_ids and not self.test_risk_ids:
            return
            
        print(f"\n🧹 Cleaning up test data...")
        headers = {"Authorization": f"Bearer {self.token}"}
        
        # Clean up actions first (they reference risks)
        for action_id in self.test_action_ids:
            try:
                response = requests.delete(f"{BASE_URL}/actions/{action_id}", headers=headers)
                if response.status_code == 200:
                    print(f"✅ Deleted test action: {action_id}")
                else:
                    print(f"⚠️ Could not delete test action {action_id}: {response.status_code}")
            except Exception as e:
                print(f"⚠️ Error deleting test action {action_id}: {str(e)}")
        
        # Clean up risks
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
        """Run all dynamic communication tests"""
        print("🚀 Starting Dynamic Communication Tests")
        print("Testing communication between Actions and Risk Register/Dashboard")
        print(f"Backend URL: {BASE_URL}")
        
        if not self.authenticate():
            print("❌ Cannot proceed without authentication")
            return False
        
        try:
            # Run all tests
            self.test_risk_dropdown_population()
            self.test_action_risk_relationship()
            self.test_dashboard_overdue_actions_dynamic()
            self.test_cross_page_communication()
            self.test_data_consistency_risk_updates()
            self.test_system_not_hardcoded()
            
        finally:
            # Always cleanup test data
            self.cleanup_test_data()
        
        self.print_summary()
        
        return self.failed == 0

if __name__ == "__main__":
    test_suite = DynamicCommunicationTest()
    success = test_suite.run_all_tests()
    
    if success:
        print("\n🎉 All dynamic communication tests passed!")
        print("✅ System is NOT hardcoded - dynamic communication verified")
    else:
        print("\n❌ Some tests failed - check the summary above")
        print("⚠️ Dynamic communication may have issues")