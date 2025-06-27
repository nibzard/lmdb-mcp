"""Tests for LMDBMCP core functionality."""

import pytest
from pathlib import Path

from lmdb_mcp.core import LMDBMCP


def test_lmdb_basic_operations(tmp_path):
    """Test basic LMDB read, write, list, and delete operations."""
    db_path = tmp_path / "test.db"
    
    with LMDBMCP(db_path) as db:
        # Test write and read
        db.write("foo", b"bar")
        assert db.read("foo") == b"bar"
        
        # Test read non-existent key
        assert db.read("nonexistent") is None
        
        # Test list keys
        assert db.list_keys() == ["foo"]
        
        # Test delete
        assert db.delete("foo") is True
        assert db.read("foo") is None
        assert db.list_keys() == []
        
        # Test delete non-existent key
        assert db.delete("nonexistent") is False


def test_lmdb_prefix_filtering(tmp_path):
    """Test prefix filtering functionality."""
    db_path = tmp_path / "test.db"
    
    with LMDBMCP(db_path) as db:
        # Write test data
        db.write("user:1", b"alice")
        db.write("user:2", b"bob")
        db.write("admin:1", b"charlie")
        db.write("guest", b"diana")
        
        # Test prefix filtering
        user_keys = db.list_keys("user:")
        assert sorted(user_keys) == ["user:1", "user:2"]
        
        admin_keys = db.list_keys("admin:")
        assert admin_keys == ["admin:1"]
        
        all_keys = db.list_keys()
        assert sorted(all_keys) == ["admin:1", "guest", "user:1", "user:2"]


def test_lmdb_cursor_scan(tmp_path):
    """Test cursor scanning functionality."""
    db_path = tmp_path / "test.db"
    
    with LMDBMCP(db_path) as db:
        # Write test data
        for i in range(10):
            db.write(f"key{i:02d}", f"value{i}".encode())
        
        # Test scan all
        results = db.cursor_scan()
        assert len(results) == 10
        assert results[0] == ("key00", b"value0")
        
        # Test scan with start
        results = db.cursor_scan(start="key05")
        assert len(results) == 5
        assert results[0][0] == "key05"
        
        # Test scan with end
        results = db.cursor_scan(end="key04")
        assert len(results) == 5
        assert results[-1][0] == "key04"
        
        # Test scan with start and end
        results = db.cursor_scan(start="key03", end="key06")
        assert len(results) == 4
        assert results[0][0] == "key03"
        assert results[-1][0] == "key06"
        
        # Test scan with limit
        results = db.cursor_scan(limit=3)
        assert len(results) == 3


def test_lmdb_stats(tmp_path):
    """Test database statistics."""
    db_path = tmp_path / "test.db"
    
    with LMDBMCP(db_path) as db:
        # Empty database stats
        stats = db.stat()
        assert stats['entries'] == 0
        
        # Add some data
        for i in range(5):
            db.write(f"key{i}", f"value{i}".encode())
        
        # Check stats again
        stats = db.stat()
        assert stats['entries'] == 5
        assert 'depth' in stats
        assert 'page_size' in stats


def test_lmdb_context_manager(tmp_path):
    """Test context manager functionality."""
    db_path = tmp_path / "test.db"
    
    # Test normal usage
    with LMDBMCP(db_path) as db:
        db.write("test", b"value")
        assert db.read("test") == b"value"
    
    # Database should be closed after context exit
    # This is mainly to ensure no errors occur during cleanup


def test_lmdb_directory_creation(tmp_path):
    """Test that parent directories are created."""
    db_path = tmp_path / "nested" / "deep" / "test.db"
    
    # Should not raise error even if directories don't exist
    with LMDBMCP(db_path) as db:
        db.write("test", b"value")
        assert db.read("test") == b"value"
    
    # Check that directory was created
    assert db_path.parent.exists()


def test_lmdb_large_values(tmp_path):
    """Test handling of large values."""
    db_path = tmp_path / "test.db"
    
    with LMDBMCP(db_path, map_size=10_000_000) as db:  # 10MB
        # Test with a reasonably large value
        large_value = b"x" * 1000  # 1KB
        db.write("large", large_value)
        assert db.read("large") == large_value


def test_lmdb_unicode_keys(tmp_path):
    """Test handling of unicode keys."""
    db_path = tmp_path / "test.db"
    
    with LMDBMCP(db_path) as db:
        # Test unicode keys
        db.write("测试", b"test_value")
        db.write("café", b"coffee")
        
        assert db.read("测试") == b"test_value"
        assert db.read("café") == b"coffee"
        
        keys = db.list_keys()
        assert "测试" in keys
        assert "café" in keys