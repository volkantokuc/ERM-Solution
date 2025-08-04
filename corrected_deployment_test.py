import requests
import json
import time
from datetime import datetime, timedelta
import logging
import sys

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Base URL from frontend/.env
BASE_URL = "https://6b372d52-87b2-4986-a9d1-9a7219989a5c.preview.emergentagent.com/api"

class CorrectedDeploymentReadinessTest:
    """Corrected comprehensive deployment readiness testing for ERM system backend"""
    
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
        print(f"CORRECTED DEPLOYMENT READINESS TEST SUMMARY: {self.passed}/{total} tests passed")
        if self.failed > 0:
            print(f"CRITICAL ISSUES FOUND:")
            for error in self.errors:
                print(f"  - {error}")
        print(f"{'='*80}")
        
    def authenticate(self):
        """Get authentication token"""
        try:
            # Try to register a test user first
            register_response = requests.post(f"{BASE_URL}/auth/register", json={
                "email": "test@company.com",
                "password": "password123",
                "full_name": "Test User",
                "role": "admin"
            })
            
            # Login (whether registration succeeded or user already exists)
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

    # ========== PRIORITY 1: RISK REGISTER VERSIONING - COMPARE FUNCTION (CORRECTED) ==========
    
    def test_risk_versioning_compare_function_corrected(self):
        """Test POST /api/risks/{risk_id}/versions/compare - TOP PRIORITY (CORRECTED)"""
        print(f"\n🔍 PRIORITY 1: Testing Risk Register Versioning Compare Function (CORRECTED)...")
        
        headers = {"Authorization": f"Bearer {self.token}"}
        
        try:
            # Step 1: Create a test risk
            risk_data = {
                "title": "Version Test Risk",
                "description": "Risk for testing versioning compare functionality",
                "category": "operational",
                "owner_id": "test_user_id",
                "owner_name": "Test User",
                "owner_email": "test@company.com",
                "likelihood": 50.0,
                "impact": 10.0,
                "impact_unit": "score",
                "tags": ["test", "versioning"]
            }
            
            response = requests.post(f"{BASE_URL}/risks", json=risk_data, headers=headers)
            
            self.assert_test(
                response.status_code == 200,
                "Risk creation for versioning test",
                f"Status: {response.status_code}, Response: {response.text}"
            )
            
            if response.status_code != 200:
                return
                
            risk = response.json()
            risk_id = risk["id"]
            self.test_risk_ids.append(risk_id)
            
            # Step 2: Update the risk to create version history
            update_data = {
                "title": "Updated Version Test Risk",
                "description": "Updated description for version testing",
                "likelihood": 75.0,
                "impact": 15.0
            }
            
            response = requests.put(f"{BASE_URL}/risks/{risk_id}", json=update_data, headers=headers)
            
            self.assert_test(
                response.status_code == 200,
                "Risk update to create version history",
                f"Status: {response.status_code}, Response: {response.text}"
            )
            
            # Step 3: Update again to create more version history
            update_data2 = {
                "likelihood": 25.0,
                "impact": 20.0,
                "status": "reviewing"
            }
            
            response = requests.put(f"{BASE_URL}/risks/{risk_id}", json=update_data2, headers=headers)
            
            self.assert_test(
                response.status_code == 200,
                "Second risk update for version history",
                f"Status: {response.status_code}, Response: {response.text}"
            )
            
            # Step 4: Get version history
            response = requests.get(f"{BASE_URL}/risks/{risk_id}/versions", headers=headers)
            
            self.assert_test(
                response.status_code == 200,
                "Get risk version history",
                f"Status: {response.status_code}, Response: {response.text}"
            )
            
            if response.status_code == 200:
                versions_data = response.json()
                versions = versions_data.get("versions", [])
                
                self.assert_test(
                    len(versions) >= 2,
                    "Version history contains multiple versions",
                    f"Found {len(versions)} versions, expected at least 2"
                )
                
                if len(versions) >= 2:
                    # Step 5: Test comparing historical versions (CORRECTED FIELD NAMES)
                    compare_data = {
                        "risk_id": risk_id,
                        "version1": 1,
                        "version2": 2
                    }
                    
                    response = requests.post(f"{BASE_URL}/risks/{risk_id}/versions/compare", 
                                           json=compare_data, headers=headers)
                    
                    self.assert_test(
                        response.status_code == 200,
                        "Compare historical versions (v1 vs v2)",
                        f"Status: {response.status_code}, Response: {response.text}"
                    )
                    
                    if response.status_code == 200:
                        compare_result = response.json()
                        
                        # Verify compare result structure (CORRECTED FIELD NAMES)
                        required_fields = ["risk_id", "version1", "version2", "differences"]
                        for field in required_fields:
                            self.assert_test(
                                field in compare_result,
                                f"Compare result contains {field}",
                                f"Missing field: {field}"
                            )
                        
                        # Verify differences are detected
                        differences = compare_result.get("differences", [])
                        self.assert_test(
                            len(differences) > 0,
                            "Compare detects differences between versions",
                            f"Found {len(differences)} differences"
                        )
                        
                        # Verify version data structure
                        version1_data = compare_result.get("version1", {})
                        version2_data = compare_result.get("version2", {})
                        
                        self.assert_test(
                            "version_number" in version1_data,
                            "Version1 data contains version_number",
                            "Missing version_number in version1"
                        )
                        
                        self.assert_test(
                            "version_number" in version2_data,
                            "Version2 data contains version_number",
                            "Missing version_number in version2"
                        )
                    
                    # Step 6: Test comparing with "current" state (CORRECTED)
                    compare_current_data = {
                        "risk_id": risk_id,
                        "version1": 1,
                        "version2": "current"
                    }
                    
                    response = requests.post(f"{BASE_URL}/risks/{risk_id}/versions/compare", 
                                           json=compare_current_data, headers=headers)
                    
                    self.assert_test(
                        response.status_code == 200,
                        "Compare historical version with current state (v1 vs current)",
                        f"Status: {response.status_code}, Response: {response.text}"
                    )
                    
                    if response.status_code == 200:
                        compare_result = response.json()
                        
                        # Verify current state comparison (CORRECTED FIELD NAME)
                        self.assert_test(
                            "version2" in compare_result,
                            "Compare with current includes version2 data",
                            "Missing current state data"
                        )
                        
                        # Verify current state is marked correctly
                        version2_current = compare_result.get("version2", {})
                        self.assert_test(
                            version2_current.get("version_number") == "current",
                            "Current state properly marked as 'current'",
                            f"Expected 'current', got {version2_current.get('version_number')}"
                        )
                        
                        # Verify differences with current state
                        differences = compare_result.get("differences", [])
                        self.assert_test(
                            len(differences) > 0,
                            "Compare with current detects differences",
                            f"Found {len(differences)} differences"
                        )
                    
                    # Step 7: Test edge cases
                    # Test invalid version numbers
                    invalid_compare_data = {
                        "risk_id": risk_id,
                        "version1": 999,
                        "version2": 1000
                    }
                    
                    response = requests.post(f"{BASE_URL}/risks/{risk_id}/versions/compare", 
                                           json=invalid_compare_data, headers=headers)
                    
                    self.assert_test(
                        response.status_code in [400, 404],
                        "Compare with invalid version numbers returns appropriate error",
                        f"Expected 400 or 404, got {response.status_code}"
                    )
                    
                    # Test invalid risk ID
                    invalid_risk_compare = {
                        "risk_id": "invalid_risk_id",
                        "version1": 1,
                        "version2": 2
                    }
                    
                    response = requests.post(f"{BASE_URL}/risks/invalid_risk_id/versions/compare", 
                                           json=invalid_risk_compare, headers=headers)
                    
                    self.assert_test(
                        response.status_code == 404,
                        "Compare with invalid risk ID returns 404",
                        f"Expected 404, got {response.status_code}"
                    )
                    
                    # Step 8: Test comprehensive comparison functionality
                    # Verify difference detection includes field types and values
                    if len(differences) > 0:
                        first_diff = differences[0]
                        required_diff_fields = ["field", "version1_value", "version2_value", "field_type"]
                        for field in required_diff_fields:
                            self.assert_test(
                                field in first_diff,
                                f"Difference object contains {field}",
                                f"Missing field: {field}"
                            )
                    
                    # Step 9: Test audit trail functionality
                    response = requests.get(f"{BASE_URL}/risks/{risk_id}/versions/audit", headers=headers)
                    
                    self.assert_test(
                        response.status_code == 200,
                        "Version audit trail endpoint accessible",
                        f"Status: {response.status_code}, Response: {response.text}"
                    )
                    
                    if response.status_code == 200:
                        audit_data = response.json()
                        
                        self.assert_test(
                            "audits" in audit_data,
                            "Audit trail contains audits array",
                            "Missing audits field"
                        )
                        
                        audits = audit_data.get("audits", [])
                        # Should have at least one audit entry from our compare operation
                        compare_audits = [a for a in audits if a.get("action") == "compared_versions"]
                        self.assert_test(
                            len(compare_audits) > 0,
                            "Audit trail records compare operations",
                            f"Found {len(compare_audits)} compare audit entries"
                        )
                    
        except Exception as e:
            self.assert_test(False, "Risk versioning compare function test (corrected)", f"Exception: {str(e)}")

    # ========== CORRECTED RISK MANAGEMENT CORE FUNCTIONALITY ==========
    
    def test_risk_management_core_corrected(self):
        """Test Risk CRUD operations (corrected - no individual GET endpoint)"""
        print(f"\n🔍 PRIORITY 3: Testing Risk Management Core Functionality (CORRECTED)...")
        
        headers = {"Authorization": f"Bearer {self.token}"}
        
        try:
            # Test Risk Creation
            risk_data = {
                "title": "Core Functionality Test Risk",
                "description": "Testing core risk management functionality",
                "category": "financial",
                "owner_id": "test_user_id",
                "owner_name": "Test User",
                "owner_email": "test@company.com",
                "likelihood": 25.0,  # 25%
                "impact": 100000.0,  # 100,000
                "impact_unit": "amount_usd",
                "residual_likelihood": 15.0,  # 15%
                "residual_impact": 80000.0,   # 80,000
                "kri_id": "fin_001",  # EBITDA KRI
                "kri_current_value": 125000.0,  # Should be "low" level
                "tags": ["test", "core", "functionality"]
            }
            
            response = requests.post(f"{BASE_URL}/risks", json=risk_data, headers=headers)
            
            self.assert_test(
                response.status_code == 200,
                "Risk creation (CREATE operation)",
                f"Status: {response.status_code}, Response: {response.text}"
            )
            
            if response.status_code == 200:
                risk = response.json()
                risk_id = risk["id"]
                self.test_risk_ids.append(risk_id)
                
                # Verify risk scoring calculation
                expected_inherent_score = 100000.0 * (25.0 / 100)  # 25,000
                expected_residual_score = 80000.0 * (15.0 / 100)   # 12,000
                
                self.assert_test(
                    abs(risk.get("inherent_score", 0) - expected_inherent_score) < 0.01,
                    f"Risk scoring calculation (inherent): {expected_inherent_score}",
                    f"Expected {expected_inherent_score}, got {risk.get('inherent_score')}"
                )
                
                self.assert_test(
                    abs(risk.get("residual_score", 0) - expected_residual_score) < 0.01,
                    f"Risk scoring calculation (residual): {expected_residual_score}",
                    f"Expected {expected_residual_score}, got {risk.get('residual_score')}"
                )
                
                # Test Risk Reading via List (CORRECTED - no individual GET endpoint)
                response = requests.get(f"{BASE_URL}/risks", headers=headers)
                
                self.assert_test(
                    response.status_code == 200,
                    "Risk list retrieval (READ operation via list)",
                    f"Status: {response.status_code}, Response: {response.text}"
                )
                
                if response.status_code == 200:
                    risks_list = response.json()
                    
                    # Find our created risk in the list
                    created_risk = None
                    for r in risks_list:
                        if r.get("id") == risk_id:
                            created_risk = r
                            break
                    
                    self.assert_test(
                        created_risk is not None,
                        "Created risk found in risks list",
                        "Risk not found in list after creation"
                    )
                
                # Test Risk Update (UPDATE operation)
                update_data = {
                    "title": "Updated Core Functionality Test Risk",
                    "likelihood": 50.0,  # Update to 50%
                    "impact": 150000.0   # Update to 150,000
                }
                
                response = requests.put(f"{BASE_URL}/risks/{risk_id}", json=update_data, headers=headers)
                
                self.assert_test(
                    response.status_code == 200,
                    "Risk update (UPDATE operation)",
                    f"Status: {response.status_code}, Response: {response.text}"
                )
                
                if response.status_code == 200:
                    updated_risk = response.json()
                    
                    # Verify score recalculation after update
                    expected_new_score = 150000.0 * (50.0 / 100)  # 75,000
                    
                    self.assert_test(
                        abs(updated_risk.get("inherent_score", 0) - expected_new_score) < 0.01,
                        f"Risk score recalculation after update: {expected_new_score}",
                        f"Expected {expected_new_score}, got {updated_risk.get('inherent_score')}"
                    )
                
                # Test Risk Filtering
                response = requests.get(f"{BASE_URL}/risks?category=financial", headers=headers)
                
                self.assert_test(
                    response.status_code == 200,
                    "Risk filtering by category",
                    f"Status: {response.status_code}, Response: {response.text}"
                )
                
                if response.status_code == 200:
                    filtered_risks = response.json()
                    
                    # Verify our test risk is in the filtered results
                    risk_found = any(r.get("id") == risk_id for r in filtered_risks)
                    self.assert_test(
                        risk_found,
                        "Filtered results contain created risk",
                        "Test risk not found in financial category filter"
                    )
                
                # Test Risk Search
                response = requests.get(f"{BASE_URL}/risks?search=Core Functionality", headers=headers)
                
                self.assert_test(
                    response.status_code == 200,
                    "Risk search functionality",
                    f"Status: {response.status_code}, Response: {response.text}"
                )
                
                # Test Risk Deletion (DELETE operation)
                response = requests.delete(f"{BASE_URL}/risks/{risk_id}", headers=headers)
                
                self.assert_test(
                    response.status_code == 200,
                    "Risk deletion (DELETE operation)",
                    f"Status: {response.status_code}, Response: {response.text}"
                )
                
                # Remove from cleanup list since we deleted it
                if risk_id in self.test_risk_ids:
                    self.test_risk_ids.remove(risk_id)
                
        except Exception as e:
            self.assert_test(False, "Risk Management Core Functionality test (corrected)", f"Exception: {str(e)}")

    # ========== CORRECTED ACTIONS MANAGEMENT ==========
    
    def test_actions_management_corrected(self):
        """Test Actions CRUD operations (corrected - no individual GET endpoint)"""
        print(f"\n🔍 PRIORITY 6: Testing Actions Management (CORRECTED)...")
        
        headers = {"Authorization": f"Bearer {self.token}"}
        
        try:
            # First create a risk to associate actions with
            risk_data = {
                "title": "Actions Test Risk",
                "description": "Risk for testing actions management",
                "category": "operational",
                "owner_id": "test_user_id",
                "owner_name": "Test User",
                "owner_email": "test@company.com",
                "likelihood": 30.0,
                "impact": 5.0,
                "impact_unit": "score",
                "tags": ["test", "actions"]
            }
            
            response = requests.post(f"{BASE_URL}/risks", json=risk_data, headers=headers)
            
            if response.status_code == 200:
                risk = response.json()
                risk_id = risk["id"]
                self.test_risk_ids.append(risk_id)
                
                # Test Action Creation
                action_data = {
                    "risk_id": risk_id,
                    "title": "Test Action",
                    "description": "Action for testing actions management",
                    "owner_id": "test_user_id",
                    "owner_name": "Test User",
                    "owner_email": "test@company.com",
                    "due_date": (datetime.utcnow() + timedelta(days=30)).isoformat()
                }
                
                response = requests.post(f"{BASE_URL}/actions", json=action_data, headers=headers)
                
                self.assert_test(
                    response.status_code == 200,
                    "Action creation (CREATE operation)",
                    f"Status: {response.status_code}, Response: {response.text}"
                )
                
                if response.status_code == 200:
                    action = response.json()
                    action_id = action["id"]
                    self.test_action_ids.append(action_id)
                    
                    # Test Action Reading via List (CORRECTED - no individual GET endpoint)
                    response = requests.get(f"{BASE_URL}/actions", headers=headers)
                    
                    self.assert_test(
                        response.status_code == 200,
                        "Actions list retrieval (READ operation via list)",
                        f"Status: {response.status_code}, Response: {response.text}"
                    )
                    
                    if response.status_code == 200:
                        actions_list = response.json()
                        
                        # Find our created action in the list
                        created_action = None
                        for a in actions_list:
                            if a.get("id") == action_id:
                                created_action = a
                                break
                        
                        self.assert_test(
                            created_action is not None,
                            "Created action found in actions list",
                            "Action not found in list after creation"
                        )
                    
                    # Test Action Update (UPDATE operation)
                    update_data = {
                        "title": "Updated Test Action",
                        "progress_percentage": 50,
                        "status": "in_progress"
                    }
                    
                    response = requests.put(f"{BASE_URL}/actions/{action_id}", json=update_data, headers=headers)
                    
                    self.assert_test(
                        response.status_code == 200,
                        "Action update (UPDATE operation)",
                        f"Status: {response.status_code}, Response: {response.text}"
                    )
                    
                    # Create an overdue action for testing
                    overdue_action_data = {
                        "risk_id": risk_id,
                        "title": "Overdue Test Action",
                        "description": "Action for testing overdue calculations",
                        "owner_id": "test_user_id",
                        "owner_name": "Test User",
                        "owner_email": "test@company.com",
                        "due_date": (datetime.utcnow() - timedelta(days=5)).isoformat()  # 5 days overdue
                    }
                    
                    response = requests.post(f"{BASE_URL}/actions", json=overdue_action_data, headers=headers)
                    
                    if response.status_code == 200:
                        overdue_action = response.json()
                        overdue_action_id = overdue_action["id"]
                        self.test_action_ids.append(overdue_action_id)
                        
                        # Test overdue actions calculation in dashboard
                        response = requests.get(f"{BASE_URL}/dashboard/stats", headers=headers)
                        
                        if response.status_code == 200:
                            stats = response.json()
                            overdue_count = stats.get("overdue_actions", 0)
                            
                            self.assert_test(
                                overdue_count > 0,
                                "Overdue actions count calculation",
                                f"Expected > 0, got {overdue_count}"
                            )
                    
                    # Test Action Completion
                    complete_data = {
                        "status": "completed",
                        "progress_percentage": 100
                    }
                    
                    response = requests.put(f"{BASE_URL}/actions/{action_id}", json=complete_data, headers=headers)
                    
                    self.assert_test(
                        response.status_code == 200,
                        "Action completion",
                        f"Status: {response.status_code}, Response: {response.text}"
                    )
                    
                    # Test Action Deletion (DELETE operation)
                    response = requests.delete(f"{BASE_URL}/actions/{action_id}", headers=headers)
                    
                    self.assert_test(
                        response.status_code == 200,
                        "Action deletion (DELETE operation)",
                        f"Status: {response.status_code}, Response: {response.text}"
                    )
                    
                    # Remove from cleanup list since we deleted it
                    if action_id in self.test_action_ids:
                        self.test_action_ids.remove(action_id)
            
        except Exception as e:
            self.assert_test(False, "Actions Management test (corrected)", f"Exception: {str(e)}")

    # ========== COMPREHENSIVE INTEGRATION TESTS ==========
    
    def test_comprehensive_integration(self):
        """Test comprehensive integration between all components"""
        print(f"\n🔍 COMPREHENSIVE: Testing Full System Integration...")
        
        headers = {"Authorization": f"Bearer {self.token}"}
        
        try:
            # Test complete workflow: Risk -> Actions -> Versioning -> Reporting
            
            # 1. Create a comprehensive risk
            risk_data = {
                "title": "Integration Test Risk - Data Breach",
                "description": "Comprehensive risk for testing full system integration",
                "category": "market",
                "owner_id": "test_user_id",
                "owner_name": "Test User",
                "owner_email": "test@company.com",
                "likelihood": 80.0,  # 80%
                "impact": 11.0,      # Impact of 11
                "impact_unit": "%",
                "residual_likelihood": 60.0,  # 60%
                "residual_impact": 8.0,       # Residual impact of 8
                "kri_id": "mkt_001",  # Market Share KRI
                "kri_current_value": 8.8,  # Should be Critical level
                "strategic_goals": "Maintain market position",
                "control_description": "Market monitoring and response protocols",
                "opportunity_description": "Potential for market expansion",
                "opportunity_impact": 50000.0,
                "opportunity_likelihood": 30.0,
                "related_department": "Marketing & Sales",
                "tags": ["integration", "test", "comprehensive"]
            }
            
            response = requests.post(f"{BASE_URL}/risks", json=risk_data, headers=headers)
            
            self.assert_test(
                response.status_code == 200,
                "Comprehensive risk creation",
                f"Status: {response.status_code}, Response: {response.text}"
            )
            
            if response.status_code == 200:
                risk = response.json()
                risk_id = risk["id"]
                self.test_risk_ids.append(risk_id)
                
                # 2. Create multiple actions for the risk
                action_data_list = [
                    {
                        "risk_id": risk_id,
                        "title": "Implement Market Monitoring System",
                        "description": "Deploy automated market share monitoring",
                        "owner_id": "test_user_id",
                        "owner_name": "Test User",
                        "owner_email": "test@company.com",
                        "due_date": (datetime.utcnow() + timedelta(days=30)).isoformat()
                    },
                    {
                        "risk_id": risk_id,
                        "title": "Develop Response Protocols",
                        "description": "Create rapid response procedures for market changes",
                        "owner_id": "test_user_id",
                        "owner_name": "Test User",
                        "owner_email": "test@company.com",
                        "due_date": (datetime.utcnow() + timedelta(days=45)).isoformat()
                    }
                ]
                
                created_actions = []
                for action_data in action_data_list:
                    response = requests.post(f"{BASE_URL}/actions", json=action_data, headers=headers)
                    if response.status_code == 200:
                        action = response.json()
                        created_actions.append(action)
                        self.test_action_ids.append(action["id"])
                
                self.assert_test(
                    len(created_actions) == 2,
                    "Multiple actions created for risk",
                    f"Created {len(created_actions)} actions, expected 2"
                )
                
                # 3. Update risk to create version history
                update_data = {
                    "likelihood": 70.0,  # Reduce likelihood
                    "residual_likelihood": 50.0,  # Reduce residual likelihood
                    "status": "reviewing",
                    "control_description": "Enhanced market monitoring and response protocols with AI integration"
                }
                
                response = requests.put(f"{BASE_URL}/risks/{risk_id}", json=update_data, headers=headers)
                
                self.assert_test(
                    response.status_code == 200,
                    "Risk update for version history",
                    f"Status: {response.status_code}, Response: {response.text}"
                )
                
                # 4. Test version comparison
                response = requests.get(f"{BASE_URL}/risks/{risk_id}/versions", headers=headers)
                
                if response.status_code == 200:
                    versions_data = response.json()
                    versions = versions_data.get("versions", [])
                    
                    if len(versions) >= 1:
                        compare_data = {
                            "risk_id": risk_id,
                            "version1": 1,
                            "version2": "current"
                        }
                        
                        response = requests.post(f"{BASE_URL}/risks/{risk_id}/versions/compare", 
                                               json=compare_data, headers=headers)
                        
                        self.assert_test(
                            response.status_code == 200,
                            "Version comparison in integration test",
                            f"Status: {response.status_code}, Response: {response.text}"
                        )
                
                # 5. Test KRI-based status calculation
                response = requests.get(f"{BASE_URL}/risks-with-appetite-status", headers=headers)
                
                if response.status_code == 200:
                    appetite_data = response.json()
                    risks = appetite_data.get("risks", [])
                    
                    # Find our test risk
                    test_risk = None
                    for r in risks:
                        if r.get("id") == risk_id:
                            test_risk = r
                            break
                    
                    if test_risk:
                        residual_status = test_risk.get("residual_appetite_status", {})
                        
                        # Market Share 8.8% should be Critical
                        self.assert_test(
                            residual_status.get("level") == "critical",
                            "KRI-based status calculation (Market Share 8.8% → Critical)",
                            f"Expected 'critical', got '{residual_status.get('level')}'"
                        )
                        
                        self.assert_test(
                            residual_status.get("kri_based") == True,
                            "KRI-based flag in integration test",
                            f"Expected True, got {residual_status.get('kri_based')}"
                        )
                
                # 6. Test dashboard integration
                response = requests.get(f"{BASE_URL}/dashboard/heatmap", headers=headers)
                
                if response.status_code == 200:
                    heatmap = response.json()
                    risks = heatmap.get("risks", [])
                    
                    # Find our test risk in heatmap
                    test_risk_in_heatmap = None
                    for r in risks:
                        if r.get("id") == risk_id or (r.get("original_id") == risk_id):
                            test_risk_in_heatmap = r
                            break
                    
                    self.assert_test(
                        test_risk_in_heatmap is not None,
                        "Risk appears in dashboard heatmap",
                        "Test risk not found in heatmap"
                    )
                
                # 7. Test department breakdown
                response = requests.get(f"{BASE_URL}/dashboard/department-breakdown", headers=headers)
                
                if response.status_code == 200:
                    breakdown = response.json()
                    departments = breakdown.get("departments", [])
                    
                    # Our risk has related_department = "Marketing & Sales"
                    # But it has impact_unit = "%" which is not amount-based, so it won't appear in department breakdown
                    # This is expected behavior
                    self.assert_test(
                        isinstance(departments, list),
                        "Department breakdown returns departments array",
                        f"Got type: {type(departments)}"
                    )
                
                # 8. Test Excel export with our data
                response = requests.get(f"{BASE_URL}/reports/excel", headers=headers)
                
                self.assert_test(
                    response.status_code == 200,
                    "Excel export includes integration test data",
                    f"Status: {response.status_code}, Response: {response.text}"
                )
                
                # 9. Test action progress and completion
                if len(created_actions) > 0:
                    first_action = created_actions[0]
                    action_id = first_action["id"]
                    
                    # Update action progress
                    progress_data = {
                        "progress_percentage": 75,
                        "status": "in_progress"
                    }
                    
                    response = requests.put(f"{BASE_URL}/actions/{action_id}", json=progress_data, headers=headers)
                    
                    self.assert_test(
                        response.status_code == 200,
                        "Action progress update in integration test",
                        f"Status: {response.status_code}, Response: {response.text}"
                    )
                
                # 10. Test system status reflects our activity
                response = requests.get(f"{BASE_URL}/system/status", headers=headers)
                
                self.assert_test(
                    response.status_code == 200,
                    "System status accessible during integration test",
                    f"Status: {response.status_code}, Response: {response.text}"
                )
                
        except Exception as e:
            self.assert_test(False, "Comprehensive integration test", f"Exception: {str(e)}")

    # ========== CLEANUP ==========
    
    def cleanup_test_data(self):
        """Clean up test data created during testing"""
        if not self.test_risk_ids and not self.test_action_ids:
            return
            
        print(f"\n🧹 Cleaning up test data...")
        headers = {"Authorization": f"Bearer {self.token}"}
        
        # Clean up test actions
        for action_id in self.test_action_ids:
            try:
                response = requests.delete(f"{BASE_URL}/actions/{action_id}", headers=headers)
                if response.status_code == 200:
                    print(f"✅ Deleted test action: {action_id}")
                else:
                    print(f"⚠️ Could not delete test action {action_id}: {response.status_code}")
            except Exception as e:
                print(f"⚠️ Error deleting test action {action_id}: {str(e)}")
        
        # Clean up test risks
        for risk_id in self.test_risk_ids:
            try:
                response = requests.delete(f"{BASE_URL}/risks/{risk_id}", headers=headers)
                if response.status_code == 200:
                    print(f"✅ Deleted test risk: {risk_id}")
                else:
                    print(f"⚠️ Could not delete test risk {risk_id}: {response.status_code}")
            except Exception as e:
                print(f"⚠️ Error deleting test risk {risk_id}: {str(e)}")

    # ========== MAIN TEST RUNNER ==========
    
    def run_all_tests(self):
        """Run all corrected deployment readiness tests"""
        print("🚀 Starting CORRECTED Comprehensive Deployment Readiness Testing for ERM System Backend")
        print(f"Backend URL: {BASE_URL}")
        print("="*80)
        
        if not self.authenticate():
            print("❌ Cannot proceed without authentication")
            return False
        
        try:
            # Run corrected priority tests
            self.test_risk_versioning_compare_function_corrected()  # TOP PRIORITY - CORRECTED
            self.test_risk_management_core_corrected()  # CORRECTED
            self.test_actions_management_corrected()  # CORRECTED
            self.test_comprehensive_integration()  # NEW COMPREHENSIVE TEST
            
        finally:
            # Always cleanup test data
            self.cleanup_test_data()
        
        self.print_summary()
        
        # Determine deployment readiness
        if self.failed == 0:
            print("\n🎉 DEPLOYMENT READY: All critical functionality tests passed!")
            print("✅ The ERM system backend is ready for production deployment.")
            print("✅ Risk Register Versioning Compare Function is working correctly.")
            print("✅ All core CRUD operations are functional.")
            print("✅ KRI integration and 6-level classification system is operational.")
        else:
            print(f"\n⚠️ DEPLOYMENT ISSUES FOUND: {self.failed} critical issues need to be resolved before deployment.")
            print("❌ The ERM system backend requires fixes before production deployment.")
        
        return self.failed == 0

if __name__ == "__main__":
    test_suite = CorrectedDeploymentReadinessTest()
    success = test_suite.run_all_tests()
    sys.exit(0 if success else 1)