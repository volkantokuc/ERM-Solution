import requests
import json
import time
from datetime import datetime, timedelta
import logging
from collections import Counter

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Base URL from frontend/.env
BASE_URL = "https://d6b9f6b2-42cd-4353-8bf6-2b56e9ffaafc.preview.emergentagent.com/api"

class ReviewHeatMapInvestigation:
    """
    Investigation suite for Heat Map Duplication Issue as requested in review:
    
    1. Check Heat Map Data: Get the /api/dashboard/heatmap endpoint data and look for duplicate risk entries
    2. Search for System Uptime Risk: Specifically look for "System Uptime" risks and check if there are duplicates with the same ID
    3. Verify Risk Database: Check if there are multiple "System Uptime" risks in the database or if one risk is being duplicated in processing
    4. Analyze Heat Map Logic: Look for any risks that appear multiple times in the heat map response
    5. Check Risk IDs: Ensure each risk has a unique ID and verify no risk appears twice with different likelihood/impact values
    """
    
    def __init__(self):
        self.passed = 0
        self.failed = 0
        self.errors = []
        self.token = None
        self.findings = []
        
    def assert_test(self, condition, test_name, error_msg=""):
        if condition:
            print(f"✅ {test_name}")
            self.passed += 1
        else:
            print(f"❌ {test_name}: {error_msg}")
            self.failed += 1
            self.errors.append(f"{test_name}: {error_msg}")
            
    def add_finding(self, finding):
        """Add investigation finding"""
        self.findings.append(finding)
        print(f"🔍 FINDING: {finding}")
            
    def print_summary(self):
        total = self.passed + self.failed
        print(f"\n{'='*80}")
        print(f"HEAT MAP DUPLICATION INVESTIGATION SUMMARY: {self.passed}/{total} tests passed")
        
        print(f"\n📋 INVESTIGATION FINDINGS:")
        for i, finding in enumerate(self.findings, 1):
            print(f"  {i}. {finding}")
        
        if self.failed > 0:
            print(f"\nFAILED TESTS:")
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
    
    def check_heatmap_data(self):
        """1. Check Heat Map Data: Get the /api/dashboard/heatmap endpoint data and look for duplicate risk entries"""
        print(f"\n🔍 INVESTIGATION 1: Checking Heat Map Data for Duplicates...")
        
        headers = {"Authorization": f"Bearer {self.token}"}
        
        try:
            response = requests.get(f"{BASE_URL}/dashboard/heatmap", headers=headers)
            
            self.assert_test(
                response.status_code == 200,
                "Heat map endpoint accessible",
                f"Got {response.status_code}: {response.text}"
            )
            
            if response.status_code == 200:
                data = response.json()
                risks = data.get("risks", [])
                
                total_entries = len(risks)
                self.add_finding(f"Total heat map entries: {total_entries}")
                
                # Check for duplicate risk IDs
                risk_ids = [risk.get("id") for risk in risks if risk.get("id")]
                risk_id_counts = Counter(risk_ids)
                
                duplicates = {risk_id: count for risk_id, count in risk_id_counts.items() if count > 1}
                
                if duplicates:
                    self.add_finding(f"DUPLICATE RISK IDs FOUND: {len(duplicates)} risks appear multiple times")
                    for risk_id, count in duplicates.items():
                        self.add_finding(f"  - Risk ID '{risk_id}' appears {count} times")
                        
                        # Find all instances of this duplicate risk
                        duplicate_instances = [risk for risk in risks if risk.get("id") == risk_id]
                        for i, instance in enumerate(duplicate_instances):
                            self.add_finding(f"    Instance {i+1}: likelihood={instance.get('likelihood')}, impact={instance.get('impact')}, score={instance.get('score')}, type={instance.get('type')}")
                    
                    self.assert_test(False, "No duplicate risk IDs in heat map", f"Found {len(duplicates)} duplicate IDs")
                else:
                    self.add_finding("No duplicate risk IDs found in heat map")
                    self.assert_test(True, "No duplicate risk IDs in heat map")
                
                # Check for risks with same title but different IDs
                risk_titles = [risk.get("title") for risk in risks if risk.get("title")]
                title_counts = Counter(risk_titles)
                
                duplicate_titles = {title: count for title, count in title_counts.items() if count > 1}
                
                if duplicate_titles:
                    self.add_finding(f"DUPLICATE RISK TITLES FOUND: {len(duplicate_titles)} titles appear multiple times")
                    for title, count in duplicate_titles.items():
                        self.add_finding(f"  - Title '{title}' appears {count} times")
                        
                        # Find all instances with this title
                        title_instances = [risk for risk in risks if risk.get("title") == title]
                        for i, instance in enumerate(title_instances):
                            self.add_finding(f"    Instance {i+1}: ID={instance.get('id')}, likelihood={instance.get('likelihood')}, impact={instance.get('impact')}, type={instance.get('type')}")
                    
                    self.assert_test(False, "No duplicate risk titles in heat map", f"Found {len(duplicate_titles)} duplicate titles")
                else:
                    self.add_finding("No duplicate risk titles found in heat map")
                    self.assert_test(True, "No duplicate risk titles in heat map")
                
                # Check inherent vs residual risk distribution
                inherent_risks = [r for r in risks if r.get("type") == "inherent"]
                residual_risks = [r for r in risks if r.get("type") == "residual"]
                
                self.add_finding(f"Risk type distribution: {len(inherent_risks)} inherent, {len(residual_risks)} residual")
                
                return risks
                
        except Exception as e:
            self.assert_test(False, "Heat map data investigation", f"Exception: {str(e)}")
            return []
    
    def search_system_uptime_risks(self, heatmap_risks):
        """2. Search for System Uptime Risk: Specifically look for "System Uptime" risks and check if there are duplicates with the same ID"""
        print(f"\n🔍 INVESTIGATION 2: Searching for System Uptime Risks...")
        
        # Search in heat map data
        system_uptime_risks = []
        for risk in heatmap_risks:
            title = risk.get("title", "").lower()
            if "system uptime" in title or "uptime" in title:
                system_uptime_risks.append(risk)
        
        if system_uptime_risks:
            self.add_finding(f"Found {len(system_uptime_risks)} 'System Uptime' related risks in heat map")
            
            # Check for duplicates among System Uptime risks
            uptime_ids = [risk.get("id") for risk in system_uptime_risks]
            uptime_id_counts = Counter(uptime_ids)
            
            uptime_duplicates = {risk_id: count for risk_id, count in uptime_id_counts.items() if count > 1}
            
            if uptime_duplicates:
                self.add_finding(f"SYSTEM UPTIME DUPLICATES FOUND: {len(uptime_duplicates)} System Uptime risks have duplicate IDs")
                for risk_id, count in uptime_duplicates.items():
                    self.add_finding(f"  - System Uptime Risk ID '{risk_id}' appears {count} times")
                    
                    # Show details of each duplicate
                    duplicate_instances = [risk for risk in system_uptime_risks if risk.get("id") == risk_id]
                    for i, instance in enumerate(duplicate_instances):
                        self.add_finding(f"    Instance {i+1}: likelihood={instance.get('likelihood')}, impact={instance.get('impact')}, score={instance.get('score')}, type={instance.get('type')}")
                
                self.assert_test(False, "No duplicate System Uptime risk IDs", f"Found {len(uptime_duplicates)} duplicates")
            else:
                self.add_finding("No duplicate System Uptime risk IDs found in heat map")
                self.assert_test(True, "No duplicate System Uptime risk IDs")
            
            # Show all System Uptime risks found
            for i, risk in enumerate(system_uptime_risks):
                self.add_finding(f"System Uptime Risk {i+1}: ID={risk.get('id')}, title='{risk.get('title')}', likelihood={risk.get('likelihood')}, impact={risk.get('impact')}, score={risk.get('score')}, type={risk.get('type')}")
        else:
            self.add_finding("No 'System Uptime' related risks found in heat map")
            self.assert_test(True, "System Uptime risk search completed")
        
        return system_uptime_risks
    
    def verify_risk_database(self):
        """3. Verify Risk Database: Check if there are multiple "System Uptime" risks in the database or if one risk is being duplicated in processing"""
        print(f"\n🔍 INVESTIGATION 3: Verifying Risk Database for System Uptime Risks...")
        
        headers = {"Authorization": f"Bearer {self.token}"}
        
        try:
            # Get all risks from database
            response = requests.get(f"{BASE_URL}/risks", headers=headers)
            
            self.assert_test(
                response.status_code == 200,
                "Risk database endpoint accessible",
                f"Got {response.status_code}: {response.text}"
            )
            
            if response.status_code == 200:
                data = response.json()
                # Handle both possible response formats
                if isinstance(data, list):
                    all_risks = data
                else:
                    all_risks = data.get("risks", [])
                
                self.add_finding(f"Total risks in database: {len(all_risks)}")
                
                # Search for System Uptime risks in database
                db_system_uptime_risks = []
                for risk in all_risks:
                    if isinstance(risk, dict):
                        title = risk.get("title", "").lower()
                        if "system uptime" in title or "uptime" in title:
                            db_system_uptime_risks.append(risk)
                
                if db_system_uptime_risks:
                    self.add_finding(f"Found {len(db_system_uptime_risks)} 'System Uptime' related risks in database")
                    
                    # Check for duplicate IDs in database
                    db_uptime_ids = [risk.get("id") for risk in db_system_uptime_risks]
                    db_uptime_id_counts = Counter(db_uptime_ids)
                    
                    db_uptime_duplicates = {risk_id: count for risk_id, count in db_uptime_id_counts.items() if count > 1}
                    
                    if db_uptime_duplicates:
                        self.add_finding(f"DATABASE DUPLICATES FOUND: {len(db_uptime_duplicates)} System Uptime risks have duplicate IDs in database")
                        for risk_id, count in db_uptime_duplicates.items():
                            self.add_finding(f"  - Database System Uptime Risk ID '{risk_id}' appears {count} times")
                        
                        self.assert_test(False, "No duplicate System Uptime risk IDs in database", f"Found {len(db_uptime_duplicates)} duplicates")
                    else:
                        self.add_finding("No duplicate System Uptime risk IDs found in database")
                        self.assert_test(True, "No duplicate System Uptime risk IDs in database")
                    
                    # Show all System Uptime risks from database
                    for i, risk in enumerate(db_system_uptime_risks):
                        self.add_finding(f"DB System Uptime Risk {i+1}: ID={risk.get('id')}, title='{risk.get('title')}', likelihood={risk.get('likelihood')}, impact={risk.get('impact')}, inherent_score={risk.get('inherent_score')}, residual_score={risk.get('residual_score')}")
                        
                        # Check if this risk has both inherent and residual values
                        has_residual = risk.get('residual_likelihood') is not None and risk.get('residual_impact') is not None
                        self.add_finding(f"  - Has residual values: {has_residual}")
                        if has_residual:
                            self.add_finding(f"  - Residual: likelihood={risk.get('residual_likelihood')}, impact={risk.get('residual_impact')}, score={risk.get('residual_score')}")
                else:
                    self.add_finding("No 'System Uptime' related risks found in database")
                    self.assert_test(True, "System Uptime database search completed")
                
                return db_system_uptime_risks
                
        except Exception as e:
            self.assert_test(False, "Risk database verification", f"Exception: {str(e)}")
            return []
    
    def analyze_heatmap_logic(self, heatmap_risks):
        """4. Analyze Heat Map Logic: Look for any risks that appear multiple times in the heat map response"""
        print(f"\n🔍 INVESTIGATION 4: Analyzing Heat Map Logic for Multiple Appearances...")
        
        # Group risks by original ID (for residual risks) or by ID (for inherent risks)
        risk_groups = {}
        
        for risk in heatmap_risks:
            # For residual risks, use original_id; for inherent risks, use id
            if risk.get("type") == "residual" and risk.get("original_id"):
                group_key = risk.get("original_id")
            else:
                group_key = risk.get("id")
            
            if group_key not in risk_groups:
                risk_groups[group_key] = []
            risk_groups[group_key].append(risk)
        
        self.add_finding(f"Heat map contains {len(risk_groups)} unique risk groups")
        
        # Check for risks appearing more than expected (should be max 2: inherent + residual)
        multiple_appearances = {}
        for group_key, risks in risk_groups.items():
            if len(risks) > 2:
                multiple_appearances[group_key] = risks
        
        if multiple_appearances:
            self.add_finding(f"MULTIPLE APPEARANCES FOUND: {len(multiple_appearances)} risks appear more than twice")
            for group_key, risks in multiple_appearances.items():
                self.add_finding(f"  - Risk group '{group_key}' appears {len(risks)} times:")
                for i, risk in enumerate(risks):
                    self.add_finding(f"    Appearance {i+1}: ID={risk.get('id')}, type={risk.get('type')}, likelihood={risk.get('likelihood')}, impact={risk.get('impact')}, score={risk.get('score')}")
            
            self.assert_test(False, "No risks appear more than twice", f"Found {len(multiple_appearances)} over-appearing risks")
        else:
            self.add_finding("No risks appear more than twice in heat map (normal for inherent + residual)")
            self.assert_test(True, "No risks appear more than twice")
        
        # Check for risks with same ID but different values
        same_id_different_values = {}
        for risk in heatmap_risks:
            risk_id = risk.get("id")
            if risk_id:
                if risk_id not in same_id_different_values:
                    same_id_different_values[risk_id] = []
                same_id_different_values[risk_id].append(risk)
        
        problematic_risks = {}
        for risk_id, instances in same_id_different_values.items():
            if len(instances) > 1:
                # Check if they have different likelihood/impact values
                likelihoods = set(instance.get('likelihood') for instance in instances)
                impacts = set(instance.get('impact') for instance in instances)
                scores = set(instance.get('score') for instance in instances)
                
                if len(likelihoods) > 1 or len(impacts) > 1 or len(scores) > 1:
                    problematic_risks[risk_id] = instances
        
        if problematic_risks:
            self.add_finding(f"SAME ID DIFFERENT VALUES FOUND: {len(problematic_risks)} risks have same ID but different likelihood/impact/score values")
            for risk_id, instances in problematic_risks.items():
                self.add_finding(f"  - Risk ID '{risk_id}' has {len(instances)} instances with different values:")
                for i, instance in enumerate(instances):
                    self.add_finding(f"    Instance {i+1}: likelihood={instance.get('likelihood')}, impact={instance.get('impact')}, score={instance.get('score')}, type={instance.get('type')}")
            
            self.assert_test(False, "No risks with same ID but different values", f"Found {len(problematic_risks)} problematic risks")
        else:
            self.add_finding("No risks found with same ID but different likelihood/impact/score values")
            self.assert_test(True, "No risks with same ID but different values")
        
        return multiple_appearances, problematic_risks
    
    def check_risk_ids_uniqueness(self, heatmap_risks):
        """5. Check Risk IDs: Ensure each risk has a unique ID and verify no risk appears twice with different likelihood/impact values"""
        print(f"\n🔍 INVESTIGATION 5: Checking Risk ID Uniqueness and Value Consistency...")
        
        # Check for missing IDs
        risks_without_ids = [risk for risk in heatmap_risks if not risk.get("id")]
        if risks_without_ids:
            self.add_finding(f"MISSING IDs FOUND: {len(risks_without_ids)} risks have no ID")
            self.assert_test(False, "All risks have IDs", f"{len(risks_without_ids)} risks missing IDs")
        else:
            self.add_finding("All risks have IDs")
            self.assert_test(True, "All risks have IDs")
        
        # Check for empty or null IDs
        risks_with_empty_ids = [risk for risk in heatmap_risks if risk.get("id") in [None, "", "null"]]
        if risks_with_empty_ids:
            self.add_finding(f"EMPTY IDs FOUND: {len(risks_with_empty_ids)} risks have empty/null IDs")
            self.assert_test(False, "No empty or null IDs", f"{len(risks_with_empty_ids)} empty IDs")
        else:
            self.add_finding("No empty or null IDs found")
            self.assert_test(True, "No empty or null IDs")
        
        # Check ID format consistency
        risk_ids = [risk.get("id") for risk in heatmap_risks if risk.get("id")]
        
        # Check for UUID format (should be 36 characters with hyphens)
        uuid_format_ids = [rid for rid in risk_ids if len(rid) == 36 and rid.count('-') == 4]
        non_uuid_format_ids = [rid for rid in risk_ids if rid not in uuid_format_ids]
        
        self.add_finding(f"ID format analysis: {len(uuid_format_ids)} UUID format, {len(non_uuid_format_ids)} non-UUID format")
        
        if non_uuid_format_ids:
            self.add_finding(f"Non-UUID format IDs found: {non_uuid_format_ids[:5]}{'...' if len(non_uuid_format_ids) > 5 else ''}")
            self.assert_test(False, "All IDs follow UUID format", f"{len(non_uuid_format_ids)} non-UUID IDs")
        else:
            self.assert_test(True, "All IDs follow UUID format")
        
        # Check for residual risk ID patterns
        residual_risks = [risk for risk in heatmap_risks if risk.get("type") == "residual"]
        residual_id_patterns = {}
        
        for risk in residual_risks:
            risk_id = risk.get("id", "")
            original_id = risk.get("original_id", "")
            
            if risk_id.endswith("_residual"):
                base_id = risk_id[:-9]  # Remove "_residual"
                if base_id == original_id:
                    residual_id_patterns["correct_pattern"] = residual_id_patterns.get("correct_pattern", 0) + 1
                else:
                    residual_id_patterns["incorrect_pattern"] = residual_id_patterns.get("incorrect_pattern", 0) + 1
            else:
                residual_id_patterns["no_suffix"] = residual_id_patterns.get("no_suffix", 0) + 1
        
        if residual_id_patterns:
            self.add_finding(f"Residual risk ID patterns: {residual_id_patterns}")
        
        # Final uniqueness check
        unique_ids = set(risk_ids)
        if len(unique_ids) == len(risk_ids):
            self.add_finding(f"All {len(risk_ids)} risk IDs are unique")
            self.assert_test(True, "All risk IDs are unique")
        else:
            duplicate_count = len(risk_ids) - len(unique_ids)
            self.add_finding(f"ID UNIQUENESS ISSUE: {duplicate_count} duplicate IDs found among {len(risk_ids)} total IDs")
            self.assert_test(False, "All risk IDs are unique", f"{duplicate_count} duplicate IDs")
    
    def generate_final_report(self, heatmap_risks, system_uptime_risks, db_system_uptime_risks):
        """Generate final investigation report as requested in review"""
        print(f"\n{'='*80}")
        print(f"FINAL HEAT MAP DUPLICATION INVESTIGATION REPORT")
        print(f"As requested in review - Focus on System Uptime risk duplication")
        print(f"{'='*80}")
        
        # Summary statistics as requested
        print(f"📊 SUMMARY STATISTICS:")
        print(f"   - Total heat map entries: {len(heatmap_risks)}")
        print(f"   - System Uptime risks in heat map: {len(system_uptime_risks)}")
        print(f"   - System Uptime risks in database: {len(db_system_uptime_risks)}")
        
        # Any duplicate risk IDs found
        risk_ids = [risk.get("id") for risk in heatmap_risks if risk.get("id")]
        risk_id_counts = Counter(risk_ids)
        duplicates = {risk_id: count for risk_id, count in risk_id_counts.items() if count > 1}
        
        print(f"   - Any duplicate risk IDs found: {len(duplicates)}")
        if duplicates:
            for risk_id, count in duplicates.items():
                print(f"     * Risk ID '{risk_id}' appears {count} times")
        
        # Details about System Uptime risks
        print(f"\n📋 SYSTEM UPTIME RISK DETAILS:")
        if system_uptime_risks:
            for i, risk in enumerate(system_uptime_risks):
                print(f"   System Uptime Risk {i+1}:")
                print(f"     - ID: {risk.get('id')}")
                print(f"     - Title: {risk.get('title')}")
                print(f"     - Likelihood: {risk.get('likelihood')}")
                print(f"     - Impact: {risk.get('impact')}")
                print(f"     - Score: {risk.get('score')}")
                print(f"     - Type: {risk.get('type')}")
        else:
            print(f"   No System Uptime risks found in current heat map")
        
        # Risk data showing likelihood, impact, and scores for comparison
        print(f"\n📊 RISK DATA COMPARISON:")
        if heatmap_risks:
            print(f"   Sample of heat map risk data for comparison:")
            for i, risk in enumerate(heatmap_risks[:3]):  # Show first 3 risks
                print(f"   Risk {i+1}:")
                print(f"     - ID: {risk.get('id')}")
                print(f"     - Title: {risk.get('title', '')[:50]}...")
                print(f"     - Likelihood: {risk.get('likelihood')}")
                print(f"     - Impact: {risk.get('impact')}")
                print(f"     - Score: {risk.get('score')}")
                print(f"     - Type: {risk.get('type')}")
        
        print(f"\n🎯 INVESTIGATION CONCLUSION:")
        if len(duplicates) == 0 and len(system_uptime_risks) == 0:
            print(f"   ✅ No heat map duplication issues found")
            print(f"   ✅ No System Uptime risks found to be duplicated")
            print(f"   ✅ All risk IDs are unique")
            print(f"   ✅ No risks appear multiple times with different values")
        else:
            print(f"   ⚠️ Investigation found potential issues:")
            if duplicates:
                print(f"     - {len(duplicates)} duplicate risk IDs detected")
            if system_uptime_risks:
                print(f"     - {len(system_uptime_risks)} System Uptime risks found (check for duplicates)")
        
        print(f"{'='*80}")
    
    def run_investigation(self):
        """Run complete heat map duplication investigation as requested in review"""
        print("🚀 Starting Heat Map Duplication Investigation")
        print(f"Backend URL: {BASE_URL}")
        print(f"Investigation Focus: System Uptime risk duplication in heat map")
        print(f"As requested in review request")
        
        if not self.authenticate():
            print("❌ Cannot proceed without authentication")
            return False
        
        # Run all investigations as requested in review
        print(f"\n📋 RUNNING 5 INVESTIGATION STEPS AS REQUESTED:")
        
        # 1. Check Heat Map Data
        heatmap_risks = self.check_heatmap_data()
        
        # 2. Search for System Uptime Risk
        system_uptime_risks = self.search_system_uptime_risks(heatmap_risks)
        
        # 3. Verify Risk Database
        db_system_uptime_risks = self.verify_risk_database()
        
        # 4. Analyze Heat Map Logic
        multiple_appearances, problematic_risks = self.analyze_heatmap_logic(heatmap_risks)
        
        # 5. Check Risk IDs
        self.check_risk_ids_uniqueness(heatmap_risks)
        
        # Generate final report as requested
        self.generate_final_report(heatmap_risks, system_uptime_risks, db_system_uptime_risks)
        
        # Print summary
        self.print_summary()
        
        return self.failed == 0

if __name__ == "__main__":
    investigation = ReviewHeatMapInvestigation()
    success = investigation.run_investigation()
    
    if success:
        print("\n✅ Investigation completed successfully - No duplication issues found")
    else:
        print("\n❌ Investigation completed with issues detected")
        exit(1)