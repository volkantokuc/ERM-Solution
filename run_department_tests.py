import unittest
import sys
import logging

# Import test classes
from department_breakdown_test import DepartmentBreakdownTest
from related_department_test import RelatedDepartmentTest

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

if __name__ == "__main__":
    # Create test suite
    test_suite = unittest.TestSuite()
    
    # Add tests from RelatedDepartmentTest
    related_department_tests = unittest.TestLoader().loadTestsFromTestCase(RelatedDepartmentTest)
    test_suite.addTest(related_department_tests)
    
    # Add tests from DepartmentBreakdownTest
    department_breakdown_tests = unittest.TestLoader().loadTestsFromTestCase(DepartmentBreakdownTest)
    test_suite.addTest(department_breakdown_tests)
    
    # Run tests
    print("\n===== STARTING RELATED DEPARTMENT FIELD TESTS =====\n")
    result = unittest.TextTestRunner(verbosity=2).run(test_suite)
    
    # Exit with appropriate status code
    sys.exit(not result.wasSuccessful())