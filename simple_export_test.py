#!/usr/bin/env python3
"""
Simple Export and Risk Classification Test
"""

import requests
import json
import pandas as pd
import io

BASE_URL = 'https://6b372d52-87b2-4986-a9d1-9a7219989a5c.preview.emergentagent.com/api'

def test_export_functionality():
    """Test export functionality and risk classification"""
    
    # Authenticate
    auth_response = requests.post(f'{BASE_URL}/auth/login', json={
        'email': 'export_test@company.com',
        'password': 'password123'
    })
    
    if auth_response.status_code != 200:
        print('❌ Authentication failed')
        return False
    
    token = auth_response.json().get('access_token')
    headers = {'Authorization': f'Bearer {token}'}
    
    print('🔍 EXPORT FUNCTIONALITY & RISK CLASSIFICATION TEST')
    print('='*60)
    
    test_results = []
    
    # Test 1: PDF Export (no filters)
    print('\n1. Testing PDF Export (no filters)...')
    try:
        pdf_response = requests.get(f'{BASE_URL}/reports/pdf', headers=headers)
        success = (
            pdf_response.status_code == 200 and
            pdf_response.headers.get('content-type') == 'application/pdf' and
            'attachment' in pdf_response.headers.get('content-disposition', '') and
            len(pdf_response.content) > 1000
        )
        test_results.append(('PDF Export (no filters)', success))
        print(f'   Status: {pdf_response.status_code}')
        print(f'   Content-Type: {pdf_response.headers.get("content-type")}')
        print(f'   Size: {len(pdf_response.content)} bytes')
        print(f'   Result: {"✅ PASS" if success else "❌ FAIL"}')
    except Exception as e:
        test_results.append(('PDF Export (no filters)', False))
        print(f'   ❌ Exception: {e}')
    
    # Test 2: Excel Export (no filters)
    print('\n2. Testing Excel Export (no filters)...')
    try:
        excel_response = requests.get(f'{BASE_URL}/reports/excel', headers=headers)
        success = (
            excel_response.status_code == 200 and
            excel_response.headers.get('content-type') == 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet' and
            'attachment' in excel_response.headers.get('content-disposition', '') and
            len(excel_response.content) > 1000
        )
        test_results.append(('Excel Export (no filters)', success))
        print(f'   Status: {excel_response.status_code}')
        print(f'   Content-Type: {excel_response.headers.get("content-type")}')
        print(f'   Size: {len(excel_response.content)} bytes')
        
        # Validate Excel content
        if excel_response.status_code == 200:
            try:
                excel_data = pd.read_excel(io.BytesIO(excel_response.content))
                print(f'   Excel Columns: {len(excel_data.columns)}')
                print(f'   Excel Rows: {len(excel_data)}')
                print(f'   Sample Columns: {list(excel_data.columns)[:5]}')
            except Exception as e:
                print(f'   Excel parsing error: {e}')
                success = False
        
        print(f'   Result: {"✅ PASS" if success else "❌ FAIL"}')
    except Exception as e:
        test_results.append(('Excel Export (no filters)', False))
        print(f'   ❌ Exception: {e}')
    
    # Test 3: PDF Export with category filter
    print('\n3. Testing PDF Export (category filter)...')
    try:
        pdf_cat_response = requests.get(f'{BASE_URL}/reports/pdf?category=financial', headers=headers)
        success = (
            pdf_cat_response.status_code == 200 and
            pdf_cat_response.headers.get('content-type') == 'application/pdf'
        )
        test_results.append(('PDF Export (category filter)', success))
        print(f'   Status: {pdf_cat_response.status_code}')
        print(f'   Size: {len(pdf_cat_response.content)} bytes')
        print(f'   Result: {"✅ PASS" if success else "❌ FAIL"}')
    except Exception as e:
        test_results.append(('PDF Export (category filter)', False))
        print(f'   ❌ Exception: {e}')
    
    # Test 4: Excel Export with status filter
    print('\n4. Testing Excel Export (status filter)...')
    try:
        excel_status_response = requests.get(f'{BASE_URL}/reports/excel?status=active', headers=headers)
        success = (
            excel_status_response.status_code == 200 and
            excel_status_response.headers.get('content-type') == 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )
        test_results.append(('Excel Export (status filter)', success))
        print(f'   Status: {excel_status_response.status_code}')
        print(f'   Size: {len(excel_status_response.content)} bytes')
        print(f'   Result: {"✅ PASS" if success else "❌ FAIL"}')
    except Exception as e:
        test_results.append(('Excel Export (status filter)', False))
        print(f'   ❌ Exception: {e}')
    
    # Test 5: Risk Score Calculation
    print('\n5. Testing Risk Score Calculation...')
    try:
        test_risk_data = {
            'title': 'Export Test Risk - Score Validation',
            'description': 'Testing risk score calculation',
            'category': 'financial',
            'owner_id': 'test-user',
            'owner_name': 'Test User',
            'owner_email': 'test@company.com',
            'likelihood': 25.0,  # 25%
            'impact': 100000,    # 100,000
            'impact_unit': 'amount_usd',
            'residual_likelihood': 15.0,  # 15%
            'residual_impact': 80000      # 80,000
        }
        
        risk_response = requests.post(f'{BASE_URL}/risks', json=test_risk_data, headers=headers)
        if risk_response.status_code in [200, 201]:
            risk = risk_response.json()
            inherent_score = risk.get('inherent_score', 0)
            residual_score = risk.get('residual_score', 0)
            
            # Expected: 25% * 100,000 = 25,000 and 15% * 80,000 = 12,000
            inherent_correct = abs(inherent_score - 25000) < 0.01
            residual_correct = abs(residual_score - 12000) < 0.01
            success = inherent_correct and residual_correct
            
            test_results.append(('Risk Score Calculation', success))
            print(f'   Created risk ID: {risk["id"]}')
            print(f'   Inherent Score: {inherent_score} (Expected: 25000) {"✅" if inherent_correct else "❌"}')
            print(f'   Residual Score: {residual_score} (Expected: 12000) {"✅" if residual_correct else "❌"}')
            print(f'   Result: {"✅ PASS" if success else "❌ FAIL"}')
            
            # Cleanup
            requests.delete(f'{BASE_URL}/risks/{risk["id"]}', headers=headers)
            print(f'   ✅ Test risk cleaned up')
        else:
            test_results.append(('Risk Score Calculation', False))
            print(f'   ❌ Failed to create test risk: {risk_response.status_code}')
    except Exception as e:
        test_results.append(('Risk Score Calculation', False))
        print(f'   ❌ Exception: {e}')
    
    # Test 6: KRI-Based Risk Classification
    print('\n6. Testing KRI-Based Risk Classification...')
    try:
        kri_response = requests.get(f'{BASE_URL}/risks-with-appetite-status', headers=headers)
        if kri_response.status_code == 200:
            risks_with_status = kri_response.json()
            
            kri_based_count = 0
            total_risks = len(risks_with_status) if isinstance(risks_with_status, list) else 0
            
            if isinstance(risks_with_status, list):
                for risk in risks_with_status:
                    if isinstance(risk, dict):
                        status = risk.get('priority_appetite_status', {})
                        if isinstance(status, dict) and status.get('kri_based'):
                            kri_based_count += 1
            
            success = kri_response.status_code == 200 and total_risks > 0
            test_results.append(('KRI-Based Risk Classification', success))
            
            print(f'   Total risks with status: {total_risks}')
            print(f'   KRI-based risks found: {kri_based_count}')
            
            # Show sample risk classification levels
            if isinstance(risks_with_status, list) and len(risks_with_status) > 0:
                sample_risk = risks_with_status[0]
                if isinstance(sample_risk, dict):
                    status = sample_risk.get('priority_appetite_status', {})
                    print(f'   Sample Risk: {sample_risk.get("title", "Unknown")[:50]}...')
                    print(f'   Risk Level: {status.get("level")}')
                    print(f'   Risk Label: {status.get("label")}')
                    print(f'   KRI Based: {status.get("kri_based")}')
            
            print(f'   Result: {"✅ PASS" if success else "❌ FAIL"}')
        else:
            test_results.append(('KRI-Based Risk Classification', False))
            print(f'   ❌ Failed to get risks with appetite status: {kri_response.status_code}')
    except Exception as e:
        test_results.append(('KRI-Based Risk Classification', False))
        print(f'   ❌ Exception: {e}')
    
    # Test 7: Authentication Required
    print('\n7. Testing Authentication Requirements...')
    try:
        # Test without auth headers
        pdf_no_auth = requests.get(f'{BASE_URL}/reports/pdf')
        excel_no_auth = requests.get(f'{BASE_URL}/reports/excel')
        
        success = (
            pdf_no_auth.status_code in [401, 403] and
            excel_no_auth.status_code in [401, 403]
        )
        test_results.append(('Authentication Required', success))
        
        print(f'   PDF without auth: {pdf_no_auth.status_code}')
        print(f'   Excel without auth: {excel_no_auth.status_code}')
        print(f'   Result: {"✅ PASS" if success else "❌ FAIL"}')
    except Exception as e:
        test_results.append(('Authentication Required', False))
        print(f'   ❌ Exception: {e}')
    
    # Summary
    print('\n' + '='*60)
    print('TEST SUMMARY')
    print('='*60)
    
    passed = sum(1 for _, success in test_results if success)
    total = len(test_results)
    
    for test_name, success in test_results:
        status = "✅ PASS" if success else "❌ FAIL"
        print(f'{status} {test_name}')
    
    print(f'\nOverall: {passed}/{total} tests passed')
    
    if passed == total:
        print('\n🎉 ALL TESTS PASSED! Export functionality and risk classification are working correctly.')
        return True
    else:
        print(f'\n💥 {total - passed} tests failed. Please review the issues above.')
        return False

if __name__ == "__main__":
    test_export_functionality()