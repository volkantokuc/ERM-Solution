import requests
import json
import time
from datetime import datetime, timedelta
import logging

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Base URL from frontend/.env
BASE_URL = "https://d6b9f6b2-42cd-4353-8bf6-2b56e9ffaafc.preview.emergentagent.com/api"

class SystemUptimeDebugTest:
    """Debug test suite for System Uptime risk duplication issue"""
    
    def __init__(self):
        self.passed = 0
        self.failed = 0
        self.errors = []
        self.token = None
        self.system_uptime_risks = []
        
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
        print(f"SYSTEM UPTIME DEBUG TEST SUMMARY: {self.passed}/{total} tests passed")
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
    
    def get_system_uptime_risks_from_heatmap(self):
        """Get exact System Uptime risk data from heat map API"""
        print(f"\n🔍 Step 1: Getting System Uptime risk data from heat map API...")
        
        headers = {"Authorization": f"Bearer {self.token}"}
        
        try:
            response = requests.get(f"{BASE_URL}/dashboard/heatmap", headers=headers)
            
            self.assert_test(
                response.status_code == 200,
                "Heat map API returns 200",
                f"Got {response.status_code}: {response.text}"
            )
            
            if response.status_code == 200:
                data = response.json()
                risks = data.get("risks", [])
                
                # Find all System Uptime risks
                system_uptime_risks = []
                for risk in risks:
                    if "System Uptime" in risk.get("title", ""):
                        system_uptime_risks.append(risk)
                
                self.system_uptime_risks = system_uptime_risks
                
                print(f"📊 Found {len(system_uptime_risks)} System Uptime risk entries in heat map")
                
                if len(system_uptime_risks) > 0:
                    print(f"\n🔍 System Uptime Risk Details:")
                    for i, risk in enumerate(system_uptime_risks):
                        print(f"  Risk {i+1}:")
                        print(f"    ID: {risk.get('id')}")
                        print(f"    Title: {risk.get('title')}")
                        print(f"    Type: {risk.get('type')}")
                        print(f"    Likelihood: {risk.get('likelihood')}")
                        print(f"    Impact: {risk.get('impact')}")
                        print(f"    Raw Impact: {risk.get('raw_impact', 'N/A')}")
                        print(f"    Score: {risk.get('score')}")
                        print(f"    Original ID: {risk.get('original_id', 'N/A')}")
                        
                        # Check for KRI-based status
                        priority_status = risk.get("priority_appetite_status", {})
                        if priority_status:
                            print(f"    KRI-based: {priority_status.get('kri_based', False)}")
                            print(f"    Level: {priority_status.get('level', 'N/A')}")
                            print(f"    Color: {priority_status.get('color_rgb', 'N/A')}")
                        print()
                
                self.assert_test(
                    len(system_uptime_risks) > 0,
                    "Found System Uptime risks in heat map",
                    "No System Uptime risks found"
                )
                
                # Check for duplicates
                unique_base_ids = set()
                for risk in system_uptime_risks:
                    base_id = risk.get('original_id') or risk.get('id')
                    if base_id in unique_base_ids:
                        self.assert_test(
                            False,
                            "No duplicate System Uptime risks found",
                            f"Duplicate base ID found: {base_id}"
                        )
                    unique_base_ids.add(base_id)
                
                if len(unique_base_ids) < len(system_uptime_risks):
                    print(f"⚠️ DUPLICATION DETECTED: {len(system_uptime_risks)} entries but only {len(unique_base_ids)} unique base IDs")
                else:
                    print(f"✅ No duplication detected: {len(system_uptime_risks)} entries with {len(unique_base_ids)} unique base IDs")
                
                return system_uptime_risks
                
        except Exception as e:
            self.assert_test(False, "Get System Uptime risks from heat map", f"Exception: {str(e)}")
            return []
    
    def simulate_frontend_grid_logic(self):
        """Simulate frontend grid logic to see which cells risks should appear in"""
        print(f"\n🔍 Step 2: Simulating frontend grid logic...")
        
        if not self.system_uptime_risks:
            print("❌ No System Uptime risks to analyze")
            return
        
        # Frontend grid boundaries (typical 5x5 grid)
        likelihood_boundaries = [0, 20, 40, 60, 80, 100]  # 0-20%, 20-40%, 40-60%, 60-80%, 80-100%
        impact_boundaries = [0, 1, 2, 3, 4, 5]  # 1-5 scale
        
        print(f"📊 Frontend Grid Boundaries:")
        print(f"  Likelihood: {likelihood_boundaries}")
        print(f"  Impact: {impact_boundaries}")
        
        for i, risk in enumerate(self.system_uptime_risks):
            print(f"\n🔍 Risk {i+1} Grid Analysis:")
            print(f"  Title: {risk.get('title')}")
            print(f"  Type: {risk.get('type')}")
            
            likelihood = risk.get('likelihood', 0)
            impact = risk.get('impact', 0)
            raw_impact = risk.get('raw_impact', impact)
            
            print(f"  Likelihood: {likelihood}%")
            print(f"  Impact (normalized): {impact}")
            print(f"  Raw Impact: {raw_impact}")
            
            # Determine likelihood column (1-5)
            likelihood_col = 1
            for j, boundary in enumerate(likelihood_boundaries[1:], 1):
                if likelihood <= boundary:
                    likelihood_col = j
                    break
            
            # Determine impact row (1-5)
            impact_row = max(1, min(5, int(impact)))
            
            print(f"  Grid Position: Column {likelihood_col} (likelihood), Row {impact_row} (impact)")
            print(f"  Grid Cell: ({likelihood_col}, {impact_row})")
            
            # Check for boundary conditions
            boundary_issues = []
            
            # Check likelihood boundaries
            for j, boundary in enumerate(likelihood_boundaries):
                if abs(likelihood - boundary) < 0.001:  # Very close to boundary
                    boundary_issues.append(f"Likelihood {likelihood}% is very close to boundary {boundary}%")
            
            # Check impact boundaries  
            for j, boundary in enumerate(impact_boundaries):
                if abs(impact - boundary) < 0.001:  # Very close to boundary
                    boundary_issues.append(f"Impact {impact} is very close to boundary {boundary}")
            
            if boundary_issues:
                print(f"  ⚠️ BOUNDARY ISSUES DETECTED:")
                for issue in boundary_issues:
                    print(f"    - {issue}")
            else:
                print(f"  ✅ No boundary issues detected")
    
    def test_floating_point_precision(self):
        """Test for floating point precision issues"""
        print(f"\n🔍 Step 3: Testing floating point precision issues...")
        
        if not self.system_uptime_risks:
            print("❌ No System Uptime risks to analyze")
            return
        
        for i, risk in enumerate(self.system_uptime_risks):
            print(f"\n🔍 Risk {i+1} Precision Analysis:")
            print(f"  Title: {risk.get('title')}")
            
            likelihood = risk.get('likelihood', 0)
            impact = risk.get('impact', 0)
            score = risk.get('score', 0)
            
            # Check for floating point representation issues
            print(f"  Likelihood: {likelihood} (type: {type(likelihood)})")
            print(f"  Impact: {impact} (type: {type(impact)})")
            print(f"  Score: {score} (type: {type(score)})")
            
            # Check if values are exactly representable
            likelihood_repr = repr(likelihood)
            impact_repr = repr(impact)
            score_repr = repr(score)
            
            print(f"  Likelihood repr: {likelihood_repr}")
            print(f"  Impact repr: {impact_repr}")
            print(f"  Score repr: {score_repr}")
            
            # Check for common floating point issues
            precision_issues = []
            
            if '.' in str(likelihood) and len(str(likelihood).split('.')[1]) > 10:
                precision_issues.append(f"Likelihood has high precision: {likelihood}")
            
            if '.' in str(impact) and len(str(impact).split('.')[1]) > 10:
                precision_issues.append(f"Impact has high precision: {impact}")
            
            if '.' in str(score) and len(str(score).split('.')[1]) > 10:
                precision_issues.append(f"Score has high precision: {score}")
            
            # Check for values very close to integers
            if abs(likelihood - round(likelihood)) < 0.0001:
                precision_issues.append(f"Likelihood {likelihood} is very close to integer {round(likelihood)}")
            
            if abs(impact - round(impact)) < 0.0001:
                precision_issues.append(f"Impact {impact} is very close to integer {round(impact)}")
            
            if precision_issues:
                print(f"  ⚠️ PRECISION ISSUES DETECTED:")
                for issue in precision_issues:
                    print(f"    - {issue}")
            else:
                print(f"  ✅ No precision issues detected")
    
    def verify_risk_data_consistency(self):
        """Verify risk data consistency and edge cases"""
        print(f"\n🔍 Step 4: Verifying risk data consistency...")
        
        if not self.system_uptime_risks:
            print("❌ No System Uptime risks to analyze")
            return
        
        # Group risks by base ID
        risk_groups = {}
        for risk in self.system_uptime_risks:
            base_id = risk.get('original_id') or risk.get('id')
            if base_id not in risk_groups:
                risk_groups[base_id] = []
            risk_groups[base_id].append(risk)
        
        print(f"📊 Risk Groups Analysis:")
        print(f"  Total risk entries: {len(self.system_uptime_risks)}")
        print(f"  Unique base IDs: {len(risk_groups)}")
        
        for base_id, risks in risk_groups.items():
            print(f"\n🔍 Base ID: {base_id}")
            print(f"  Number of entries: {len(risks)}")
            
            if len(risks) > 1:
                print(f"  ⚠️ MULTIPLE ENTRIES DETECTED for base ID {base_id}")
                
                # Analyze differences between entries
                for i, risk in enumerate(risks):
                    print(f"    Entry {i+1}:")
                    print(f"      ID: {risk.get('id')}")
                    print(f"      Type: {risk.get('type')}")
                    print(f"      Likelihood: {risk.get('likelihood')}")
                    print(f"      Impact: {risk.get('impact')}")
                    print(f"      Score: {risk.get('score')}")
                    
                    # Check for KRI status
                    priority_status = risk.get("priority_appetite_status", {})
                    if priority_status:
                        print(f"      KRI-based: {priority_status.get('kri_based', False)}")
                        print(f"      Level: {priority_status.get('level', 'N/A')}")
                
                # Check if entries are truly different or duplicates
                first_risk = risks[0]
                are_duplicates = True
                for risk in risks[1:]:
                    if (risk.get('likelihood') != first_risk.get('likelihood') or
                        risk.get('impact') != first_risk.get('impact') or
                        risk.get('type') != first_risk.get('type')):
                        are_duplicates = False
                        break
                
                if are_duplicates:
                    print(f"    ❌ TRUE DUPLICATES: All entries have identical values")
                    self.assert_test(
                        False,
                        f"No true duplicates for base ID {base_id}",
                        f"Found {len(risks)} identical entries"
                    )
                else:
                    print(f"    ℹ️ DIFFERENT ENTRIES: Entries have different values (likely inherent vs residual)")
            else:
                print(f"  ✅ Single entry (no duplication)")
    
    def test_boundary_conditions_detailed(self):
        """Test detailed boundary conditions that could cause duplication"""
        print(f"\n🔍 Step 5: Testing detailed boundary conditions...")
        
        if not self.system_uptime_risks:
            print("❌ No System Uptime risks to analyze")
            return
        
        # Common boundary values that might cause issues
        critical_boundaries = {
            'likelihood': [0, 20, 40, 60, 80, 100],
            'impact': [1, 2, 3, 4, 5],
            'score': [5, 10, 15, 20, 25]
        }
        
        for i, risk in enumerate(self.system_uptime_risks):
            print(f"\n🔍 Risk {i+1} Boundary Analysis:")
            print(f"  Title: {risk.get('title')}")
            
            likelihood = risk.get('likelihood', 0)
            impact = risk.get('impact', 0)
            score = risk.get('score', 0)
            
            boundary_matches = []
            
            # Check likelihood boundaries
            for boundary in critical_boundaries['likelihood']:
                if abs(likelihood - boundary) < 0.1:  # Within 0.1% of boundary
                    boundary_matches.append(f"Likelihood {likelihood}% matches boundary {boundary}%")
            
            # Check impact boundaries
            for boundary in critical_boundaries['impact']:
                if abs(impact - boundary) < 0.1:  # Within 0.1 of boundary
                    boundary_matches.append(f"Impact {impact} matches boundary {boundary}")
            
            # Check score boundaries
            for boundary in critical_boundaries['score']:
                if abs(score - boundary) < 0.1:  # Within 0.1 of boundary
                    boundary_matches.append(f"Score {score} matches boundary {boundary}")
            
            if boundary_matches:
                print(f"  ⚠️ BOUNDARY MATCHES DETECTED:")
                for match in boundary_matches:
                    print(f"    - {match}")
                    
                # This could be a cause of duplication if the frontend logic
                # has inclusive/exclusive boundary issues
                self.assert_test(
                    False,
                    f"Risk {i+1} boundary condition analysis",
                    f"Risk values are very close to grid boundaries: {boundary_matches}"
                )
            else:
                print(f"  ✅ No critical boundary matches")
    
    def run_debug_analysis(self):
        """Run complete debug analysis for System Uptime risk duplication"""
        print("🚀 Starting System Uptime Risk Duplication Debug Analysis")
        print(f"Backend URL: {BASE_URL}")
        print("="*80)
        
        if not self.authenticate():
            print("❌ Cannot proceed without authentication")
            return False
        
        # Step 1: Get exact risk data
        self.get_system_uptime_risks_from_heatmap()
        
        # Step 2: Simulate frontend grid logic
        self.simulate_frontend_grid_logic()
        
        # Step 3: Test floating point precision
        self.test_floating_point_precision()
        
        # Step 4: Verify data consistency
        self.verify_risk_data_consistency()
        
        # Step 5: Test boundary conditions
        self.test_boundary_conditions_detailed()
        
        self.print_summary()
        
        # Provide specific recommendations
        print(f"\n🔍 DEBUGGING RECOMMENDATIONS:")
        
        if len(self.system_uptime_risks) > 1:
            print(f"1. DUPLICATION CONFIRMED: Found {len(self.system_uptime_risks)} System Uptime risk entries")
            
            # Check if they're inherent vs residual
            inherent_count = len([r for r in self.system_uptime_risks if r.get('type') == 'inherent'])
            residual_count = len([r for r in self.system_uptime_risks if r.get('type') == 'residual'])
            
            if inherent_count > 0 and residual_count > 0:
                print(f"2. LIKELY CAUSE: Normal inherent ({inherent_count}) vs residual ({residual_count}) risk display")
                print(f"3. RECOMMENDATION: Check frontend toggle logic - user might be seeing 'Both' mode")
            else:
                print(f"2. LIKELY CAUSE: True duplication - same risk type appearing multiple times")
                print(f"3. RECOMMENDATION: Check backend heat map logic for duplicate risk generation")
        else:
            print(f"1. NO DUPLICATION DETECTED: Only {len(self.system_uptime_risks)} System Uptime risk entry found")
            print(f"2. RECOMMENDATION: User issue might be resolved or intermittent")
        
        # Check for boundary issues
        boundary_risks = []
        for risk in self.system_uptime_risks:
            likelihood = risk.get('likelihood', 0)
            impact = risk.get('impact', 0)
            if (likelihood % 20 < 1 or likelihood % 20 > 19) or (impact % 1 < 0.1 or impact % 1 > 0.9):
                boundary_risks.append(risk)
        
        if boundary_risks:
            print(f"4. BOUNDARY ISSUE DETECTED: {len(boundary_risks)} risks have values very close to grid boundaries")
            print(f"5. RECOMMENDATION: Review frontend grid boundary logic (inclusive vs exclusive conditions)")
        
        return self.failed == 0

if __name__ == "__main__":
    test = SystemUptimeDebugTest()
    success = test.run_debug_analysis()
    
    if success:
        print(f"\n✅ Debug analysis completed successfully")
    else:
        print(f"\n❌ Debug analysis found issues - see recommendations above")