"""
ml-service/scripts/run_api_tests.py
Direct executable API test script.
"""

from tests.test_api import *

if __name__ == "__main__":
    import pytest
    pytest.main(["-v", "ml-service/tests/test_api.py"])
