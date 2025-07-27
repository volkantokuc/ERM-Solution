import requests
import json
import time
from datetime import datetime, timedelta
import logging

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Base URL from frontend/.env
BASE_URL = "https://d6f8092f-8d05-471f-92e9-56be2560b059.preview.emergentagent.com/api"

class KRIIntegrationTest:
    """Test suite for KRI Integration Backend Implementation"""
    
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
        print(f"KRI INTEGRATION TEST SUMMARY: {self.passed}/{total} tests passed")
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
    
    def test_kri_endpoints_by_category(self):
        """Test GET /api/kris/by-category/{category} for all categories"""
        print(f"\n🔍 Testing KRI Endpoints by Category...")
        
        headers = {"Authorization": f"Bearer {self.token}"}
        
        # Test all risk categories
        categories = ["operational", "financial", "strategic", "market", "compliance_reputational", "external"]
        
        for category in categories:
            try:
                response = requests.get(f"{BASE_URL}/kris/by-category/{category}", headers=headers)
                
                self.assert_test(
                    response.status_code == 200,
                    f"KRI endpoint for {category} returns 200",
                    f"Got {response.status_code}: {response.text}"
                )
                
                if response.status_code == 200:
                    data = response.json()
                    
                    # Check response structure
                    self.assert_test(
                        "kris" in data,
                        f"KRI response for {category} contains 'kris' field"
                    )
                    
                    self.assert_test(
                        isinstance(data.get("kris"), list),
                        f"KRI response for {category} has 'kris' as array"
                    )
                    
                    # Check KRI data structure if KRIs exist
                    kris = data.get("kris", [])
                    if len(kris) > 0:
                        first_kri = kris[0]
                        required_fields = ["id", "name", "description", "unit", "logic", "reference", "in_tolerance", "out_of_tolerance"]
                        
                        for field in required_fields:
                            self.assert_test(
                                field in first_kri,
                                f"KRI for {category} contains {field} field"
                            )
                    
                    print(f"📊 Category {category}: Found {len(kris)} KRIs")
                    
            except Exception as e:
                self.assert_test(False, f"KRI endpoint test for {category}", f"Exception: {str(e)}")
    
    def test_risk_creation_with_kri(self):
        """Test POST /api/risks with kri_id field"""
        print(f"\n🔍 Testing Risk Creation with KRI ID...")
        
        headers = {"Authorization": f"Bearer {self.token}"}
        
        # First, get available KRIs to use a valid kri_id
        kri_id = None
        try:
            response = requests.get(f"{BASE_URL}/kris/by-category/financial", headers=headers)
            if response.status_code == 200:
                data = response.json()
                kris = data.get("kris", [])
                if len(kris) > 0:
                    kri_id = str(kris[0].get("id"))  # Ensure it's a string
        except:
            pass
        
        # Create risk with KRI ID
        risk_data = {
            "title": "KRI Integration Test Risk",
            "description": "Test risk for KRI integration functionality",
            "category": "financial",
            "owner_id": self.user_id,
            "owner_name": "Test User",
            "owner_email": "test@company.com",
            "likelihood": 25.0,
            "impact": 100000,
            "impact_unit": "amount_usd",
            "kri_id": kri_id,  # Link to KRI
            "tags": ["test", "kri"]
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
                
                # Verify kri_id is saved
                self.assert_test(
                    risk.get("kri_id") == kri_id,
                    "Risk contains correct kri_id field",
                    f"Expected: {kri_id}, Got: {risk.get('kri_id')}"
                )
                
                # Verify other fields
                self.assert_test(
                    risk.get("title") == risk_data["title"],
                    "Risk title saved correctly"
                )
                
                self.assert_test(
                    risk.get("inherent_score") == 25000,  # 100000 * (25/100)
                    "Risk score calculated correctly",
                    f"Expected: 25000, Got: {risk.get('inherent_score')}"
                )
                
                # Save risk ID for later tests
                self.test_risk_ids.append(risk["id"])
                
                print(f"📊 Risk created with KRI ID: {kri_id}")
                
        except Exception as e:
            self.assert_test(False, "Risk creation with KRI ID", f"Exception: {str(e)}")
    
    def test_risk_retrieval_with_kri(self):
        """Test GET /api/risks and GET /api/risks-with-appetite-status for KRI data"""
        print(f"\n🔍 Testing Risk Retrieval with KRI Data...")
        
        headers = {"Authorization": f"Bearer {self.token}"}
        
        # Test GET /api/risks
        try:
            response = requests.get(f"{BASE_URL}/risks", headers=headers)
            
            self.assert_test(
                response.status_code == 200,
                "GET /api/risks returns 200",
                f"Got {response.status_code}: {response.text}"
            )
            
            if response.status_code == 200:
                risks = response.json()
                
                # Find our test risk
                test_risk = None
                for risk in risks:
                    if risk.get("id") in self.test_risk_ids:
                        test_risk = risk
                        break
                
                if test_risk:
                    self.assert_test(
                        "kri_id" in test_risk,
                        "Risk from GET /api/risks contains kri_id field"
                    )
                    
                    self.assert_test(
                        test_risk.get("kri_id") is not None,
                        "Risk kri_id is not null"
                    )
                    
                    print(f"📊 Found test risk with KRI ID: {test_risk.get('kri_id')}")
                
        except Exception as e:
            self.assert_test(False, "GET /api/risks with KRI", f"Exception: {str(e)}")
        
        # Test GET /api/risks-with-appetite-status
        try:
            response = requests.get(f"{BASE_URL}/risks-with-appetite-status", headers=headers)
            
            self.assert_test(
                response.status_code == 200,
                "GET /api/risks-with-appetite-status returns 200",
                f"Got {response.status_code}: {response.text}"
            )
            
            if response.status_code == 200:
                data = response.json()
                risks = data.get("risks", [])
                
                # Find our test risk
                test_risk = None
                for risk in risks:
                    if risk.get("id") in self.test_risk_ids:
                        test_risk = risk
                        break
                
                if test_risk:
                    self.assert_test(
                        "kri_id" in test_risk,
                        "Risk from appetite status endpoint contains kri_id"
                    )
                    
                    # Check appetite status structure
                    self.assert_test(
                        "inherent_appetite_status" in test_risk,
                        "Risk contains inherent_appetite_status"
                    )
                    
                    if "inherent_appetite_status" in test_risk:
                        status = test_risk["inherent_appetite_status"]
                        required_fields = ["level", "label", "color_rgb", "description"]
                        
                        for field in required_fields:
                            self.assert_test(
                                field in status,
                                f"Appetite status contains {field}"
                            )
                    
                    print(f"📊 Risk appetite status calculated with KRI integration")
                
        except Exception as e:
            self.assert_test(False, "GET /api/risks-with-appetite-status with KRI", f"Exception: {str(e)}")
    
    def test_heatmap_data_integration(self):
        """Test GET /api/dashboard/heatmap for KRI-based data"""
        print(f"\n🔍 Testing Heat Map Data Integration...")
        
        headers = {"Authorization": f"Bearer {self.token}"}
        
        try:
            response = requests.get(f"{BASE_URL}/dashboard/heatmap", headers=headers)
            
            self.assert_test(
                response.status_code == 200,
                "GET /api/dashboard/heatmap returns 200",
                f"Got {response.status_code}: {response.text}"
            )
            
            if response.status_code == 200:
                data = response.json()
                risks = data.get("risks", [])
                
                self.assert_test(
                    len(risks) > 0,
                    "Heatmap contains risk data"
                )
                
                # Find our test risk
                test_risk = None
                for risk in risks:
                    if risk.get("id") in self.test_risk_ids:
                        test_risk = risk
                        break
                
                if test_risk:
                    # Check KRI-related fields
                    self.assert_test(
                        "kri_id" in test_risk,
                        "Heatmap risk contains kri_id field"
                    )
                    
                    self.assert_test(
                        "has_kri" in test_risk,
                        "Heatmap risk contains has_kri field"
                    )
                    
                    self.assert_test(
                        test_risk.get("has_kri") == True,
                        "Heatmap risk has_kri is True for KRI-linked risk"
                    )
                    
                    # Check appetite status integration
                    self.assert_test(
                        "priority_appetite_status" in test_risk,
                        "Heatmap risk contains priority_appetite_status"
                    )
                    
                    print(f"📊 Heatmap data includes KRI integration fields")
                
                # Check overall data structure
                if len(risks) > 0:
                    first_risk = risks[0]
                    expected_fields = ["id", "title", "likelihood", "impact", "inherent_score", "type"]
                    
                    for field in expected_fields:
                        self.assert_test(
                            field in first_risk,
                            f"Heatmap risk contains {field} field"
                        )
                
        except Exception as e:
            self.assert_test(False, "Heatmap data integration test", f"Exception: {str(e)}")
    
    def test_risk_update_with_kri(self):
        """Test PUT /api/risks/{risk_id} with KRI updates"""
        print(f"\n🔍 Testing Risk Update with KRI...")
        
        if not self.test_risk_ids:
            print("⚠️ No test risks available for update test")
            return
        
        headers = {"Authorization": f"Bearer {self.token}"}
        risk_id = self.test_risk_ids[0]
        
        # Get a different KRI ID for update test
        new_kri_id = None
        try:
            response = requests.get(f"{BASE_URL}/kris/by-category/operational", headers=headers)
            if response.status_code == 200:
                data = response.json()
                kris = data.get("kris", [])
                if len(kris) > 0:
                    new_kri_id = str(kris[0].get("id"))  # Ensure it's a string
        except:
            pass
        
        # Update risk with new KRI ID
        update_data = {
            "kri_id": new_kri_id,
            "likelihood": 30.0,  # Update likelihood too
            "category": "operational"  # Change category to match new KRI
        }
        
        try:
            response = requests.put(f"{BASE_URL}/risks/{risk_id}", json=update_data, headers=headers)
            
            self.assert_test(
                response.status_code == 200,
                "Risk update with KRI returns 200",
                f"Got {response.status_code}: {response.text}"
            )
            
            if response.status_code == 200:
                updated_risk = response.json()
                
                # Verify kri_id is updated
                self.assert_test(
                    updated_risk.get("kri_id") == new_kri_id,
                    "Risk kri_id updated correctly",
                    f"Expected: {new_kri_id}, Got: {updated_risk.get('kri_id')}"
                )
                
                # Verify likelihood is updated
                self.assert_test(
                    updated_risk.get("likelihood") == 30.0,
                    "Risk likelihood updated correctly"
                )
                
                # Verify score recalculated
                expected_score = 100000 * (30.0 / 100)  # 30000
                self.assert_test(
                    updated_risk.get("inherent_score") == expected_score,
                    "Risk score recalculated after update",
                    f"Expected: {expected_score}, Got: {updated_risk.get('inherent_score')}"
                )
                
                print(f"📊 Risk updated with new KRI ID: {new_kri_id}")
                
        except Exception as e:
            self.assert_test(False, "Risk update with KRI", f"Exception: {str(e)}")
    
    def test_kri_data_persistence(self):
        """Test that KRI data persists correctly in database"""
        print(f"\n🔍 Testing KRI Data Persistence...")
        
        if not self.test_risk_ids:
            print("⚠️ No test risks available for persistence test")
            return
        
        headers = {"Authorization": f"Bearer {self.token}"}
        risk_id = self.test_risk_ids[0]
        
        # Get the risk multiple times to verify persistence
        try:
            # First retrieval
            response1 = requests.get(f"{BASE_URL}/risks", headers=headers)
            self.assert_test(response1.status_code == 200, "First risk retrieval successful")
            
            if response1.status_code == 200:
                risks1 = response1.json()
                test_risk1 = next((r for r in risks1 if r["id"] == risk_id), None)
                
                if test_risk1:
                    kri_id_1 = test_risk1.get("kri_id")
                    
                    # Wait a moment and retrieve again
                    time.sleep(1)
                    
                    # Second retrieval
                    response2 = requests.get(f"{BASE_URL}/risks", headers=headers)
                    self.assert_test(response2.status_code == 200, "Second risk retrieval successful")
                    
                    if response2.status_code == 200:
                        risks2 = response2.json()
                        test_risk2 = next((r for r in risks2 if r["id"] == risk_id), None)
                        
                        if test_risk2:
                            kri_id_2 = test_risk2.get("kri_id")
                            
                            self.assert_test(
                                kri_id_1 == kri_id_2,
                                "KRI ID persists correctly across retrievals",
                                f"First: {kri_id_1}, Second: {kri_id_2}"
                            )
                            
                            print(f"📊 KRI data persistence verified")
                
        except Exception as e:
            self.assert_test(False, "KRI data persistence test", f"Exception: {str(e)}")
    
    def test_kri_appetite_status_calculation(self):
        """Test that KRI-based appetite status is calculated correctly"""
        print(f"\n🔍 Testing KRI-Based Appetite Status Calculation...")
        
        headers = {"Authorization": f"Bearer {self.token}"}
        
        try:
            # Get risks with appetite status
            response = requests.get(f"{BASE_URL}/risks-with-appetite-status", headers=headers)
            
            self.assert_test(
                response.status_code == 200,
                "Appetite status endpoint accessible"
            )
            
            if response.status_code == 200:
                data = response.json()
                risks = data.get("risks", [])
                
                # Find risks with KRI IDs
                kri_risks = [r for r in risks if r.get("kri_id")]
                
                self.assert_test(
                    len(kri_risks) > 0,
                    "Found risks with KRI integration"
                )
                
                if len(kri_risks) > 0:
                    kri_risk = kri_risks[0]
                    
                    # Check appetite status structure
                    appetite_status = kri_risk.get("inherent_appetite_status")
                    if appetite_status:
                        # Verify 6-level classification
                        valid_levels = ["very_low", "low", "medium", "high", "very_high", "critical"]
                        
                        self.assert_test(
                            appetite_status.get("level") in valid_levels,
                            "KRI-based appetite status uses 6-level classification"
                        )
                        
                        # Verify RGB color format
                        color_rgb = appetite_status.get("color_rgb", "")
                        self.assert_test(
                            color_rgb.startswith("rgb(") and color_rgb.endswith(")"),
                            "KRI-based appetite status has proper RGB color format"
                        )
                        
                        print(f"📊 KRI-based appetite status: {appetite_status.get('level')} - {appetite_status.get('label')}")
                
        except Exception as e:
            self.assert_test(False, "KRI appetite status calculation test", f"Exception: {str(e)}")
    
    def cleanup_test_data(self):
        """Clean up test risks created during testing"""
        print(f"\n🧹 Cleaning up test data...")
        
        headers = {"Authorization": f"Bearer {self.token}"}
        
        for risk_id in self.test_risk_ids:
            try:
                response = requests.delete(f"{BASE_URL}/risks/{risk_id}", headers=headers)
                if response.status_code == 200:
                    print(f"✅ Cleaned up test risk: {risk_id}")
                else:
                    print(f"⚠️ Could not clean up test risk: {risk_id}")
            except Exception as e:
                print(f"⚠️ Error cleaning up test risk {risk_id}: {str(e)}")
    
    def run_all_tests(self):
        """Run all KRI integration tests"""
        print("🚀 Starting KRI Integration Backend Tests")
        print(f"Backend URL: {BASE_URL}")
        
        if not self.authenticate():
            print("❌ Cannot proceed without authentication")
            return False
        
        # Run all test methods
        self.test_kri_endpoints_by_category()
        self.test_risk_creation_with_kri()
        self.test_risk_retrieval_with_kri()
        self.test_heatmap_data_integration()
        self.test_risk_update_with_kri()
        self.test_kri_data_persistence()
        self.test_kri_appetite_status_calculation()
        
        # Clean up test data
        self.cleanup_test_data()
        
        self.print_summary()
        
        return self.failed == 0

if __name__ == "__main__":
    test_suite = KRIIntegrationTest()
    success = test_suite.run_all_tests()
    
    if success:
        print("\n🎉 All KRI integration tests passed!")
    else:
        print(f"\n💥 {test_suite.failed} KRI integration tests failed!")
        exit(1)