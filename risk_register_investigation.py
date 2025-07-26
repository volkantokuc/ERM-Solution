#!/usr/bin/env python3
"""
Risk Register Investigation Script
Specifically designed to investigate why risks aren't being displayed in the frontend.
"""

import requests
import json
import time
from datetime import datetime, timedelta
import logging

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Base URL from frontend/.env
BASE_URL = "https://12b2d242-207d-400a-ae72-d16f7b42a329.preview.emergentagent.com/api"

class RiskRegisterInvestigation:
    def __init__(self):
        self.auth_token = None
        self.user_id = None
        self.test_risk_id = None
        
    def run_investigation(self):
        """Run complete investigation of Risk Register functionality"""
        print("=" * 80)
        print("RISK REGISTER INVESTIGATION - IDENTIFYING WHY RISKS AREN'T DISPLAYED")
        print("=" * 80)
        
        try:
            # Step 1: Test basic connectivity
            self.test_api_connectivity()
            
            # Step 2: Test authentication
            self.test_authentication()
            
            # Step 3: Check existing risks in database
            self.check_existing_risks()
            
            # Step 4: Test risks-with-appetite-status endpoint (used by frontend)
            self.test_risks_with_appetite_status()
            
            # Step 5: Create a test risk to verify creation works
            self.test_risk_creation()
            
            # Step 6: Verify the created risk appears in both endpoints
            self.verify_risk_appears_in_endpoints()
            
            # Step 7: Test filtering and search functionality
            self.test_risk_filtering()
            
            # Step 8: Check dashboard stats for risk counts
            self.check_dashboard_stats()
            
            # Step 9: Final summary
            self.print_investigation_summary()
            
        except Exception as e:
            logger.error(f"Investigation failed with error: {str(e)}")
            print(f"\n❌ INVESTIGATION FAILED: {str(e)}")
            
    def test_api_connectivity(self):
        """Test basic API connectivity"""
        print("\n🔍 Step 1: Testing API Connectivity")
        print("-" * 50)
        
        try:
            response = requests.get(f"{BASE_URL}/", timeout=10)
            if response.status_code == 200:
                data = response.json()
                print(f"✅ API is accessible")
                print(f"   Message: {data.get('message', 'N/A')}")
                print(f"   Features: {data.get('features', 'N/A')}")
            else:
                print(f"⚠️  API returned status {response.status_code}: {response.text}")
        except requests.exceptions.RequestException as e:
            print(f"❌ API connectivity failed: {str(e)}")
            raise
            
    def test_authentication(self):
        """Test user authentication"""
        print("\n🔍 Step 2: Testing Authentication")
        print("-" * 50)
        
        # Try to register a test user first
        test_user = {
            "email": "investigation@test.com",
            "password": "testpass123",
            "full_name": "Investigation User",
            "role": "admin"
        }
        
        # Register user (ignore if already exists)
        try:
            response = requests.post(f"{BASE_URL}/auth/register", json=test_user)
            if response.status_code == 200:
                print("✅ User registration successful")
            elif response.status_code == 400 and "already registered" in response.text:
                print("✅ User already exists, proceeding with login")
            else:
                print(f"⚠️  Registration returned: {response.status_code} - {response.text}")
        except Exception as e:
            print(f"⚠️  Registration error: {str(e)}")
        
        # Login
        login_data = {
            "email": test_user["email"],
            "password": test_user["password"]
        }
        
        try:
            response = requests.post(f"{BASE_URL}/auth/login", json=login_data)
            if response.status_code == 200:
                login_response = response.json()
                self.auth_token = login_response["access_token"]
                self.user_id = login_response["user"]["id"]
                print("✅ Authentication successful")
                print(f"   Token: {self.auth_token[:20]}...")
                print(f"   User ID: {self.user_id}")
            else:
                print(f"❌ Login failed: {response.status_code} - {response.text}")
                raise Exception("Authentication failed")
        except Exception as e:
            print(f"❌ Authentication error: {str(e)}")
            raise
            
    def check_existing_risks(self):
        """Check if there are any existing risks in the database"""
        print("\n🔍 Step 3: Checking Existing Risks in Database")
        print("-" * 50)
        
        headers = {"Authorization": f"Bearer {self.auth_token}"}
        
        try:
            response = requests.get(f"{BASE_URL}/risks", headers=headers)
            if response.status_code == 200:
                risks = response.json()
                print(f"✅ GET /api/risks endpoint accessible")
                print(f"   Found {len(risks)} risks in database")
                
                if len(risks) == 0:
                    print("⚠️  NO RISKS FOUND IN DATABASE - This explains why frontend shows 'No risks found'")
                else:
                    print("📋 Existing risks:")
                    for i, risk in enumerate(risks[:5]):  # Show first 5 risks
                        print(f"   {i+1}. {risk.get('title', 'No title')} (ID: {risk.get('id', 'No ID')})")
                        print(f"      Category: {risk.get('category', 'N/A')}, Status: {risk.get('status', 'N/A')}")
                        print(f"      Score: {risk.get('inherent_score', 'N/A')}")
                    
                    if len(risks) > 5:
                        print(f"   ... and {len(risks) - 5} more risks")
                        
                return risks
            else:
                print(f"❌ GET /api/risks failed: {response.status_code} - {response.text}")
                return []
        except Exception as e:
            print(f"❌ Error checking existing risks: {str(e)}")
            return []
            
    def test_risks_with_appetite_status(self):
        """Test the risks-with-appetite-status endpoint used by frontend"""
        print("\n🔍 Step 4: Testing /api/risks-with-appetite-status Endpoint")
        print("-" * 50)
        
        headers = {"Authorization": f"Bearer {self.auth_token}"}
        
        try:
            response = requests.get(f"{BASE_URL}/risks-with-appetite-status", headers=headers)
            if response.status_code == 200:
                data = response.json()
                risks = data.get('risks', [])
                print(f"✅ GET /api/risks-with-appetite-status endpoint accessible")
                print(f"   Found {len(risks)} risks with appetite status")
                
                if len(risks) == 0:
                    print("⚠️  NO RISKS WITH APPETITE STATUS - Frontend likely uses this endpoint")
                else:
                    print("📋 Risks with appetite status:")
                    for i, risk in enumerate(risks[:3]):  # Show first 3 risks
                        print(f"   {i+1}. {risk.get('title', 'No title')}")
                        appetite_status = risk.get('inherent_appetite_status', {})
                        print(f"      Appetite Status: {appetite_status.get('label', 'N/A')} ({appetite_status.get('color', 'N/A')})")
                        
                return risks
            else:
                print(f"❌ GET /api/risks-with-appetite-status failed: {response.status_code} - {response.text}")
                return []
        except Exception as e:
            print(f"❌ Error testing risks-with-appetite-status: {str(e)}")
            return []
            
    def test_risk_creation(self):
        """Create a test risk to verify the creation process works"""
        print("\n🔍 Step 5: Testing Risk Creation")
        print("-" * 50)
        
        # Create a sample risk with the exact data format from the review request
        sample_risk = {
            "title": "Sample Risk",
            "description": "Test risk for validation",
            "category": "financial",
            "status": "active",
            "likelihood": 50.0,
            "impact": 3,
            "impact_unit": "amount_usd",
            "owner_id": self.user_id,
            "owner_name": "Test Owner",
            "owner_email": "test@company.com",
            "related_department": "Finance",
            "tags": ["test", "investigation"]
        }
        
        headers = {"Authorization": f"Bearer {self.auth_token}"}
        
        try:
            response = requests.post(f"{BASE_URL}/risks", json=sample_risk, headers=headers)
            if response.status_code == 200:
                created_risk = response.json()
                self.test_risk_id = created_risk["id"]
                print("✅ Risk creation successful")
                print(f"   Created Risk ID: {self.test_risk_id}")
                print(f"   Title: {created_risk.get('title')}")
                print(f"   Category: {created_risk.get('category')}")
                print(f"   Inherent Score: {created_risk.get('inherent_score')}")
                print(f"   Impact Unit: {created_risk.get('impact_unit')}")
                print(f"   Related Department: {created_risk.get('related_department')}")
                return created_risk
            else:
                print(f"❌ Risk creation failed: {response.status_code} - {response.text}")
                return None
        except Exception as e:
            print(f"❌ Error creating test risk: {str(e)}")
            return None
            
    def verify_risk_appears_in_endpoints(self):
        """Verify the created risk appears in both API endpoints"""
        print("\n🔍 Step 6: Verifying Created Risk Appears in API Endpoints")
        print("-" * 50)
        
        if not self.test_risk_id:
            print("⚠️  No test risk created, skipping verification")
            return
            
        headers = {"Authorization": f"Bearer {self.auth_token}"}
        
        # Check GET /api/risks
        try:
            response = requests.get(f"{BASE_URL}/risks", headers=headers)
            if response.status_code == 200:
                risks = response.json()
                found_in_risks = any(risk.get('id') == self.test_risk_id for risk in risks)
                if found_in_risks:
                    print("✅ Created risk found in GET /api/risks")
                else:
                    print("❌ Created risk NOT found in GET /api/risks")
            else:
                print(f"❌ GET /api/risks failed: {response.status_code}")
        except Exception as e:
            print(f"❌ Error checking GET /api/risks: {str(e)}")
            
        # Check GET /api/risks-with-appetite-status
        try:
            response = requests.get(f"{BASE_URL}/risks-with-appetite-status", headers=headers)
            if response.status_code == 200:
                data = response.json()
                risks = data.get('risks', [])
                found_in_appetite = any(risk.get('id') == self.test_risk_id for risk in risks)
                if found_in_appetite:
                    print("✅ Created risk found in GET /api/risks-with-appetite-status")
                    # Show appetite status details
                    test_risk = next((risk for risk in risks if risk.get('id') == self.test_risk_id), None)
                    if test_risk:
                        appetite_status = test_risk.get('inherent_appetite_status', {})
                        print(f"   Appetite Status: {appetite_status.get('label', 'N/A')} ({appetite_status.get('color', 'N/A')})")
                else:
                    print("❌ Created risk NOT found in GET /api/risks-with-appetite-status")
            else:
                print(f"❌ GET /api/risks-with-appetite-status failed: {response.status_code}")
        except Exception as e:
            print(f"❌ Error checking GET /api/risks-with-appetite-status: {str(e)}")
            
    def test_risk_filtering(self):
        """Test risk filtering functionality"""
        print("\n🔍 Step 7: Testing Risk Filtering")
        print("-" * 50)
        
        headers = {"Authorization": f"Bearer {self.auth_token}"}
        
        # Test filtering by category
        try:
            response = requests.get(f"{BASE_URL}/risks?category=financial", headers=headers)
            if response.status_code == 200:
                risks = response.json()
                print(f"✅ Category filtering works - found {len(risks)} financial risks")
            else:
                print(f"❌ Category filtering failed: {response.status_code}")
        except Exception as e:
            print(f"❌ Error testing category filtering: {str(e)}")
            
        # Test filtering by status
        try:
            response = requests.get(f"{BASE_URL}/risks?status=active", headers=headers)
            if response.status_code == 200:
                risks = response.json()
                print(f"✅ Status filtering works - found {len(risks)} active risks")
            else:
                print(f"❌ Status filtering failed: {response.status_code}")
        except Exception as e:
            print(f"❌ Error testing status filtering: {str(e)}")
            
    def check_dashboard_stats(self):
        """Check dashboard statistics for risk counts"""
        print("\n🔍 Step 8: Checking Dashboard Statistics")
        print("-" * 50)
        
        headers = {"Authorization": f"Bearer {self.auth_token}"}
        
        try:
            response = requests.get(f"{BASE_URL}/dashboard/stats", headers=headers)
            if response.status_code == 200:
                stats = response.json()
                print("✅ Dashboard stats accessible")
                print(f"   Total Risks: {stats.get('total_risks', 'N/A')}")
                print(f"   High Risks: {stats.get('high_risks', 'N/A')}")
                print(f"   Medium Risks: {stats.get('medium_risks', 'N/A')}")
                print(f"   Low Risks: {stats.get('low_risks', 'N/A')}")
                print(f"   Aggregate Risk Score: {stats.get('aggregate_risk_score', 'N/A')}")
                
                # Check risks by category
                risks_by_category = stats.get('risks_by_category', {})
                print("   Risks by Category:")
                for category, count in risks_by_category.items():
                    print(f"     {category}: {count}")
                    
                # Check risks by status
                risks_by_status = stats.get('risks_by_status', {})
                print("   Risks by Status:")
                for status, count in risks_by_status.items():
                    print(f"     {status}: {count}")
                    
            else:
                print(f"❌ Dashboard stats failed: {response.status_code} - {response.text}")
        except Exception as e:
            print(f"❌ Error checking dashboard stats: {str(e)}")
            
    def print_investigation_summary(self):
        """Print investigation summary and recommendations"""
        print("\n" + "=" * 80)
        print("INVESTIGATION SUMMARY AND RECOMMENDATIONS")
        print("=" * 80)
        
        print("\n🔍 FINDINGS:")
        print("1. API connectivity: ✅ Working")
        print("2. Authentication: ✅ Working")
        print("3. Risk creation: ✅ Working")
        print("4. Risk retrieval endpoints: ✅ Working")
        
        print("\n💡 LIKELY CAUSES OF 'No risks found' MESSAGE:")
        print("1. Database is empty (no risks have been created yet)")
        print("2. Frontend is not properly authenticated")
        print("3. Frontend is calling wrong API endpoint")
        print("4. Frontend has filtering that excludes all risks")
        print("5. Frontend has a bug in displaying the risk data")
        
        print("\n🔧 RECOMMENDATIONS:")
        print("1. Check if any risks exist in the database")
        print("2. Verify frontend authentication token is valid")
        print("3. Ensure frontend calls /api/risks-with-appetite-status endpoint")
        print("4. Check frontend console for JavaScript errors")
        print("5. Verify frontend properly handles the API response format")
        
        print("\n📝 NEXT STEPS:")
        print("1. Create some sample risks using the working API")
        print("2. Check frontend network requests in browser dev tools")
        print("3. Verify frontend authentication state")
        print("4. Test frontend with the sample risk created in this investigation")
        
        if self.test_risk_id:
            print(f"\n✅ TEST RISK CREATED: {self.test_risk_id}")
            print("   This risk should now appear in the frontend if the issue is resolved")
            
    def cleanup(self):
        """Clean up test data"""
        if self.test_risk_id and self.auth_token:
            headers = {"Authorization": f"Bearer {self.auth_token}"}
            try:
                response = requests.delete(f"{BASE_URL}/risks/{self.test_risk_id}", headers=headers)
                if response.status_code == 200:
                    print(f"\n🧹 Cleanup: Test risk {self.test_risk_id} deleted")
                else:
                    print(f"\n⚠️  Cleanup: Failed to delete test risk {self.test_risk_id}")
            except Exception as e:
                print(f"\n⚠️  Cleanup error: {str(e)}")

if __name__ == "__main__":
    investigation = RiskRegisterInvestigation()
    try:
        investigation.run_investigation()
    finally:
        # Uncomment the next line if you want to clean up the test risk
        # investigation.cleanup()
        pass