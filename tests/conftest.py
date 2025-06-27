"""Test configuration and fixtures."""

import pytest
import tempfile
import shutil
from pathlib import Path


@pytest.fixture
def tmp_path():
    """Create a temporary directory for testing."""
    temp_dir = Path(tempfile.mkdtemp())
    yield temp_dir
    shutil.rmtree(temp_dir, ignore_errors=True)


@pytest.fixture
def sample_data():
    """Sample data for testing."""
    return {
        "users": {
            "user:1": b"alice",
            "user:2": b"bob",
            "user:3": b"charlie"
        },
        "configs": {
            "config:app": b'{"debug": true, "port": 8080}',
            "config:db": b'{"host": "localhost", "port": 5432}'
        },
        "sessions": {
            "session:abc123": b'{"user_id": 1, "expires": 1234567890}',
            "session:def456": b'{"user_id": 2, "expires": 1234567891}'
        }
    }