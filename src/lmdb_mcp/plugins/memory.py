"""Memory patterns plugin providing structured data management."""

from __future__ import annotations

import json
import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional, Union, TYPE_CHECKING

from .base import LMDBPlugin, PluginCapabilities, DataPattern, Operation

if TYPE_CHECKING:
    from ..core import LMDBMCP


class AsyncMCPAdapter:
    """Adapter to make sync LMDBMCP work with async interface."""

    def __init__(self, mcp: LMDBMCP):
        """Initialize with sync MCP instance."""
        self.mcp = mcp

    async def read(self, key: str) -> Optional[str]:
        """Async read that works with sync MCP."""
        data = self.mcp.read(key)
        if data:
            return data.decode()
        return None

    async def write(self, key: str, value: str) -> None:
        """Async write that works with sync MCP."""
        self.mcp.write(key, value.encode())

    async def delete(self, key: str) -> None:
        """Async delete that works with sync MCP."""
        self.mcp.delete(key)

    async def list_keys(self, prefix: str = "") -> List[str]:
        """Async list_keys that works with sync MCP."""
        return self.mcp.list_keys(prefix)


class MemoryPatternsPlugin(LMDBPlugin):
    """Plugin providing structured memory patterns with schema validation.
    
    This plugin enables organized data storage using namespaces, collections,
    and structured key patterns. It provides the foundation for other plugins
    that need organized data access.
    """
    
    # Plugin metadata
    name = "memory_patterns"
    version = "1.0.0"
    description = "Structured memory patterns with schema validation"
    author = "APEX Team"
    
    # Schema patterns this plugin manages
    schema_patterns = [
        "/{namespace}/{collection}/{id}",
        "/{namespace}/index/{collection}/{field}",
        "/{namespace}/metadata/{collection}",
        "/{namespace}/schema/{collection}",
        "/{namespace}/stats",
    ]
    
    # This plugin provides foundational patterns
    reserved_namespaces = {"system", "global"}
    shared_namespaces = {"projects", "cache", "temp"}
    
    def __init__(self):
        super().__init__()
        self.mcp: Optional[AsyncMCPAdapter] = None
    
    async def initialize(self, core: LMDBMCP, config: Dict[str, Any]) -> None:
        """Initialize the memory patterns plugin."""
        await super().initialize(core, config)
        self.mcp = AsyncMCPAdapter(core)
        
        # Initialize global schemas storage
        await self._ensure_global_schemas()
    
    def get_capabilities(self) -> PluginCapabilities:
        """Return plugin capabilities."""
        return PluginCapabilities(
            features={
                "structured_storage",
                "schema_validation", 
                "namespaces",
                "collections",
                "indexing",
                "metadata",
            },
            data_patterns=[
                DataPattern(
                    name="collection_record",
                    pattern="/{namespace}/{collection}/{id}",
                    description="Individual records in a collection",
                    schema={
                        "type": "object",
                        "properties": {
                            "id": {"type": "string"},
                            "created_at": {"type": "string", "format": "date-time"},
                            "updated_at": {"type": "string", "format": "date-time"},
                        },
                        "required": ["id"]
                    },
                    indexes=["created_at", "updated_at"],
                ),
                DataPattern(
                    name="collection_metadata",
                    pattern="/{namespace}/metadata/{collection}",
                    description="Metadata about collections",
                    schema={
                        "type": "object", 
                        "properties": {
                            "name": {"type": "string"},
                            "schema": {"type": "object"},
                            "created_at": {"type": "string", "format": "date-time"},
                            "record_count": {"type": "integer"},
                        }
                    }
                ),
            ],
            operations=[
                Operation(
                    name="create_collection",
                    description="Create a new collection with schema",
                    parameters={
                        "type": "object",
                        "properties": {
                            "namespace": {"type": "string"},
                            "collection": {"type": "string"},
                            "schema": {"type": "object"},
                        },
                        "required": ["namespace", "collection"]
                    },
                    performance="fast"
                ),
                Operation(
                    name="insert_record",
                    description="Insert a record into a collection",
                    parameters={
                        "type": "object",
                        "properties": {
                            "namespace": {"type": "string"},
                            "collection": {"type": "string"},
                            "id": {"type": "string"},
                            "data": {"type": "object"},
                        },
                        "required": ["namespace", "collection", "data"]
                    },
                    performance="fast"
                ),
                Operation(
                    name="get_record",
                    description="Get a record by ID",
                    parameters={
                        "type": "object", 
                        "properties": {
                            "namespace": {"type": "string"},
                            "collection": {"type": "string"},
                            "id": {"type": "string"},
                        },
                        "required": ["namespace", "collection", "id"]
                    },
                    performance="fast"
                ),
            ],
            performance={
                "read_speed": "fast",
                "write_speed": "fast", 
                "memory_usage": "low",
                "disk_usage": "low",
            },
            constraints={
                "max_key_length": 255,
                "supports_transactions": True,
                "supports_async": True,
            }
        )
    
    # Core collection operations
    
    async def create_collection(
        self, 
        namespace: str, 
        collection: str, 
        schema: Optional[Dict[str, Any]] = None
    ) -> None:
        """Create a new collection with optional schema.
        
        Args:
            namespace: Namespace for the collection
            collection: Collection name
            schema: JSON schema for validation (optional)
        """
        # Validate namespace and collection names
        self._validate_name(namespace, "namespace")
        self._validate_name(collection, "collection")
        
        metadata = {
            "name": collection,
            "namespace": namespace,
            "schema": schema or {},
            "created_at": datetime.now().isoformat(),
            "updated_at": datetime.now().isoformat(),
            "record_count": 0,
            "version": "1.0.0",
        }
        
        # Store collection metadata
        metadata_key = self._format_key(
            "/{namespace}/metadata/{collection}",
            namespace=namespace,
            collection=collection
        )
        await self.mcp.write(metadata_key, json.dumps(metadata))
        
        # Store schema if provided
        if schema:
            schema_key = self._format_key(
                "/{namespace}/schema/{collection}",
                namespace=namespace,
                collection=collection
            )
            await self.mcp.write(schema_key, json.dumps(schema))
    
    async def insert_record(
        self,
        namespace: str,
        collection: str,
        data: Dict[str, Any],
        id: Optional[str] = None
    ) -> str:
        """Insert a record into a collection.
        
        Args:
            namespace: Namespace containing the collection
            collection: Collection name
            data: Record data to insert
            id: Optional record ID (generated if not provided)
            
        Returns:
            Record ID
        """
        # Generate ID if not provided
        if not id:
            id = str(uuid.uuid4())
        
        # Ensure required timestamps
        now = datetime.now().isoformat()
        if "created_at" not in data:
            data["created_at"] = now
        data["updated_at"] = now
        data["id"] = id
        
        # Validate against schema if exists
        await self._validate_record(namespace, collection, data)
        
        # Store record
        record_key = self._format_key(
            "/{namespace}/{collection}/{id}",
            namespace=namespace,
            collection=collection,
            id=id
        )
        await self.mcp.write(record_key, json.dumps(data))
        
        # Update collection metadata
        await self._update_collection_stats(namespace, collection, 1)
        
        return id
    
    async def get_record(
        self, 
        namespace: str, 
        collection: str, 
        id: str
    ) -> Optional[Dict[str, Any]]:
        """Get a record by ID.
        
        Args:
            namespace: Namespace containing the collection
            collection: Collection name  
            id: Record ID
            
        Returns:
            Record data or None if not found
        """
        record_key = self._format_key(
            "/{namespace}/{collection}/{id}",
            namespace=namespace,
            collection=collection,
            id=id
        )
        
        data = await self.mcp.read(record_key)
        if data:
            return json.loads(data)
        return None
    
    async def update_record(
        self,
        namespace: str,
        collection: str,
        id: str,
        updates: Dict[str, Any],
        partial: bool = True
    ) -> bool:
        """Update a record.
        
        Args:
            namespace: Namespace containing the collection
            collection: Collection name
            id: Record ID  
            updates: Updates to apply
            partial: If True, merge updates; if False, replace record
            
        Returns:
            True if record was updated, False if not found
        """
        # Get existing record
        existing = await self.get_record(namespace, collection, id)
        if not existing:
            return False
        
        if partial:
            # Merge updates
            existing.update(updates)
            data = existing
        else:
            # Replace record
            data = updates.copy()
            data["id"] = id
            if "created_at" not in data and "created_at" in existing:
                data["created_at"] = existing["created_at"]
        
        # Update timestamp
        data["updated_at"] = datetime.now().isoformat()
        
        # Validate against schema
        await self._validate_record(namespace, collection, data)
        
        # Store updated record
        record_key = self._format_key(
            "/{namespace}/{collection}/{id}",
            namespace=namespace,
            collection=collection,
            id=id
        )
        await self.mcp.write(record_key, json.dumps(data))
        
        return True
    
    async def delete_record(
        self, 
        namespace: str, 
        collection: str, 
        id: str
    ) -> bool:
        """Delete a record.
        
        Args:
            namespace: Namespace containing the collection
            collection: Collection name
            id: Record ID
            
        Returns:
            True if record was deleted, False if not found
        """
        record_key = self._format_key(
            "/{namespace}/{collection}/{id}",
            namespace=namespace,
            collection=collection,
            id=id
        )
        
        # Check if record exists
        existing = await self.mcp.read(record_key)
        if not existing:
            return False
        
        # Delete record
        await self.mcp.delete(record_key)
        
        # Update collection stats
        await self._update_collection_stats(namespace, collection, -1)
        
        return True
    
    async def list_records(
        self,
        namespace: str,
        collection: str,
        limit: Optional[int] = None,
        offset: int = 0
    ) -> List[Dict[str, Any]]:
        """List records in a collection.
        
        Args:
            namespace: Namespace containing the collection
            collection: Collection name
            limit: Maximum records to return
            offset: Number of records to skip
            
        Returns:
            List of records
        """
        prefix = f"/{namespace}/{collection}/"
        keys = await self.mcp.list_keys(prefix)
        
        # Sort keys and apply pagination
        keys.sort()
        if offset > 0:
            keys = keys[offset:]
        if limit:
            keys = keys[:limit]
        
        # Fetch records
        records = []
        for key in keys:
            data = await self.mcp.read(key)
            if data:
                records.append(json.loads(data))
        
        return records
    
    # Collection management
    
    async def get_collection_metadata(
        self, 
        namespace: str, 
        collection: str
    ) -> Optional[Dict[str, Any]]:
        """Get collection metadata.
        
        Args:
            namespace: Namespace containing the collection
            collection: Collection name
            
        Returns:
            Collection metadata or None if not found
        """
        metadata_key = self._format_key(
            "/{namespace}/metadata/{collection}",
            namespace=namespace,
            collection=collection
        )
        
        data = await self.mcp.read(metadata_key)
        if data:
            return json.loads(data)
        return None
    
    async def list_collections(self, namespace: str) -> List[str]:
        """List all collections in a namespace.
        
        Args:
            namespace: Namespace to list collections from
            
        Returns:
            List of collection names
        """
        prefix = f"/{namespace}/metadata/"
        keys = await self.mcp.list_keys(prefix)
        
        # Extract collection names from metadata keys
        collections = []
        for key in keys:
            parts = key.split("/")
            if len(parts) >= 4:  # /{namespace}/metadata/{collection}
                collections.append(parts[3])
        
        return sorted(collections)
    
    async def delete_collection(self, namespace: str, collection: str) -> bool:
        """Delete an entire collection.
        
        Args:
            namespace: Namespace containing the collection
            collection: Collection name
            
        Returns:
            True if collection was deleted
        """
        # Delete all records in collection
        prefix = f"/{namespace}/{collection}/"
        record_keys = await self.mcp.list_keys(prefix)
        for key in record_keys:
            await self.mcp.delete(key)
        
        # Delete metadata
        metadata_key = f"/{namespace}/metadata/{collection}"
        await self.mcp.delete(metadata_key)
        
        # Delete schema
        schema_key = f"/{namespace}/schema/{collection}"
        await self.mcp.delete(schema_key)
        
        return True
    
    # Schema operations
    
    async def get_collection_schema(
        self, 
        namespace: str, 
        collection: str
    ) -> Optional[Dict[str, Any]]:
        """Get collection schema.
        
        Args:
            namespace: Namespace containing the collection
            collection: Collection name
            
        Returns:
            Schema dictionary or None if no schema
        """
        schema_key = self._format_key(
            "/{namespace}/schema/{collection}",
            namespace=namespace,
            collection=collection
        )
        
        data = await self.mcp.read(schema_key)
        if data:
            return json.loads(data)
        return None
    
    async def update_collection_schema(
        self,
        namespace: str,
        collection: str,
        schema: Dict[str, Any]
    ) -> None:
        """Update collection schema.
        
        Args:
            namespace: Namespace containing the collection
            collection: Collection name
            schema: New schema
        """
        schema_key = self._format_key(
            "/{namespace}/schema/{collection}",
            namespace=namespace,
            collection=collection
        )
        await self.mcp.write(schema_key, json.dumps(schema))
        
        # Update metadata
        metadata = await self.get_collection_metadata(namespace, collection)
        if metadata:
            metadata["schema"] = schema
            metadata["updated_at"] = datetime.now().isoformat()
            
            metadata_key = self._format_key(
                "/{namespace}/metadata/{collection}",
                namespace=namespace,
                collection=collection
            )
            await self.mcp.write(metadata_key, json.dumps(metadata))
    
    # Utility methods
    
    def _format_key(self, pattern: str, **kwargs) -> str:
        """Format a key pattern with variables.
        
        Args:
            pattern: Key pattern with {variable} placeholders
            **kwargs: Variable values
            
        Returns:
            Formatted key
        """
        return pattern.format(**kwargs)
    
    def _validate_name(self, name: str, type_name: str) -> None:
        """Validate namespace or collection name.
        
        Args:
            name: Name to validate
            type_name: Type of name (for error messages)
            
        Raises:
            ValueError: If name is invalid
        """
        if not name:
            raise ValueError(f"{type_name} cannot be empty")
        
        if not isinstance(name, str):
            raise ValueError(f"{type_name} must be a string")
        
        # Check for invalid characters - allow / for namespaces
        if type_name == "namespace":
            invalid_chars = {'\\', ':', '*', '?', '"', '<', '>', '|'}
        else:
            invalid_chars = {'/', '\\', ':', '*', '?', '"', '<', '>', '|'}
            
        if any(char in name for char in invalid_chars):
            raise ValueError(f"{type_name} contains invalid characters: {invalid_chars}")
        
        if len(name) > 200:  # Increased limit for namespaces with paths
            raise ValueError(f"{type_name} too long (max 200 characters)")
    
    async def _validate_record(
        self, 
        namespace: str, 
        collection: str, 
        data: Dict[str, Any]
    ) -> None:
        """Validate record against collection schema.
        
        Args:
            namespace: Namespace containing the collection
            collection: Collection name
            data: Record data to validate
            
        Raises:
            ValueError: If record doesn't match schema
        """
        schema = await self.get_collection_schema(namespace, collection)
        if not schema:
            return  # No schema to validate against
        
        # Basic JSON schema validation
        # In a production system, you'd use a proper JSON schema validator
        if "type" in schema and schema["type"] == "object":
            if not isinstance(data, dict):
                raise ValueError("Record must be an object")
            
            # Check required fields
            required = schema.get("required", [])
            for field in required:
                if field not in data:
                    raise ValueError(f"Required field '{field}' missing")
            
            # Check field types
            properties = schema.get("properties", {})
            for field, value in data.items():
                if field in properties:
                    field_schema = properties[field]
                    expected_type = field_schema.get("type")
                    
                    if expected_type == "string" and not isinstance(value, str):
                        raise ValueError(f"Field '{field}' must be a string")
                    elif expected_type == "integer" and not isinstance(value, int):
                        raise ValueError(f"Field '{field}' must be an integer")
                    elif expected_type == "number" and not isinstance(value, (int, float)):
                        raise ValueError(f"Field '{field}' must be a number")
                    elif expected_type == "boolean" and not isinstance(value, bool):
                        raise ValueError(f"Field '{field}' must be a boolean")
                    elif expected_type == "array" and not isinstance(value, list):
                        raise ValueError(f"Field '{field}' must be an array")
                    elif expected_type == "object" and not isinstance(value, dict):
                        raise ValueError(f"Field '{field}' must be an object")
    
    async def _update_collection_stats(
        self, 
        namespace: str, 
        collection: str, 
        delta: int
    ) -> None:
        """Update collection statistics.
        
        Args:
            namespace: Namespace containing the collection
            collection: Collection name
            delta: Change in record count
        """
        metadata = await self.get_collection_metadata(namespace, collection)
        if metadata:
            metadata["record_count"] = metadata.get("record_count", 0) + delta
            metadata["updated_at"] = datetime.now().isoformat()
            
            metadata_key = self._format_key(
                "/{namespace}/metadata/{collection}",
                namespace=namespace,
                collection=collection
            )
            await self.mcp.write(metadata_key, json.dumps(metadata))
    
    async def _ensure_global_schemas(self) -> None:
        """Ensure global schema storage is initialized."""
        global_schemas_key = "/global/schemas"
        existing = await self.mcp.read(global_schemas_key)
        
        if not existing:
            initial_schemas = {
                "version": "1.0.0",
                "created_at": datetime.now().isoformat(),
                "schemas": {},
            }
            await self.mcp.write(global_schemas_key, json.dumps(initial_schemas))