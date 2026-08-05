"""
Pytest configuration and fixtures for tests.
Provides mocking for external dependencies like Supabase SDK.
"""

import sys
from unittest.mock import Mock, MagicMock
import pytest


# Mock supabase SDK before importing app modules
# This handles compatibility issues with Python 3.14
sys.modules['supabase'] = MagicMock()
sys.modules['postgrest'] = MagicMock()
sys.modules['httpx'] = MagicMock()
sys.modules['httpcore'] = MagicMock()
sys.modules['realtime'] = MagicMock()
sys.modules['storage3'] = MagicMock()
