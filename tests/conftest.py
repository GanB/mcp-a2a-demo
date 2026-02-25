"""Pytest configuration."""

import os
import sys

# Ensure project root is on PYTHONPATH
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Force mock mode for tests
os.environ["MOCK_AWS"] = "true"
