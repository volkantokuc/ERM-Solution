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

class RiskClassificationPDFRemovalTest:
    """Test suite for Risk Classification Form Fix and PDF Export Removal"""
    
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
        print(f"RISK CLASSIFICATION & PDF REMOVAL TEST SUMMARY: {self.passed}/{total} tests passed")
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
    
    def test_risk_creation_with_zero_values(self):
        """Test that risk creation/update with likelihood=0 and impact=0 values works correctly"""
        print(f"\n🔍 Testing Risk Creation with Zero Values...")
        
        headers = {"Authorization": f"Bearer {self.token}"}
        
        # Test Case 1: Create risk with likelihood=0
        try:
            risk_data_zero_likelihood = {
                "title": "Test Risk - Zero Likelihood",
                "description": "Test risk with zero likelihood value",
                "category": "operational",
                "owner_id": "test_user_id",
                "owner_name": "Test User",
                "owner_email": "test@company.com",
                "likelihood": 0.0,  # Zero likelihood
                "impact": 50.0,
                "impact_unit": "score",
                "tags": ["test", "zero_likelihood"]
            }
            
            response = requests.post(f"{BASE_URL}/risks", json=risk_data_zero_likelihood, headers=headers)
            
            self.assert_test(
                response.status_code == 200,
                "Risk creation with likelihood=0 succeeds",
                f"Got {response.status_code}: {response.text}"
            )
            
            if response.status_code == 200:
                risk = response.json()
                risk_id = risk["id"]
                self.test_risk_ids.append(risk_id)
                
                # Verify the zero likelihood is preserved
                self.assert_test(
                    risk.get("likelihood") == 0.0,
                    "Zero likelihood value is preserved in created risk",
                    f"Expected 0.0, got {risk.get('likelihood')}"
                )
                
                # Verify score calculation with zero likelihood
                expected_score = 50.0 * (0.0 / 100)  # Should be 0
                self.assert_test(
                    risk.get("inherent_score") == expected_score,
                    "Risk score calculated correctly with zero likelihood",
                    f"Expected {expected_score}, got {risk.get('inherent_score')}"
                )
                
        except Exception as e:
            self.assert_test(False, "Risk creation with zero likelihood", f"Exception: {str(e)}")
        
        # Test Case 2: Create risk with impact=0
        try:
            risk_data_zero_impact = {
                "title": "Test Risk - Zero Impact",
                "description": "Test risk with zero impact value",
                "category": "financial",
                "owner_id": "test_user_id",
                "owner_name": "Test User",
                "owner_email": "test@company.com",
                "likelihood": 75.0,
                "impact": 0.0,  # Zero impact
                "impact_unit": "amount",
                "tags": ["test", "zero_impact"]
            }
            
            response = requests.post(f"{BASE_URL}/risks", json=risk_data_zero_impact, headers=headers)
            
            self.assert_test(
                response.status_code == 200,
                "Risk creation with impact=0 succeeds",
                f"Got {response.status_code}: {response.text}"
            )
            
            if response.status_code == 200:
                risk = response.json()
                risk_id = risk["id"]
                self.test_risk_ids.append(risk_id)
                
                # Verify the zero impact is preserved
                self.assert_test(
                    risk.get("impact") == 0.0,
                    "Zero impact value is preserved in created risk",
                    f"Expected 0.0, got {risk.get('impact')}"
                )
                
                # Verify score calculation with zero impact
                expected_score = 0.0 * (75.0 / 100)  # Should be 0
                self.assert_test(
                    risk.get("inherent_score") == expected_score,
                    "Risk score calculated correctly with zero impact",
                    f"Expected {expected_score}, got {risk.get('inherent_score')}"
                )
                
        except Exception as e:
            self.assert_test(False, "Risk creation with zero impact", f"Exception: {str(e)}")
        
        # Test Case 3: Create risk with both likelihood=0 and impact=0
        try:
            risk_data_both_zero = {
                "title": "Test Risk - Both Zero",
                "description": "Test risk with both zero likelihood and impact",
                "category": "market",
                "owner_id": "test_user_id",
                "owner_name": "Test User",
                "owner_email": "test@company.com",
                "likelihood": 0.0,  # Zero likelihood
                "impact": 0.0,      # Zero impact
                "impact_unit": "score",
                "tags": ["test", "both_zero"]
            }
            
            response = requests.post(f"{BASE_URL}/risks", json=risk_data_both_zero, headers=headers)
            
            self.assert_test(
                response.status_code == 200,
                "Risk creation with both likelihood=0 and impact=0 succeeds",
                f"Got {response.status_code}: {response.text}"
            )
            
            if response.status_code == 200:
                risk = response.json()
                risk_id = risk["id"]
                self.test_risk_ids.append(risk_id)
                
                # Verify both zero values are preserved
                self.assert_test(
                    risk.get("likelihood") == 0.0 and risk.get("impact") == 0.0,
                    "Both zero values are preserved in created risk",
                    f"Likelihood: {risk.get('likelihood')}, Impact: {risk.get('impact')}"
                )
                
                # Verify score calculation with both zero
                expected_score = 0.0 * (0.0 / 100)  # Should be 0
                self.assert_test(
                    risk.get("inherent_score") == expected_score,
                    "Risk score calculated correctly with both zero values",
                    f"Expected {expected_score}, got {risk.get('inherent_score')}"
                )
                
        except Exception as e:
            self.assert_test(False, "Risk creation with both zero values", f"Exception: {str(e)}")
    
    def test_risk_update_with_zero_values(self):
        """Test that risk updates with zero values work correctly"""
        print(f"\n🔍 Testing Risk Updates with Zero Values...")
        
        headers = {"Authorization": f"Bearer {self.token}"}
        
        # First create a normal risk
        try:
            risk_data = {
                "title": "Test Risk - For Update",
                "description": "Test risk to be updated with zero values",
                "category": "compliance_reputational",
                "owner_id": "test_user_id",
                "owner_name": "Test User",
                "owner_email": "test@company.com",
                "likelihood": 50.0,
                "impact": 25.0,
                "impact_unit": "score",
                "tags": ["test", "update"]
            }
            
            response = requests.post(f"{BASE_URL}/risks", json=risk_data, headers=headers)
            
            if response.status_code == 200:
                risk = response.json()
                risk_id = risk["id"]
                self.test_risk_ids.append(risk_id)
                
                # Update with zero likelihood
                update_data = {
                    "likelihood": 0.0
                }
                
                response = requests.put(f"{BASE_URL}/risks/{risk_id}", json=update_data, headers=headers)
                
                self.assert_test(
                    response.status_code == 200,
                    "Risk update with likelihood=0 succeeds",
                    f"Got {response.status_code}: {response.text}"
                )
                
                if response.status_code == 200:
                    updated_risk = response.json()
                    
                    self.assert_test(
                        updated_risk.get("likelihood") == 0.0,
                        "Zero likelihood preserved after update",
                        f"Expected 0.0, got {updated_risk.get('likelihood')}"
                    )
                    
                    # Verify score recalculation
                    expected_score = 25.0 * (0.0 / 100)  # Should be 0
                    self.assert_test(
                        updated_risk.get("inherent_score") == expected_score,
                        "Risk score recalculated correctly after zero likelihood update",
                        f"Expected {expected_score}, got {updated_risk.get('inherent_score')}"
                    )
                
                # Update with zero impact
                update_data = {
                    "impact": 0.0
                }
                
                response = requests.put(f"{BASE_URL}/risks/{risk_id}", json=update_data, headers=headers)
                
                self.assert_test(
                    response.status_code == 200,
                    "Risk update with impact=0 succeeds",
                    f"Got {response.status_code}: {response.text}"
                )
                
                if response.status_code == 200:
                    updated_risk = response.json()
                    
                    self.assert_test(
                        updated_risk.get("impact") == 0.0,
                        "Zero impact preserved after update",
                        f"Expected 0.0, got {updated_risk.get('impact')}"
                    )
                    
                    # Verify score recalculation (both should be zero now)
                    expected_score = 0.0 * (0.0 / 100)  # Should be 0
                    self.assert_test(
                        updated_risk.get("inherent_score") == expected_score,
                        "Risk score recalculated correctly after zero impact update",
                        f"Expected {expected_score}, got {updated_risk.get('inherent_score')}"
                    )
                
        except Exception as e:
            self.assert_test(False, "Risk update with zero values", f"Exception: {str(e)}")
    
    def test_pdf_export_endpoint_removed(self):
        """Test that PDF export endpoint is no longer accessible (should return 404)"""
        print(f"\n🔍 Testing PDF Export Endpoint Removal...")
        
        headers = {"Authorization": f"Bearer {self.token}"}
        
        # Test various PDF export endpoint patterns
        pdf_endpoints = [
            "/reports/pdf",
            "/api/reports/pdf",
            "/reports/pdf?category=financial",
            "/api/reports/pdf?category=operational"
        ]
        
        for endpoint in pdf_endpoints:
            try:
                full_url = f"{BASE_URL.replace('/api', '')}{endpoint}" if not endpoint.startswith('/api') else f"{BASE_URL.replace('/api', '')}{endpoint}"
                response = requests.get(full_url, headers=headers)
                
                self.assert_test(
                    response.status_code == 404,
                    f"PDF export endpoint {endpoint} returns 404 (removed)",
                    f"Expected 404, got {response.status_code}: {response.text[:200]}"
                )
                
            except Exception as e:
                self.assert_test(False, f"PDF export endpoint test {endpoint}", f"Exception: {str(e)}")
        
        # Test POST requests to PDF endpoints (in case they were POST)
        for endpoint in pdf_endpoints:
            try:
                full_url = f"{BASE_URL.replace('/api', '')}{endpoint}" if not endpoint.startswith('/api') else f"{BASE_URL.replace('/api', '')}{endpoint}"
                response = requests.post(full_url, headers=headers, json={})
                
                self.assert_test(
                    response.status_code == 404,
                    f"PDF export POST endpoint {endpoint} returns 404 (removed)",
                    f"Expected 404, got {response.status_code}: {response.text[:200]}"
                )
                
            except Exception as e:
                self.assert_test(False, f"PDF export POST endpoint test {endpoint}", f"Exception: {str(e)}")
    
    def test_excel_export_functionality(self):
        """Test that Excel export functionality still works properly"""
        print(f"\n🔍 Testing Excel Export Functionality...")
        
        headers = {"Authorization": f"Bearer {self.token}"}
        
        try:
            # Test basic Excel export
            response = requests.get(f"{BASE_URL.replace('/api', '')}/reports/excel", headers=headers)
            
            self.assert_test(
                response.status_code == 200,
                "Excel export endpoint returns 200",
                f"Got {response.status_code}: {response.text[:200]}"
            )
            
            if response.status_code == 200:
                # Check Content-Type header
                content_type = response.headers.get('Content-Type', '')
                self.assert_test(
                    'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet' in content_type,
                    "Excel export has correct Content-Type header",
                    f"Got Content-Type: {content_type}"
                )
                
                # Check Content-Disposition header
                content_disposition = response.headers.get('Content-Disposition', '')
                self.assert_test(
                    'attachment' in content_disposition and 'filename' in content_disposition,
                    "Excel export has proper Content-Disposition header",
                    f"Got Content-Disposition: {content_disposition}"
                )
                
                # Check that response has content
                self.assert_test(
                    len(response.content) > 1000,  # Excel files should be substantial
                    "Excel export returns substantial content",
                    f"Content length: {len(response.content)} bytes"
                )
            
            # Test Excel export with filters
            response = requests.get(f"{BASE_URL.replace('/api', '')}/reports/excel?status=active", headers=headers)
            
            self.assert_test(
                response.status_code == 200,
                "Excel export with status filter works",
                f"Got {response.status_code}: {response.text[:200]}"
            )
            
            # Test Excel export with category filter
            response = requests.get(f"{BASE_URL.replace('/api', '')}/reports/excel?category=financial", headers=headers)
            
            self.assert_test(
                response.status_code == 200,
                "Excel export with category filter works",
                f"Got {response.status_code}: {response.text[:200]}"
            )
            
        except Exception as e:
            self.assert_test(False, "Excel export functionality test", f"Exception: {str(e)}")
    
    def test_risk_crud_operations(self):
        """Test risk CRUD operations to ensure no regressions"""
        print(f"\n🔍 Testing Risk CRUD Operations for Regressions...")
        
        headers = {"Authorization": f"Bearer {self.token}"}
        
        # Test CREATE operation
        try:
            risk_data = {
                "title": "CRUD Test Risk",
                "description": "Test risk for CRUD operations regression testing",
                "category": "strategic",
                "owner_id": "test_user_id",
                "owner_name": "Test User",
                "owner_email": "test@company.com",
                "likelihood": 45.0,
                "impact": 75.0,
                "impact_unit": "score",
                "residual_likelihood": 30.0,
                "residual_impact": 50.0,
                "strategic_goals": "Test strategic goals",
                "control_description": "Test control description",
                "opportunity_description": "Test opportunity description",
                "opportunity_impact": 25.0,
                "opportunity_likelihood": 60.0,
                "related_department": "IT Department",
                "tags": ["test", "crud", "regression"]
            }
            
            response = requests.post(f"{BASE_URL}/risks", json=risk_data, headers=headers)
            
            self.assert_test(
                response.status_code == 200,
                "Risk CREATE operation works",
                f"Got {response.status_code}: {response.text[:200]}"
            )
            
            if response.status_code == 200:
                risk = response.json()
                risk_id = risk["id"]
                self.test_risk_ids.append(risk_id)
                
                # Verify all fields are preserved
                self.assert_test(
                    risk.get("title") == risk_data["title"],
                    "Risk title preserved in CREATE"
                )
                self.assert_test(
                    risk.get("likelihood") == risk_data["likelihood"],
                    "Risk likelihood preserved in CREATE"
                )
                self.assert_test(
                    risk.get("impact") == risk_data["impact"],
                    "Risk impact preserved in CREATE"
                )
                self.assert_test(
                    risk.get("residual_likelihood") == risk_data["residual_likelihood"],
                    "Risk residual_likelihood preserved in CREATE"
                )
                self.assert_test(
                    risk.get("residual_impact") == risk_data["residual_impact"],
                    "Risk residual_impact preserved in CREATE"
                )
                self.assert_test(
                    risk.get("related_department") == risk_data["related_department"],
                    "Risk related_department preserved in CREATE"
                )
                
                # Test READ operation
                response = requests.get(f"{BASE_URL}/risks/{risk_id}", headers=headers)
                
                self.assert_test(
                    response.status_code == 200,
                    "Risk READ operation works",
                    f"Got {response.status_code}: {response.text[:200]}"
                )
                
                # Test UPDATE operation
                update_data = {
                    "title": "Updated CRUD Test Risk",
                    "likelihood": 55.0,
                    "impact": 85.0,
                    "related_department": "Finance Department"
                }
                
                response = requests.put(f"{BASE_URL}/risks/{risk_id}", json=update_data, headers=headers)
                
                self.assert_test(
                    response.status_code == 200,
                    "Risk UPDATE operation works",
                    f"Got {response.status_code}: {response.text[:200]}"
                )
                
                if response.status_code == 200:
                    updated_risk = response.json()
                    
                    # Verify updates were applied
                    self.assert_test(
                        updated_risk.get("title") == update_data["title"],
                        "Risk title updated correctly"
                    )
                    self.assert_test(
                        updated_risk.get("likelihood") == update_data["likelihood"],
                        "Risk likelihood updated correctly"
                    )
                    self.assert_test(
                        updated_risk.get("impact") == update_data["impact"],
                        "Risk impact updated correctly"
                    )
                    self.assert_test(
                        updated_risk.get("related_department") == update_data["related_department"],
                        "Risk related_department updated correctly"
                    )
                    
                    # Verify score recalculation
                    expected_score = 85.0 * (55.0 / 100)  # 46.75
                    self.assert_test(
                        abs(updated_risk.get("inherent_score", 0) - expected_score) < 0.01,
                        "Risk score recalculated correctly after update",
                        f"Expected {expected_score}, got {updated_risk.get('inherent_score')}"
                    )
                
                # Test LIST operation
                response = requests.get(f"{BASE_URL}/risks", headers=headers)
                
                self.assert_test(
                    response.status_code == 200,
                    "Risk LIST operation works",
                    f"Got {response.status_code}: {response.text[:200]}"
                )
                
                if response.status_code == 200:
                    risks_list = response.json()
                    
                    # Find our test risk in the list
                    found_risk = None
                    for r in risks_list:
                        if r.get("id") == risk_id:
                            found_risk = r
                            break
                    
                    self.assert_test(
                        found_risk is not None,
                        "Created risk appears in LIST operation",
                        "Risk not found in list"
                    )
                
        except Exception as e:
            self.assert_test(False, "Risk CRUD operations test", f"Exception: {str(e)}")
    
    def test_backend_stability_after_reportlab_removal(self):
        """Test that the backend is stable after ReportLab removal"""
        print(f"\n🔍 Testing Backend Stability After ReportLab Removal...")
        
        headers = {"Authorization": f"Bearer {self.token}"}
        
        # Test key endpoints to ensure they still work
        endpoints_to_test = [
            ("/dashboard/stats", "Dashboard stats"),
            ("/dashboard/heatmap", "Dashboard heatmap"),
            ("/dashboard/department-breakdown", "Department breakdown"),
            ("/risks", "Risks list"),
            ("/actions", "Actions list"),
            ("/system/status", "System status")
        ]
        
        for endpoint, description in endpoints_to_test:
            try:
                response = requests.get(f"{BASE_URL}{endpoint}", headers=headers)
                
                self.assert_test(
                    response.status_code == 200,
                    f"{description} endpoint works after ReportLab removal",
                    f"Got {response.status_code}: {response.text[:200]}"
                )
                
                # Check that response is valid JSON
                if response.status_code == 200:
                    try:
                        data = response.json()
                        self.assert_test(
                            isinstance(data, (dict, list)),
                            f"{description} returns valid JSON",
                            f"Response is not valid JSON: {type(data)}"
                        )
                    except json.JSONDecodeError as e:
                        self.assert_test(False, f"{description} JSON parsing", f"JSON decode error: {str(e)}")
                
            except Exception as e:
                self.assert_test(False, f"{description} endpoint stability test", f"Exception: {str(e)}")
        
        # Test that server can handle multiple concurrent requests
        try:
            import threading
            import time
            
            results = []
            
            def make_request():
                try:
                    response = requests.get(f"{BASE_URL}/dashboard/stats", headers=headers, timeout=10)
                    results.append(response.status_code == 200)
                except:
                    results.append(False)
            
            # Create 5 concurrent requests
            threads = []
            for i in range(5):
                thread = threading.Thread(target=make_request)
                threads.append(thread)
                thread.start()
            
            # Wait for all threads to complete
            for thread in threads:
                thread.join(timeout=15)
            
            success_rate = sum(results) / len(results) if results else 0
            self.assert_test(
                success_rate >= 0.8,  # At least 80% success rate
                "Backend handles concurrent requests after ReportLab removal",
                f"Success rate: {success_rate:.2%} ({sum(results)}/{len(results)})"
            )
            
        except Exception as e:
            self.assert_test(False, "Concurrent requests stability test", f"Exception: {str(e)}")
    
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
        """Run all tests for risk classification fix and PDF removal"""
        print("🚀 Starting Risk Classification Form Fix and PDF Export Removal Tests")
        print(f"Backend URL: {BASE_URL}")
        
        if not self.authenticate():
            print("❌ Cannot proceed without authentication")
            return False
        
        try:
            # Run all tests
            self.test_risk_creation_with_zero_values()
            self.test_risk_update_with_zero_values()
            self.test_pdf_export_endpoint_removed()
            self.test_excel_export_functionality()
            self.test_risk_crud_operations()
            self.test_backend_stability_after_reportlab_removal()
            
        finally:
            # Always cleanup test data
            self.cleanup_test_risks()
        
        self.print_summary()
        
        return self.failed == 0

if __name__ == "__main__":
    test_suite = RiskClassificationPDFRemovalTest()
    success = test_suite.run_all_tests()
    
    if success:
        print("\n🎉 All tests passed! Backend functionality is working correctly after fixes.")
    else:
        print(f"\n⚠️ Some tests failed. Please review the {test_suite.failed} failed test(s) above.")
        exit(1)