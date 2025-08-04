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
BASE_URL = "https://d6b9f6b2-42cd-4353-8bf6-2b56e9ffaafc.preview.emergentagent.com/api"

class HeatMapDuplicationInvestigation:
    """Comprehensive investigation of heat map duplication issues"""
    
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
        """Add a finding to the investigation report"""
        self.findings.append(finding)
        print(f"🔍 FINDING: {finding}")
            
    def print_summary(self):
        total = self.passed + self.failed
        print(f"\n{'='*80}")
        print(f"HEAT MAP DUPLICATION INVESTIGATION SUMMARY: {self.passed}/{total} tests passed")
        
        if self.findings:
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
    
    def investigate_current_heatmap_data(self):
        """1. Check Current Heat Map Data - Get the current /api/dashboard/heatmap response"""
        print(f"\n🔍 INVESTIGATION 1: Current Heat Map Data Analysis...")
        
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
                
                print(f"📊 Total risks in heat map: {len(risks)}")
                
                # Analyze risk types
                inherent_risks = [r for r in risks if r.get("type") == "inherent"]
                residual_risks = [r for r in risks if r.get("type") == "residual"]
                
                print(f"📊 Inherent risks: {len(inherent_risks)}")
                print(f"📊 Residual risks: {len(residual_risks)}")
                
                self.add_finding(f"Heat map contains {len(risks)} total risks ({len(inherent_risks)} inherent, {len(residual_risks)} residual)")
                
                # Check for duplicate entries by title
                risk_titles = [r.get("title", "").lower() for r in risks]
                title_counts = Counter(risk_titles)
                duplicates_by_title = {title: count for title, count in title_counts.items() if count > 1}
                
                if duplicates_by_title:
                    self.add_finding(f"Found duplicate risk titles: {duplicates_by_title}")
                    for title, count in duplicates_by_title.items():
                        print(f"⚠️ DUPLICATE TITLE: '{title}' appears {count} times")
                else:
                    self.add_finding("No duplicate risk titles found in heat map")
                
                # Check for duplicate IDs
                risk_ids = [r.get("id", "") for r in risks]
                id_counts = Counter(risk_ids)
                duplicates_by_id = {risk_id: count for risk_id, count in id_counts.items() if count > 1}
                
                if duplicates_by_id:
                    self.add_finding(f"Found duplicate risk IDs: {duplicates_by_id}")
                    for risk_id, count in duplicates_by_id.items():
                        print(f"⚠️ DUPLICATE ID: '{risk_id}' appears {count} times")
                else:
                    self.add_finding("No duplicate risk IDs found in heat map")
                
                # Look specifically for "market risk" and "system uptime" risks
                market_risks = [r for r in risks if "market" in r.get("title", "").lower()]
                system_uptime_risks = [r for r in risks if "system uptime" in r.get("title", "").lower() or "uptime" in r.get("title", "").lower()]
                
                print(f"\n🎯 SPECIFIC RISK ANALYSIS:")
                print(f"Market-related risks: {len(market_risks)}")
                for risk in market_risks:
                    print(f"  - ID: {risk.get('id')}, Title: '{risk.get('title')}', Type: {risk.get('type')}")
                
                print(f"System Uptime-related risks: {len(system_uptime_risks)}")
                for risk in system_uptime_risks:
                    print(f"  - ID: {risk.get('id')}, Title: '{risk.get('title')}', Type: {risk.get('type')}")
                
                if len(market_risks) > 1:
                    self.add_finding(f"Found {len(market_risks)} market-related risks - potential duplication")
                if len(system_uptime_risks) > 1:
                    self.add_finding(f"Found {len(system_uptime_risks)} system uptime-related risks - potential duplication")
                
                # Check residual risk relationships
                residual_original_ids = [r.get("original_id") for r in residual_risks if r.get("original_id")]
                original_id_counts = Counter(residual_original_ids)
                multiple_residuals = {orig_id: count for orig_id, count in original_id_counts.items() if count > 1}
                
                if multiple_residuals:
                    self.add_finding(f"Found risks with multiple residual entries: {multiple_residuals}")
                    for orig_id, count in multiple_residuals.items():
                        print(f"⚠️ MULTIPLE RESIDUALS: Original ID '{orig_id}' has {count} residual entries")
                
                return risks
                
        except Exception as e:
            self.assert_test(False, "Heat map data investigation", f"Exception: {str(e)}")
            return []
    
    def investigate_risk_database(self):
        """2. Analyze Risk Database - Check for multiple risks with similar names"""
        print(f"\n🔍 INVESTIGATION 2: Risk Database Analysis...")
        
        headers = {"Authorization": f"Bearer {self.token}"}
        
        try:
            # Get all risks from the database
            response = requests.get(f"{BASE_URL}/risks", headers=headers)
            
            self.assert_test(
                response.status_code == 200,
                "Risk database accessible",
                f"Got {response.status_code}: {response.text}"
            )
            
            if response.status_code == 200:
                risks = response.json()
                
                print(f"📊 Total risks in database: {len(risks)}")
                
                # Analyze risk titles for similarities
                risk_titles = [r.get("title", "") for r in risks]
                
                # Look for exact duplicates
                title_counts = Counter(risk_titles)
                exact_duplicates = {title: count for title, count in title_counts.items() if count > 1}
                
                if exact_duplicates:
                    self.add_finding(f"Found exact duplicate risk titles in database: {exact_duplicates}")
                    for title, count in exact_duplicates.items():
                        print(f"⚠️ EXACT DUPLICATE: '{title}' appears {count} times in database")
                        # Show the duplicate risks
                        duplicate_risks = [r for r in risks if r.get("title") == title]
                        for risk in duplicate_risks:
                            print(f"    - ID: {risk.get('id')}, Owner: {risk.get('owner_name')}, Created: {risk.get('created_at')}")
                
                # Look for similar titles (case-insensitive)
                title_lower_counts = Counter([title.lower() for title in risk_titles])
                similar_duplicates = {title: count for title, count in title_lower_counts.items() if count > 1}
                
                if similar_duplicates:
                    self.add_finding(f"Found similar risk titles (case-insensitive): {similar_duplicates}")
                
                # Search specifically for market and system uptime risks
                market_db_risks = [r for r in risks if "market" in r.get("title", "").lower()]
                uptime_db_risks = [r for r in risks if "system uptime" in r.get("title", "").lower() or "uptime" in r.get("title", "").lower()]
                
                print(f"\n🎯 DATABASE SPECIFIC RISK ANALYSIS:")
                print(f"Market-related risks in database: {len(market_db_risks)}")
                for risk in market_db_risks:
                    print(f"  - ID: {risk.get('id')}, Title: '{risk.get('title')}', Status: {risk.get('status')}")
                    print(f"    Inherent: L={risk.get('likelihood')}%, I={risk.get('impact')}, Score={risk.get('inherent_score')}")
                    if risk.get('residual_likelihood') is not None:
                        print(f"    Residual: L={risk.get('residual_likelihood')}%, I={risk.get('residual_impact')}, Score={risk.get('residual_score')}")
                
                print(f"System Uptime-related risks in database: {len(uptime_db_risks)}")
                for risk in uptime_db_risks:
                    print(f"  - ID: {risk.get('id')}, Title: '{risk.get('title')}', Status: {risk.get('status')}")
                    print(f"    Inherent: L={risk.get('likelihood')}%, I={risk.get('impact')}, Score={risk.get('inherent_score')}")
                    if risk.get('residual_likelihood') is not None:
                        print(f"    Residual: L={risk.get('residual_likelihood')}%, I={risk.get('residual_impact')}, Score={risk.get('residual_score')}")
                
                if len(market_db_risks) > 1:
                    self.add_finding(f"Database contains {len(market_db_risks)} market-related risks")
                if len(uptime_db_risks) > 1:
                    self.add_finding(f"Database contains {len(uptime_db_risks)} system uptime-related risks")
                
                return risks
                
        except Exception as e:
            self.assert_test(False, "Risk database investigation", f"Exception: {str(e)}")
            return []
    
    def investigate_risk_ids_and_relationships(self, heatmap_risks, db_risks):
        """3. Verify Risk IDs - Look for risks with same title but different IDs, or same ID appearing multiple times"""
        print(f"\n🔍 INVESTIGATION 3: Risk ID and Relationship Analysis...")
        
        # Create mappings for analysis
        db_risks_by_id = {r.get("id"): r for r in db_risks}
        heatmap_risks_by_id = defaultdict(list)
        
        for risk in heatmap_risks:
            heatmap_risks_by_id[risk.get("id")].append(risk)
        
        # Check for same ID appearing multiple times in heatmap
        multiple_entries = {risk_id: entries for risk_id, entries in heatmap_risks_by_id.items() if len(entries) > 1}
        
        if multiple_entries:
            self.add_finding(f"Found risk IDs appearing multiple times in heatmap: {list(multiple_entries.keys())}")
            for risk_id, entries in multiple_entries.items():
                print(f"⚠️ MULTIPLE ENTRIES: Risk ID '{risk_id}' appears {len(entries)} times in heatmap")
                for i, entry in enumerate(entries):
                    print(f"    Entry {i+1}: Type={entry.get('type')}, Title='{entry.get('title')}'")
        
        # Check for orphaned residual risks (residual risks without corresponding inherent risk)
        inherent_ids = {r.get("id") for r in heatmap_risks if r.get("type") == "inherent"}
        residual_original_ids = {r.get("original_id") for r in heatmap_risks if r.get("type") == "residual" and r.get("original_id")}
        
        orphaned_residuals = residual_original_ids - inherent_ids
        if orphaned_residuals:
            self.add_finding(f"Found orphaned residual risks (no corresponding inherent): {orphaned_residuals}")
            for orig_id in orphaned_residuals:
                print(f"⚠️ ORPHANED RESIDUAL: Original ID '{orig_id}' has residual but no inherent risk in heatmap")
        
        # Check for missing residual risks (inherent risks that should have residual but don't)
        db_risks_with_residual = {r.get("id") for r in db_risks if r.get("residual_likelihood") is not None and r.get("residual_impact") is not None}
        heatmap_residual_originals = {r.get("original_id") for r in heatmap_risks if r.get("type") == "residual"}
        
        missing_residuals = db_risks_with_residual - heatmap_residual_originals
        if missing_residuals:
            self.add_finding(f"Found risks with residual data in DB but missing from heatmap: {missing_residuals}")
            for risk_id in missing_residuals:
                db_risk = db_risks_by_id.get(risk_id)
                if db_risk:
                    print(f"⚠️ MISSING RESIDUAL: '{db_risk.get('title')}' (ID: {risk_id}) has residual data but no residual entry in heatmap")
        
        # Check for title mismatches between database and heatmap
        title_mismatches = []
        for heatmap_risk in heatmap_risks:
            if heatmap_risk.get("type") == "inherent":  # Only check inherent risks
                risk_id = heatmap_risk.get("id")
                db_risk = db_risks_by_id.get(risk_id)
                if db_risk and db_risk.get("title") != heatmap_risk.get("title"):
                    title_mismatches.append({
                        "id": risk_id,
                        "db_title": db_risk.get("title"),
                        "heatmap_title": heatmap_risk.get("title")
                    })
        
        if title_mismatches:
            self.add_finding(f"Found title mismatches between database and heatmap: {len(title_mismatches)} cases")
            for mismatch in title_mismatches:
                print(f"⚠️ TITLE MISMATCH: ID '{mismatch['id']}' - DB: '{mismatch['db_title']}' vs Heatmap: '{mismatch['heatmap_title']}'")
    
    def investigate_backend_logic(self):
        """4. Check for Data Corruption - Verify if backend logic is creating duplicate entries"""
        print(f"\n🔍 INVESTIGATION 4: Backend Logic Analysis...")
        
        headers = {"Authorization": f"Bearer {self.token}"}
        
        try:
            # Test the heatmap endpoint multiple times to check for consistency
            print("Testing heatmap endpoint consistency...")
            
            responses = []
            for i in range(3):
                response = requests.get(f"{BASE_URL}/dashboard/heatmap", headers=headers)
                if response.status_code == 200:
                    responses.append(response.json())
                time.sleep(1)  # Small delay between requests
            
            if len(responses) >= 2:
                # Compare responses for consistency
                first_risks = responses[0].get("risks", [])
                second_risks = responses[1].get("risks", [])
                
                if len(first_risks) != len(second_risks):
                    self.add_finding(f"Inconsistent heatmap responses: {len(first_risks)} vs {len(second_risks)} risks")
                else:
                    self.add_finding("Heatmap endpoint returns consistent number of risks across multiple calls")
                
                # Check if the same risks are returned
                first_ids = sorted([r.get("id") + "_" + r.get("type", "") for r in first_risks])
                second_ids = sorted([r.get("id") + "_" + r.get("type", "") for r in second_risks])
                
                if first_ids != second_ids:
                    self.add_finding("Heatmap endpoint returns different risk sets across calls - potential backend issue")
                else:
                    self.add_finding("Heatmap endpoint returns consistent risk sets across multiple calls")
            
            # Check if there are any risks with both inherent and residual data that might be causing duplication
            response = requests.get(f"{BASE_URL}/risks", headers=headers)
            if response.status_code == 200:
                all_risks = response.json()
                
                risks_with_both = []
                for risk in all_risks:
                    has_inherent = risk.get("likelihood") is not None and risk.get("impact") is not None
                    has_residual = risk.get("residual_likelihood") is not None and risk.get("residual_impact") is not None
                    
                    if has_inherent and has_residual:
                        risks_with_both.append(risk)
                
                print(f"📊 Risks with both inherent and residual data: {len(risks_with_both)}")
                
                # Check if these risks appear correctly in heatmap
                heatmap_response = requests.get(f"{BASE_URL}/dashboard/heatmap", headers=headers)
                if heatmap_response.status_code == 200:
                    heatmap_data = heatmap_response.json()
                    heatmap_risks = heatmap_data.get("risks", [])
                    
                    for risk in risks_with_both:
                        risk_id = risk.get("id")
                        
                        # Should have exactly one inherent and one residual entry
                        inherent_entries = [r for r in heatmap_risks if r.get("id") == risk_id and r.get("type") == "inherent"]
                        residual_entries = [r for r in heatmap_risks if r.get("original_id") == risk_id and r.get("type") == "residual"]
                        
                        if len(inherent_entries) != 1:
                            self.add_finding(f"Risk '{risk.get('title')}' (ID: {risk_id}) has {len(inherent_entries)} inherent entries (expected 1)")
                        
                        if len(residual_entries) != 1:
                            self.add_finding(f"Risk '{risk.get('title')}' (ID: {risk_id}) has {len(residual_entries)} residual entries (expected 1)")
                        
                        if len(inherent_entries) > 1 or len(residual_entries) > 1:
                            print(f"⚠️ DUPLICATION DETECTED: '{risk.get('title')}' - {len(inherent_entries)} inherent, {len(residual_entries)} residual")
                
        except Exception as e:
            self.assert_test(False, "Backend logic investigation", f"Exception: {str(e)}")
    
    def trace_specific_risks(self):
        """5. Trace Specific Risks - Focus on 'Market Risk' and 'System Uptime' risks"""
        print(f"\n🔍 INVESTIGATION 5: Specific Risk Tracing (Market Risk & System Uptime)...")
        
        headers = {"Authorization": f"Bearer {self.token}"}
        
        try:
            # Get all risks from database
            db_response = requests.get(f"{BASE_URL}/risks", headers=headers)
            heatmap_response = requests.get(f"{BASE_URL}/dashboard/heatmap", headers=headers)
            
            if db_response.status_code == 200 and heatmap_response.status_code == 200:
                db_risks = db_response.json()
                heatmap_risks = heatmap_response.json().get("risks", [])
                
                # Search for market-related risks
                market_keywords = ["market risk", "market", "market share", "competitive"]
                uptime_keywords = ["system uptime", "uptime", "availability", "downtime"]
                
                print("\n🎯 MARKET RISK ANALYSIS:")
                market_risks_db = []
                for risk in db_risks:
                    title_lower = risk.get("title", "").lower()
                    if any(keyword in title_lower for keyword in market_keywords):
                        market_risks_db.append(risk)
                
                print(f"Found {len(market_risks_db)} market-related risks in database:")
                for i, risk in enumerate(market_risks_db, 1):
                    print(f"  {i}. ID: {risk.get('id')}")
                    print(f"     Title: '{risk.get('title')}'")
                    print(f"     Category: {risk.get('category')}")
                    print(f"     Status: {risk.get('status')}")
                    print(f"     Inherent: L={risk.get('likelihood')}%, I={risk.get('impact')}, Score={risk.get('inherent_score')}")
                    if risk.get('residual_likelihood') is not None:
                        print(f"     Residual: L={risk.get('residual_likelihood')}%, I={risk.get('residual_impact')}, Score={risk.get('residual_score')}")
                    print(f"     Created: {risk.get('created_at')}")
                    print()
                
                # Check how these appear in heatmap
                print("Market risks in heatmap:")
                market_heatmap_count = 0
                for risk in heatmap_risks:
                    title_lower = risk.get("title", "").lower()
                    if any(keyword in title_lower for keyword in market_keywords):
                        market_heatmap_count += 1
                        print(f"  - ID: {risk.get('id')}, Type: {risk.get('type')}, Title: '{risk.get('title')}'")
                        if risk.get('type') == 'residual':
                            print(f"    Original ID: {risk.get('original_id')}")
                
                self.add_finding(f"Market risks: {len(market_risks_db)} in database, {market_heatmap_count} entries in heatmap")
                
                print("\n🎯 SYSTEM UPTIME RISK ANALYSIS:")
                uptime_risks_db = []
                for risk in db_risks:
                    title_lower = risk.get("title", "").lower()
                    if any(keyword in title_lower for keyword in uptime_keywords):
                        uptime_risks_db.append(risk)
                
                print(f"Found {len(uptime_risks_db)} uptime-related risks in database:")
                for i, risk in enumerate(uptime_risks_db, 1):
                    print(f"  {i}. ID: {risk.get('id')}")
                    print(f"     Title: '{risk.get('title')}'")
                    print(f"     Category: {risk.get('category')}")
                    print(f"     Status: {risk.get('status')}")
                    print(f"     Inherent: L={risk.get('likelihood')}%, I={risk.get('impact')}, Score={risk.get('inherent_score')}")
                    if risk.get('residual_likelihood') is not None:
                        print(f"     Residual: L={risk.get('residual_likelihood')}%, I={risk.get('residual_impact')}, Score={risk.get('residual_score')}")
                    print(f"     Created: {risk.get('created_at')}")
                    print()
                
                # Check how these appear in heatmap
                print("System uptime risks in heatmap:")
                uptime_heatmap_count = 0
                for risk in heatmap_risks:
                    title_lower = risk.get("title", "").lower()
                    if any(keyword in title_lower for keyword in uptime_keywords):
                        uptime_heatmap_count += 1
                        print(f"  - ID: {risk.get('id')}, Type: {risk.get('type')}, Title: '{risk.get('title')}'")
                        if risk.get('type') == 'residual':
                            print(f"    Original ID: {risk.get('original_id')}")
                
                self.add_finding(f"System uptime risks: {len(uptime_risks_db)} in database, {uptime_heatmap_count} entries in heatmap")
                
                # Final analysis
                if market_heatmap_count > len(market_risks_db):
                    self.add_finding(f"⚠️ DUPLICATION CONFIRMED: Market risks appear {market_heatmap_count} times in heatmap but only {len(market_risks_db)} exist in database")
                
                if uptime_heatmap_count > len(uptime_risks_db):
                    self.add_finding(f"⚠️ DUPLICATION CONFIRMED: System uptime risks appear {uptime_heatmap_count} times in heatmap but only {len(uptime_risks_db)} exist in database")
                
        except Exception as e:
            self.assert_test(False, "Specific risk tracing", f"Exception: {str(e)}")
    
    def run_full_investigation(self):
        """Run the complete heat map duplication investigation"""
        print("🚀 Starting Heat Map Duplication Investigation")
        print(f"Backend URL: {BASE_URL}")
        print("="*80)
        
        if not self.authenticate():
            print("❌ Cannot proceed without authentication")
            return False
        
        # Run all investigations
        heatmap_risks = self.investigate_current_heatmap_data()
        db_risks = self.investigate_risk_database()
        
        if heatmap_risks and db_risks:
            self.investigate_risk_ids_and_relationships(heatmap_risks, db_risks)
        
        self.investigate_backend_logic()
        self.trace_specific_risks()
        
        self.print_summary()
        
        return self.failed == 0

if __name__ == "__main__":
    investigation = HeatMapDuplicationInvestigation()
    investigation.run_full_investigation()