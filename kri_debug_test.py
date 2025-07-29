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

class KRIDebugTest:
    """Debug test suite for KRI persistence and risk status calculation issues"""
    
    def __init__(self):
        self.passed = 0
        self.failed = 0
        self.errors = []
        self.token = None
        self.test_risk_id = None
        self.test_kri_id = None
        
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
        print(f"KRI DEBUG TEST SUMMARY: {self.passed}/{total} tests passed")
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
                print(f"❌ Authentication failed: {response.status_code} - {response.text}")
                return False
        except Exception as e:
            print(f"❌ Authentication error: {str(e)}")
            return False
    
    def test_kri_persistence_create_risk(self):
        """Test 1: Create a test risk with a specific KRI ID via POST /api/risks"""
        print(f"\n🔍 Testing KRI Persistence - Create Risk with KRI ID...")
        
        headers = {"Authorization": f"Bearer {self.token}"}
        
        # First, get available KRIs to use a valid KRI ID
        try:
            kri_response = requests.get(f"{BASE_URL}/risk-appetite/kri-thresholds", headers=headers)
            if kri_response.status_code == 200:
                kri_data = kri_response.json()
                # Find a KRI to use for testing
                test_kri = None
                for category, cat_data in kri_data.get("kri_thresholds", {}).items():
                    for kri in cat_data.get("kris", []):
                        if kri.get("id"):
                            test_kri = kri
                            self.test_kri_id = kri["id"]
                            break
                    if test_kri:
                        break
                
                if not test_kri:
                    print("⚠️ No KRIs found in system, using mock KRI ID")
                    self.test_kri_id = "fin_001"  # Use mock KRI ID
            else:
                print("⚠️ Could not fetch KRIs, using mock KRI ID")
                self.test_kri_id = "fin_001"  # Use mock KRI ID
        except Exception as e:
            print(f"⚠️ Error fetching KRIs: {str(e)}, using mock KRI ID")
            self.test_kri_id = "fin_001"  # Use mock KRI ID
        
        # Create a test risk with KRI ID
        risk_data = {
            "title": "KRI Test Risk - Data Breach Impact",
            "description": "Test risk for KRI persistence debugging with specific KRI linkage",
            "category": "financial",
            "owner_id": "test-user-id",
            "owner_name": "Test User",
            "owner_email": "test@company.com",
            "likelihood": 25.0,  # 25%
            "impact": 150000,    # 150,000 TL
            "impact_unit": "amount_tl",
            "kri_id": self.test_kri_id,  # Link to KRI
            "tags": ["kri-test", "debug"]
        }
        
        try:
            response = requests.post(f"{BASE_URL}/risks", json=risk_data, headers=headers)
            
            self.assert_test(
                response.status_code == 200,
                "Risk creation with KRI ID returns 200",
                f"Got {response.status_code}: {response.text}"
            )
            
            if response.status_code == 200:
                risk = response.json()
                self.test_risk_id = risk.get("id")
                
                # Check if kri_id field is present in response
                self.assert_test(
                    "kri_id" in risk,
                    "Created risk contains kri_id field in response",
                    "kri_id field missing from risk creation response"
                )
                
                # Check if kri_id value matches what we sent
                self.assert_test(
                    risk.get("kri_id") == self.test_kri_id,
                    "Created risk kri_id matches sent value",
                    f"Expected: {self.test_kri_id}, Got: {risk.get('kri_id')}"
                )
                
                print(f"📊 Created risk ID: {self.test_risk_id}")
                print(f"📊 KRI ID in response: {risk.get('kri_id')}")
                print(f"📊 Risk data: {json.dumps(risk, indent=2)}")
                
        except Exception as e:
            self.assert_test(False, "Risk creation with KRI ID", f"Exception: {str(e)}")
    
    def test_kri_persistence_retrieve_risk(self):
        """Test 2: Retrieve the risk via GET /api/risks and confirm kri_id is returned"""
        print(f"\n🔍 Testing KRI Persistence - Retrieve Risk and Verify KRI ID...")
        
        if not self.test_risk_id:
            print("❌ No test risk ID available, skipping retrieval test")
            return
        
        headers = {"Authorization": f"Bearer {self.token}"}
        
        try:
            # Get all risks and find our test risk
            response = requests.get(f"{BASE_URL}/risks", headers=headers)
            
            self.assert_test(
                response.status_code == 200,
                "Risk retrieval returns 200",
                f"Got {response.status_code}: {response.text}"
            )
            
            if response.status_code == 200:
                risks = response.json()
                
                # Find our test risk
                test_risk = None
                for risk in risks:
                    if risk.get("id") == self.test_risk_id:
                        test_risk = risk
                        break
                
                self.assert_test(
                    test_risk is not None,
                    "Test risk found in risks list",
                    f"Risk with ID {self.test_risk_id} not found"
                )
                
                if test_risk:
                    # Check if kri_id field is present
                    self.assert_test(
                        "kri_id" in test_risk,
                        "Retrieved risk contains kri_id field",
                        "kri_id field missing from retrieved risk"
                    )
                    
                    # Check if kri_id value is correct
                    self.assert_test(
                        test_risk.get("kri_id") == self.test_kri_id,
                        "Retrieved risk kri_id matches expected value",
                        f"Expected: {self.test_kri_id}, Got: {test_risk.get('kri_id')}"
                    )
                    
                    print(f"📊 Retrieved risk KRI ID: {test_risk.get('kri_id')}")
                    print(f"📊 Retrieved risk data: {json.dumps(test_risk, indent=2)}")
                
        except Exception as e:
            self.assert_test(False, "Risk retrieval with KRI ID", f"Exception: {str(e)}")
    
    def test_kri_persistence_update_risk(self):
        """Test 3: Test updating risk with PUT /api/risks/{risk_id} including kri_id"""
        print(f"\n🔍 Testing KRI Persistence - Update Risk with KRI ID...")
        
        if not self.test_risk_id:
            print("❌ No test risk ID available, skipping update test")
            return
        
        headers = {"Authorization": f"Bearer {self.token}"}
        
        # Update risk with new KRI ID and other fields
        new_kri_id = "mkt_001"  # Different KRI ID
        update_data = {
            "likelihood": 35.0,  # Update likelihood
            "impact": 200000,    # Update impact
            "kri_id": new_kri_id,  # Update KRI ID
            "description": "Updated test risk for KRI persistence debugging - modified KRI linkage"
        }
        
        try:
            response = requests.put(f"{BASE_URL}/risks/{self.test_risk_id}", json=update_data, headers=headers)
            
            self.assert_test(
                response.status_code == 200,
                "Risk update with KRI ID returns 200",
                f"Got {response.status_code}: {response.text}"
            )
            
            if response.status_code == 200:
                updated_risk = response.json()
                
                # Check if kri_id field is present in update response
                self.assert_test(
                    "kri_id" in updated_risk,
                    "Updated risk contains kri_id field in response",
                    "kri_id field missing from risk update response"
                )
                
                # Check if kri_id value was updated correctly
                self.assert_test(
                    updated_risk.get("kri_id") == new_kri_id,
                    "Updated risk kri_id matches new value",
                    f"Expected: {new_kri_id}, Got: {updated_risk.get('kri_id')}"
                )
                
                # Check if other fields were updated
                self.assert_test(
                    updated_risk.get("likelihood") == 35.0,
                    "Risk likelihood updated correctly",
                    f"Expected: 35.0, Got: {updated_risk.get('likelihood')}"
                )
                
                self.assert_test(
                    updated_risk.get("impact") == 200000,
                    "Risk impact updated correctly",
                    f"Expected: 200000, Got: {updated_risk.get('impact')}"
                )
                
                print(f"📊 Updated risk KRI ID: {updated_risk.get('kri_id')}")
                print(f"📊 Updated risk data: {json.dumps(updated_risk, indent=2)}")
                
        except Exception as e:
            self.assert_test(False, "Risk update with KRI ID", f"Exception: {str(e)}")
    
    def test_risk_status_calculation_with_appetite(self):
        """Test 4: GET /api/risks-with-appetite-status - check if KRI-based status is calculated correctly"""
        print(f"\n🔍 Testing Risk Status Calculation - Risks with Appetite Status...")
        
        headers = {"Authorization": f"Bearer {self.token}"}
        
        try:
            response = requests.get(f"{BASE_URL}/risks-with-appetite-status", headers=headers)
            
            self.assert_test(
                response.status_code == 200,
                "Risks with appetite status returns 200",
                f"Got {response.status_code}: {response.text}"
            )
            
            if response.status_code == 200:
                data = response.json()
                risks = data.get("risks", [])
                
                self.assert_test(
                    len(risks) > 0,
                    "Risks with appetite status returns risks",
                    "No risks found in appetite status response"
                )
                
                # Find our test risk
                test_risk = None
                for risk in risks:
                    if risk.get("id") == self.test_risk_id:
                        test_risk = risk
                        break
                
                if test_risk:
                    print(f"📊 Found test risk in appetite status response")
                    
                    # Check if kri_id is present
                    self.assert_test(
                        "kri_id" in test_risk,
                        "Test risk contains kri_id in appetite status response",
                        "kri_id field missing from appetite status response"
                    )
                    
                    # Check appetite status structure
                    self.assert_test(
                        "inherent_appetite_status" in test_risk,
                        "Test risk contains inherent_appetite_status",
                        "inherent_appetite_status missing"
                    )
                    
                    if "inherent_appetite_status" in test_risk:
                        appetite_status = test_risk["inherent_appetite_status"]
                        
                        # Check if kri_based flag exists and is set correctly
                        has_kri_based = "kri_based" in appetite_status
                        if has_kri_based:
                            self.assert_test(
                                appetite_status.get("kri_based") == True,
                                "Appetite status has kri_based flag set to true",
                                f"kri_based flag is {appetite_status.get('kri_based')}"
                            )
                        else:
                            print("⚠️ kri_based flag not found in appetite status")
                        
                        # Check required appetite status fields
                        required_fields = ["level", "label", "color_rgb", "description"]
                        for field in required_fields:
                            self.assert_test(
                                field in appetite_status,
                                f"Appetite status contains {field}",
                                f"Missing field: {field}"
                            )
                        
                        print(f"📊 Test risk appetite status: {json.dumps(appetite_status, indent=2)}")
                    
                    print(f"📊 Test risk in appetite response: {json.dumps(test_risk, indent=2)}")
                else:
                    print("⚠️ Test risk not found in appetite status response")
                
                # Check if any risks have KRI-based status calculation
                kri_based_risks = []
                for risk in risks:
                    if risk.get("kri_id"):
                        kri_based_risks.append(risk)
                
                print(f"📊 Found {len(kri_based_risks)} risks with KRI IDs")
                
                if len(kri_based_risks) > 0:
                    sample_kri_risk = kri_based_risks[0]
                    print(f"📊 Sample KRI-based risk: {json.dumps(sample_kri_risk, indent=2)}")
                
        except Exception as e:
            self.assert_test(False, "Risks with appetite status", f"Exception: {str(e)}")
    
    def test_heat_map_data_investigation(self):
        """Test 5: GET /api/dashboard/heatmap - check if risks are returned with proper data structure"""
        print(f"\n🔍 Testing Heat Map Data Investigation...")
        
        headers = {"Authorization": f"Bearer {self.token}"}
        
        try:
            response = requests.get(f"{BASE_URL}/dashboard/heatmap", headers=headers)
            
            self.assert_test(
                response.status_code == 200,
                "Heat map endpoint returns 200",
                f"Got {response.status_code}: {response.text}"
            )
            
            if response.status_code == 200:
                data = response.json()
                risks = data.get("risks", [])
                
                self.assert_test(
                    len(risks) > 0,
                    "Heat map returns risks",
                    "No risks found in heat map response"
                )
                
                # Check data structure of risks
                if len(risks) > 0:
                    sample_risk = risks[0]
                    
                    # Check required fields for heat map display
                    required_fields = ["id", "title", "likelihood", "impact", "score", "type"]
                    for field in required_fields:
                        self.assert_test(
                            field in sample_risk,
                            f"Heat map risk contains {field}",
                            f"Missing field: {field}"
                        )
                    
                    # Check if appetite_status is present
                    has_appetite_status = "appetite_status" in sample_risk
                    if has_appetite_status:
                        print("✅ Heat map risks contain appetite_status field")
                    else:
                        print("⚠️ Heat map risks missing appetite_status field")
                    
                    # Check for KRI-related fields
                    kri_fields = ["kri_id", "has_kri", "priority_appetite_status"]
                    kri_field_count = 0
                    for field in kri_fields:
                        if field in sample_risk:
                            kri_field_count += 1
                            print(f"✅ Heat map risk contains {field}")
                    
                    print(f"📊 Heat map risks have {kri_field_count}/{len(kri_fields)} KRI-related fields")
                    
                    # Find our test risk in heat map
                    test_risk_in_heatmap = None
                    for risk in risks:
                        if risk.get("id") == self.test_risk_id:
                            test_risk_in_heatmap = risk
                            break
                    
                    if test_risk_in_heatmap:
                        print(f"📊 Test risk found in heat map")
                        print(f"📊 Test risk heat map data: {json.dumps(test_risk_in_heatmap, indent=2)}")
                        
                        # Check if KRI ID is preserved in heat map
                        self.assert_test(
                            test_risk_in_heatmap.get("kri_id") is not None,
                            "Test risk has kri_id in heat map",
                            "kri_id missing from test risk in heat map"
                        )
                    else:
                        print("⚠️ Test risk not found in heat map")
                    
                    # Check for residual vs inherent prioritization
                    inherent_risks = [r for r in risks if r.get("type") == "inherent"]
                    residual_risks = [r for r in risks if r.get("type") == "residual"]
                    
                    print(f"📊 Heat map contains {len(inherent_risks)} inherent risks and {len(residual_risks)} residual risks")
                    
                    if len(residual_risks) > 0:
                        sample_residual = residual_risks[0]
                        self.assert_test(
                            "original_id" in sample_residual,
                            "Residual risks contain original_id",
                            "original_id missing from residual risk"
                        )
                        print(f"📊 Sample residual risk: {json.dumps(sample_residual, indent=2)}")
                    
                    print(f"📊 Sample heat map risk: {json.dumps(sample_risk, indent=2)}")
                
        except Exception as e:
            self.assert_test(False, "Heat map data investigation", f"Exception: {str(e)}")
    
    def test_database_verification_via_api(self):
        """Test 6: Database verification via API calls to check KRI field persistence"""
        print(f"\n🔍 Testing Database Verification via API...")
        
        headers = {"Authorization": f"Bearer {self.token}"}
        
        # Create a new risk specifically for database verification
        db_test_risk_data = {
            "title": "Database Verification Risk - KRI Field Test",
            "description": "Risk created specifically to verify KRI field persistence in database",
            "category": "operational",
            "owner_id": "test-user-id",
            "owner_name": "Test User",
            "owner_email": "test@company.com",
            "likelihood": 40.0,
            "impact": 75000,
            "impact_unit": "amount_usd",
            "kri_id": "ops_001",  # Specific KRI ID for testing
            "tags": ["database-test", "kri-persistence"]
        }
        
        try:
            # Create the risk
            create_response = requests.post(f"{BASE_URL}/risks", json=db_test_risk_data, headers=headers)
            
            self.assert_test(
                create_response.status_code == 200,
                "Database verification risk created successfully",
                f"Got {create_response.status_code}: {create_response.text}"
            )
            
            if create_response.status_code == 200:
                created_risk = create_response.json()
                db_test_risk_id = created_risk.get("id")
                
                # Immediately retrieve the risk to verify persistence
                retrieve_response = requests.get(f"{BASE_URL}/risks", headers=headers)
                
                if retrieve_response.status_code == 200:
                    all_risks = retrieve_response.json()
                    
                    # Find our database test risk
                    db_test_risk = None
                    for risk in all_risks:
                        if risk.get("id") == db_test_risk_id:
                            db_test_risk = risk
                            break
                    
                    self.assert_test(
                        db_test_risk is not None,
                        "Database verification risk found after creation",
                        f"Risk with ID {db_test_risk_id} not found"
                    )
                    
                    if db_test_risk:
                        # Verify KRI ID field exists and matches
                        self.assert_test(
                            "kri_id" in db_test_risk,
                            "Database verification risk contains kri_id field",
                            "kri_id field missing from database"
                        )
                        
                        self.assert_test(
                            db_test_risk.get("kri_id") == "ops_001",
                            "Database verification risk kri_id matches expected value",
                            f"Expected: ops_001, Got: {db_test_risk.get('kri_id')}"
                        )
                        
                        # Verify other fields are also persisted correctly
                        self.assert_test(
                            db_test_risk.get("likelihood") == 40.0,
                            "Database verification risk likelihood persisted correctly",
                            f"Expected: 40.0, Got: {db_test_risk.get('likelihood')}"
                        )
                        
                        self.assert_test(
                            db_test_risk.get("impact") == 75000,
                            "Database verification risk impact persisted correctly",
                            f"Expected: 75000, Got: {db_test_risk.get('impact')}"
                        )
                        
                        print(f"📊 Database verification risk: {json.dumps(db_test_risk, indent=2)}")
                        
                        # Test updating the KRI ID
                        update_data = {"kri_id": "ops_002"}
                        update_response = requests.put(f"{BASE_URL}/risks/{db_test_risk_id}", json=update_data, headers=headers)
                        
                        if update_response.status_code == 200:
                            updated_risk = update_response.json()
                            
                            self.assert_test(
                                updated_risk.get("kri_id") == "ops_002",
                                "Database verification risk kri_id updated successfully",
                                f"Expected: ops_002, Got: {updated_risk.get('kri_id')}"
                            )
                            
                            print(f"📊 Updated database verification risk: {json.dumps(updated_risk, indent=2)}")
                        else:
                            print(f"⚠️ Failed to update database verification risk: {update_response.status_code}")
                
        except Exception as e:
            self.assert_test(False, "Database verification via API", f"Exception: {str(e)}")
    
    def run_all_tests(self):
        """Run all KRI debugging tests"""
        print("🚀 Starting KRI Persistence and Risk Status Calculation Debug Tests")
        print(f"Backend URL: {BASE_URL}")
        print("="*80)
        
        if not self.authenticate():
            print("❌ Cannot proceed without authentication")
            return False
        
        # Run all debug tests
        self.test_kri_persistence_create_risk()
        self.test_kri_persistence_retrieve_risk()
        self.test_kri_persistence_update_risk()
        self.test_risk_status_calculation_with_appetite()
        self.test_heat_map_data_investigation()
        self.test_database_verification_via_api()
        
        self.print_summary()
        
        return self.failed == 0

if __name__ == "__main__":
    test_suite = KRIDebugTest()
    success = test_suite.run_all_tests()
    
    if success:
        print("\n🎉 All KRI debug tests passed!")
    else:
        print(f"\n💥 {test_suite.failed} KRI debug tests failed!")
        print("\nDETAILED ANALYSIS:")
        print("- Check if kri_id field is properly defined in Risk model")
        print("- Verify kri_id field is included in RiskCreate and RiskUpdate models")
        print("- Ensure kri_id field is saved to and retrieved from database")
        print("- Check if KRI-based appetite status calculation is implemented")
        print("- Verify heat map includes KRI-related fields")