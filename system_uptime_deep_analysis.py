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

class SystemUptimeDeepAnalysis:
    """Deep analysis of System Uptime risk data across all endpoints"""
    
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
    
    def analyze_all_risks_endpoint(self):
        """Analyze all risks from the main risks endpoint"""
        print(f"\n🔍 ANALYZING ALL RISKS ENDPOINT...")
        
        headers = {"Authorization": f"Bearer {self.token}"}
        
        try:
            response = requests.get(f"{BASE_URL}/risks", headers=headers)
            
            if response.status_code == 200:
                risks = response.json()
                
                # Find System Uptime risks
                system_uptime_risks = []
                for risk in risks:
                    if "System Uptime" in risk.get("title", ""):
                        system_uptime_risks.append(risk)
                
                print(f"📊 Found {len(system_uptime_risks)} System Uptime risks in main risks endpoint")
                
                for i, risk in enumerate(system_uptime_risks):
                    print(f"\n  Risk {i+1} (Main Endpoint):")
                    print(f"    ID: {risk.get('id')}")
                    print(f"    Title: {risk.get('title')}")
                    print(f"    Category: {risk.get('category')}")
                    print(f"    Likelihood: {risk.get('likelihood')}")
                    print(f"    Impact: {risk.get('impact')}")
                    print(f"    Impact Unit: {risk.get('impact_unit')}")
                    print(f"    Inherent Score: {risk.get('inherent_score')}")
                    print(f"    Residual Likelihood: {risk.get('residual_likelihood')}")
                    print(f"    Residual Impact: {risk.get('residual_impact')}")
                    print(f"    Residual Score: {risk.get('residual_score')}")
                    print(f"    KRI ID: {risk.get('kri_id')}")
                    print(f"    KRI Current Value: {risk.get('kri_current_value')}")
                    print(f"    Status: {risk.get('status')}")
                
                return system_uptime_risks
            else:
                print(f"❌ Failed to get risks: {response.status_code}")
                return []
                
        except Exception as e:
            print(f"❌ Exception in analyze_all_risks_endpoint: {str(e)}")
            return []
    
    def analyze_risks_with_appetite_status(self):
        """Analyze risks with appetite status endpoint"""
        print(f"\n🔍 ANALYZING RISKS WITH APPETITE STATUS ENDPOINT...")
        
        headers = {"Authorization": f"Bearer {self.token}"}
        
        try:
            response = requests.get(f"{BASE_URL}/risks-with-appetite-status", headers=headers)
            
            if response.status_code == 200:
                data = response.json()
                risks = data.get("risks", [])
                
                # Find System Uptime risks
                system_uptime_risks = []
                for risk in risks:
                    if "System Uptime" in risk.get("title", ""):
                        system_uptime_risks.append(risk)
                
                print(f"📊 Found {len(system_uptime_risks)} System Uptime risks in appetite status endpoint")
                
                for i, risk in enumerate(system_uptime_risks):
                    print(f"\n  Risk {i+1} (Appetite Status Endpoint):")
                    print(f"    ID: {risk.get('id')}")
                    print(f"    Title: {risk.get('title')}")
                    print(f"    Likelihood: {risk.get('likelihood')}")
                    print(f"    Impact: {risk.get('impact')}")
                    print(f"    Inherent Score: {risk.get('inherent_score')}")
                    print(f"    Residual Score: {risk.get('residual_score')}")
                    
                    # Analyze appetite status
                    inherent_status = risk.get("inherent_appetite_status", {})
                    residual_status = risk.get("residual_appetite_status", {})
                    priority_status = risk.get("priority_appetite_status", {})
                    
                    print(f"    Inherent Status: {inherent_status.get('level')} ({inherent_status.get('kri_based', False)})")
                    print(f"    Residual Status: {residual_status.get('level')} ({residual_status.get('kri_based', False)})")
                    print(f"    Priority Status: {priority_status.get('level')} ({priority_status.get('kri_based', False)})")
                
                return system_uptime_risks
            else:
                print(f"❌ Failed to get risks with appetite status: {response.status_code}")
                return []
                
        except Exception as e:
            print(f"❌ Exception in analyze_risks_with_appetite_status: {str(e)}")
            return []
    
    def analyze_heatmap_endpoint(self):
        """Analyze heatmap endpoint in detail"""
        print(f"\n🔍 ANALYZING HEATMAP ENDPOINT IN DETAIL...")
        
        headers = {"Authorization": f"Bearer {self.token}"}
        
        try:
            response = requests.get(f"{BASE_URL}/dashboard/heatmap", headers=headers)
            
            if response.status_code == 200:
                data = response.json()
                risks = data.get("risks", [])
                
                # Find System Uptime risks
                system_uptime_risks = []
                for risk in risks:
                    if "System Uptime" in risk.get("title", ""):
                        system_uptime_risks.append(risk)
                
                print(f"📊 Found {len(system_uptime_risks)} System Uptime risks in heatmap endpoint")
                
                # Analyze all risks to understand the pattern
                inherent_risks = [r for r in risks if r.get("type") == "inherent"]
                residual_risks = [r for r in risks if r.get("type") == "residual"]
                
                print(f"📊 Total heatmap risks: {len(risks)} (Inherent: {len(inherent_risks)}, Residual: {len(residual_risks)})")
                
                for i, risk in enumerate(system_uptime_risks):
                    print(f"\n  Risk {i+1} (Heatmap Endpoint):")
                    print(f"    ID: {risk.get('id')}")
                    print(f"    Title: {risk.get('title')}")
                    print(f"    Type: {risk.get('type')}")
                    print(f"    Likelihood: {risk.get('likelihood')}")
                    print(f"    Impact: {risk.get('impact')}")
                    print(f"    Raw Impact: {risk.get('raw_impact')}")
                    print(f"    Score: {risk.get('score')}")
                    print(f"    Original ID: {risk.get('original_id')}")
                    
                    # Check priority appetite status
                    priority_status = risk.get("priority_appetite_status", {})
                    if priority_status:
                        print(f"    Priority Status: {priority_status.get('level')} (KRI: {priority_status.get('kri_based', False)})")
                        print(f"    Color: {priority_status.get('color_rgb')}")
                
                # Check if there should be an inherent risk too
                print(f"\n🔍 CHECKING FOR MISSING INHERENT RISK...")
                system_uptime_inherent = [r for r in system_uptime_risks if r.get("type") == "inherent"]
                system_uptime_residual = [r for r in system_uptime_risks if r.get("type") == "residual"]
                
                print(f"  System Uptime Inherent: {len(system_uptime_inherent)}")
                print(f"  System Uptime Residual: {len(system_uptime_residual)}")
                
                if len(system_uptime_residual) > 0 and len(system_uptime_inherent) == 0:
                    print(f"  ⚠️ POTENTIAL ISSUE: Found residual but no inherent System Uptime risk")
                    print(f"  This could indicate the inherent risk is being filtered out or not generated")
                
                return system_uptime_risks
            else:
                print(f"❌ Failed to get heatmap: {response.status_code}")
                return []
                
        except Exception as e:
            print(f"❌ Exception in analyze_heatmap_endpoint: {str(e)}")
            return []
    
    def simulate_duplication_scenarios(self):
        """Simulate potential duplication scenarios"""
        print(f"\n🔍 SIMULATING POTENTIAL DUPLICATION SCENARIOS...")
        
        # Test different boundary conditions that might cause duplication
        test_scenarios = [
            {
                "name": "Exact 100% likelihood boundary",
                "likelihood": 100.0,
                "impact": 1.0,
                "description": "Risk exactly on 100% likelihood boundary"
            },
            {
                "name": "Just under 100% likelihood",
                "likelihood": 99.99,
                "impact": 1.0,
                "description": "Risk just under 100% likelihood boundary"
            },
            {
                "name": "Exact impact boundary",
                "likelihood": 100.0,
                "impact": 1.0,
                "description": "Risk exactly on impact=1 boundary"
            },
            {
                "name": "Just over impact boundary",
                "likelihood": 100.0,
                "impact": 1.001,
                "description": "Risk just over impact=1 boundary"
            }
        ]
        
        for scenario in test_scenarios:
            print(f"\n  Scenario: {scenario['name']}")
            print(f"    Likelihood: {scenario['likelihood']}%")
            print(f"    Impact: {scenario['impact']}")
            
            # Simulate frontend grid logic
            likelihood = scenario['likelihood']
            impact = scenario['impact']
            
            # Determine grid position
            likelihood_col = 5 if likelihood == 100.0 else min(5, max(1, int(likelihood / 20) + 1))
            impact_row = max(1, min(5, int(impact)))
            
            print(f"    Grid Position: ({likelihood_col}, {impact_row})")
            
            # Check for potential boundary issues
            boundary_issues = []
            
            if likelihood == 100.0:
                boundary_issues.append("Likelihood exactly at 100% boundary")
            if abs(impact - 1.0) < 0.01:
                boundary_issues.append("Impact very close to 1.0 boundary")
            
            if boundary_issues:
                print(f"    ⚠️ Boundary Issues: {', '.join(boundary_issues)}")
            else:
                print(f"    ✅ No boundary issues")
    
    def check_kri_configuration(self):
        """Check KRI configuration for System Uptime"""
        print(f"\n🔍 CHECKING KRI CONFIGURATION FOR SYSTEM UPTIME...")
        
        headers = {"Authorization": f"Bearer {self.token}"}
        
        try:
            # Check operational KRIs
            response = requests.get(f"{BASE_URL}/kris/by-category/operational", headers=headers)
            
            if response.status_code == 200:
                data = response.json()
                kris = data.get("kris", [])
                
                # Find System Uptime KRI
                system_uptime_kri = None
                for kri in kris:
                    if "System Uptime" in kri.get("name", ""):
                        system_uptime_kri = kri
                        break
                
                if system_uptime_kri:
                    print(f"📊 Found System Uptime KRI:")
                    print(f"    ID: {system_uptime_kri.get('id')}")
                    print(f"    Name: {system_uptime_kri.get('name')}")
                    print(f"    Logic: {system_uptime_kri.get('logic')}")
                    print(f"    Reference: {system_uptime_kri.get('reference')}")
                    print(f"    In Tolerance: {system_uptime_kri.get('in_tolerance')}")
                    print(f"    Out of Tolerance: {system_uptime_kri.get('out_of_tolerance')}")
                    print(f"    Unit: {system_uptime_kri.get('unit')}")
                    
                    # Calculate medians for 6-level classification
                    ref = system_uptime_kri.get('reference', 0)
                    in_tol = system_uptime_kri.get('in_tolerance', 0)
                    out_tol = system_uptime_kri.get('out_of_tolerance', 0)
                    
                    if system_uptime_kri.get('logic') == 'descending':
                        median1 = (ref + in_tol) / 2
                        median2 = (in_tol + out_tol) / 2
                        
                        print(f"    Calculated Medians (Descending):")
                        print(f"      Median 1 (Ref-InTol): {median1}")
                        print(f"      Median 2 (InTol-OutTol): {median2}")
                        
                        # Test classification for 99.5% (current value)
                        test_value = 99.5
                        print(f"    Classification for {test_value}%:")
                        
                        if test_value >= ref:
                            level = "very_low"
                        elif test_value > median1:
                            level = "low"
                        elif test_value > in_tol:
                            level = "medium"
                        elif test_value > median2:
                            level = "high"
                        elif test_value > out_tol:
                            level = "very_high"
                        else:
                            level = "critical"
                        
                        print(f"      Expected Level: {level}")
                    
                    return system_uptime_kri
                else:
                    print(f"❌ System Uptime KRI not found in operational category")
                    return None
            else:
                print(f"❌ Failed to get operational KRIs: {response.status_code}")
                return None
                
        except Exception as e:
            print(f"❌ Exception in check_kri_configuration: {str(e)}")
            return None
    
    def run_deep_analysis(self):
        """Run complete deep analysis"""
        print("🚀 Starting System Uptime Deep Analysis")
        print(f"Backend URL: {BASE_URL}")
        print("="*80)
        
        if not self.authenticate():
            print("❌ Cannot proceed without authentication")
            return False
        
        # Analyze all endpoints
        main_risks = self.analyze_all_risks_endpoint()
        appetite_risks = self.analyze_risks_with_appetite_status()
        heatmap_risks = self.analyze_heatmap_endpoint()
        
        # Check KRI configuration
        kri_config = self.check_kri_configuration()
        
        # Simulate duplication scenarios
        self.simulate_duplication_scenarios()
        
        # Summary analysis
        print(f"\n🔍 SUMMARY ANALYSIS:")
        print(f"  Main Risks Endpoint: {len(main_risks)} System Uptime risks")
        print(f"  Appetite Status Endpoint: {len(appetite_risks)} System Uptime risks")
        print(f"  Heatmap Endpoint: {len(heatmap_risks)} System Uptime risks")
        
        # Check for inconsistencies
        if len(main_risks) != len(appetite_risks):
            print(f"  ⚠️ INCONSISTENCY: Different counts between main risks and appetite status")
        
        if len(main_risks) > 0 and len(heatmap_risks) == 0:
            print(f"  ⚠️ POTENTIAL ISSUE: Risks exist but not showing in heatmap")
        elif len(main_risks) == 0 and len(heatmap_risks) > 0:
            print(f"  ⚠️ POTENTIAL ISSUE: Heatmap shows risks that don't exist in main endpoint")
        
        # Check for the specific duplication issue
        if len(heatmap_risks) > 1:
            print(f"  ❌ DUPLICATION CONFIRMED: {len(heatmap_risks)} System Uptime risks in heatmap")
        else:
            print(f"  ✅ NO CURRENT DUPLICATION: Only {len(heatmap_risks)} System Uptime risk in heatmap")
        
        # Provide specific recommendations
        print(f"\n🔍 SPECIFIC FINDINGS AND RECOMMENDATIONS:")
        
        if len(heatmap_risks) == 1:
            risk = heatmap_risks[0]
            if risk.get('type') == 'residual' and risk.get('likelihood') == 100.0:
                print(f"1. BOUNDARY ISSUE CONFIRMED: System Uptime risk has 100% likelihood (exact boundary)")
                print(f"2. IMPACT PRECISION ISSUE: Impact value {risk.get('impact')} has high precision")
                print(f"3. POTENTIAL CAUSE: Frontend grid logic may have inclusive/exclusive boundary conflicts")
                print(f"4. RECOMMENDATION: Check frontend code for boundary condition handling at 100% likelihood")
                print(f"5. RECOMMENDATION: Review impact normalization logic for precision issues")
        
        if len(main_risks) > 0:
            main_risk = main_risks[0]
            if main_risk.get('residual_likelihood') and main_risk.get('likelihood'):
                print(f"6. INHERENT VS RESIDUAL: Risk has both inherent and residual values")
                print(f"   - Inherent: {main_risk.get('likelihood')}% likelihood, {main_risk.get('impact')} impact")
                print(f"   - Residual: {main_risk.get('residual_likelihood')}% likelihood, {main_risk.get('residual_impact')} impact")
                print(f"7. RECOMMENDATION: Verify frontend toggle logic for 'Both' mode display")
        
        return True

if __name__ == "__main__":
    test = SystemUptimeDeepAnalysis()
    success = test.run_deep_analysis()
    
    if success:
        print(f"\n✅ Deep analysis completed successfully")
    else:
        print(f"\n❌ Deep analysis encountered issues")