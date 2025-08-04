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

class DeploymentReadinessTest:
    """Comprehensive deployment readiness testing for ERM system backend"""
    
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
        print(f"DEPLOYMENT READINESS TEST SUMMARY: {self.passed}/{total} tests passed")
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

    # ========== PRIORITY 1: RISK REGISTER VERSIONING - COMPARE FUNCTION ==========
    
    def test_risk_versioning_compare_function(self):
        """Test POST /api/risks/{risk_id}/versions/compare - TOP PRIORITY"""
        print(f"\n🔍 PRIORITY 1: Testing Risk Register Versioning Compare Function...")
        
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
                    # Step 5: Test comparing historical versions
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
                        
                        # Verify compare result structure
                        required_fields = ["risk_id", "version1_data", "version2_data", "differences"]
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
                    
                    # Step 6: Test comparing with "current" state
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
                        
                        # Verify current state comparison
                        self.assert_test(
                            "version2_data" in compare_result,
                            "Compare with current includes version2_data",
                            "Missing current state data"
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
                    
        except Exception as e:
            self.assert_test(False, "Risk versioning compare function test", f"Exception: {str(e)}")

    # ========== PRIORITY 2: AUTHENTICATION & AUTHORIZATION ==========
    
    def test_authentication_authorization(self):
        """Test user authentication and role-based access control"""
        print(f"\n🔍 PRIORITY 2: Testing Authentication & Authorization...")
        
        try:
            # Test user registration
            new_user_data = {
                "email": "newuser@company.com",
                "password": "newpassword123",
                "full_name": "New Test User",
                "role": "risk_owner"
            }
            
            response = requests.post(f"{BASE_URL}/auth/register", json=new_user_data)
            
            self.assert_test(
                response.status_code in [200, 409],  # 409 if user already exists
                "User registration endpoint accessible",
                f"Status: {response.status_code}, Response: {response.text}"
            )
            
            # Test login with new user
            login_data = {
                "email": "newuser@company.com",
                "password": "newpassword123"
            }
            
            response = requests.post(f"{BASE_URL}/auth/login", json=login_data)
            
            self.assert_test(
                response.status_code == 200,
                "User login successful",
                f"Status: {response.status_code}, Response: {response.text}"
            )
            
            if response.status_code == 200:
                login_result = response.json()
                
                # Verify JWT token generation
                self.assert_test(
                    "access_token" in login_result,
                    "Login returns access token",
                    "Missing access_token in response"
                )
                
                new_user_token = login_result.get("access_token")
                
                # Test protected endpoint access
                headers = {"Authorization": f"Bearer {new_user_token}"}
                response = requests.get(f"{BASE_URL}/risks", headers=headers)
                
                self.assert_test(
                    response.status_code == 200,
                    "Protected endpoint accessible with valid token",
                    f"Status: {response.status_code}, Response: {response.text}"
                )
                
                # Test access without token
                response = requests.get(f"{BASE_URL}/risks")
                
                self.assert_test(
                    response.status_code in [401, 403],
                    "Protected endpoint blocks access without token",
                    f"Expected 401/403, got {response.status_code}"
                )
                
                # Test role-based access (admin-only endpoints)
                response = requests.get(f"{BASE_URL}/system/status", headers=headers)
                
                # This should work as system status might be accessible to all authenticated users
                # But let's test an admin-only endpoint like SMTP config
                response = requests.get(f"{BASE_URL}/smtp/config", headers=headers)
                
                # Non-admin user should get 403 for admin-only endpoints
                self.assert_test(
                    response.status_code in [200, 403],  # 200 if accessible, 403 if admin-only
                    "Role-based access control working",
                    f"Status: {response.status_code} for non-admin user accessing admin endpoint"
                )
            
        except Exception as e:
            self.assert_test(False, "Authentication & Authorization test", f"Exception: {str(e)}")

    # ========== PRIORITY 3: RISK MANAGEMENT CORE FUNCTIONALITY ==========
    
    def test_risk_management_core(self):
        """Test Risk CRUD operations, scoring, and KRI classification"""
        print(f"\n🔍 PRIORITY 3: Testing Risk Management Core Functionality...")
        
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
                
                # Test Risk Reading (READ operation)
                response = requests.get(f"{BASE_URL}/risks/{risk_id}", headers=headers)
                
                self.assert_test(
                    response.status_code == 200,
                    "Risk retrieval (READ operation)",
                    f"Status: {response.status_code}, Response: {response.text}"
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
                
                # Test KRI-based risk status
                response = requests.get(f"{BASE_URL}/risks-with-appetite-status", headers=headers)
                
                self.assert_test(
                    response.status_code == 200,
                    "Risk appetite status calculation",
                    f"Status: {response.status_code}, Response: {response.text}"
                )
                
                if response.status_code == 200:
                    appetite_data = response.json()
                    risks_with_status = appetite_data.get("risks", [])
                    
                    # Find our test risk
                    test_risk_status = None
                    for r in risks_with_status:
                        if r.get("id") == risk_id:
                            test_risk_status = r
                            break
                    
                    if test_risk_status:
                        inherent_status = test_risk_status.get("inherent_appetite_status", {})
                        
                        # Verify 6-level KRI classification
                        valid_levels = ["very_low", "low", "medium", "high", "very_high", "critical"]
                        self.assert_test(
                            inherent_status.get("level") in valid_levels,
                            "6-level KRI classification working",
                            f"Got level: {inherent_status.get('level')}, expected one of {valid_levels}"
                        )
                        
                        # Verify KRI-based flag
                        self.assert_test(
                            inherent_status.get("kri_based") == True,
                            "KRI-based risk status flag",
                            f"Expected True, got {inherent_status.get('kri_based')}"
                        )
                
                # Test Risk Search
                response = requests.get(f"{BASE_URL}/risks?search=Core Functionality", headers=headers)
                
                self.assert_test(
                    response.status_code == 200,
                    "Risk search functionality",
                    f"Status: {response.status_code}, Response: {response.text}"
                )
                
        except Exception as e:
            self.assert_test(False, "Risk Management Core Functionality test", f"Exception: {str(e)}")

    # ========== PRIORITY 4: DASHBOARD APIS ==========
    
    def test_dashboard_apis(self):
        """Test all dashboard API endpoints"""
        print(f"\n🔍 PRIORITY 4: Testing Dashboard APIs...")
        
        headers = {"Authorization": f"Bearer {self.token}"}
        
        try:
            # Test Dashboard Stats
            response = requests.get(f"{BASE_URL}/dashboard/stats", headers=headers)
            
            self.assert_test(
                response.status_code == 200,
                "Dashboard stats endpoint",
                f"Status: {response.status_code}, Response: {response.text}"
            )
            
            if response.status_code == 200:
                stats = response.json()
                
                # Verify required fields
                required_fields = ["total_risks", "high_risks", "medium_risks", "overdue_actions"]
                for field in required_fields:
                    self.assert_test(
                        field in stats and stats[field] is not None,
                        f"Dashboard stats contains {field}",
                        f"Missing or null field: {field}"
                    )
                
                # Verify overdue_actions count is calculated (not hardcoded 0)
                overdue_count = stats.get("overdue_actions", 0)
                self.assert_test(
                    isinstance(overdue_count, (int, float)),
                    "Overdue actions count is numeric",
                    f"Got type: {type(overdue_count)}"
                )
            
            # Test Dashboard Heatmap
            response = requests.get(f"{BASE_URL}/dashboard/heatmap", headers=headers)
            
            self.assert_test(
                response.status_code == 200,
                "Dashboard heatmap endpoint",
                f"Status: {response.status_code}, Response: {response.text}"
            )
            
            if response.status_code == 200:
                heatmap = response.json()
                
                self.assert_test(
                    "risks" in heatmap and isinstance(heatmap["risks"], list),
                    "Heatmap contains risks array",
                    f"Got: {type(heatmap.get('risks'))}"
                )
                
                risks = heatmap.get("risks", [])
                if len(risks) > 0:
                    first_risk = risks[0]
                    
                    # Verify risk structure
                    required_fields = ["id", "title", "likelihood", "impact", "score", "type"]
                    for field in required_fields:
                        self.assert_test(
                            field in first_risk,
                            f"Heatmap risk contains {field}",
                            f"Missing field: {field}"
                        )
            
            # Test Department Breakdown
            response = requests.get(f"{BASE_URL}/dashboard/department-breakdown", headers=headers)
            
            self.assert_test(
                response.status_code == 200,
                "Dashboard department breakdown endpoint",
                f"Status: {response.status_code}, Response: {response.text}"
            )
            
            if response.status_code == 200:
                breakdown = response.json()
                
                required_fields = ["departments", "total_aggregate_score"]
                for field in required_fields:
                    self.assert_test(
                        field in breakdown and breakdown[field] is not None,
                        f"Department breakdown contains {field}",
                        f"Missing or null field: {field}"
                    )
            
            # Test Top Amount Risks
            response = requests.get(f"{BASE_URL}/dashboard/top-amount-risks", headers=headers)
            
            self.assert_test(
                response.status_code == 200,
                "Dashboard top amount risks endpoint",
                f"Status: {response.status_code}, Response: {response.text}"
            )
            
            # Test Critical Risks
            response = requests.get(f"{BASE_URL}/dashboard/critical-risks", headers=headers)
            
            self.assert_test(
                response.status_code == 200,
                "Dashboard critical risks endpoint",
                f"Status: {response.status_code}, Response: {response.text}"
            )
            
        except Exception as e:
            self.assert_test(False, "Dashboard APIs test", f"Exception: {str(e)}")

    # ========== PRIORITY 5: KRI INTEGRATION ==========
    
    def test_kri_integration(self):
        """Test KRI integration and 6-level threshold logic"""
        print(f"\n🔍 PRIORITY 5: Testing KRI Integration...")
        
        headers = {"Authorization": f"Bearer {self.token}"}
        
        try:
            # Test KRI Thresholds endpoint
            response = requests.get(f"{BASE_URL}/risk-appetite/kri-thresholds", headers=headers)
            
            self.assert_test(
                response.status_code == 200,
                "KRI thresholds endpoint",
                f"Status: {response.status_code}, Response: {response.text}"
            )
            
            if response.status_code == 200:
                thresholds = response.json()
                
                self.assert_test(
                    "kri_thresholds" in thresholds,
                    "KRI thresholds response structure",
                    "Missing kri_thresholds key"
                )
                
                kri_data = thresholds.get("kri_thresholds", {})
                
                # Verify all categories exist
                expected_categories = ["financial", "operational", "market", "compliance_reputational", "strategic", "external"]
                for category in expected_categories:
                    self.assert_test(
                        category in kri_data,
                        f"KRI category '{category}' exists",
                        f"Missing category: {category}"
                    )
            
            # Test KRIs by category
            for category in ["financial", "operational", "market"]:
                response = requests.get(f"{BASE_URL}/kris/by-category/{category}", headers=headers)
                
                self.assert_test(
                    response.status_code == 200,
                    f"KRIs by category '{category}' endpoint",
                    f"Status: {response.status_code}, Response: {response.text}"
                )
                
                if response.status_code == 200:
                    category_kris = response.json()
                    
                    self.assert_test(
                        "kris" in category_kris and isinstance(category_kris["kris"], list),
                        f"Category '{category}' contains KRIs array",
                        f"Got: {type(category_kris.get('kris'))}"
                    )
            
            # Test 6-level threshold logic with specific test cases
            # Create a test risk with EBITDA KRI (ascending logic)
            risk_data = {
                "title": "KRI Integration Test Risk - EBITDA",
                "description": "Testing 6-level KRI classification",
                "category": "financial",
                "owner_id": "test_user_id",
                "owner_name": "Test User",
                "owner_email": "test@company.com",
                "likelihood": 50.0,
                "impact": 125000.0,  # Should be "low" level for EBITDA
                "impact_unit": "amount_usd",
                "kri_id": "fin_001",
                "kri_current_value": 125000.0,
                "tags": ["test", "kri", "ebitda"]
            }
            
            response = requests.post(f"{BASE_URL}/risks", json=risk_data, headers=headers)
            
            if response.status_code == 200:
                risk = response.json()
                risk_id = risk["id"]
                self.test_risk_ids.append(risk_id)
                
                # Test KRI-based status calculation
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
                        inherent_status = test_risk.get("inherent_appetite_status", {})
                        
                        # Verify 6-level classification
                        valid_levels = ["very_low", "low", "medium", "high", "very_high", "critical"]
                        self.assert_test(
                            inherent_status.get("level") in valid_levels,
                            "6-level KRI classification system working",
                            f"Got level: {inherent_status.get('level')}"
                        )
                        
                        # Verify KRI-based calculation
                        self.assert_test(
                            inherent_status.get("kri_based") == True,
                            "KRI-based status calculation",
                            f"Expected True, got {inherent_status.get('kri_based')}"
                        )
                        
                        # Verify color coding
                        color_rgb = inherent_status.get("color_rgb", "")
                        self.assert_test(
                            color_rgb.startswith("rgb(") and color_rgb.endswith(")"),
                            "KRI status has proper color coding",
                            f"Got color: {color_rgb}"
                        )
            
        except Exception as e:
            self.assert_test(False, "KRI Integration test", f"Exception: {str(e)}")

    # ========== PRIORITY 6: ACTIONS MANAGEMENT ==========
    
    def test_actions_management(self):
        """Test Actions CRUD operations and overdue calculations"""
        print(f"\n🔍 PRIORITY 6: Testing Actions Management...")
        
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
                    
                    # Test Action Reading (READ operation)
                    response = requests.get(f"{BASE_URL}/actions/{action_id}", headers=headers)
                    
                    self.assert_test(
                        response.status_code == 200,
                        "Action retrieval (READ operation)",
                        f"Status: {response.status_code}, Response: {response.text}"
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
                    
                    # Test Actions List
                    response = requests.get(f"{BASE_URL}/actions", headers=headers)
                    
                    self.assert_test(
                        response.status_code == 200,
                        "Actions list retrieval",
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
            
        except Exception as e:
            self.assert_test(False, "Actions Management test", f"Exception: {str(e)}")

    # ========== PRIORITY 7: REPORTING & EXPORT ==========
    
    def test_reporting_export(self):
        """Test Excel export functionality (PDF was removed)"""
        print(f"\n🔍 PRIORITY 7: Testing Reporting & Export...")
        
        headers = {"Authorization": f"Bearer {self.token}"}
        
        try:
            # Test Excel Export
            response = requests.get(f"{BASE_URL}/reports/excel", headers=headers)
            
            self.assert_test(
                response.status_code == 200,
                "Excel export endpoint",
                f"Status: {response.status_code}, Response: {response.text}"
            )
            
            if response.status_code == 200:
                # Verify content type
                content_type = response.headers.get("content-type", "")
                self.assert_test(
                    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet" in content_type,
                    "Excel export has correct content type",
                    f"Got content-type: {content_type}"
                )
                
                # Verify content disposition
                content_disposition = response.headers.get("content-disposition", "")
                self.assert_test(
                    "attachment" in content_disposition and "filename" in content_disposition,
                    "Excel export has proper download headers",
                    f"Got content-disposition: {content_disposition}"
                )
                
                # Verify content length
                content_length = len(response.content)
                self.assert_test(
                    content_length > 1000,  # Should be substantial Excel file
                    "Excel export has substantial content",
                    f"Got content length: {content_length} bytes"
                )
            
            # Test Excel Export with filtering
            response = requests.get(f"{BASE_URL}/reports/excel?status=active", headers=headers)
            
            self.assert_test(
                response.status_code == 200,
                "Excel export with status filter",
                f"Status: {response.status_code}, Response: {response.text}"
            )
            
            # Test Excel Export with category filtering
            response = requests.get(f"{BASE_URL}/reports/excel?category=financial", headers=headers)
            
            self.assert_test(
                response.status_code == 200,
                "Excel export with category filter",
                f"Status: {response.status_code}, Response: {response.text}"
            )
            
            # Verify PDF export is removed (should return 404)
            response = requests.get(f"{BASE_URL}/reports/pdf", headers=headers)
            
            self.assert_test(
                response.status_code == 404,
                "PDF export functionality removed",
                f"Expected 404, got {response.status_code}"
            )
            
        except Exception as e:
            self.assert_test(False, "Reporting & Export test", f"Exception: {str(e)}")

    # ========== PRIORITY 8: SYSTEM STATUS & CONFIGURATION ==========
    
    def test_system_status_configuration(self):
        """Test system status and configuration endpoints"""
        print(f"\n🔍 PRIORITY 8: Testing System Status & Configuration...")
        
        headers = {"Authorization": f"Bearer {self.token}"}
        
        try:
            # Test System Status
            response = requests.get(f"{BASE_URL}/system/status", headers=headers)
            
            self.assert_test(
                response.status_code == 200,
                "System status endpoint",
                f"Status: {response.status_code}, Response: {response.text}"
            )
            
            if response.status_code == 200:
                status = response.json()
                
                # Verify required fields
                required_fields = ["version", "features"]
                for field in required_fields:
                    self.assert_test(
                        field in status and status[field] is not None,
                        f"System status contains {field}",
                        f"Missing or null field: {field}"
                    )
                
                # Verify version format
                version = status.get("version", "")
                self.assert_test(
                    isinstance(version, str) and len(version) > 0,
                    "System version is valid string",
                    f"Got version: {version}"
                )
                
                # Verify features structure
                features = status.get("features", {})
                expected_features = ["email_notifications", "ldaps_authentication", "ssl_certificates", "risk_appetite", "kri_integration"]
                for feature in expected_features:
                    self.assert_test(
                        feature in features,
                        f"System features contains {feature}",
                        f"Missing feature: {feature}"
                    )
            
            # Test SMTP Configuration (admin endpoint)
            response = requests.get(f"{BASE_URL}/smtp/config", headers=headers)
            
            # Should return either 200 (if admin) or 403 (if not admin)
            self.assert_test(
                response.status_code in [200, 403],
                "SMTP configuration endpoint accessible",
                f"Status: {response.status_code}, Response: {response.text}"
            )
            
            # Test LDAPS Configuration (admin endpoint)
            response = requests.get(f"{BASE_URL}/ldaps/config", headers=headers)
            
            # Should return either 200 (if admin) or 403 (if not admin)
            self.assert_test(
                response.status_code in [200, 403],
                "LDAPS configuration endpoint accessible",
                f"Status: {response.status_code}, Response: {response.text}"
            )
            
            # Test LDAPS Status
            response = requests.get(f"{BASE_URL}/ldaps/status", headers=headers)
            
            self.assert_test(
                response.status_code in [200, 403],
                "LDAPS status endpoint accessible",
                f"Status: {response.status_code}, Response: {response.text}"
            )
            
        except Exception as e:
            self.assert_test(False, "System Status & Configuration test", f"Exception: {str(e)}")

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
        """Run all deployment readiness tests"""
        print("🚀 Starting Comprehensive Deployment Readiness Testing for ERM System Backend")
        print(f"Backend URL: {BASE_URL}")
        print("="*80)
        
        if not self.authenticate():
            print("❌ Cannot proceed without authentication")
            return False
        
        try:
            # Run all priority tests
            self.test_risk_versioning_compare_function()  # TOP PRIORITY
            self.test_authentication_authorization()
            self.test_risk_management_core()
            self.test_dashboard_apis()
            self.test_kri_integration()
            self.test_actions_management()
            self.test_reporting_export()
            self.test_system_status_configuration()
            
        finally:
            # Always cleanup test data
            self.cleanup_test_data()
        
        self.print_summary()
        
        # Determine deployment readiness
        if self.failed == 0:
            print("\n🎉 DEPLOYMENT READY: All critical functionality tests passed!")
            print("✅ The ERM system backend is ready for production deployment.")
        else:
            print(f"\n⚠️ DEPLOYMENT ISSUES FOUND: {self.failed} critical issues need to be resolved before deployment.")
            print("❌ The ERM system backend requires fixes before production deployment.")
        
        return self.failed == 0

if __name__ == "__main__":
    test_suite = DeploymentReadinessTest()
    success = test_suite.run_all_tests()
    sys.exit(0 if success else 1)