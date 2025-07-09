#!/usr/bin/env python3
import unittest
import sys
import logging
from risk_appetite_consistency_test import RiskAppetiteConsistencyTest

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def run_risk_appetite_consistency_tests():
    """Run tests to verify risk appetite state management and persistence"""
    logger.info("Starting risk appetite consistency testing...")
    
    # Create test suite with all tests from RiskAppetiteConsistencyTest
    suite = unittest.TestLoader().loadTestsFromTestCase(RiskAppetiteConsistencyTest)
    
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
    success = run_risk_appetite_consistency_tests()
    sys.exit(0 if success else 1)