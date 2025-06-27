"""Test the plugin system functionality."""

import pytest
import tempfile
from pathlib import Path

from lmdb_mcp import AgentDatabase, LMDBWithPlugins


@pytest.mark.asyncio
async def test_agent_database_creation():
    """Test creating an agent database with plugins."""
    with tempfile.TemporaryDirectory() as temp_dir:
        db_path = Path(temp_dir) / "test_agent.lmdb"
        
        # Create a coding agent database
        async with AgentDatabase(
            workspace_path=db_path,
            agent_type="coding",
            estimated_size=10_485_760  # 10MB
        ) as db:
            # Check that plugins are loaded
            plugins = db.get_all_plugins()
            assert "memory_patterns" in plugins
            
            # Test basic functionality
            await db.create_namespace("test_project")
            
            # Store some structured data
            record_id = await db.store_structured_data(
                namespace="test_project",
                collection="tasks",
                data={
                    "title": "Implement feature X",
                    "status": "pending",
                    "priority": "high",
                }
            )
            
            assert record_id is not None
            
            # Retrieve the data
            retrieved = await db.get_structured_data(
                namespace="test_project",
                collection="tasks",
                id=record_id
            )
            
            assert retrieved is not None
            assert retrieved["title"] == "Implement feature X"
            assert retrieved["status"] == "pending"
            assert "created_at" in retrieved
            assert "updated_at" in retrieved


@pytest.mark.asyncio
async def test_memory_patterns_plugin():
    """Test the memory patterns plugin directly."""
    with tempfile.TemporaryDirectory() as temp_dir:
        db_path = Path(temp_dir) / "test_memory.lmdb"
        
        async with LMDBWithPlugins(
            path=db_path,
            plugins=["memory_patterns"]
        ) as db:
            memory_plugin = db.get_plugin("memory_patterns")
            assert memory_plugin is not None
            
            # Test collection creation
            await memory_plugin.create_collection(
                namespace="test",
                collection="users",
                schema={
                    "type": "object",
                    "properties": {
                        "name": {"type": "string"},
                        "email": {"type": "string"},
                        "age": {"type": "integer"}
                    },
                    "required": ["name", "email"]
                }
            )
            
            # Test record insertion
            user_id = await memory_plugin.insert_record(
                namespace="test",
                collection="users",
                data={
                    "name": "John Doe",
                    "email": "john@example.com",
                    "age": 30
                }
            )
            
            assert user_id is not None
            
            # Test record retrieval
            user = await memory_plugin.get_record("test", "users", user_id)
            assert user is not None
            assert user["name"] == "John Doe"
            assert user["email"] == "john@example.com"
            assert user["age"] == 30
            
            # Test schema validation
            with pytest.raises(ValueError, match="Required field"):
                await memory_plugin.insert_record(
                    namespace="test",
                    collection="users",
                    data={"name": "Jane Doe"}  # Missing required email
                )
            
            # Test collection listing
            collections = await memory_plugin.list_collections("test")
            assert "users" in collections
            
            # Test record listing
            users = await memory_plugin.list_records("test", "users")
            assert len(users) == 1
            assert users[0]["name"] == "John Doe"


@pytest.mark.asyncio
async def test_plugin_capabilities():
    """Test plugin capability reporting."""
    with tempfile.TemporaryDirectory() as temp_dir:
        db_path = Path(temp_dir) / "test_capabilities.lmdb"
        
        async with LMDBWithPlugins(
            path=db_path,
            plugins=["memory_patterns"]
        ) as db:
            capabilities = db.get_capabilities()
            assert "memory_patterns" in capabilities
            
            memory_caps = capabilities["memory_patterns"]
            assert "structured_storage" in memory_caps.features
            assert "schema_validation" in memory_caps.features
            assert len(memory_caps.data_patterns) > 0
            assert len(memory_caps.operations) > 0


@pytest.mark.asyncio
async def test_key_routing():
    """Test that keys are routed to the correct plugin."""
    with tempfile.TemporaryDirectory() as temp_dir:
        db_path = Path(temp_dir) / "test_routing.lmdb"
        
        async with LMDBWithPlugins(
            path=db_path,
            plugins=["memory_patterns"]
        ) as db:
            # Test key routing
            plugin = db.get_plugin_for_key("/test/collection/record123")
            assert plugin is not None
            assert plugin.name == "memory_patterns"
            
            # Test non-matching key
            plugin = db.get_plugin_for_key("/some/random/path")
            # Should still match memory_patterns with its flexible patterns
            assert plugin is None or plugin.name == "memory_patterns"


if __name__ == "__main__":
    pytest.main([__file__])