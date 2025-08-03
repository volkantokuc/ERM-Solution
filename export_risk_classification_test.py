#!/usr/bin/env python3
"""
Export Functionality and Risk Classification Test Suite
Testing the newly added export functionality and validating risk classification fixes
"""

import requests
import json
import time
from datetime import datetime, timedelta
import logging
import base64
import sys
import io
import pandas as pd
from typing import Dict, List, Any

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Base URL from frontend/.env
BASE_URL = "https://bb77c3c0-3390-4ca2-9b46-b191537626c0.preview.emergentagent.com/api"

class ExportRiskClassificationTest:
    """Test suite for Export Functionality and Risk Classification"""
    
    def __init__(self):
        self.passed = 0
        self.failed = 0
        self.errors = []
        self.token = None
        self.test_risks = []  # Store created test risks for cleanup
        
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
        print(f"EXPORT & RISK CLASSIFICATION TEST SUMMARY: {self.passed}/{total} tests passed")
        if self.failed > 0:
            print(f"FAILED TESTS:")
            for error in self.errors:
                print(f"  - {error}")
        print(f"{'='*80}")
        
    def authenticate(self):
        """Get authentication token"""
        try:
            # First try to register a test user
            register_response = requests.post(f"{BASE_URL}/auth/register", json={
                "email": "export_test@company.com",
                "password": "password123",
                "full_name": "Export Test User",
                "role": "admin"
            })
            
            # Then login (whether registration succeeded or user already exists)
            response = requests.post(f"{BASE_URL}/auth/login", json={
                "email": "export_test@company.com",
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
    
    def create_test_risk(self, title: str, category: str, likelihood: float, impact: float, 
                        impact_unit: str = "score", status: str = "active", 
                        residual_likelihood: float = None, residual_impact: float = None,
                        kri_id: str = None, kri_current_value: float = None) -> Dict:
        """Create a test risk for testing purposes"""
        headers = {"Authorization": f"Bearer {self.token}"}
        
        risk_data = {
            "title": title,
            "description": f"Test risk for export functionality: {title}",
            "category": category,
            "owner_id": "test-user-id",
            "owner_name": "Export Test User",
            "owner_email": "export_test@company.com",
            "likelihood": likelihood,
            "impact": impact,
            "impact_unit": impact_unit,
            "status": status,
            "tags": ["export_test", "automated_test"]
        }
        
        # Add residual values if provided
        if residual_likelihood is not None:
            risk_data["residual_likelihood"] = residual_likelihood
        if residual_impact is not None:
            risk_data["residual_impact"] = residual_impact
            
        # Add KRI fields if provided
        if kri_id is not None:
            risk_data["kri_id"] = kri_id
        if kri_current_value is not None:
            risk_data["kri_current_value"] = kri_current_value
        
        try:
            response = requests.post(f"{BASE_URL}/risks", json=risk_data, headers=headers)
            if response.status_code in [200, 201]:  # Accept both 200 and 201 as success
                risk = response.json()
                self.test_risks.append(risk["id"])
                print(f"✅ Created test risk: {risk['title']} (ID: {risk['id']})")
                return risk
            else:
                print(f"❌ Failed to create test risk: {response.status_code} - {response.text}")
                return None
        except Exception as e:
            print(f"❌ Error creating test risk: {str(e)}")
            return None
    
    def cleanup_test_risks(self):
        """Clean up created test risks"""
        headers = {"Authorization": f"Bearer {self.token}"}
        
        for risk_id in self.test_risks:
            try:
                requests.delete(f"{BASE_URL}/risks/{risk_id}", headers=headers)
            except Exception as e:
                print(f"⚠️ Failed to cleanup risk {risk_id}: {str(e)}")
        
        self.test_risks.clear()
    
    def test_export_pdf_endpoint(self):
        """Test PDF export endpoint with various filters"""
        print(f"\n🔍 Testing PDF Export Endpoint...")
        
        headers = {"Authorization": f"Bearer {self.token}"}
        
        # Create test risks with different categories and statuses
        test_risks = [
            self.create_test_risk("PDF Test Risk 1", "financial", 25.0, 100000, "amount_usd", "active"),
            self.create_test_risk("PDF Test Risk 2", "operational", 50.0, 15, "score", "reviewing"),
            self.create_test_risk("PDF Test Risk 3", "market", 75.0, 50000, "amount_eur", "active"),
            self.create_test_risk("PDF Test Risk 4", "compliance_reputational", 30.0, 8, "score", "mitigated")
        ]
        
        # Wait a moment for risks to be created
        time.sleep(1)
        
        # Test 1: PDF generation with no filters (all risks)
        try:
            response = requests.get(f"{BASE_URL}/reports/pdf", headers=headers)
            
            self.assert_test(
                response.status_code == 200,
                "PDF export endpoint returns 200 (no filters)",
                f"Got {response.status_code}: {response.text[:200] if response.text else 'No response text'}"
            )
            
            self.assert_test(
                response.headers.get('content-type') == 'application/pdf',
                "PDF export returns correct Content-Type",
                f"Got content-type: {response.headers.get('content-type')}"
            )
            
            self.assert_test(
                'attachment' in response.headers.get('content-disposition', ''),
                "PDF export has proper Content-Disposition header",
                f"Got content-disposition: {response.headers.get('content-disposition')}"
            )
            
            self.assert_test(
                len(response.content) > 1000,  # PDF should be substantial
                "PDF export generates substantial content",
                f"PDF size: {len(response.content)} bytes"
            )
            
        except Exception as e:
            self.assert_test(False, "PDF export (no filters)", f"Exception: {str(e)}")
        
        # Test 2: PDF generation with category filter
        try:
            response = requests.get(f"{BASE_URL}/reports/pdf?category=financial", headers=headers)
            
            self.assert_test(
                response.status_code == 200,
                "PDF export with category filter returns 200",
                f"Got {response.status_code}: {response.text[:200] if response.text else 'No response text'}"
            )
            
            self.assert_test(
                response.headers.get('content-type') == 'application/pdf',
                "PDF export with category filter returns correct Content-Type",
                f"Got content-type: {response.headers.get('content-type')}"
            )
            
        except Exception as e:
            self.assert_test(False, "PDF export (category filter)", f"Exception: {str(e)}")
        
        # Test 3: PDF generation with status filter
        try:
            response = requests.get(f"{BASE_URL}/reports/pdf?status=active", headers=headers)
            
            self.assert_test(
                response.status_code == 200,
                "PDF export with status filter returns 200",
                f"Got {response.status_code}: {response.text[:200] if response.text else 'No response text'}"
            )
            
        except Exception as e:
            self.assert_test(False, "PDF export (status filter)", f"Exception: {str(e)}")
        
        # Test 4: PDF generation with both category and status filters
        try:
            response = requests.get(f"{BASE_URL}/reports/pdf?category=operational&status=reviewing", headers=headers)
            
            self.assert_test(
                response.status_code == 200,
                "PDF export with both filters returns 200",
                f"Got {response.status_code}: {response.text[:200] if response.text else 'No response text'}"
            )
            
        except Exception as e:
            self.assert_test(False, "PDF export (both filters)", f"Exception: {str(e)}")
        
        # Test 5: PDF generation with no matching filters (edge case)
        try:
            response = requests.get(f"{BASE_URL}/reports/pdf?category=nonexistent", headers=headers)
            
            self.assert_test(
                response.status_code == 200,
                "PDF export with no matching filters returns 200",
                f"Got {response.status_code}: {response.text[:200] if response.text else 'No response text'}"
            )
            
            # Should still generate a PDF even with no matching risks
            self.assert_test(
                response.headers.get('content-type') == 'application/pdf',
                "PDF export with no matches still returns PDF",
                f"Got content-type: {response.headers.get('content-type')}"
            )
            
        except Exception as e:
            self.assert_test(False, "PDF export (no matches)", f"Exception: {str(e)}")
    
    def test_export_excel_endpoint(self):
        """Test Excel export endpoint with various filters"""
        print(f"\n🔍 Testing Excel Export Endpoint...")
        
        headers = {"Authorization": f"Bearer {self.token}"}
        
        # Test 1: Excel generation with no filters (all risks)
        try:
            response = requests.get(f"{BASE_URL}/reports/excel", headers=headers)
            
            self.assert_test(
                response.status_code == 200,
                "Excel export endpoint returns 200 (no filters)",
                f"Got {response.status_code}: {response.text[:200] if response.text else 'No response text'}"
            )
            
            self.assert_test(
                response.headers.get('content-type') == 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
                "Excel export returns correct Content-Type",
                f"Got content-type: {response.headers.get('content-type')}"
            )
            
            self.assert_test(
                'attachment' in response.headers.get('content-disposition', ''),
                "Excel export has proper Content-Disposition header",
                f"Got content-disposition: {response.headers.get('content-disposition')}"
            )
            
            self.assert_test(
                len(response.content) > 1000,  # Excel should be substantial
                "Excel export generates substantial content",
                f"Excel size: {len(response.content)} bytes"
            )
            
            # Try to read the Excel content to verify it's valid
            try:
                excel_data = pd.read_excel(io.BytesIO(response.content))
                self.assert_test(
                    len(excel_data.columns) > 5,  # Should have multiple columns
                    "Excel export contains expected columns",
                    f"Found {len(excel_data.columns)} columns"
                )
                
                # Check for expected columns
                expected_columns = ['Title', 'Category', 'Status', 'Likelihood', 'Impact', 'Risk Score']
                found_columns = [col for col in expected_columns if col in excel_data.columns]
                self.assert_test(
                    len(found_columns) >= 4,  # At least 4 expected columns should be present
                    "Excel export contains expected column names",
                    f"Found columns: {found_columns}"
                )
                
            except Exception as e:
                self.assert_test(False, "Excel content validation", f"Failed to read Excel: {str(e)}")
            
        except Exception as e:
            self.assert_test(False, "Excel export (no filters)", f"Exception: {str(e)}")
        
        # Test 2: Excel generation with category filter
        try:
            response = requests.get(f"{BASE_URL}/reports/excel?category=financial", headers=headers)
            
            self.assert_test(
                response.status_code == 200,
                "Excel export with category filter returns 200",
                f"Got {response.status_code}: {response.text[:200] if response.text else 'No response text'}"
            )
            
        except Exception as e:
            self.assert_test(False, "Excel export (category filter)", f"Exception: {str(e)}")
        
        # Test 3: Excel generation with status filter
        try:
            response = requests.get(f"{BASE_URL}/reports/excel?status=active", headers=headers)
            
            self.assert_test(
                response.status_code == 200,
                "Excel export with status filter returns 200",
                f"Got {response.status_code}: {response.text[:200] if response.text else 'No response text'}"
            )
            
        except Exception as e:
            self.assert_test(False, "Excel export (status filter)", f"Exception: {str(e)}")
        
        # Test 4: Excel generation with both filters
        try:
            response = requests.get(f"{BASE_URL}/reports/excel?category=operational&status=reviewing", headers=headers)
            
            self.assert_test(
                response.status_code == 200,
                "Excel export with both filters returns 200",
                f"Got {response.status_code}: {response.text[:200] if response.text else 'No response text'}"
            )
            
        except Exception as e:
            self.assert_test(False, "Excel export (both filters)", f"Exception: {str(e)}")
        
        # Test 5: Excel generation with no matching filters (edge case)
        try:
            response = requests.get(f"{BASE_URL}/reports/excel?category=nonexistent", headers=headers)
            
            self.assert_test(
                response.status_code == 200,
                "Excel export with no matching filters returns 200",
                f"Got {response.status_code}: {response.text[:200] if response.text else 'No response text'}"
            )
            
        except Exception as e:
            self.assert_test(False, "Excel export (no matches)", f"Exception: {str(e)}")
    
    def test_risk_score_calculation(self):
        """Test risk score calculation and validation"""
        print(f"\n🔍 Testing Risk Score Calculation...")
        
        headers = {"Authorization": f"Bearer {self.token}"}
        
        # Test case 1: Basic risk score calculation (likelihood * impact)
        test_risk = self.create_test_risk(
            "Score Test Risk 1", 
            "financial", 
            likelihood=25.0,  # 25%
            impact=100000,    # 100,000
            impact_unit="amount_usd"
        )
        
        if test_risk:
            expected_score = 25000  # 25% * 100,000 = 25,000
            actual_score = test_risk.get("inherent_score", 0)
            
            self.assert_test(
                abs(actual_score - expected_score) < 0.01,  # Allow for floating point precision
                "Risk score calculation (25% * 100,000 = 25,000)",
                f"Expected: {expected_score}, Got: {actual_score}"
            )
        
        # Test case 2: Different likelihood and impact values
        test_risk2 = self.create_test_risk(
            "Score Test Risk 2",
            "operational",
            likelihood=50.0,  # 50%
            impact=200000,    # 200,000
            impact_unit="amount_eur"
        )
        
        if test_risk2:
            expected_score = 100000  # 50% * 200,000 = 100,000
            actual_score = test_risk2.get("inherent_score", 0)
            
            self.assert_test(
                abs(actual_score - expected_score) < 0.01,
                "Risk score calculation (50% * 200,000 = 100,000)",
                f"Expected: {expected_score}, Got: {actual_score}"
            )
        
        # Test case 3: Residual risk score calculation
        test_risk3 = self.create_test_risk(
            "Score Test Risk 3",
            "market",
            likelihood=75.0,     # 75%
            impact=50000,        # 50,000
            impact_unit="amount_usd",
            residual_likelihood=30.0,  # 30%
            residual_impact=40000      # 40,000
        )
        
        if test_risk3:
            expected_inherent = 37500   # 75% * 50,000 = 37,500
            expected_residual = 12000   # 30% * 40,000 = 12,000
            
            actual_inherent = test_risk3.get("inherent_score", 0)
            actual_residual = test_risk3.get("residual_score", 0)
            
            self.assert_test(
                abs(actual_inherent - expected_inherent) < 0.01,
                "Inherent risk score calculation (75% * 50,000 = 37,500)",
                f"Expected: {expected_inherent}, Got: {actual_inherent}"
            )
            
            self.assert_test(
                abs(actual_residual - expected_residual) < 0.01,
                "Residual risk score calculation (30% * 40,000 = 12,000)",
                f"Expected: {expected_residual}, Got: {actual_residual}"
            )
    
    def test_6_level_risk_classification(self):
        """Test 6-level risk classification thresholds"""
        print(f"\n🔍 Testing 6-Level Risk Classification...")
        
        headers = {"Authorization": f"Bearer {self.token}"}
        
        # First, get the risk appetite thresholds to understand the classification
        try:
            response = requests.get(f"{BASE_URL}/risk-appetite/kri-thresholds", headers=headers)
            
            self.assert_test(
                response.status_code == 200,
                "Risk appetite thresholds endpoint accessible",
                f"Got {response.status_code}: {response.text[:200] if response.text else 'No response text'}"
            )
            
            if response.status_code == 200:
                thresholds = response.json()
                print(f"📊 Risk appetite thresholds: {json.dumps(thresholds, indent=2)}")
                
                # Test with KRI-based risk classification
                # Create a risk with KRI integration
                test_risk_kri = self.create_test_risk(
                    "KRI Classification Test",
                    "financial",
                    likelihood=80.0,  # 80%
                    impact=11,        # Raw impact value
                    impact_unit="score",
                    kri_id="fin_001",  # EBITDA KRI
                    kri_current_value=125000  # Should be 'low' level based on EBITDA thresholds
                )
                
                if test_risk_kri:
                    # Get the risk with appetite status
                    risk_response = requests.get(f"{BASE_URL}/risks-with-appetite-status", headers=headers)
                    
                    if risk_response.status_code == 200:
                        risks_with_status = risk_response.json()
                        
                        # Find our test risk
                        test_risk_status = None
                        for risk in risks_with_status:
                            if risk["id"] == test_risk_kri["id"]:
                                test_risk_status = risk
                                break
                        
                        if test_risk_status:
                            appetite_status = test_risk_status.get("priority_appetite_status", {})
                            
                            self.assert_test(
                                appetite_status.get("kri_based") == True,
                                "Risk with KRI ID shows kri_based=true",
                                f"Got kri_based: {appetite_status.get('kri_based')}"
                            )
                            
                            self.assert_test(
                                appetite_status.get("level") in ["very_low", "low", "medium", "high", "very_high", "critical"],
                                "Risk classification uses 6-level system",
                                f"Got level: {appetite_status.get('level')}"
                            )
                            
                            self.assert_test(
                                "color_rgb" in appetite_status,
                                "Risk classification includes color coding",
                                f"Missing color_rgb in: {appetite_status}"
                            )
                            
                            print(f"📊 KRI-based risk status: {json.dumps(appetite_status, indent=2)}")
                        else:
                            self.assert_test(False, "Find KRI test risk in appetite status", "Risk not found in appetite status response")
                    else:
                        self.assert_test(False, "Get risks with appetite status", f"Got {risk_response.status_code}")
                
        except Exception as e:
            self.assert_test(False, "6-level risk classification test", f"Exception: {str(e)}")
    
    def test_authentication_required(self):
        """Test that export endpoints require authentication"""
        print(f"\n🔍 Testing Authentication Requirements...")
        
        # Test PDF endpoint without authentication
        try:
            response = requests.get(f"{BASE_URL}/reports/pdf")
            
            self.assert_test(
                response.status_code in [401, 403],
                "PDF export requires authentication",
                f"Expected 401/403, got {response.status_code}"
            )
            
        except Exception as e:
            self.assert_test(False, "PDF export authentication test", f"Exception: {str(e)}")
        
        # Test Excel endpoint without authentication
        try:
            response = requests.get(f"{BASE_URL}/reports/excel")
            
            self.assert_test(
                response.status_code in [401, 403],
                "Excel export requires authentication",
                f"Expected 401/403, got {response.status_code}"
            )
            
        except Exception as e:
            self.assert_test(False, "Excel export authentication test", f"Exception: {str(e)}")
    
    def test_error_handling(self):
        """Test error handling for invalid parameters"""
        print(f"\n🔍 Testing Error Handling...")
        
        headers = {"Authorization": f"Bearer {self.token}"}
        
        # Test invalid category parameter
        try:
            response = requests.get(f"{BASE_URL}/reports/pdf?category=invalid_category", headers=headers)
            
            # Should still return 200 but with empty results or handle gracefully
            self.assert_test(
                response.status_code == 200,
                "PDF export handles invalid category gracefully",
                f"Got {response.status_code}: {response.text[:200] if response.text else 'No response text'}"
            )
            
        except Exception as e:
            self.assert_test(False, "PDF export invalid category test", f"Exception: {str(e)}")
        
        # Test invalid status parameter
        try:
            response = requests.get(f"{BASE_URL}/reports/excel?status=invalid_status", headers=headers)
            
            self.assert_test(
                response.status_code == 200,
                "Excel export handles invalid status gracefully",
                f"Got {response.status_code}: {response.text[:200] if response.text else 'No response text'}"
            )
            
        except Exception as e:
            self.assert_test(False, "Excel export invalid status test", f"Exception: {str(e)}")
    
    def run_all_tests(self):
        """Run all test suites"""
        print(f"🚀 Starting Export Functionality and Risk Classification Tests...")
        print(f"📍 Testing against: {BASE_URL}")
        
        # Authenticate first
        if not self.authenticate():
            print("❌ Authentication failed. Cannot proceed with tests.")
            return False
        
        try:
            # Run all test suites
            self.test_authentication_required()
            self.test_export_pdf_endpoint()
            self.test_export_excel_endpoint()
            self.test_risk_score_calculation()
            self.test_6_level_risk_classification()
            self.test_error_handling()
            
        finally:
            # Clean up test data
            print(f"\n🧹 Cleaning up test data...")
            self.cleanup_test_risks()
        
        # Print final summary
        self.print_summary()
        
        return self.failed == 0

def main():
    """Main test execution"""
    test_suite = ExportRiskClassificationTest()
    success = test_suite.run_all_tests()
    
    if success:
        print(f"\n🎉 All tests passed! Export functionality and risk classification are working correctly.")
        sys.exit(0)
    else:
        print(f"\n💥 Some tests failed. Please review the issues above.")
        sys.exit(1)

if __name__ == "__main__":
    main()