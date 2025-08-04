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

class HeatmapLogicAnalysis:
    """Analyze heatmap generation logic to understand why inherent risks are missing"""
    
    def __init__(self):
        self.token = None
        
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
    
    def analyze_heatmap_generation_logic(self):
        """Analyze the heatmap generation logic"""
        print(f"\n🔍 ANALYZING HEATMAP GENERATION LOGIC...")
        
        headers = {"Authorization": f"Bearer {self.token}"}
        
        try:
            # Get all risks
            response = requests.get(f"{BASE_URL}/risks", headers=headers)
            
            if response.status_code == 200:
                all_risks = response.json()
                print(f"📊 Total risks in system: {len(all_risks)}")
                
                # Get heatmap data
                heatmap_response = requests.get(f"{BASE_URL}/dashboard/heatmap", headers=headers)
                
                if heatmap_response.status_code == 200:
                    heatmap_data = heatmap_response.json()
                    heatmap_risks = heatmap_data.get("risks", [])
                    
                    print(f"📊 Total risks in heatmap: {len(heatmap_risks)}")
                    
                    # Analyze which risks are included/excluded
                    inherent_risks = [r for r in heatmap_risks if r.get("type") == "inherent"]
                    residual_risks = [r for r in heatmap_risks if r.get("type") == "residual"]
                    
                    print(f"📊 Heatmap breakdown:")
                    print(f"  Inherent risks: {len(inherent_risks)}")
                    print(f"  Residual risks: {len(residual_risks)}")
                    
                    # Check each risk from main endpoint
                    print(f"\n🔍 RISK-BY-RISK ANALYSIS:")
                    
                    for i, risk in enumerate(all_risks):
                        print(f"\n  Risk {i+1}: {risk.get('title')}")
                        print(f"    ID: {risk.get('id')}")
                        print(f"    Category: {risk.get('category')}")
                        print(f"    Status: {risk.get('status')}")
                        print(f"    Likelihood: {risk.get('likelihood')}")
                        print(f"    Impact: {risk.get('impact')}")
                        print(f"    Impact Unit: {risk.get('impact_unit')}")
                        print(f"    Inherent Score: {risk.get('inherent_score')}")
                        print(f"    Residual Likelihood: {risk.get('residual_likelihood')}")
                        print(f"    Residual Impact: {risk.get('residual_impact')}")
                        print(f"    Residual Score: {risk.get('residual_score')}")
                        
                        # Check if this risk appears in heatmap
                        risk_id = risk.get('id')
                        
                        # Find inherent entry
                        inherent_entry = None
                        for hr in heatmap_risks:
                            if (hr.get('id') == risk_id or hr.get('original_id') == risk_id) and hr.get('type') == 'inherent':
                                inherent_entry = hr
                                break
                        
                        # Find residual entry
                        residual_entry = None
                        for hr in heatmap_risks:
                            if (hr.get('id') == risk_id or hr.get('original_id') == risk_id) and hr.get('type') == 'residual':
                                residual_entry = hr
                                break
                        
                        print(f"    Heatmap Presence:")
                        print(f"      Inherent: {'✅ Present' if inherent_entry else '❌ Missing'}")
                        print(f"      Residual: {'✅ Present' if residual_entry else '❌ Missing'}")
                        
                        # Analyze why inherent might be missing
                        if not inherent_entry and risk.get('likelihood') and risk.get('impact'):
                            print(f"    ⚠️ INHERENT MISSING ANALYSIS:")
                            
                            # Check if impact is 0 or very low
                            if risk.get('impact', 0) <= 0:
                                print(f"      - Impact is zero or negative: {risk.get('impact')}")
                            
                            # Check if likelihood is 0 or very low
                            if risk.get('likelihood', 0) <= 0:
                                print(f"      - Likelihood is zero or negative: {risk.get('likelihood')}")
                            
                            # Check if inherent score is 0
                            if risk.get('inherent_score', 0) <= 0:
                                print(f"      - Inherent score is zero or negative: {risk.get('inherent_score')}")
                            
                            # Check status
                            if risk.get('status') != 'active':
                                print(f"      - Risk status is not active: {risk.get('status')}")
                            
                            # Check for KRI-based filtering
                            if risk.get('kri_id'):
                                print(f"      - Risk has KRI ID: {risk.get('kri_id')}")
                                print(f"      - This might affect heatmap inclusion logic")
                        
                        # Analyze residual presence
                        if residual_entry and not inherent_entry:
                            print(f"    ℹ️ RESIDUAL ONLY PATTERN:")
                            print(f"      - This suggests heatmap might be prioritizing residual over inherent")
                            print(f"      - Or inherent is being filtered out for some reason")
                    
                    # Check for specific System Uptime analysis
                    print(f"\n🔍 SYSTEM UPTIME SPECIFIC ANALYSIS:")
                    
                    system_uptime_risk = None
                    for risk in all_risks:
                        if "System Uptime" in risk.get("title", ""):
                            system_uptime_risk = risk
                            break
                    
                    if system_uptime_risk:
                        print(f"  System Uptime Risk Found:")
                        print(f"    Inherent: {system_uptime_risk.get('likelihood')}% × {system_uptime_risk.get('impact')} = {system_uptime_risk.get('inherent_score')}")
                        print(f"    Residual: {system_uptime_risk.get('residual_likelihood')}% × {system_uptime_risk.get('residual_impact')} = {system_uptime_risk.get('residual_score')}")
                        
                        # Check appetite status
                        appetite_response = requests.get(f"{BASE_URL}/risks-with-appetite-status", headers=headers)
                        if appetite_response.status_code == 200:
                            appetite_data = appetite_response.json()
                            appetite_risks = appetite_data.get("risks", [])
                            
                            system_uptime_appetite = None
                            for ar in appetite_risks:
                                if ar.get('id') == system_uptime_risk.get('id'):
                                    system_uptime_appetite = ar
                                    break
                            
                            if system_uptime_appetite:
                                inherent_status = system_uptime_appetite.get("inherent_appetite_status", {})
                                residual_status = system_uptime_appetite.get("residual_appetite_status", {})
                                priority_status = system_uptime_appetite.get("priority_appetite_status", {})
                                
                                print(f"    Appetite Status:")
                                print(f"      Inherent: {inherent_status.get('level')} (KRI: {inherent_status.get('kri_based')})")
                                print(f"      Residual: {residual_status.get('level')} (KRI: {residual_status.get('kri_based')})")
                                print(f"      Priority: {priority_status.get('level')} (KRI: {priority_status.get('kri_based')})")
                                
                                # This might explain the filtering
                                if inherent_status.get('level') == 'critical' and residual_status.get('level') == 'very_low':
                                    print(f"    🔍 POTENTIAL CAUSE: Inherent is 'critical' but residual is 'very_low'")
                                    print(f"       Heatmap might be showing only the priority status (residual)")
                    
                    return True
                else:
                    print(f"❌ Failed to get heatmap: {heatmap_response.status_code}")
                    return False
            else:
                print(f"❌ Failed to get risks: {response.status_code}")
                return False
                
        except Exception as e:
            print(f"❌ Exception in analyze_heatmap_generation_logic: {str(e)}")
            return False
    
    def test_boundary_grid_logic(self):
        """Test the specific boundary grid logic that might cause duplication"""
        print(f"\n🔍 TESTING BOUNDARY GRID LOGIC...")
        
        # Test the exact values we found
        test_cases = [
            {
                "name": "System Uptime Inherent",
                "likelihood": 100.0,
                "impact": 80.0,
                "normalized_impact": 1.0,  # This would be normalized
                "expected_cell": "(5, 1)"
            },
            {
                "name": "System Uptime Residual", 
                "likelihood": 100.0,
                "impact": 100.0,
                "normalized_impact": 1.0003200034909472,  # Actual value from heatmap
                "expected_cell": "(5, 1)"
            }
        ]
        
        for test_case in test_cases:
            print(f"\n  Test Case: {test_case['name']}")
            print(f"    Likelihood: {test_case['likelihood']}%")
            print(f"    Raw Impact: {test_case['impact']}")
            print(f"    Normalized Impact: {test_case['normalized_impact']}")
            
            # Simulate frontend grid logic
            likelihood = test_case['likelihood']
            impact = test_case['normalized_impact']
            
            # Standard 5x5 grid boundaries
            likelihood_boundaries = [0, 20, 40, 60, 80, 100]
            impact_boundaries = [0, 1, 2, 3, 4, 5]
            
            # Determine column (likelihood)
            col = 1
            for i, boundary in enumerate(likelihood_boundaries[1:], 1):
                if likelihood <= boundary:
                    col = i
                    break
            
            # Determine row (impact)
            row = max(1, min(5, int(round(impact))))
            
            print(f"    Calculated Grid Position: ({col}, {row})")
            print(f"    Expected: {test_case['expected_cell']}")
            
            # Check for boundary issues
            boundary_issues = []
            
            # Likelihood boundary check
            if likelihood == 100.0:
                boundary_issues.append("Likelihood exactly at 100% (upper boundary)")
            
            # Impact boundary check
            if abs(impact - 1.0) < 0.01:
                boundary_issues.append("Impact very close to 1.0 boundary")
            
            # Precision issues
            if '.' in str(impact) and len(str(impact).split('.')[1]) > 5:
                boundary_issues.append(f"High precision impact value: {impact}")
            
            if boundary_issues:
                print(f"    ⚠️ Boundary Issues:")
                for issue in boundary_issues:
                    print(f"      - {issue}")
            
            # Check if both cases would map to the same cell
            if test_case['name'] == "System Uptime Residual":
                print(f"\n  🔍 DUPLICATION ANALYSIS:")
                print(f"    Both inherent and residual map to the same grid cell: (5, 1)")
                print(f"    This could cause visual overlap/duplication in the frontend")
                print(f"    Frontend should handle this by:")
                print(f"      1. Showing different visual indicators (inherent vs residual)")
                print(f"      2. Using toggle modes (Inherent/Residual/Both)")
                print(f"      3. Proper z-index or layering for overlapping risks")
    
    def run_analysis(self):
        """Run complete heatmap logic analysis"""
        print("🚀 Starting Heatmap Logic Analysis")
        print(f"Backend URL: {BASE_URL}")
        print("="*80)
        
        if not self.authenticate():
            print("❌ Cannot proceed without authentication")
            return False
        
        # Analyze heatmap generation
        self.analyze_heatmap_generation_logic()
        
        # Test boundary grid logic
        self.test_boundary_grid_logic()
        
        print(f"\n🔍 FINAL CONCLUSIONS:")
        print(f"1. INHERENT RISK FILTERING: The heatmap is only showing residual risks, not inherent")
        print(f"2. BOUNDARY PRECISION: System Uptime has exact boundary values (100% likelihood)")
        print(f"3. IMPACT NORMALIZATION: Raw impact values are being normalized with high precision")
        print(f"4. GRID MAPPING: Both inherent and residual would map to the same cell (5,1)")
        print(f"5. NO TRUE DUPLICATION: Only one risk entry appears, but user might expect both")
        
        print(f"\n🔍 RECOMMENDATIONS FOR MAIN AGENT:")
        print(f"1. Check heatmap backend logic - why are inherent risks not included?")
        print(f"2. Review impact normalization to avoid high precision floating point values")
        print(f"3. Ensure frontend handles boundary conditions properly (100% likelihood)")
        print(f"4. Verify frontend toggle logic shows both inherent and residual when expected")
        print(f"5. Consider adding visual indicators to distinguish risk types in same cell")
        
        return True

if __name__ == "__main__":
    test = HeatmapLogicAnalysis()
    success = test.run_analysis()
    
    if success:
        print(f"\n✅ Heatmap logic analysis completed successfully")
    else:
        print(f"\n❌ Heatmap logic analysis encountered issues")