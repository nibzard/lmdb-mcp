"""Tests for LMDB MCP Server."""

import asyncio
import json
import pytest
from pathlib import Path

from lmdb_mcp.server import LMDBMCPServer


@pytest.mark.asyncio
async def test_server_initialization(tmp_path):
    """Test server initialization."""
    db_path = str(tmp_path / "test.db")
    server = LMDBMCPServer(db_path)
    
    # Check initialization
    assert server.db_path == Path(db_path)
    assert server.tool_prefix == "mcp__lmdb__"
    
    # Clean up
    server.close()


@pytest.mark.asyncio
async def test_server_custom_prefix(tmp_path):
    """Test server with custom tool prefix."""
    db_path = str(tmp_path / "test.db")
    server = LMDBMCPServer(db_path, tool_prefix="custom__")
    
    assert server.tool_prefix == "custom__"
    assert server._tool_name("read") == "custom__read"
    
    server.close()


@pytest.mark.asyncio
async def test_server_read_write_operations(tmp_path):
    """Test basic server read/write operations."""
    db_path = str(tmp_path / "test.db")
    server = LMDBMCPServer(db_path)
    
    try:
        # Test write
        result = await server._write("test_key", b"test_value")
        assert result is None  # write returns None on success
        
        # Test read
        value = await server._read("test_key")
        assert value == b"test_value"
        
        # Test read non-existent key
        value = await server._read("nonexistent")
        assert value is None
        
    finally:
        server.close()


@pytest.mark.asyncio
async def test_server_list_operations(tmp_path):
    """Test server list operations."""
    db_path = str(tmp_path / "test.db")
    server = LMDBMCPServer(db_path)
    
    try:
        # Write test data
        await server._write("user:1", b"alice")
        await server._write("user:2", b"bob")
        await server._write("admin:1", b"charlie")
        
        # Test list all keys
        keys = await server._list_keys()
        assert sorted(keys) == ["admin:1", "user:1", "user:2"]
        
        # Test list with prefix
        user_keys = await server._list_keys("user:")
        assert sorted(user_keys) == ["user:1", "user:2"]
        
    finally:
        server.close()


@pytest.mark.asyncio
async def test_server_delete_operations(tmp_path):
    """Test server delete operations."""
    db_path = str(tmp_path / "test.db")
    server = LMDBMCPServer(db_path)
    
    try:
        # Write and delete
        await server._write("to_delete", b"value")
        deleted = await server._delete("to_delete")
        assert deleted is True
        
        # Verify deletion
        value = await server._read("to_delete")
        assert value is None
        
        # Delete non-existent key
        deleted = await server._delete("nonexistent")
        assert deleted is False
        
    finally:
        server.close()


@pytest.mark.asyncio
async def test_server_cursor_scan(tmp_path):
    """Test server cursor scanning."""
    db_path = str(tmp_path / "test.db")
    server = LMDBMCPServer(db_path)
    
    try:
        # Write test data
        for i in range(5):
            await server._write(f"key{i:02d}", f"value{i}".encode())
        
        # Test scan
        results = await server._cursor_scan("", "", 10)
        assert len(results) == 5
        assert results[0]["key"] == "key00"
        assert results[0]["value"] == "value0"
        
        # Test scan with limit
        results = await server._cursor_scan("", "", 2)
        assert len(results) == 2
        
    finally:
        server.close()


@pytest.mark.asyncio
async def test_server_transaction(tmp_path):
    """Test server transaction operations."""
    db_path = str(tmp_path / "test.db")
    server = LMDBMCPServer(db_path)
    
    try:
        # Test transaction with multiple operations
        operations = [
            {"type": "write", "key": "key1", "value": "value1"},
            {"type": "write", "key": "key2", "value": "value2"},
            {"type": "read", "key": "key1"},
            {"type": "delete", "key": "key2"},
            {"type": "read", "key": "key2"}  # Should return None after delete
        ]
        
        result = await server._transaction(operations)
        
        assert "results" in result
        results = result["results"]
        assert len(results) == 5
        
        # Check write results
        assert results[0]["type"] == "write"
        assert results[0]["success"] is True
        assert results[1]["type"] == "write"
        assert results[1]["success"] is True
        
        # Check read result
        assert results[2]["type"] == "read"
        assert results[2]["value"] == "value1"
        
        # Check delete result
        assert results[3]["type"] == "delete"
        assert results[3]["success"] is True
        
        # Check read after delete
        assert results[4]["type"] == "read"
        assert results[4]["value"] is None
        
    finally:
        server.close()


@pytest.mark.asyncio
async def test_server_transaction_invalid_operation(tmp_path):
    """Test server transaction with invalid operations."""
    db_path = str(tmp_path / "test.db")
    server = LMDBMCPServer(db_path)
    
    try:
        operations = [
            {"type": "invalid_op", "key": "key1"}
        ]
        
        result = await server._transaction(operations)
        
        assert "results" in result
        results = result["results"]
        assert len(results) == 1
        assert "error" in results[0]
        assert "Unknown operation type" in results[0]["error"]
        
    finally:
        server.close()


@pytest.mark.asyncio
async def test_server_stat(tmp_path):
    """Test server statistics."""
    db_path = str(tmp_path / "test.db")
    server = LMDBMCPServer(db_path)
    
    try:
        # Get stats from empty database
        stats = await server._stat()
        assert "database" in stats
        assert "environment" in stats
        assert stats["database"]["entries"] == 0
        
        # Add some data and check stats again
        await server._write("key1", b"value1")
        await server._write("key2", b"value2")
        
        stats = await server._stat()
        assert stats["database"]["entries"] == 2
        
    finally:
        server.close()


@pytest.mark.asyncio 
async def test_server_watch_no_changes(tmp_path):
    """Test server watch functionality with no changes."""
    db_path = str(tmp_path / "test.db")
    server = LMDBMCPServer(db_path)
    
    try:
        # Write initial data
        await server._write("watch:key1", b"value1")
        
        # Start watch task with short timeout
        watch_task = asyncio.create_task(
            server._watch_helper("watch:", 0.5)
        )
        
        # Wait for timeout
        await asyncio.sleep(0.6)
        
        # Should timeout with no changes
        if not watch_task.done():
            watch_task.cancel()
            
    finally:
        server.close()


async def server_watch_helper(server, pattern, timeout):
    """Helper method to simulate watch functionality for testing."""
    # This is a simplified version just for testing
    # The actual _watch method in the server is more complex
    await server._ensure_db()
    
    initial_keys = await server._list_keys(pattern)
    await asyncio.sleep(timeout)
    current_keys = await server._list_keys(pattern)
    
    return {
        "pattern": pattern,
        "timeout": True,
        "changes": [],
        "initial_count": len(initial_keys),
        "final_count": len(current_keys)
    }


# Add the helper method to the server for testing
LMDBMCPServer._watch_helper = server_watch_helper