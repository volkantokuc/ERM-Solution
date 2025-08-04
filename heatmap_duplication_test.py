import requests
import json
import time
from datetime import datetime, timedelta
import logging
from collections import defaultdict, Counter

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Base URL from frontend/.env
BASE_URL = "https://6b372d52-87b2-4986-a9d1-9a7219989a5c.preview.emergentagent.com/api"

class HeatMapDuplicationTest:
    """Test suite for investigating heat map duplication issues"""
    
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
        print(f"HEAT MAP DUPLICATION TEST SUMMARY: {self.passed}/{total} tests passed")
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
    
    def test_heatmap_basic_structure(self):
        """Test basic heat map structure and data integrity"""
        print(f"\n🔍 Testing Heat Map Basic Structure...")
        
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
                
                # Check basic structure
                self.assert_test(
                    "risks" in data,
                    "Heat map response contains 'risks' array"
                )
                
                risks = data.get("risks", [])
                self.assert_test(
                    isinstance(risks, list),
                    "Heat map risks is an array",
                    f"risks is {type(risks)}"
                )
                
                print(f"📊 Heat map contains {len(risks)} total risk entries")
                
                # Check required fields in each risk entry
                if len(risks) > 0:
                    sample_risk = risks[0]
                    required_fields = ["id", "title", "likelihood", "impact", "score", "type"]
                    
                    for field in required_fields:
                        self.assert_test(
                            field in sample_risk,
                            f"Risk entry contains required field: {field}",
                            f"Missing field: {field}"
                        )
                
                return risks
            else:
                return []
                
        except Exception as e:
            self.assert_test(False, "Heat map basic structure test", f"Exception: {str(e)}")
            return []
    
    def test_duplicate_risk_ids(self, risks):
        """Test for duplicate risk IDs in heat map data"""
        print(f"\n🔍 Testing for Duplicate Risk IDs...")
        
        if not risks:
            print("⚠️ No risks data to analyze")
            return
        
        # Count occurrences of each risk ID
        id_counts = defaultdict(int)
        duplicate_ids = []
        
        for risk in risks:
            risk_id = risk.get("id", "")
            id_counts[risk_id] += 1
            
        # Find duplicates
        for risk_id, count in id_counts.items():
            if count > 1:
                duplicate_ids.append((risk_id, count))
        
        self.assert_test(
            len(duplicate_ids) == 0,
            "No duplicate risk IDs found in heat map",
            f"Found {len(duplicate_ids)} duplicate IDs: {duplicate_ids}"
        )
        
        if duplicate_ids:
            print(f"🚨 DUPLICATE RISK IDs DETECTED:")
            for risk_id, count in duplicate_ids:
                print(f"   - Risk ID '{risk_id}' appears {count} times")
                
                # Show details of duplicated risks
                duplicated_risks = [r for r in risks if r.get("id") == risk_id]
                for i, risk in enumerate(duplicated_risks):
                    print(f"     Entry {i+1}: type={risk.get('type')}, title={risk.get('title')[:50]}...")
        
        return duplicate_ids
    
    def test_market_category_risks(self, risks):
        """Test specifically for Market category risks and their duplication"""
        print(f"\n🔍 Testing Market Category Risks...")
        
        if not risks:
            print("⚠️ No risks data to analyze")
            return
        
        # Find all Market category risks
        market_risks = [r for r in risks if r.get("category") == "market"]
        
        print(f"📊 Found {len(market_risks)} Market category risks in heat map")
        
        if len(market_risks) == 0:
            print("ℹ️ No Market category risks found")
            return
        
        # Check for duplicates within Market category
        market_id_counts = defaultdict(int)
        market_duplicates = []
        
        for risk in market_risks:
            risk_id = risk.get("id", "")
            market_id_counts[risk_id] += 1
        
        for risk_id, count in market_id_counts.items():
            if count > 1:
                market_duplicates.append((risk_id, count))
        
        self.assert_test(
            len(market_duplicates) == 0,
            "No duplicate Market category risks found",
            f"Found {len(market_duplicates)} duplicate Market risks: {market_duplicates}"
        )
        
        if market_duplicates:
            print(f"🚨 DUPLICATE MARKET RISKS DETECTED:")
            for risk_id, count in market_duplicates:
                print(f"   - Market Risk ID '{risk_id}' appears {count} times")
                
                # Show details
                duplicated_market_risks = [r for r in market_risks if r.get("id") == risk_id]
                for i, risk in enumerate(duplicated_market_risks):
                    print(f"     Entry {i+1}: type={risk.get('type')}, likelihood={risk.get('likelihood')}, impact={risk.get('impact')}")
        
        # Analyze Market risks by type
        market_inherent = [r for r in market_risks if r.get("type") == "inherent"]
        market_residual = [r for r in market_risks if r.get("type") == "residual"]
        
        print(f"📊 Market risks breakdown: {len(market_inherent)} inherent, {len(market_residual)} residual")
        
        return market_risks
    
    def test_type_field_values(self, risks):
        """Test the 'type' field values (inherent vs residual)"""
        print(f"\n🔍 Testing Type Field Values...")
        
        if not risks:
            print("⚠️ No risks data to analyze")
            return
        
        # Count risks by type
        type_counts = defaultdict(int)
        invalid_types = []
        
        for risk in risks:
            risk_type = risk.get("type", "")
            type_counts[risk_type] += 1
            
            if risk_type not in ["inherent", "residual"]:
                invalid_types.append((risk.get("id", "unknown"), risk_type))
        
        print(f"📊 Risk type distribution:")
        for risk_type, count in type_counts.items():
            print(f"   - {risk_type}: {count} risks")
        
        self.assert_test(
            len(invalid_types) == 0,
            "All risks have valid type values (inherent or residual)",
            f"Found {len(invalid_types)} risks with invalid types: {invalid_types}"
        )
        
        # Check that residual risks have original_id reference
        residual_risks = [r for r in risks if r.get("type") == "residual"]
        residual_without_original = []
        
        for risk in residual_risks:
            if "original_id" not in risk or not risk.get("original_id"):
                residual_without_original.append(risk.get("id", "unknown"))
        
        self.assert_test(
            len(residual_without_original) == 0,
            "All residual risks have original_id reference",
            f"Found {len(residual_without_original)} residual risks without original_id: {residual_without_original}"
        )
        
        return type_counts
    
    def test_inherent_residual_pairing(self, risks):
        """Test if risks with both inherent and residual data are being duplicated"""
        print(f"\n🔍 Testing Inherent-Residual Risk Pairing...")
        
        if not risks:
            print("⚠️ No risks data to analyze")
            return
        
        # Group risks by their base ID (removing _residual suffix)
        risk_groups = defaultdict(list)
        
        for risk in risks:
            risk_id = risk.get("id", "")
            risk_type = risk.get("type", "")
            
            # Determine base ID
            if risk_type == "residual" and risk_id.endswith("_residual"):
                base_id = risk_id[:-9]  # Remove "_residual" suffix
            else:
                base_id = risk_id
            
            risk_groups[base_id].append(risk)
        
        print(f"📊 Found {len(risk_groups)} unique risk groups")
        
        # Analyze pairing patterns
        single_risks = 0
        paired_risks = 0
        over_paired_risks = 0
        problematic_groups = []
        
        for base_id, group in risk_groups.items():
            if len(group) == 1:
                single_risks += 1
            elif len(group) == 2:
                paired_risks += 1
                # Check if it's a proper inherent-residual pair
                types = [r.get("type") for r in group]
                if not ("inherent" in types and "residual" in types):
                    problematic_groups.append((base_id, group))
            else:
                over_paired_risks += 1
                problematic_groups.append((base_id, group))
        
        print(f"📊 Risk pairing analysis:")
        print(f"   - Single risks (inherent only): {single_risks}")
        print(f"   - Properly paired risks: {paired_risks}")
        print(f"   - Over-paired risks (>2 entries): {over_paired_risks}")
        
        self.assert_test(
            over_paired_risks == 0,
            "No risks have more than 2 entries (inherent + residual)",
            f"Found {over_paired_risks} risks with excessive entries"
        )
        
        if problematic_groups:
            print(f"🚨 PROBLEMATIC RISK GROUPS:")
            for base_id, group in problematic_groups[:5]:  # Show first 5
                print(f"   - Base ID '{base_id}' has {len(group)} entries:")
                for risk in group:
                    print(f"     * ID: {risk.get('id')}, Type: {risk.get('type')}, Title: {risk.get('title', '')[:30]}...")
        
        return risk_groups
    
    def create_test_risk_scenarios(self):
        """Create test risks with different scenarios to understand duplication root cause"""
        print(f"\n🔍 Creating Test Risk Scenarios...")
        
        headers = {"Authorization": f"Bearer {self.token}"}
        
        test_scenarios = [
            {
                "name": "Market Risk - Inherent Only",
                "data": {
                    "title": "Test Market Risk - Inherent Only",
                    "description": "Test risk with only inherent values",
                    "category": "market",
                    "owner_id": "test_user_id",
                    "owner_name": "Test User",
                    "owner_email": "test@company.com",
                    "likelihood": 60.0,
                    "impact": 15.0,
                    "impact_unit": "score",
                    "tags": ["test", "market", "inherent_only"]
                }
            },
            {
                "name": "Market Risk - Both Inherent and Residual",
                "data": {
                    "title": "Test Market Risk - Both Values",
                    "description": "Test risk with both inherent and residual values",
                    "category": "market",
                    "owner_id": "test_user_id",
                    "owner_name": "Test User",
                    "owner_email": "test@company.com",
                    "likelihood": 70.0,
                    "impact": 20.0,
                    "impact_unit": "score",
                    "residual_likelihood": 40.0,
                    "residual_impact": 12.0,
                    "tags": ["test", "market", "both_values"]
                }
            },
            {
                "name": "Market Risk - With KRI",
                "data": {
                    "title": "Test Market Risk - With KRI",
                    "description": "Test risk with KRI integration",
                    "category": "market",
                    "owner_id": "test_user_id",
                    "owner_name": "Test User",
                    "owner_email": "test@company.com",
                    "likelihood": 50.0,
                    "impact": 18.0,
                    "impact_unit": "%",
                    "residual_likelihood": 30.0,
                    "residual_impact": 10.0,
                    "kri_id": "mkt_001",
                    "kri_current_value": 12.5,
                    "tags": ["test", "market", "kri"]
                }
            }
        ]
        
        created_risks = []
        
        for scenario in test_scenarios:
            try:
                response = requests.post(f"{BASE_URL}/risks", json=scenario["data"], headers=headers)
                
                if response.status_code == 200:
                    risk = response.json()
                    risk_id = risk["id"]
                    self.test_risk_ids.append(risk_id)
                    created_risks.append((scenario["name"], risk))
                    
                    print(f"✅ Created: {scenario['name']} (ID: {risk_id})")
                else:
                    print(f"❌ Failed to create: {scenario['name']} - Status: {response.status_code}")
                    
            except Exception as e:
                print(f"❌ Error creating {scenario['name']}: {str(e)}")
        
        return created_risks
    
    def test_heatmap_after_risk_creation(self, created_risks):
        """Test heat map data after creating test risks"""
        print(f"\n🔍 Testing Heat Map After Creating Test Risks...")
        
        headers = {"Authorization": f"Bearer {self.token}"}
        
        # Wait a moment for data to be processed
        time.sleep(2)
        
        try:
            response = requests.get(f"{BASE_URL}/dashboard/heatmap", headers=headers)
            
            if response.status_code == 200:
                data = response.json()
                risks = data.get("risks", [])
                
                print(f"📊 Heat map now contains {len(risks)} total risk entries")
                
                # Find our test risks in the heat map
                test_risk_ids = [risk_id for risk_id in self.test_risk_ids]
                found_test_risks = []
                
                for risk in risks:
                    risk_id = risk.get("id", "")
                    # Check both direct ID and base ID (for residual risks)
                    base_id = risk_id.replace("_residual", "") if risk_id.endswith("_residual") else risk_id
                    
                    if risk_id in test_risk_ids or base_id in test_risk_ids:
                        found_test_risks.append(risk)
                
                print(f"📊 Found {len(found_test_risks)} test risk entries in heat map")
                
                # Analyze test risks for duplication patterns
                test_risk_analysis = defaultdict(list)
                for risk in found_test_risks:
                    risk_id = risk.get("id", "")
                    base_id = risk_id.replace("_residual", "") if risk_id.endswith("_residual") else risk_id
                    test_risk_analysis[base_id].append(risk)
                
                print(f"📊 Test risk analysis:")
                for base_id, risk_entries in test_risk_analysis.items():
                    print(f"   - Base ID {base_id}: {len(risk_entries)} entries")
                    for entry in risk_entries:
                        print(f"     * ID: {entry.get('id')}, Type: {entry.get('type')}, Score: {entry.get('score')}")
                
                # Check for unexpected duplications
                unexpected_duplications = []
                for base_id, risk_entries in test_risk_analysis.items():
                    if len(risk_entries) > 2:
                        unexpected_duplications.append((base_id, len(risk_entries)))
                
                self.assert_test(
                    len(unexpected_duplications) == 0,
                    "No unexpected duplications in test risks",
                    f"Found unexpected duplications: {unexpected_duplications}"
                )
                
                return found_test_risks
            else:
                print(f"❌ Failed to get heat map data: {response.status_code}")
                return []
                
        except Exception as e:
            self.assert_test(False, "Heat map after risk creation test", f"Exception: {str(e)}")
            return []
    
    def analyze_duplication_patterns(self, risks):
        """Analyze patterns in risk duplication to identify root cause"""
        print(f"\n🔍 Analyzing Duplication Patterns...")
        
        if not risks:
            print("⚠️ No risks data to analyze")
            return
        
        # Group risks by various attributes to find patterns
        patterns = {
            "by_category": defaultdict(list),
            "by_type": defaultdict(list),
            "by_kri_status": defaultdict(list),
            "by_residual_presence": defaultdict(list)
        }
        
        for risk in risks:
            # By category
            patterns["by_category"][risk.get("category", "unknown")].append(risk)
            
            # By type
            patterns["by_type"][risk.get("type", "unknown")].append(risk)
            
            # By KRI status
            has_kri = bool(risk.get("kri_id"))
            patterns["by_kri_status"][f"has_kri_{has_kri}"].append(risk)
            
            # By residual presence (check if original risk has residual data)
            if risk.get("type") == "residual":
                patterns["by_residual_presence"]["has_residual"].append(risk)
            else:
                patterns["by_residual_presence"]["inherent_only"].append(risk)
        
        print(f"📊 Duplication Pattern Analysis:")
        
        for pattern_type, pattern_data in patterns.items():
            print(f"\n   {pattern_type.upper()}:")
            for key, risk_list in pattern_data.items():
                print(f"     - {key}: {len(risk_list)} risks")
        
        # Look for specific duplication indicators
        duplicate_indicators = []
        
        # Check if any risk appears multiple times with same type
        risk_type_combinations = defaultdict(int)
        for risk in risks:
            key = f"{risk.get('id', '')}_{risk.get('type', '')}"
            risk_type_combinations[key] += 1
        
        for key, count in risk_type_combinations.items():
            if count > 1:
                duplicate_indicators.append(f"Risk-Type combination '{key}' appears {count} times")
        
        if duplicate_indicators:
            print(f"\n🚨 DUPLICATION INDICATORS:")
            for indicator in duplicate_indicators:
                print(f"   - {indicator}")
        else:
            print(f"\n✅ No obvious duplication patterns detected")
        
        return patterns
    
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
        """Run all heat map duplication tests"""
        print("🚀 Starting Heat Map Duplication Investigation")
        print(f"Backend URL: {BASE_URL}")
        
        if not self.authenticate():
            print("❌ Cannot proceed without authentication")
            return False
        
        try:
            # Test 1: Basic structure and get current risks
            risks = self.test_heatmap_basic_structure()
            
            # Test 2: Check for duplicate risk IDs
            duplicate_ids = self.test_duplicate_risk_ids(risks)
            
            # Test 3: Focus on Market category risks
            market_risks = self.test_market_category_risks(risks)
            
            # Test 4: Verify type field values
            type_counts = self.test_type_field_values(risks)
            
            # Test 5: Test inherent-residual pairing
            risk_groups = self.test_inherent_residual_pairing(risks)
            
            # Test 6: Create test scenarios
            created_risks = self.create_test_risk_scenarios()
            
            # Test 7: Test heat map after creating test risks
            updated_risks = self.test_heatmap_after_risk_creation(created_risks)
            
            # Test 8: Analyze duplication patterns
            self.analyze_duplication_patterns(risks)
            
            # Generate detailed report
            self.generate_detailed_report(risks, duplicate_ids, market_risks, type_counts, risk_groups)
            
        finally:
            # Always cleanup test data
            self.cleanup_test_risks()
        
        self.print_summary()
        
        return self.failed == 0
    
    def generate_detailed_report(self, risks, duplicate_ids, market_risks, type_counts, risk_groups):
        """Generate a detailed report of findings"""
        print(f"\n{'='*80}")
        print(f"DETAILED HEAT MAP DUPLICATION INVESTIGATION REPORT")
        print(f"{'='*80}")
        
        print(f"\n📊 OVERALL STATISTICS:")
        print(f"   - Total risk entries in heat map: {len(risks)}")
        print(f"   - Unique risk groups: {len(risk_groups)}")
        print(f"   - Market category risks: {len(market_risks)}")
        
        print(f"\n📊 TYPE DISTRIBUTION:")
        for risk_type, count in type_counts.items():
            print(f"   - {risk_type}: {count}")
        
        print(f"\n📊 DUPLICATION ANALYSIS:")
        if duplicate_ids:
            print(f"   - Found {len(duplicate_ids)} duplicate risk IDs")
            for risk_id, count in duplicate_ids:
                print(f"     * '{risk_id}' appears {count} times")
        else:
            print(f"   - No duplicate risk IDs detected")
        
        print(f"\n📊 RISK PAIRING ANALYSIS:")
        single_count = sum(1 for group in risk_groups.values() if len(group) == 1)
        paired_count = sum(1 for group in risk_groups.values() if len(group) == 2)
        over_paired_count = sum(1 for group in risk_groups.values() if len(group) > 2)
        
        print(f"   - Single risks (inherent only): {single_count}")
        print(f"   - Properly paired risks: {paired_count}")
        print(f"   - Over-paired risks: {over_paired_count}")
        
        if over_paired_count > 0:
            print(f"\n🚨 OVER-PAIRED RISKS DETAILS:")
            for base_id, group in risk_groups.items():
                if len(group) > 2:
                    print(f"   - Base ID '{base_id}' has {len(group)} entries:")
                    for risk in group:
                        print(f"     * {risk.get('id')} ({risk.get('type')}) - {risk.get('title', '')[:40]}...")
        
        print(f"\n📊 MARKET CATEGORY SPECIFIC:")
        if market_risks:
            market_inherent = len([r for r in market_risks if r.get('type') == 'inherent'])
            market_residual = len([r for r in market_risks if r.get('type') == 'residual'])
            print(f"   - Market inherent risks: {market_inherent}")
            print(f"   - Market residual risks: {market_residual}")
            
            # Check for Market-specific duplications
            market_ids = [r.get('id') for r in market_risks]
            market_id_counts = defaultdict(int)
            for risk_id in market_ids:
                market_id_counts[risk_id] += 1
            
            market_duplicates = [(rid, count) for rid, count in market_id_counts.items() if count > 1]
            if market_duplicates:
                print(f"   - Market duplicate IDs: {len(market_duplicates)}")
                for risk_id, count in market_duplicates:
                    print(f"     * '{risk_id}' appears {count} times")
            else:
                print(f"   - No Market-specific duplicates found")
        else:
            print(f"   - No Market category risks found")
        
        print(f"\n{'='*80}")

if __name__ == "__main__":
    test_suite = HeatMapDuplicationTest()
    success = test_suite.run_all_tests()
    
    if success:
        print("\n🎉 All heat map duplication tests passed!")
    else:
        print("\n⚠️ Some heat map duplication tests failed. Check the report above.")