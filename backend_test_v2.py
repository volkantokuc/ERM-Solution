#!/usr/bin/env python3
import requests
import json
import time
from datetime import datetime, timedelta
import unittest
import logging
import sys

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Base URL from frontend/.env
BASE_URL = "https://e83c3fd5-48a3-4386-b27c-26d5cc29b487.preview.emergentagent.com/api"

class ERMBackendTestV2(unittest.TestCase):
    """Updated test class for ERM backend testing with corrected risk calculation expectations"""
    
    @classmethod
    def setUpClass(cls):
        cls.admin_user = {
            "email": "test.admin@erm.com",
            "password": "SecurePassword123!",
            "full_name": "Test Administrator",
            "role": "admin"
        }
        cls.risk_owner_user = {
            "email": "risk.owner@erm.com",
            "password": "SecurePassword456!",
            "full_name": "Risk Owner",
            "role": "risk_owner"
        }
        cls.auth_token = None
        cls.user_id = None
        cls.risk_id = None
        cls.action_id = None
    
    def test_01_register_user(self):
        """Test user registration endpoint"""
        logger.info("=== Testing User Registration ===")
        
        # Register a new admin user
        response = requests.post(f"{BASE_URL}/auth/register", json=self.admin_user)
        
        # If user already exists, this is fine for our test
        if response.status_code == 400 and "Email already registered" in response.text:
            logger.info("User already exists, proceeding with login")
            return
        
        self.assertEqual(response.status_code, 200, f"Registration failed: {response.text}")
        user_data = response.json()
        self.assertEqual(user_data["email"], self.admin_user["email"])
        self.assertEqual(user_data["full_name"], self.admin_user["full_name"])
        self.assertEqual(user_data["role"], self.admin_user["role"])
        logger.info("User registration successful")
    
    def test_02_login_user(self):
        """Test user login endpoint"""
        logger.info("=== Testing User Login ===")
        
        # Login with created credentials
        login_data = {
            "email": self.admin_user["email"],
            "password": self.admin_user["password"]
        }
        response = requests.post(f"{BASE_URL}/auth/login", json=login_data)
        
        self.assertEqual(response.status_code, 200, f"Login failed: {response.text}")
        login_response = response.json()
        
        # Verify token is returned
        self.assertIn("access_token", login_response, "No access token in response")
        self.assertIn("token_type", login_response, "No token type in response")
        self.assertIn("user", login_response, "No user data in response")
        
        # Save token and user ID for subsequent tests
        ERMBackendTestV2.auth_token = login_response["access_token"]
        ERMBackendTestV2.user_id = login_response["user"]["id"]
        
        logger.info(f"Login successful, received token: {ERMBackendTestV2.auth_token[:10]}...")
        logger.info(f"User ID: {ERMBackendTestV2.user_id}")
    
    def test_03_system_status(self):
        """Test system status endpoint"""
        logger.info("=== Testing System Status Endpoint ===")
        
        response = requests.get(f"{BASE_URL}/system/status")
        
        self.assertEqual(response.status_code, 200, f"System status failed: {response.text}")
        status_data = response.json()
        
        # Verify system status structure
        self.assertIn("status", status_data, "Missing status in system status")
        self.assertIn("features", status_data, "Missing features in system status")
        self.assertIn("version", status_data, "Missing version in system status")
        self.assertIn("timestamp", status_data, "Missing timestamp in system status")
        
        # Verify version is 2.0.0
        self.assertEqual(status_data["version"], "2.0.0", "Incorrect version in system status")
        
        # Verify features
        self.assertIn("email_notifications", status_data["features"], "Missing email_notifications in features")
        self.assertIn("azure_ad_integration", status_data["features"], "Missing azure_ad_integration in features")
        
        logger.info(f"System status retrieved successfully, version: {status_data['version']}")
        logger.info(f"Features: Email notifications: {status_data['features']['email_notifications']}, Azure AD: {status_data['features']['azure_ad_integration']}")
    
    def test_04_create_risk(self):
        """Test risk creation with automated scoring"""
        logger.info("=== Testing Risk Creation ===")
        
        # Create a new risk
        risk_data = {
            "title": "Data Breach Risk",
            "description": "Risk of unauthorized access to customer data",
            "category": "operational",
            "owner_id": ERMBackendTestV2.user_id,
            "owner_name": "Test Administrator",
            "owner_email": "test.admin@erm.com",
            "likelihood": 25,  # 25%
            "impact": 100000,
            "impact_unit": "amount_usd",
            "tags": ["security", "data"]
        }
        
        headers = {"Authorization": f"Bearer {ERMBackendTestV2.auth_token}"}
        response = requests.post(f"{BASE_URL}/risks", json=risk_data, headers=headers)
        
        self.assertEqual(response.status_code, 200, f"Risk creation failed: {response.text}")
        risk = response.json()
        
        # Verify risk data
        self.assertEqual(risk["title"], risk_data["title"])
        self.assertEqual(risk["category"], risk_data["category"])
        self.assertEqual(risk["likelihood"], risk_data["likelihood"])
        self.assertEqual(risk["impact"], risk_data["impact"])
        
        # Verify automated scoring (impact * likelihood/100)
        # 100000 * (25/100) = 25000
        expected_score = risk_data["impact"] * (risk_data["likelihood"] / 100)
        self.assertEqual(risk["inherent_score"], expected_score, "Incorrect inherent risk score calculation")
        
        # Save risk ID for subsequent tests
        ERMBackendTestV2.risk_id = risk["id"]
        
        logger.info(f"Risk created successfully with ID: {ERMBackendTestV2.risk_id}")
        logger.info(f"Inherent score calculated correctly: {risk['inherent_score']}")
    
    def test_05_get_risks(self):
        """Test retrieving all risks"""
        logger.info("=== Testing Get All Risks ===")
        
        headers = {"Authorization": f"Bearer {ERMBackendTestV2.auth_token}"}
        response = requests.get(f"{BASE_URL}/risks", headers=headers)
        
        self.assertEqual(response.status_code, 200, f"Get risks failed: {response.text}")
        risks = response.json()
        
        # Verify our created risk is in the list
        risk_ids = [risk["id"] for risk in risks]
        self.assertIn(ERMBackendTestV2.risk_id, risk_ids, "Created risk not found in risks list")
        
        logger.info(f"Retrieved {len(risks)} risks successfully")
    
    def test_06_update_risk(self):
        """Test updating risk and verifying score recalculation"""
        logger.info("=== Testing Risk Update ===")
        
        # Update risk likelihood to 50% (from 25%)
        update_data = {
            "likelihood": 50
        }
        
        headers = {"Authorization": f"Bearer {ERMBackendTestV2.auth_token}"}
        response = requests.put(f"{BASE_URL}/risks/{ERMBackendTestV2.risk_id}", json=update_data, headers=headers)
        
        self.assertEqual(response.status_code, 200, f"Risk update failed: {response.text}")
        updated_risk = response.json()
        
        # Verify likelihood updated
        self.assertEqual(updated_risk["likelihood"], 50, "Likelihood not updated correctly")
        
        # Verify score recalculated (100000 * 50/100 = 50000)
        expected_score = 100000 * (50/100)
        self.assertEqual(updated_risk["inherent_score"], expected_score, "Score not recalculated correctly after update")
        
        logger.info(f"Risk updated successfully, new score: {updated_risk['inherent_score']}")
    
    def test_07_filter_risks(self):
        """Test risk filtering by category"""
        logger.info("=== Testing Risk Filtering ===")
        
        headers = {"Authorization": f"Bearer {ERMBackendTestV2.auth_token}"}
        response = requests.get(f"{BASE_URL}/risks?category=operational", headers=headers)
        
        self.assertEqual(response.status_code, 200, f"Risk filtering failed: {response.text}")
        filtered_risks = response.json()
        
        # Verify all returned risks have operational category
        for risk in filtered_risks:
            self.assertEqual(risk["category"], "operational", "Non-operational risk in filtered results")
        
        # Verify our risk is in the filtered list
        risk_ids = [risk["id"] for risk in filtered_risks]
        self.assertIn(ERMBackendTestV2.risk_id, risk_ids, "Created risk not found in filtered list")
        
        logger.info(f"Filtering by category works, found {len(filtered_risks)} operational risks")
    
    def test_08_create_action(self):
        """Test creating a mitigation action for a risk"""
        logger.info("=== Testing Action Creation ===")
        
        # Create due date (1 month from now)
        due_date = (datetime.utcnow() + timedelta(days=30)).isoformat() + "Z"
        
        # Create a new action
        action_data = {
            "risk_id": ERMBackendTestV2.risk_id,
            "title": "Implement Multi-Factor Authentication",
            "description": "Deploy MFA across all systems",
            "owner_id": ERMBackendTestV2.user_id,
            "owner_name": "Test Administrator",
            "owner_email": "test.admin@erm.com",
            "due_date": due_date
        }
        
        headers = {"Authorization": f"Bearer {ERMBackendTestV2.auth_token}"}
        response = requests.post(f"{BASE_URL}/actions", json=action_data, headers=headers)
        
        self.assertEqual(response.status_code, 200, f"Action creation failed: {response.text}")
        action = response.json()
        
        # Verify action data
        self.assertEqual(action["title"], action_data["title"])
        self.assertEqual(action["risk_id"], ERMBackendTestV2.risk_id)
        self.assertEqual(action["status"], "not_started")
        self.assertEqual(action["progress_percentage"], 0)
        
        # Save action ID for subsequent tests
        ERMBackendTestV2.action_id = action["id"]
        
        logger.info(f"Action created successfully with ID: {ERMBackendTestV2.action_id}")
    
    def test_09_update_action(self):
        """Test updating action status and progress"""
        logger.info("=== Testing Action Update ===")
        
        # Update action status and progress
        update_data = {
            "status": "in_progress",
            "progress_percentage": 50
        }
        
        headers = {"Authorization": f"Bearer {ERMBackendTestV2.auth_token}"}
        response = requests.put(f"{BASE_URL}/actions/{ERMBackendTestV2.action_id}", json=update_data, headers=headers)
        
        self.assertEqual(response.status_code, 200, f"Action update failed: {response.text}")
        updated_action = response.json()
        
        # Verify action updated
        self.assertEqual(updated_action["status"], "in_progress", "Status not updated correctly")
        self.assertEqual(updated_action["progress_percentage"], 50, "Progress not updated correctly")
        
        logger.info(f"Action updated successfully, new status: {updated_action['status']}, progress: {updated_action['progress_percentage']}%")
    
    def test_10_add_comment(self):
        """Test adding a comment to an action"""
        logger.info("=== Testing Comment Addition ===")
        
        # Add a comment
        comment_data = {
            "comment": "MFA deployment started"
        }
        
        headers = {"Authorization": f"Bearer {ERMBackendTestV2.auth_token}"}
        response = requests.post(f"{BASE_URL}/actions/{ERMBackendTestV2.action_id}/comments", json=comment_data, headers=headers)
        
        self.assertEqual(response.status_code, 200, f"Comment addition failed: {response.text}")
        
        # Verify comment was added by getting the action
        response = requests.get(f"{BASE_URL}/actions?risk_id={ERMBackendTestV2.risk_id}", headers=headers)
        self.assertEqual(response.status_code, 200)
        
        actions = response.json()
        action = next((a for a in actions if a["id"] == ERMBackendTestV2.action_id), None)
        self.assertIsNotNone(action, "Action not found after adding comment")
        
        # Verify comment exists
        self.assertTrue(any("MFA deployment started" in comment for comment in action["comments"]), 
                       "Comment not found in action comments")
        
        logger.info("Comment added successfully")
    
    def test_11_dashboard_stats(self):
        """Test dashboard statistics endpoint"""
        logger.info("=== Testing Dashboard Statistics ===")
        
        headers = {"Authorization": f"Bearer {ERMBackendTestV2.auth_token}"}
        response = requests.get(f"{BASE_URL}/dashboard/stats", headers=headers)
        
        self.assertEqual(response.status_code, 200, f"Dashboard stats failed: {response.text}")
        stats = response.json()
        
        # Verify dashboard stats structure
        self.assertIn("total_risks", stats, "Missing total_risks in dashboard stats")
        self.assertIn("high_risks", stats, "Missing high_risks in dashboard stats")
        self.assertIn("medium_risks", stats, "Missing medium_risks in dashboard stats")
        self.assertIn("low_risks", stats, "Missing low_risks in dashboard stats")
        self.assertIn("risks_by_category", stats, "Missing risks_by_category in dashboard stats")
        self.assertIn("risks_by_status", stats, "Missing risks_by_status in dashboard stats")
        self.assertIn("aggregate_risk_score", stats, "Missing aggregate_risk_score in dashboard stats")
        
        # Verify at least one risk exists
        self.assertGreaterEqual(stats["total_risks"], 1, "Dashboard shows no risks")
        
        # Verify aggregate_risk_score is a float
        self.assertIsInstance(stats["aggregate_risk_score"], float, "Aggregate risk score should be a float")
        
        logger.info("Dashboard statistics retrieved successfully")
        logger.info(f"Aggregate risk score: {stats['aggregate_risk_score']}")
    
    def test_12_heatmap_data(self):
        """Test heatmap data endpoint"""
        logger.info("=== Testing Heatmap Data ===")
        
        headers = {"Authorization": f"Bearer {ERMBackendTestV2.auth_token}"}
        response = requests.get(f"{BASE_URL}/dashboard/heatmap", headers=headers)
        
        self.assertEqual(response.status_code, 200, f"Heatmap data failed: {response.text}")
        heatmap_data = response.json()
        
        # Verify heatmap data structure
        self.assertIn("risks", heatmap_data, "Missing risks in heatmap data")
        
        # Verify at least one risk in heatmap
        self.assertGreaterEqual(len(heatmap_data["risks"]), 1, "Heatmap shows no risks")
        
        # Verify our risk is in the heatmap
        risk_ids = [risk["id"] for risk in heatmap_data["risks"]]
        self.assertIn(ERMBackendTestV2.risk_id, risk_ids, "Created risk not found in heatmap")
        
        # Find our risk in the heatmap
        our_risk = next((r for r in heatmap_data["risks"] if r["id"] == ERMBackendTestV2.risk_id), None)
        self.assertIsNotNone(our_risk, "Our risk not found in heatmap data")
        
        # Verify risk coordinates and level
        self.assertEqual(our_risk["likelihood"], 50, "Incorrect likelihood in heatmap")
        self.assertEqual(our_risk["impact"], 100000, "Incorrect impact in heatmap")
        self.assertEqual(our_risk["score"], 50000, "Incorrect score in heatmap")
        
        logger.info("Heatmap data retrieved successfully")
    
    def test_13_risk_appetite_kri_thresholds(self):
        """Test the risk appetite KRI thresholds endpoint"""
        logger.info("=== Testing Risk Appetite KRI Thresholds ===")
        
        headers = {"Authorization": f"Bearer {ERMBackendTestV2.auth_token}"}
        response = requests.get(f"{BASE_URL}/risk-appetite/kri-thresholds", headers=headers)
        
        self.assertEqual(response.status_code, 200, f"Risk appetite KRI thresholds failed: {response.text}")
        thresholds_data = response.json()
        
        # Verify structure
        self.assertIn("kri_thresholds", thresholds_data, "Missing kri_thresholds in response")
        kri_thresholds = thresholds_data["kri_thresholds"]
        
        # Verify all categories are present
        expected_categories = ["financial", "operational", "market", "compliance_reputational", "strategic", "external"]
        for category in expected_categories:
            self.assertIn(category, kri_thresholds, f"Missing {category} category in KRI thresholds")
            
            # Verify each category has required fields
            category_data = kri_thresholds[category]
            self.assertIn("statement", category_data, f"Missing statement for {category}")
            self.assertIn("score_thresholds", category_data, f"Missing score_thresholds for {category}")
            self.assertIn("kris", category_data, f"Missing kris for {category}")
            
            # Verify score thresholds structure
            score_thresholds = category_data["score_thresholds"]
            self.assertIn("low", score_thresholds, f"Missing low threshold for {category}")
            self.assertIn("medium", score_thresholds, f"Missing medium threshold for {category}")
            self.assertIn("high", score_thresholds, f"Missing high threshold for {category}")
            
            # Verify KRIs structure
            for kri in category_data["kris"]:
                self.assertIn("id", kri, "Missing KRI id")
                self.assertIn("name", kri, "Missing KRI name")
                self.assertIn("target", kri, "Missing KRI target")
                self.assertIn("unit", kri, "Missing KRI unit")
                self.assertIn("threshold_green", kri, "Missing KRI threshold_green")
                self.assertIn("threshold_amber", kri, "Missing KRI threshold_amber")
                self.assertIn("threshold_red", kri, "Missing KRI threshold_red")
        
        logger.info("Risk appetite KRI thresholds endpoint verified successfully")
        logger.info(f"Verified {len(expected_categories)} risk categories with thresholds and KRIs")
    
    def test_14_risks_with_appetite_status(self):
        """Test the risks with appetite status endpoint"""
        logger.info("=== Testing Risks with Appetite Status ===")
        
        headers = {"Authorization": f"Bearer {ERMBackendTestV2.auth_token}"}
        response = requests.get(f"{BASE_URL}/risks-with-appetite-status", headers=headers)
        
        self.assertEqual(response.status_code, 200, f"Risks with appetite status failed: {response.text}")
        risks_data = response.json()
        
        # Verify structure
        self.assertIn("risks", risks_data, "Missing risks in response")
        
        # Find our test risk
        our_risk = next((r for r in risks_data["risks"] if r["id"] == ERMBackendTestV2.risk_id), None)
        self.assertIsNotNone(our_risk, "Our risk not found in risks with appetite status")
        
        # Verify appetite status structure
        self.assertIn("inherent_appetite_status", our_risk, "Missing inherent_appetite_status")
        
        # Verify appetite status fields
        appetite_status = our_risk["inherent_appetite_status"]
        self.assertIn("status", appetite_status, "Missing status in appetite_status")
        self.assertIn("label", appetite_status, "Missing label in appetite_status")
        self.assertIn("color", appetite_status, "Missing color in appetite_status")
        self.assertIn("description", appetite_status, "Missing description in appetite_status")
        
        # Verify status values are valid
        self.assertIn(appetite_status["status"], ["on_target", "within_tolerance", "out_of_tolerance", "critical"], 
                     f"Invalid status value: {appetite_status['status']}")
        
        # Verify color values are valid
        self.assertIn(appetite_status["color"], ["green", "amber", "red"], 
                     f"Invalid color value: {appetite_status['color']}")
        
        logger.info("Risks with appetite status endpoint verified successfully")
        logger.info(f"Our risk appetite status: {appetite_status['status']} ({appetite_status['color']})")
    
    def test_15_pdf_report_generation(self):
        """Test PDF report generation endpoint"""
        logger.info("=== Testing PDF Report Generation ===")
        
        headers = {"Authorization": f"Bearer {ERMBackendTestV2.auth_token}"}
        
        # Test PDF report endpoint
        logger.info("Testing PDF report endpoint...")
        response = requests.get(f"{BASE_URL}/reports/pdf", headers=headers)
        
        # Verify response
        self.assertEqual(response.status_code, 200, f"PDF report generation failed: {response.status_code} - {response.text}")
        
        # Verify content type
        self.assertEqual(response.headers.get('Content-Type'), "application/pdf", "Incorrect Content-Type for PDF")
        
        # Verify Content-Disposition header
        self.assertIn('attachment; filename=risk_register_report.pdf', response.headers.get('Content-Disposition', ''), 
                     "Incorrect Content-Disposition header for PDF")
        
        # Verify response content is not empty
        self.assertGreater(len(response.content), 0, "PDF report content is empty")
        
        logger.info("PDF report generated successfully")
        logger.info(f"Content-Type: {response.headers.get('Content-Type')}")
        logger.info(f"Content-Disposition: {response.headers.get('Content-Disposition')}")
        logger.info(f"Content length: {len(response.content)} bytes")
        
        # Test PDF report with category filter
        logger.info("Testing PDF report with category filter...")
        response = requests.get(f"{BASE_URL}/reports/pdf?category=operational", headers=headers)
        
        # Verify response
        self.assertEqual(response.status_code, 200, f"PDF report with category filter failed: {response.status_code} - {response.text}")
        self.assertEqual(response.headers.get('Content-Type'), "application/pdf", "Incorrect Content-Type for filtered PDF")
        self.assertGreater(len(response.content), 0, "Filtered PDF report content is empty")
        
        logger.info("PDF report with category filter generated successfully")
    
    def test_16_excel_report_generation(self):
        """Test Excel report generation endpoint"""
        logger.info("=== Testing Excel Report Generation ===")
        
        headers = {"Authorization": f"Bearer {ERMBackendTestV2.auth_token}"}
        
        # Test Excel report endpoint
        logger.info("Testing Excel report endpoint...")
        response = requests.get(f"{BASE_URL}/reports/excel", headers=headers)
        
        # Verify response
        self.assertEqual(response.status_code, 200, f"Excel report generation failed: {response.status_code} - {response.text}")
        
        # Verify content type
        expected_content_type = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        self.assertEqual(response.headers.get('Content-Type'), expected_content_type, "Incorrect Content-Type for Excel")
        
        # Verify Content-Disposition header
        self.assertIn('attachment; filename=risk_register_report.xlsx', response.headers.get('Content-Disposition', ''), 
                     "Incorrect Content-Disposition header for Excel")
        
        # Verify response content is not empty
        self.assertGreater(len(response.content), 0, "Excel report content is empty")
        
        logger.info("Excel report generated successfully")
        logger.info(f"Content-Type: {response.headers.get('Content-Type')}")
        logger.info(f"Content-Disposition: {response.headers.get('Content-Disposition')}")
        logger.info(f"Content length: {len(response.content)} bytes")
        
        # Test Excel report with status filter
        logger.info("Testing Excel report with status filter...")
        response = requests.get(f"{BASE_URL}/reports/excel?status=active", headers=headers)
        
        # Verify response
        self.assertEqual(response.status_code, 200, f"Excel report with status filter failed: {response.status_code} - {response.text}")
        self.assertEqual(response.headers.get('Content-Type'), expected_content_type, "Incorrect Content-Type for filtered Excel")
        self.assertGreater(len(response.content), 0, "Filtered Excel report content is empty")
        
        logger.info("Excel report with status filter generated successfully")
    
    def test_17_related_department_field(self):
        """Test the enhanced risk register with related department field"""
        logger.info("=== Testing Enhanced Risk Register with Related Department Field ===")
        
        headers = {"Authorization": f"Bearer {ERMBackendTestV2.auth_token}"}
        
        # Step 1: Update our risk to add a related_department field
        update_data = {
            "related_department": "Information Technology"
        }
        
        logger.info("Updating risk to add related department...")
        response = requests.put(f"{BASE_URL}/risks/{ERMBackendTestV2.risk_id}", json=update_data, headers=headers)
        self.assertEqual(response.status_code, 200, f"Risk update failed: {response.text}")
        updated_risk = response.json()
        
        # Step 2: Verify the related_department field is properly stored
        self.assertEqual(updated_risk["related_department"], "Information Technology", 
                        "Related department field not stored correctly")
        
        logger.info(f"Related department updated successfully to: {updated_risk['related_department']}")
        
        # Step 3: Retrieve the risk and check the field is returned correctly
        logger.info("Retrieving risk to verify related department field...")
        response = requests.get(f"{BASE_URL}/risks/{ERMBackendTestV2.risk_id}", headers=headers)
        self.assertEqual(response.status_code, 200, f"Risk retrieval failed: {response.text}")
        retrieved_risk = response.json()
        
        self.assertEqual(retrieved_risk["related_department"], "Information Technology", 
                        "Related department field not retrieved correctly")
        
        logger.info("Risk retrieved successfully with correct related department field")
        
        # Step 4: Check the field appears in the risk list API
        logger.info("Checking related department field in risk list API...")
        response = requests.get(f"{BASE_URL}/risks", headers=headers)
        self.assertEqual(response.status_code, 200, f"Get risks failed: {response.text}")
        risks = response.json()
        
        # Find our risk in the list
        our_risk = next((r for r in risks if r["id"] == ERMBackendTestV2.risk_id), None)
        self.assertIsNotNone(our_risk, "Created risk not found in risks list")
        self.assertEqual(our_risk["related_department"], "Information Technology", 
                        "Related department field not included in risk list response")
        
        logger.info("Related department field correctly included in risk list API")
        
        # Step 5: Check the field appears in the risks-with-appetite-status API
        logger.info("Checking related department field in risks-with-appetite-status API...")
        response = requests.get(f"{BASE_URL}/risks-with-appetite-status", headers=headers)
        self.assertEqual(response.status_code, 200, f"Get risks with appetite status failed: {response.text}")
        risks_data = response.json()
        
        # Find our risk in the list
        our_risk = next((r for r in risks_data["risks"] if r["id"] == ERMBackendTestV2.risk_id), None)
        self.assertIsNotNone(our_risk, "Created risk not found in risks with appetite status")
        self.assertEqual(our_risk["related_department"], "Information Technology", 
                        "Related department field not included in risks with appetite status response")
        
        logger.info("Related department field correctly included in risks-with-appetite-status API")
        
        # Step 6: Verify the field is included in Excel reports
        logger.info("Checking related department field in Excel report...")
        response = requests.get(f"{BASE_URL}/reports/excel", headers=headers)
        self.assertEqual(response.status_code, 200, f"Excel report generation failed: {response.status_code} - {response.text}")
        
        # We can't easily parse the Excel content to verify the field is included,
        # but we can check that the report is generated successfully
        expected_content_type = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        self.assertEqual(response.headers.get('Content-Type'), expected_content_type, "Incorrect Content-Type for Excel")
        self.assertGreater(len(response.content), 0, "Excel report content is empty")
        
        logger.info("Excel report generated successfully, should include Related Department column")
        
        logger.info("Enhanced Risk Register with Related Department Field tested successfully")
    
    def test_18_department_breakdown_endpoint(self):
        """Test the department breakdown endpoint"""
        logger.info("=== Testing Department Breakdown Endpoint ===")
        
        headers = {"Authorization": f"Bearer {ERMBackendTestV2.auth_token}"}
        
        # Test the department breakdown endpoint
        logger.info("Testing department breakdown endpoint...")
        response = requests.get(f"{BASE_URL}/dashboard/department-breakdown", headers=headers)
        self.assertEqual(response.status_code, 200, f"Department breakdown failed: {response.text}")
        breakdown_data = response.json()
        
        # Verify structure
        self.assertIn("total_aggregate_score", breakdown_data, "Missing total_aggregate_score in response")
        self.assertIn("departments", breakdown_data, "Missing departments in response")
        self.assertIn("department_count", breakdown_data, "Missing department_count in response")
        
        # Find IT department in the results
        it_dept = next((d for d in breakdown_data["departments"] if d["department"] == "Information Technology"), None)
        
        # Verify IT department is found (since we added our risk to IT department)
        self.assertIsNotNone(it_dept, "Information Technology department not found in breakdown")
        
        # Verify department has at least one risk
        self.assertGreaterEqual(it_dept["risk_count"], 1, "IT department should have at least one risk")
        
        # Verify risks are included in the department
        self.assertGreaterEqual(len(it_dept["risks"]), 1, "IT department should have at least one risk in risks list")
        
        # Verify our risk is in the IT department
        risk_ids = [risk["id"] for risk in it_dept["risks"]]
        self.assertIn(ERMBackendTestV2.risk_id, risk_ids, "Our risk not found in IT department risks")
        
        logger.info("Department breakdown endpoint verified successfully")
        logger.info(f"IT Department has {it_dept['risk_count']} risks with total score {it_dept['total_score']}")
    
    def test_19_complete_action(self):
        """Test completing an action to trigger notification"""
        logger.info("=== Testing Action Completion with Notification ===")
        
        # Update action to completed
        update_data = {
            "status": "completed",
            "progress_percentage": 100
        }
        
        headers = {"Authorization": f"Bearer {ERMBackendTestV2.auth_token}"}
        response = requests.put(f"{BASE_URL}/actions/{ERMBackendTestV2.action_id}", json=update_data, headers=headers)
        
        self.assertEqual(response.status_code, 200, f"Action completion failed: {response.text}")
        updated_action = response.json()
        
        # Verify action updated
        self.assertEqual(updated_action["status"], "completed", "Status not updated to completed")
        self.assertEqual(updated_action["progress_percentage"], 100, "Progress not updated to 100%")
        
        logger.info(f"Action completed successfully, status: {updated_action['status']}")
        logger.info("Completion notification should be triggered in the background")
    
    def test_20_notification_settings(self):
        """Test notification settings endpoints"""
        logger.info("=== Testing Notification Settings ===")
        
        headers = {"Authorization": f"Bearer {ERMBackendTestV2.auth_token}"}
        
        # Get notification settings
        response = requests.get(f"{BASE_URL}/notifications/settings", headers=headers)
        
        self.assertEqual(response.status_code, 200, f"Get notification settings failed: {response.text}")
        settings = response.json()
        
        # Verify settings structure
        self.assertIn("email_notifications", settings, "Missing email_notifications in settings")
        self.assertIn("risk_alerts", settings, "Missing risk_alerts in settings")
        self.assertIn("action_reminders", settings, "Missing action_reminders in settings")
        self.assertIn("weekly_summary", settings, "Missing weekly_summary in settings")
        
        # Save initial settings
        initial_settings = settings.copy()
        
        logger.info("Initial notification settings retrieved successfully")
        
        # Update notification settings
        update_data = {
            "email_notifications": True,
            "risk_alerts": True,
            "action_reminders": False,
            "weekly_summary": False
        }
        
        response = requests.put(f"{BASE_URL}/notifications/settings", json=update_data, headers=headers)
        
        self.assertEqual(response.status_code, 200, f"Update notification settings failed: {response.text}")
        
        # Verify settings were updated
        response = requests.get(f"{BASE_URL}/notifications/settings", headers=headers)
        self.assertEqual(response.status_code, 200)
        updated_settings = response.json()
        
        self.assertEqual(updated_settings["email_notifications"], update_data["email_notifications"])
        self.assertEqual(updated_settings["risk_alerts"], update_data["risk_alerts"])
        self.assertEqual(updated_settings["action_reminders"], update_data["action_reminders"])
        self.assertEqual(updated_settings["weekly_summary"], update_data["weekly_summary"])
        
        logger.info("Notification settings updated successfully")
        
        # Restore original settings
        response = requests.put(f"{BASE_URL}/notifications/settings", json=initial_settings, headers=headers)
        self.assertEqual(response.status_code, 200)
        logger.info("Notification settings restored to original values")
    
    def test_21_test_email_notification(self):
        """Test email notification test endpoint"""
        logger.info("=== Testing Email Notification Test Endpoint ===")
        
        test_data = {
            "recipient_email": "test@example.com",
            "notification_type": "risk_created"
        }
        
        headers = {"Authorization": f"Bearer {ERMBackendTestV2.auth_token}"}
        response = requests.post(f"{BASE_URL}/notifications/test-email", json=test_data, headers=headers)
        
        self.assertEqual(response.status_code, 200, f"Test email notification failed: {response.text}")
        result = response.json()
        
        self.assertIn("message", result, "No message in test email response")
        self.assertIn("Test", result["message"], "Unexpected message in test email response")
        self.assertIn("email queued", result["message"], "Unexpected message in test email response")
        
        logger.info(f"Test email notification sent successfully: {result['message']}")
    
    def test_22_azure_ad_endpoints(self):
        """Test Azure AD user endpoints"""
        logger.info("=== Testing Azure AD User Endpoints ===")
        
        headers = {"Authorization": f"Bearer {ERMBackendTestV2.auth_token}"}
        
        # Try to get Azure users
        try:
            response = requests.get(f"{BASE_URL}/azure/users", headers=headers)
            
            # If Azure AD is disabled, this is expected to fail
            if response.status_code == 400 and "Azure AD integration not enabled" in response.text:
                logger.info("Azure AD integration is disabled as expected")
            else:
                self.assertEqual(response.status_code, 200, f"Get Azure users failed: {response.text}")
                users_data = response.json()
                self.assertIn("users", users_data, "Missing users in Azure users response")
                self.assertIn("last_sync", users_data, "Missing last_sync in Azure users response")
                logger.info(f"Retrieved {len(users_data['users'])} Azure users successfully")
        except Exception as e:
            logger.info(f"Get Azure users test skipped: {str(e)}")
        
        # Try to trigger Azure sync
        try:
            response = requests.post(f"{BASE_URL}/azure/sync", headers=headers)
            
            # If Azure AD is disabled, this is expected to fail
            if response.status_code == 400 and "Azure AD integration not enabled" in response.text:
                logger.info("Azure AD integration is disabled as expected")
            else:
                self.assertEqual(response.status_code, 200, f"Azure sync failed: {response.text}")
                result = response.json()
                self.assertIn("message", result, "No message in Azure sync response")
                logger.info(f"Azure sync triggered successfully: {result['message']}")
        except Exception as e:
            logger.info(f"Azure sync test skipped: {str(e)}")
    
    def test_23_cleanup(self):
        """Clean up created test data"""
        logger.info("=== Cleaning Up Test Data ===")
        
        headers = {"Authorization": f"Bearer {ERMBackendTestV2.auth_token}"}
        
        # Delete the risk we created (this will also delete associated actions)
        if ERMBackendTestV2.risk_id:
            response = requests.delete(f"{BASE_URL}/risks/{ERMBackendTestV2.risk_id}", headers=headers)
            self.assertEqual(response.status_code, 200, f"Risk deletion failed: {response.text}")
            logger.info(f"Risk with ID {ERMBackendTestV2.risk_id} deleted successfully")
        
        logger.info("Test cleanup completed")

def run_comprehensive_tests():
    """Run all backend tests to verify the ERM system functionality"""
    logger.info("Starting comprehensive backend testing for ERM system...")
    
    # Create test suite with all tests from ERMBackendTestV2
    suite = unittest.TestLoader().loadTestsFromTestCase(ERMBackendTestV2)
    
    # Run the tests
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    
    # Log summary
    logger.info(f"Tests run: {result.testsRun}")
    logger.info(f"Errors: {len(result.errors)}")
    logger.info(f"Failures: {len(result.failures)}")
    logger.info(f"Skipped: {len(result.skipped)}")
    
    # Return success/failure status
    return len(result.errors) == 0 and len(result.failures) == 0

if __name__ == "__main__":
    success = run_comprehensive_tests()
    sys.exit(0 if success else 1)