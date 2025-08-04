import requests
import json
import time
from datetime import datetime, timedelta
import logging
from collections import defaultdict

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Base URL from frontend/.env
BASE_URL = "https://6b372d52-87b2-4986-a9d1-9a7219989a5c.preview.emergentagent.com/api"

class DetailedHeatMapInvestigation:
    """Detailed investigation of heat map data vs actual risks"""
    
    def __init__(self):
        self.passed = 0
        self.failed = 0
        self.errors = []
        self.token = None
        
    def assert_test(self, condition, test_name, error_msg=""):
        if condition:
            print(f"✅ {test_name}")
            self.passed += 1
        else:
            print(f"❌ {test_name}: {error_msg}")
            self.failed += 1
            self.errors.append(f"{test_name}: {error_msg}")
            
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
    
    def get_all_risks(self):
        """Get all risks from the risks endpoint"""
        print(f"\n🔍 Getting All Risks from Database...")
        
        headers = {"Authorization": f"Bearer {self.token}"}
        
        try:
            response = requests.get(f"{BASE_URL}/risks", headers=headers)
            
            if response.status_code == 200:
                risks = response.json()
                print(f"📊 Found {len(risks)} risks in database")
                
                # Analyze risk data
                categories = defaultdict(int)
                has_residual = 0
                has_inherent = 0
                
                for risk in risks:
                    categories[risk.get("category", "unknown")] += 1
                    
                    # Check if risk has residual data
                    if risk.get("residual_likelihood") is not None and risk.get("residual_impact") is not None:
                        has_residual += 1
                    
                    has_inherent += 1  # All risks have inherent data
                
                print(f"📊 Risk categories:")
                for category, count in categories.items():
                    print(f"   - {category}: {count}")
                
                print(f"📊 Risk data types:")
                print(f"   - Risks with inherent data: {has_inherent}")
                print(f"   - Risks with residual data: {has_residual}")
                
                return risks
            else:
                print(f"❌ Failed to get risks: {response.status_code}")
                return []
                
        except Exception as e:
            print(f"❌ Error getting risks: {str(e)}")
            return []
    
    def get_heatmap_data(self):
        """Get heat map data"""
        print(f"\n🔍 Getting Heat Map Data...")
        
        headers = {"Authorization": f"Bearer {self.token}"}
        
        try:
            response = requests.get(f"{BASE_URL}/dashboard/heatmap", headers=headers)
            
            if response.status_code == 200:
                data = response.json()
                risks = data.get("risks", [])
                print(f"📊 Heat map contains {len(risks)} risk entries")
                
                # Analyze heat map data
                types = defaultdict(int)
                categories = defaultdict(int)
                
                for risk in risks:
                    types[risk.get("type", "unknown")] += 1
                    categories[risk.get("category", "unknown")] += 1
                
                print(f"📊 Heat map types:")
                for risk_type, count in types.items():
                    print(f"   - {risk_type}: {count}")
                
                print(f"📊 Heat map categories:")
                for category, count in categories.items():
                    print(f"   - {category}: {count}")
                
                return risks
            else:
                print(f"❌ Failed to get heat map: {response.status_code}")
                return []
                
        except Exception as e:
            print(f"❌ Error getting heat map: {str(e)}")
            return []
    
    def compare_risks_vs_heatmap(self, all_risks, heatmap_risks):
        """Compare actual risks with heat map data"""
        print(f"\n🔍 Comparing Database Risks vs Heat Map Data...")
        
        print(f"📊 COMPARISON SUMMARY:")
        print(f"   - Database risks: {len(all_risks)}")
        print(f"   - Heat map entries: {len(heatmap_risks)}")
        
        # Expected heat map entries calculation
        expected_entries = 0
        for risk in all_risks:
            expected_entries += 1  # Inherent entry
            if risk.get("residual_likelihood") is not None and risk.get("residual_impact") is not None:
                expected_entries += 1  # Residual entry
        
        print(f"   - Expected heat map entries: {expected_entries}")
        
        # Check if we're missing inherent entries
        inherent_in_heatmap = len([r for r in heatmap_risks if r.get("type") == "inherent"])
        residual_in_heatmap = len([r for r in heatmap_risks if r.get("type") == "residual"])
        
        print(f"📊 HEAT MAP TYPE BREAKDOWN:")
        print(f"   - Inherent entries: {inherent_in_heatmap}")
        print(f"   - Residual entries: {residual_in_heatmap}")
        
        # This is the key issue - if we have 0 inherent entries, that's the problem
        if inherent_in_heatmap == 0 and len(all_risks) > 0:
            print(f"🚨 CRITICAL ISSUE: No inherent risk entries in heat map!")
            print(f"   This suggests the heat map is only showing residual risks")
            
            # Check if all database risks should have inherent entries
            risks_with_inherent = len([r for r in all_risks if r.get("likelihood") is not None and r.get("impact") is not None])
            print(f"   - Database risks with inherent data: {risks_with_inherent}")
            
            return False
        
        return True
    
    def create_comprehensive_test_risks(self):
        """Create comprehensive test risks to understand the issue"""
        print(f"\n🔍 Creating Comprehensive Test Risks...")
        
        headers = {"Authorization": f"Bearer {self.token}"}
        
        test_risks = [
            {
                "name": "Market Risk - Inherent Only",
                "data": {
                    "title": "Market Test Risk - Inherent Only",
                    "description": "Market risk with only inherent values",
                    "category": "market",
                    "owner_id": "test_user_id",
                    "owner_name": "Test User",
                    "owner_email": "test@company.com",
                    "likelihood": 75.0,
                    "impact": 25.0,
                    "impact_unit": "score",
                    "tags": ["test", "market", "inherent_only"]
                }
            },
            {
                "name": "Market Risk - Both Values",
                "data": {
                    "title": "Market Test Risk - Both Values",
                    "description": "Market risk with both inherent and residual values",
                    "category": "market",
                    "owner_id": "test_user_id",
                    "owner_name": "Test User",
                    "owner_email": "test@company.com",
                    "likelihood": 80.0,
                    "impact": 30.0,
                    "impact_unit": "score",
                    "residual_likelihood": 50.0,
                    "residual_impact": 15.0,
                    "tags": ["test", "market", "both_values"]
                }
            },
            {
                "name": "Financial Risk - Inherent Only",
                "data": {
                    "title": "Financial Test Risk - Inherent Only",
                    "description": "Financial risk with only inherent values",
                    "category": "financial",
                    "owner_id": "test_user_id",
                    "owner_name": "Test User",
                    "owner_email": "test@company.com",
                    "likelihood": 60.0,
                    "impact": 20.0,
                    "impact_unit": "amount",
                    "tags": ["test", "financial", "inherent_only"]
                }
            },
            {
                "name": "Financial Risk - Both Values",
                "data": {
                    "title": "Financial Test Risk - Both Values",
                    "description": "Financial risk with both inherent and residual values",
                    "category": "financial",
                    "owner_id": "test_user_id",
                    "owner_name": "Test User",
                    "owner_email": "test@company.com",
                    "likelihood": 70.0,
                    "impact": 35.0,
                    "impact_unit": "amount",
                    "residual_likelihood": 40.0,
                    "residual_impact": 18.0,
                    "tags": ["test", "financial", "both_values"]
                }
            }
        ]
        
        created_risk_ids = []
        
        for test_risk in test_risks:
            try:
                response = requests.post(f"{BASE_URL}/risks", json=test_risk["data"], headers=headers)
                
                if response.status_code == 200:
                    risk = response.json()
                    risk_id = risk["id"]
                    created_risk_ids.append(risk_id)
                    
                    print(f"✅ Created: {test_risk['name']} (ID: {risk_id})")
                    print(f"   - Inherent Score: {risk.get('inherent_score')}")
                    print(f"   - Residual Score: {risk.get('residual_score')}")
                else:
                    print(f"❌ Failed to create: {test_risk['name']} - Status: {response.status_code}")
                    
            except Exception as e:
                print(f"❌ Error creating {test_risk['name']}: {str(e)}")
        
        return created_risk_ids
    
    def test_heatmap_after_comprehensive_risks(self, created_risk_ids):
        """Test heat map after creating comprehensive test risks"""
        print(f"\n🔍 Testing Heat Map After Creating Comprehensive Test Risks...")
        
        headers = {"Authorization": f"Bearer {self.token}"}
        
        # Wait for data to be processed
        time.sleep(2)
        
        try:
            response = requests.get(f"{BASE_URL}/dashboard/heatmap", headers=headers)
            
            if response.status_code == 200:
                data = response.json()
                risks = data.get("risks", [])
                
                print(f"📊 Heat map now contains {len(risks)} total risk entries")
                
                # Analyze the heat map entries
                types = defaultdict(int)
                categories = defaultdict(int)
                test_risk_entries = []
                
                for risk in risks:
                    types[risk.get("type", "unknown")] += 1
                    categories[risk.get("category", "unknown")] += 1
                    
                    # Check if this is one of our test risks
                    risk_id = risk.get("id", "")
                    base_id = risk_id.replace("_residual", "") if risk_id.endswith("_residual") else risk_id
                    
                    if risk_id in created_risk_ids or base_id in created_risk_ids:
                        test_risk_entries.append(risk)
                
                print(f"📊 Heat map analysis after test risk creation:")
                print(f"   - Types: {dict(types)}")
                print(f"   - Categories: {dict(categories)}")
                print(f"   - Test risk entries found: {len(test_risk_entries)}")
                
                # Detailed analysis of test risk entries
                if test_risk_entries:
                    print(f"\n📊 Test Risk Entries in Heat Map:")
                    for risk in test_risk_entries:
                        print(f"   - ID: {risk.get('id')}")
                        print(f"     Type: {risk.get('type')}")
                        print(f"     Category: {risk.get('category')}")
                        print(f"     Title: {risk.get('title', '')[:50]}...")
                        print(f"     Score: {risk.get('score')}")
                        print(f"     Likelihood: {risk.get('likelihood')}")
                        print(f"     Impact: {risk.get('impact')}")
                        if risk.get('type') == 'residual':
                            print(f"     Original ID: {risk.get('original_id')}")
                        print()
                
                # Check for the critical issue: Are we seeing inherent risks?
                inherent_count = types.get("inherent", 0)
                residual_count = types.get("residual", 0)
                
                if inherent_count == 0 and len(created_risk_ids) > 0:
                    print(f"🚨 CONFIRMED ISSUE: No inherent risks in heat map despite creating {len(created_risk_ids)} risks!")
                    print(f"   This confirms the heat map duplication issue is related to missing inherent entries")
                    return False
                elif inherent_count > 0:
                    print(f"✅ Heat map contains both inherent ({inherent_count}) and residual ({residual_count}) entries")
                    return True
                
                return risks
            else:
                print(f"❌ Failed to get heat map data: {response.status_code}")
                return []
                
        except Exception as e:
            print(f"❌ Error testing heat map after comprehensive risks: {str(e)}")
            return []
    
    def investigate_backend_heatmap_logic(self):
        """Investigate the backend heat map logic by examining the raw response"""
        print(f"\n🔍 Investigating Backend Heat Map Logic...")
        
        headers = {"Authorization": f"Bearer {self.token}"}
        
        try:
            # Get raw response
            response = requests.get(f"{BASE_URL}/dashboard/heatmap", headers=headers)
            
            if response.status_code == 200:
                raw_text = response.text
                print(f"📊 Raw response length: {len(raw_text)} characters")
                
                # Parse and analyze
                data = response.json()
                risks = data.get("risks", [])
                
                print(f"📊 Detailed Heat Map Response Analysis:")
                print(f"   - Response keys: {list(data.keys())}")
                print(f"   - Risks array length: {len(risks)}")
                
                if len(risks) > 0:
                    # Analyze first few risks in detail
                    print(f"\n📊 Sample Risk Entries (first 3):")
                    for i, risk in enumerate(risks[:3]):
                        print(f"   Risk {i+1}:")
                        print(f"     - ID: {risk.get('id')}")
                        print(f"     - Type: {risk.get('type')}")
                        print(f"     - Title: {risk.get('title', '')}")
                        print(f"     - Category: {risk.get('category')}")
                        print(f"     - Likelihood: {risk.get('likelihood')}")
                        print(f"     - Impact: {risk.get('impact')}")
                        print(f"     - Score: {risk.get('score')}")
                        print(f"     - Raw Impact: {risk.get('raw_impact', 'N/A')}")
                        print(f"     - Original ID: {risk.get('original_id', 'N/A')}")
                        print(f"     - Priority Appetite Status: {risk.get('priority_appetite_status', {}).get('level', 'N/A')}")
                        print()
                
                # Check for any patterns that might indicate filtering issues
                unique_base_ids = set()
                for risk in risks:
                    risk_id = risk.get("id", "")
                    base_id = risk_id.replace("_residual", "") if risk_id.endswith("_residual") else risk_id
                    unique_base_ids.add(base_id)
                
                print(f"📊 Unique base risk IDs: {len(unique_base_ids)}")
                print(f"📊 Total heat map entries: {len(risks)}")
                print(f"📊 Ratio: {len(risks) / len(unique_base_ids) if len(unique_base_ids) > 0 else 0:.2f} entries per unique risk")
                
                return risks
            else:
                print(f"❌ Failed to get heat map for investigation: {response.status_code}")
                return []
                
        except Exception as e:
            print(f"❌ Error investigating backend heat map logic: {str(e)}")
            return []
    
    def cleanup_test_risks(self, risk_ids):
        """Clean up test risks"""
        if not risk_ids:
            return
            
        print(f"\n🧹 Cleaning up {len(risk_ids)} test risks...")
        headers = {"Authorization": f"Bearer {self.token}"}
        
        for risk_id in risk_ids:
            try:
                response = requests.delete(f"{BASE_URL}/risks/{risk_id}", headers=headers)
                if response.status_code == 200:
                    print(f"✅ Deleted test risk: {risk_id}")
                else:
                    print(f"⚠️ Could not delete test risk {risk_id}: {response.status_code}")
            except Exception as e:
                print(f"⚠️ Error deleting test risk {risk_id}: {str(e)}")
    
    def run_investigation(self):
        """Run the detailed investigation"""
        print("🚀 Starting Detailed Heat Map Investigation")
        print(f"Backend URL: {BASE_URL}")
        
        if not self.authenticate():
            print("❌ Cannot proceed without authentication")
            return False
        
        created_risk_ids = []
        
        try:
            # Step 1: Get all risks from database
            all_risks = self.get_all_risks()
            
            # Step 2: Get current heat map data
            heatmap_risks = self.get_heatmap_data()
            
            # Step 3: Compare risks vs heat map
            comparison_ok = self.compare_risks_vs_heatmap(all_risks, heatmap_risks)
            
            # Step 4: Create comprehensive test risks
            created_risk_ids = self.create_comprehensive_test_risks()
            
            # Step 5: Test heat map after creating comprehensive risks
            updated_heatmap = self.test_heatmap_after_comprehensive_risks(created_risk_ids)
            
            # Step 6: Investigate backend logic
            backend_analysis = self.investigate_backend_heatmap_logic()
            
            # Generate final report
            self.generate_investigation_report(all_risks, heatmap_risks, comparison_ok, created_risk_ids, updated_heatmap)
            
        finally:
            # Always cleanup
            self.cleanup_test_risks(created_risk_ids)
        
        return True
    
    def generate_investigation_report(self, all_risks, heatmap_risks, comparison_ok, created_risk_ids, updated_heatmap):
        """Generate final investigation report"""
        print(f"\n{'='*80}")
        print(f"DETAILED HEAT MAP INVESTIGATION FINAL REPORT")
        print(f"{'='*80}")
        
        print(f"\n🔍 INVESTIGATION SUMMARY:")
        print(f"   - Database risks analyzed: {len(all_risks)}")
        print(f"   - Initial heat map entries: {len(heatmap_risks)}")
        print(f"   - Test risks created: {len(created_risk_ids)}")
        print(f"   - Updated heat map entries: {len(updated_heatmap) if isinstance(updated_heatmap, list) else 'N/A'}")
        
        print(f"\n🔍 KEY FINDINGS:")
        
        # Finding 1: Type distribution
        if heatmap_risks:
            inherent_count = len([r for r in heatmap_risks if r.get("type") == "inherent"])
            residual_count = len([r for r in heatmap_risks if r.get("type") == "residual"])
            
            print(f"   1. Heat Map Type Distribution:")
            print(f"      - Inherent risks: {inherent_count}")
            print(f"      - Residual risks: {residual_count}")
            
            if inherent_count == 0 and len(all_risks) > 0:
                print(f"      🚨 CRITICAL: No inherent risks in heat map despite having {len(all_risks)} database risks!")
                print(f"      This indicates the heat map is filtering out inherent risk entries.")
            
        # Finding 2: Expected vs actual entries
        if all_risks:
            expected_inherent = len(all_risks)
            expected_residual = len([r for r in all_risks if r.get("residual_likelihood") is not None and r.get("residual_impact") is not None])
            expected_total = expected_inherent + expected_residual
            
            print(f"   2. Expected vs Actual Entries:")
            print(f"      - Expected inherent entries: {expected_inherent}")
            print(f"      - Expected residual entries: {expected_residual}")
            print(f"      - Expected total entries: {expected_total}")
            print(f"      - Actual heat map entries: {len(heatmap_risks)}")
            
            if len(heatmap_risks) != expected_total:
                print(f"      🚨 MISMATCH: Heat map entries don't match expected count!")
        
        # Finding 3: Duplication analysis
        if heatmap_risks:
            risk_id_counts = defaultdict(int)
            for risk in heatmap_risks:
                risk_id_counts[risk.get("id", "")] += 1
            
            duplicates = [(rid, count) for rid, count in risk_id_counts.items() if count > 1]
            
            print(f"   3. Duplication Analysis:")
            if duplicates:
                print(f"      🚨 Found {len(duplicates)} duplicate risk IDs:")
                for risk_id, count in duplicates:
                    print(f"         - '{risk_id}' appears {count} times")
            else:
                print(f"      ✅ No duplicate risk IDs found")
        
        print(f"\n🔍 ROOT CAUSE ANALYSIS:")
        
        if heatmap_risks:
            inherent_count = len([r for r in heatmap_risks if r.get("type") == "inherent"])
            
            if inherent_count == 0 and len(all_risks) > 0:
                print(f"   🎯 PRIMARY ISSUE: Heat map is not displaying inherent risk entries")
                print(f"      - This could be due to:")
                print(f"        1. Backend filtering logic excluding inherent risks")
                print(f"        2. Frontend filtering that only shows residual risks")
                print(f"        3. Database query issue in heat map endpoint")
                print(f"        4. Logic error in risk type assignment")
                
                print(f"\n   🔧 RECOMMENDED INVESTIGATION:")
                print(f"      1. Check the /api/dashboard/heatmap endpoint implementation")
                print(f"      2. Verify the risk type assignment logic")
                print(f"      3. Check if there's a filter excluding inherent risks")
                print(f"      4. Verify the frontend heat map component logic")
            else:
                print(f"   ✅ Heat map appears to be working correctly")
                print(f"      - Shows both inherent and residual risks as expected")
        
        print(f"\n{'='*80}")

if __name__ == "__main__":
    investigation = DetailedHeatMapInvestigation()
    investigation.run_investigation()