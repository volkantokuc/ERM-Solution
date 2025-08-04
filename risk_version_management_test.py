import requests
import json
import time
from datetime import datetime, timedelta
import unittest
import logging
import sys

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Base URL from frontend/.env
BASE_URL = "https://6b372d52-87b2-4986-a9d1-9a7219989a5c.preview.emergentagent.com/api"

class RiskVersionManagementTest:
    """Comprehensive test suite for Risk Version Management functionality"""
    
    def __init__(self):
        self.passed = 0
        self.failed = 0
        self.errors = []
        self.token = None
        self.test_risk_id = None
        self.created_versions = []
        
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
        print(f"RISK VERSION MANAGEMENT TEST SUMMARY: {self.passed}/{total} tests passed")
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
        """Create a test risk for version management testing"""
        print(f"\n🔍 Creating Test Risk for Version Management...")
        
        headers = {"Authorization": f"Bearer {self.token}"}
        
        risk_data = {
            "title": "Version Management Test Risk",
            "description": "Initial description for version testing",
            "category": "operational",
            "owner_id": "test_user_id",
            "owner_name": "Test User",
            "owner_email": "test@company.com",
            "likelihood": 50.0,
            "impact": 10.0,
            "impact_unit": "score",
            "residual_likelihood": 30.0,
            "residual_impact": 8.0,
            "status": "active",
            "tags": ["test", "version", "management"],
            "strategic_goals": "Initial strategic goals",
            "control_description": "Initial control description",
            "related_department": "IT Department"
        }
        
        try:
            response = requests.post(f"{BASE_URL}/risks", json=risk_data, headers=headers)
            
            self.assert_test(
                response.status_code == 200,
                "Test risk creation returns 200",
                f"Got {response.status_code}: {response.text}"
            )
            
            if response.status_code == 200:
                risk = response.json()
                self.test_risk_id = risk["id"]
                
                # Verify initial risk data
                self.assert_test(
                    risk.get("title") == "Version Management Test Risk",
                    "Test risk has correct title"
                )
                self.assert_test(
                    risk.get("inherent_score") == 5.0,  # 50% * 10 = 5.0
                    "Test risk has correct inherent score calculation",
                    f"Expected 5.0, got {risk.get('inherent_score')}"
                )
                self.assert_test(
                    risk.get("residual_score") == 2.4,  # 30% * 8 = 2.4
                    "Test risk has correct residual score calculation",
                    f"Expected 2.4, got {risk.get('residual_score')}"
                )
                
                print(f"📊 Created test risk with ID: {self.test_risk_id}")
                return True
            else:
                return False
                
        except Exception as e:
            self.assert_test(False, "Create test risk", f"Exception: {str(e)}")
            return False
    
    def test_version_creation_on_update(self):
        """Test that updating a risk automatically creates a version snapshot"""
        print(f"\n🔍 Testing Version Creation on Risk Update...")
        
        if not self.test_risk_id:
            self.assert_test(False, "Version creation test", "No test risk available")
            return
        
        headers = {"Authorization": f"Bearer {self.token}"}
        
        try:
            # Update the risk to trigger version creation
            update_data = {
                "title": "Updated Version Management Test Risk",
                "description": "Updated description for version testing",
                "likelihood": 75.0,
                "impact": 12.0,
                "strategic_goals": "Updated strategic goals"
            }
            
            response = requests.put(f"{BASE_URL}/risks/{self.test_risk_id}", 
                                  json=update_data, headers=headers)
            
            self.assert_test(
                response.status_code == 200,
                "Risk update returns 200",
                f"Got {response.status_code}: {response.text}"
            )
            
            if response.status_code == 200:
                updated_risk = response.json()
                
                # Verify the risk was updated
                self.assert_test(
                    updated_risk.get("title") == "Updated Version Management Test Risk",
                    "Risk title was updated correctly"
                )
                self.assert_test(
                    updated_risk.get("likelihood") == 75.0,
                    "Risk likelihood was updated correctly"
                )
                self.assert_test(
                    updated_risk.get("inherent_score") == 9.0,  # 75% * 12 = 9.0
                    "Risk score was recalculated correctly",
                    f"Expected 9.0, got {updated_risk.get('inherent_score')}"
                )
                
                # Check if version was created by getting version history
                time.sleep(1)  # Give a moment for version creation
                
                response = requests.get(f"{BASE_URL}/risks/{self.test_risk_id}/versions", 
                                      headers=headers)
                
                self.assert_test(
                    response.status_code == 200,
                    "Version history endpoint returns 200",
                    f"Got {response.status_code}: {response.text}"
                )
                
                if response.status_code == 200:
                    version_data = response.json()
                    versions = version_data.get("versions", [])
                    
                    self.assert_test(
                        len(versions) >= 1,
                        "At least one version was created",
                        f"Found {len(versions)} versions"
                    )
                    
                    if len(versions) > 0:
                        first_version = versions[0]  # Most recent version
                        
                        # Verify version contains complete snapshot
                        self.assert_test(
                            first_version.get("title") == "Version Management Test Risk",
                            "Version contains original title",
                            f"Expected 'Version Management Test Risk', got '{first_version.get('title')}'"
                        )
                        self.assert_test(
                            first_version.get("likelihood") == 50.0,
                            "Version contains original likelihood",
                            f"Expected 50.0, got {first_version.get('likelihood')}"
                        )
                        self.assert_test(
                            first_version.get("version_number") == 1,
                            "Version has correct version number",
                            f"Expected 1, got {first_version.get('version_number')}"
                        )
                        self.assert_test(
                            "updated_by" in first_version,
                            "Version contains updated_by field"
                        )
                        self.assert_test(
                            "updated_at" in first_version,
                            "Version contains updated_at timestamp"
                        )
                        
                        self.created_versions.append(first_version.get("version_number"))
                        print(f"📊 Version {first_version.get('version_number')} created successfully")
                
        except Exception as e:
            self.assert_test(False, "Version creation on update test", f"Exception: {str(e)}")
    
    def test_multiple_updates_create_versions(self):
        """Test that multiple updates create multiple versions with auto-incrementing numbers"""
        print(f"\n🔍 Testing Multiple Updates Create Multiple Versions...")
        
        if not self.test_risk_id:
            self.assert_test(False, "Multiple versions test", "No test risk available")
            return
        
        headers = {"Authorization": f"Bearer {self.token}"}
        
        try:
            # Perform second update
            update_data_2 = {
                "description": "Second update for version testing",
                "impact": 15.0,
                "related_department": "Finance Department"
            }
            
            response = requests.put(f"{BASE_URL}/risks/{self.test_risk_id}", 
                                  json=update_data_2, headers=headers)
            
            self.assert_test(
                response.status_code == 200,
                "Second risk update returns 200"
            )
            
            time.sleep(1)  # Give a moment for version creation
            
            # Perform third update
            update_data_3 = {
                "status": "reviewing",
                "tags": ["test", "version", "management", "updated"],
                "control_description": "Updated control description"
            }
            
            response = requests.put(f"{BASE_URL}/risks/{self.test_risk_id}", 
                                  json=update_data_3, headers=headers)
            
            self.assert_test(
                response.status_code == 200,
                "Third risk update returns 200"
            )
            
            time.sleep(1)  # Give a moment for version creation
            
            # Check version history
            response = requests.get(f"{BASE_URL}/risks/{self.test_risk_id}/versions", 
                                  headers=headers)
            
            if response.status_code == 200:
                version_data = response.json()
                versions = version_data.get("versions", [])
                
                self.assert_test(
                    len(versions) >= 3,
                    "At least three versions were created",
                    f"Found {len(versions)} versions"
                )
                
                # Verify versions are in descending order (newest first)
                if len(versions) >= 2:
                    self.assert_test(
                        versions[0].get("version_number") > versions[1].get("version_number"),
                        "Versions are returned in descending order (newest first)"
                    )
                
                # Verify version numbers auto-increment correctly
                version_numbers = [v.get("version_number") for v in versions]
                expected_versions = list(range(len(versions), 0, -1))  # [3, 2, 1] for 3 versions
                
                self.assert_test(
                    version_numbers == expected_versions,
                    "Version numbers auto-increment correctly",
                    f"Expected {expected_versions}, got {version_numbers}"
                )
                
                # Store version numbers for later tests
                self.created_versions = version_numbers
                print(f"📊 Created {len(versions)} versions with numbers: {version_numbers}")
                
        except Exception as e:
            self.assert_test(False, "Multiple versions test", f"Exception: {str(e)}")
    
    def test_version_history_api(self):
        """Test GET /api/risks/{risk_id}/versions endpoint"""
        print(f"\n🔍 Testing Version History API...")
        
        if not self.test_risk_id:
            self.assert_test(False, "Version history API test", "No test risk available")
            return
        
        headers = {"Authorization": f"Bearer {self.token}"}
        
        try:
            response = requests.get(f"{BASE_URL}/risks/{self.test_risk_id}/versions", 
                                  headers=headers)
            
            self.assert_test(
                response.status_code == 200,
                "Version history endpoint returns 200",
                f"Got {response.status_code}: {response.text}"
            )
            
            if response.status_code == 200:
                data = response.json()
                
                # Check response structure
                required_fields = ["risk_id", "risk_title", "versions", "total_versions"]
                for field in required_fields:
                    self.assert_test(
                        field in data,
                        f"Version history response contains {field}",
                        f"Missing field: {field}"
                    )
                
                # Verify risk_id matches
                self.assert_test(
                    data.get("risk_id") == self.test_risk_id,
                    "Response contains correct risk_id"
                )
                
                # Verify versions structure
                versions = data.get("versions", [])
                self.assert_test(
                    isinstance(versions, list),
                    "Versions is an array"
                )
                
                self.assert_test(
                    len(versions) == data.get("total_versions"),
                    "Total versions count matches array length"
                )
                
                # Check individual version structure
                if len(versions) > 0:
                    version = versions[0]
                    version_required_fields = [
                        "id", "risk_id", "version_number", "updated_by", "updated_by_name",
                        "updated_at", "title", "description", "category", "likelihood",
                        "impact", "inherent_score", "original_created_at", "original_updated_at"
                    ]
                    
                    for field in version_required_fields:
                        self.assert_test(
                            field in version,
                            f"Version contains {field} field",
                            f"Missing field: {field}"
                        )
                    
                    # Verify version data integrity
                    self.assert_test(
                        version.get("risk_id") == self.test_risk_id,
                        "Version contains correct risk_id"
                    )
                    self.assert_test(
                        isinstance(version.get("version_number"), int),
                        "Version number is an integer"
                    )
                    self.assert_test(
                        version.get("updated_at") is not None,
                        "Version has updated_at timestamp"
                    )
                
                print(f"📊 Version history API returned {len(versions)} versions")
                
        except Exception as e:
            self.assert_test(False, "Version history API test", f"Exception: {str(e)}")
    
    def test_version_comparison_api(self):
        """Test POST /api/risks/{risk_id}/versions/compare endpoint"""
        print(f"\n🔍 Testing Version Comparison API...")
        
        if not self.test_risk_id or len(self.created_versions) < 2:
            self.assert_test(False, "Version comparison test", "Need at least 2 versions")
            return
        
        headers = {"Authorization": f"Bearer {self.token}"}
        
        try:
            # Compare two different versions
            compare_data = {
                "risk_id": self.test_risk_id,
                "version1": self.created_versions[0],  # Newest version
                "version2": self.created_versions[1]   # Second newest version
            }
            
            response = requests.post(f"{BASE_URL}/risks/{self.test_risk_id}/versions/compare", 
                                   json=compare_data, headers=headers)
            
            self.assert_test(
                response.status_code == 200,
                "Version comparison endpoint returns 200",
                f"Got {response.status_code}: {response.text}"
            )
            
            if response.status_code == 200:
                data = response.json()
                
                # Check response structure
                required_fields = ["risk_id", "risk_title", "version1", "version2", "differences", "differences_count"]
                for field in required_fields:
                    self.assert_test(
                        field in data,
                        f"Comparison response contains {field}",
                        f"Missing field: {field}"
                    )
                
                # Verify versions are included
                version1 = data.get("version1", {})
                version2 = data.get("version2", {})
                
                self.assert_test(
                    version1.get("version_number") == compare_data["version1"],
                    "Version1 has correct version number"
                )
                self.assert_test(
                    version2.get("version_number") == compare_data["version2"],
                    "Version2 has correct version number"
                )
                
                # Check differences structure
                differences = data.get("differences", [])
                self.assert_test(
                    isinstance(differences, list),
                    "Differences is an array"
                )
                
                self.assert_test(
                    len(differences) == data.get("differences_count"),
                    "Differences count matches array length"
                )
                
                # Verify differences contain expected changes
                if len(differences) > 0:
                    diff = differences[0]
                    diff_required_fields = ["field", "version1_value", "version2_value", "field_type"]
                    
                    for field in diff_required_fields:
                        self.assert_test(
                            field in diff,
                            f"Difference contains {field} field",
                            f"Missing field: {field}"
                        )
                
                print(f"📊 Version comparison found {len(differences)} differences")
                
                # Test comparing identical versions (should have no differences)
                identical_compare = {
                    "risk_id": self.test_risk_id,
                    "version1": self.created_versions[0],
                    "version2": self.created_versions[0]
                }
                
                response = requests.post(f"{BASE_URL}/risks/{self.test_risk_id}/versions/compare", 
                                       json=identical_compare, headers=headers)
                
                if response.status_code == 200:
                    identical_data = response.json()
                    identical_differences = identical_data.get("differences", [])
                    
                    self.assert_test(
                        len(identical_differences) == 0,
                        "Comparing identical versions returns no differences",
                        f"Expected 0 differences, got {len(identical_differences)}"
                    )
                
        except Exception as e:
            self.assert_test(False, "Version comparison test", f"Exception: {str(e)}")
    
    def test_version_rollback_api(self):
        """Test POST /api/risks/{risk_id}/versions/rollback endpoint"""
        print(f"\n🔍 Testing Version Rollback API...")
        
        if not self.test_risk_id or len(self.created_versions) < 2:
            self.assert_test(False, "Version rollback test", "Need at least 2 versions")
            return
        
        headers = {"Authorization": f"Bearer {self.token}"}
        
        try:
            # Get current risk state before rollback
            response = requests.get(f"{BASE_URL}/risks/{self.test_risk_id}", headers=headers)
            current_risk = response.json() if response.status_code == 200 else {}
            
            # Rollback to an earlier version
            target_version = self.created_versions[-1]  # Oldest version
            rollback_data = {
                "risk_id": self.test_risk_id,
                "target_version": target_version,
                "reason": "Testing rollback functionality"
            }
            
            response = requests.post(f"{BASE_URL}/risks/{self.test_risk_id}/versions/rollback", 
                                   json=rollback_data, headers=headers)
            
            self.assert_test(
                response.status_code == 200,
                "Version rollback endpoint returns 200",
                f"Got {response.status_code}: {response.text}"
            )
            
            if response.status_code == 200:
                data = response.json()
                
                # Check response structure
                required_fields = ["message", "risk_id", "rolled_back_to_version", "reason", "updated_risk"]
                for field in required_fields:
                    self.assert_test(
                        field in data,
                        f"Rollback response contains {field}",
                        f"Missing field: {field}"
                    )
                
                # Verify rollback details
                self.assert_test(
                    data.get("rolled_back_to_version") == target_version,
                    "Rollback response shows correct target version"
                )
                self.assert_test(
                    data.get("reason") == "Testing rollback functionality",
                    "Rollback response includes provided reason"
                )
                
                # Verify the risk was actually rolled back
                updated_risk = data.get("updated_risk", {})
                self.assert_test(
                    updated_risk.get("title") == "Version Management Test Risk",
                    "Risk was rolled back to original title",
                    f"Expected 'Version Management Test Risk', got '{updated_risk.get('title')}'"
                )
                
                # Verify current state was saved before rollback by checking version count
                time.sleep(1)  # Give a moment for version creation
                
                response = requests.get(f"{BASE_URL}/risks/{self.test_risk_id}/versions", 
                                      headers=headers)
                
                if response.status_code == 200:
                    version_data = response.json()
                    versions_after_rollback = version_data.get("versions", [])
                    
                    self.assert_test(
                        len(versions_after_rollback) > len(self.created_versions),
                        "Current state was saved before rollback (version count increased)",
                        f"Before: {len(self.created_versions)}, After: {len(versions_after_rollback)}"
                    )
                
                print(f"📊 Successfully rolled back to version {target_version}")
                
        except Exception as e:
            self.assert_test(False, "Version rollback test", f"Exception: {str(e)}")
    
    def test_audit_trail_api(self):
        """Test GET /api/risks/{risk_id}/versions/audit endpoint"""
        print(f"\n🔍 Testing Audit Trail API...")
        
        if not self.test_risk_id:
            self.assert_test(False, "Audit trail test", "No test risk available")
            return
        
        headers = {"Authorization": f"Bearer {self.token}"}
        
        try:
            response = requests.get(f"{BASE_URL}/risks/{self.test_risk_id}/versions/audit", 
                                  headers=headers)
            
            self.assert_test(
                response.status_code == 200,
                "Audit trail endpoint returns 200",
                f"Got {response.status_code}: {response.text}"
            )
            
            if response.status_code == 200:
                data = response.json()
                
                # Check response structure
                required_fields = ["risk_id", "risk_title", "audit_records", "total_operations"]
                for field in required_fields:
                    self.assert_test(
                        field in data,
                        f"Audit trail response contains {field}",
                        f"Missing field: {field}"
                    )
                
                # Verify audit records
                audit_records = data.get("audit_records", [])
                self.assert_test(
                    isinstance(audit_records, list),
                    "Audit records is an array"
                )
                
                self.assert_test(
                    len(audit_records) == data.get("total_operations"),
                    "Total operations count matches array length"
                )
                
                # We should have audit records for our operations
                expected_actions = ["viewed_history", "compared_versions", "rolled_back"]
                found_actions = [record.get("action") for record in audit_records]
                
                for action in expected_actions:
                    self.assert_test(
                        action in found_actions,
                        f"Audit trail contains '{action}' operation",
                        f"Found actions: {found_actions}"
                    )
                
                # Check individual audit record structure
                if len(audit_records) > 0:
                    record = audit_records[0]
                    record_required_fields = [
                        "id", "risk_id", "user_id", "user_name", "action", "timestamp"
                    ]
                    
                    for field in record_required_fields:
                        self.assert_test(
                            field in record,
                            f"Audit record contains {field} field",
                            f"Missing field: {field}"
                        )
                    
                    # Verify audit record data
                    self.assert_test(
                        record.get("risk_id") == self.test_risk_id,
                        "Audit record contains correct risk_id"
                    )
                    self.assert_test(
                        record.get("user_name") is not None,
                        "Audit record contains user information"
                    )
                    self.assert_test(
                        record.get("timestamp") is not None,
                        "Audit record contains timestamp"
                    )
                
                print(f"📊 Audit trail contains {len(audit_records)} operations")
                
        except Exception as e:
            self.assert_test(False, "Audit trail test", f"Exception: {str(e)}")
    
    def test_error_handling(self):
        """Test error handling for version management endpoints"""
        print(f"\n🔍 Testing Error Handling...")
        
        headers = {"Authorization": f"Bearer {self.token}"}
        
        try:
            # Test with non-existent risk ID
            fake_risk_id = "non-existent-risk-id"
            
            # Test version history with non-existent risk
            response = requests.get(f"{BASE_URL}/risks/{fake_risk_id}/versions", 
                                  headers=headers)
            
            self.assert_test(
                response.status_code == 404,
                "Version history returns 404 for non-existent risk",
                f"Got {response.status_code}"
            )
            
            # Test version comparison with non-existent versions
            if self.test_risk_id:
                compare_data = {
                    "risk_id": self.test_risk_id,
                    "version1": 999,  # Non-existent version
                    "version2": 998   # Non-existent version
                }
                
                response = requests.post(f"{BASE_URL}/risks/{self.test_risk_id}/versions/compare", 
                                       json=compare_data, headers=headers)
                
                self.assert_test(
                    response.status_code == 404,
                    "Version comparison returns 404 for non-existent versions",
                    f"Got {response.status_code}"
                )
            
            # Test rollback with non-existent version
            if self.test_risk_id:
                rollback_data = {
                    "risk_id": self.test_risk_id,
                    "target_version": 999,  # Non-existent version
                    "reason": "Testing error handling"
                }
                
                response = requests.post(f"{BASE_URL}/risks/{self.test_risk_id}/versions/rollback", 
                                       json=rollback_data, headers=headers)
                
                self.assert_test(
                    response.status_code == 404,
                    "Version rollback returns 404 for non-existent version",
                    f"Got {response.status_code}"
                )
            
            # Test audit trail with non-existent risk
            response = requests.get(f"{BASE_URL}/risks/{fake_risk_id}/versions/audit", 
                                  headers=headers)
            
            self.assert_test(
                response.status_code == 404,
                "Audit trail returns 404 for non-existent risk",
                f"Got {response.status_code}"
            )
            
        except Exception as e:
            self.assert_test(False, "Error handling test", f"Exception: {str(e)}")
    
    def cleanup_test_data(self):
        """Clean up test risk created during testing"""
        if not self.test_risk_id:
            return
            
        print(f"\n🧹 Cleaning up test risk...")
        headers = {"Authorization": f"Bearer {self.token}"}
        
        try:
            response = requests.delete(f"{BASE_URL}/risks/{self.test_risk_id}", headers=headers)
            if response.status_code == 200:
                print(f"✅ Deleted test risk: {self.test_risk_id}")
            else:
                print(f"⚠️ Could not delete test risk {self.test_risk_id}: {response.status_code}")
        except Exception as e:
            print(f"⚠️ Error deleting test risk {self.test_risk_id}: {str(e)}")
    
    def run_all_tests(self):
        """Run all risk version management tests"""
        print("🚀 Starting Risk Version Management Comprehensive Tests")
        print(f"Backend URL: {BASE_URL}")
        
        if not self.authenticate():
            print("❌ Cannot proceed without authentication")
            return False
        
        try:
            # Run all tests in sequence
            if self.create_test_risk():
                self.test_version_creation_on_update()
                self.test_multiple_updates_create_versions()
                self.test_version_history_api()
                self.test_version_comparison_api()
                self.test_version_rollback_api()
                self.test_audit_trail_api()
                self.test_error_handling()
            
        finally:
            # Always cleanup test data
            self.cleanup_test_data()
        
        self.print_summary()
        
        return self.failed == 0

def main():
    """Main function to run the tests"""
    test_suite = RiskVersionManagementTest()
    success = test_suite.run_all_tests()
    
    if success:
        print("\n🎉 All Risk Version Management tests passed!")
        sys.exit(0)
    else:
        print(f"\n💥 {test_suite.failed} test(s) failed!")
        sys.exit(1)

if __name__ == "__main__":
    main()