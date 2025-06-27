"""Enhanced LMDB core with plugin support."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Optional, TYPE_CHECKING

from .core import LMDBMCP
from .plugins import PluginManager

if TYPE_CHECKING:
    from .plugins.base import LMDBPlugin


class LMDBWithPlugins(LMDBMCP):
    """Enhanced LMDB wrapper with plugin support.
    
    This class extends the basic LMDB wrapper with a plugin system that allows
    modular extension of functionality. Plugins can provide features like:
    - Structured data patterns
    - Query capabilities  
    - Caching strategies
    - Backup/restore
    - Domain-specific logic
    """
    
    def __init__(
        self, 
        path: Path | str, 
        map_size: int = 1_073_741_824,
        plugins: Optional[List[str]] = None,
        plugin_config: Optional[Dict[str, Dict[str, Any]]] = None
    ):
        """Initialize LMDB with plugins.
        
        Args:
            path: Path to LMDB database directory
            map_size: Maximum size database may grow to
            plugins: List of plugin names to load
            plugin_config: Configuration for each plugin
        """
        super().__init__(path, map_size)
        
        self.plugin_manager = PluginManager(self)
        self._plugins_to_load = plugins or []
        self._plugin_config = plugin_config or {}
        self._plugins_loaded = False
    
    async def initialize_plugins(self) -> None:
        """Initialize the plugin system."""
        if self._plugins_loaded:
            return
            
        if self._plugins_to_load:
            await self.plugin_manager.load_plugins(
                self._plugins_to_load,
                self._plugin_config
            )
        
        self._plugins_loaded = True
    
    async def shutdown(self) -> None:
        """Shutdown database and all plugins."""
        if self._plugins_loaded:
            await self.plugin_manager.shutdown_plugins()
        
        self.close()
    
    def get_plugin(self, name: str) -> Optional[LMDBPlugin]:
        """Get a loaded plugin by name."""
        return self.plugin_manager.get_plugin(name)
    
    def get_all_plugins(self) -> Dict[str, LMDBPlugin]:
        """Get all loaded plugins."""
        return self.plugin_manager.get_all_plugins()
    
    def get_plugin_for_key(self, key: str) -> Optional[LMDBPlugin]:
        """Find the plugin that handles a specific key."""
        return self.plugin_manager.get_plugin_for_key(key)
    
    def get_capabilities(self) -> Dict[str, Any]:
        """Get capabilities of all loaded plugins."""
        return self.plugin_manager.get_plugin_capabilities()
    
    # Context manager support
    async def __aenter__(self):
        """Async context manager entry."""
        await self.initialize_plugins()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit."""
        await self.shutdown()


class AgentDatabase(LMDBWithPlugins):
    """Database customized for AI agents.
    
    This class provides a high-level interface for AI agents to work with
    structured data using appropriate plugins for their domain.
    """
    
    def __init__(
        self,
        workspace_path: Path | str,
        agent_type: str = "general",
        estimated_size: int = 1_073_741_824,
        custom_plugins: Optional[List[str]] = None,
        custom_config: Optional[Dict[str, Any]] = None
    ):
        """Initialize database for an AI agent.
        
        Args:
            workspace_path: Path to agent's workspace
            agent_type: Type of agent (coding, analysis, chat, etc.)
            estimated_size: Expected database size
            custom_plugins: Additional plugins to load
            custom_config: Custom configuration
        """
        # Determine plugins based on agent type
        base_plugins = self._get_plugins_for_agent_type(agent_type)
        if custom_plugins:
            base_plugins.extend(custom_plugins)
        
        # Build configuration
        config = self._get_config_for_agent_type(agent_type)
        if custom_config:
            config.update(custom_config)
        
        super().__init__(
            path=workspace_path,
            map_size=estimated_size,
            plugins=base_plugins,
            plugin_config=config
        )
        
        self.agent_type = agent_type
    
    def _get_plugins_for_agent_type(self, agent_type: str) -> List[str]:
        """Get recommended plugins for agent type."""
        # For now, only use plugins that are actually implemented
        available_plugins = ["memory_patterns"]
        
        plugin_sets = {
            "coding": [
                "memory_patterns",  # Structured data
                # "query_engine",     # Search capabilities (TODO)
                # "cache_manager",    # Cache build artifacts (TODO)
                # "context_service",  # Handle large files (TODO)
            ],
            "analysis": [
                "memory_patterns",  # Structured data
                # "query_engine",     # Complex queries (TODO)
                # "snapshot_manager", # Data versioning (TODO)
                # "cache_manager",    # Cache computations (TODO)
            ],
            "chat": [
                "memory_patterns",  # Conversation history
                # "context_service",  # Long conversations (TODO)
                # "cache_manager",    # Response caching (TODO)
            ],
            "general": [
                "memory_patterns",  # Basic structured storage
            ]
        }
        
        requested = plugin_sets.get(agent_type, plugin_sets["general"])
        # Filter to only available plugins
        return [p for p in requested if p in available_plugins]
    
    def _get_config_for_agent_type(self, agent_type: str) -> Dict[str, Dict[str, Any]]:
        """Get recommended configuration for agent type."""
        configs = {
            "coding": {
                "cache_manager": {
                    "default_ttl": 3600,  # 1 hour for build artifacts
                    "max_memory_mb": 512,
                },
                "context_service": {
                    "chunk_size": 4096,   # Good for code files
                    "max_content_mb": 100,
                },
            },
            "analysis": {
                "cache_manager": {
                    "default_ttl": 7200,  # 2 hours for computations
                    "max_memory_mb": 1024,
                },
                "snapshot_manager": {
                    "auto_snapshot_interval": 300,  # 5 minutes
                    "max_snapshots": 50,
                },
            },
            "chat": {
                "context_service": {
                    "chunk_size": 2048,   # Smaller chunks for conversations
                    "max_content_mb": 50,
                },
                "cache_manager": {
                    "default_ttl": 1800,  # 30 minutes for responses
                    "max_memory_mb": 256,
                },
            },
        }
        
        return configs.get(agent_type, {})
    
    # High-level agent operations
    
    async def create_namespace(self, name: str) -> None:
        """Create a namespace for the agent.
        
        Args:
            name: Namespace name
        """
        memory_plugin = self.get_plugin("memory_patterns")
        if memory_plugin:
            # Create a marker collection to establish the namespace
            await memory_plugin.create_collection(name, "_namespace_info", {
                "type": "object",
                "properties": {
                    "created_by": {"type": "string"},
                    "agent_type": {"type": "string"},
                }
            })
            
            await memory_plugin.insert_record(
                name, "_namespace_info", {
                    "created_by": "agent_database",
                    "agent_type": self.agent_type,
                }
            )
    
    async def store_structured_data(
        self,
        namespace: str,
        collection: str,
        data: Dict[str, Any],
        id: Optional[str] = None
    ) -> str:
        """Store structured data in a collection.
        
        Args:
            namespace: Namespace for the data
            collection: Collection name
            data: Data to store
            id: Optional record ID
            
        Returns:
            Record ID
        """
        memory_plugin = self.get_plugin("memory_patterns")
        if not memory_plugin:
            raise RuntimeError("Memory patterns plugin not loaded")
        
        return await memory_plugin.insert_record(namespace, collection, data, id)
    
    async def get_structured_data(
        self,
        namespace: str,
        collection: str,
        id: str
    ) -> Optional[Dict[str, Any]]:
        """Get structured data by ID.
        
        Args:
            namespace: Namespace containing the data
            collection: Collection name
            id: Record ID
            
        Returns:
            Record data or None
        """
        memory_plugin = self.get_plugin("memory_patterns")
        if not memory_plugin:
            return None
        
        return await memory_plugin.get_record(namespace, collection, id)
    
    async def query_data(
        self,
        namespace: str,
        collection: str,
        filters: Optional[Dict[str, Any]] = None,
        limit: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """Query data in a collection.
        
        Args:
            namespace: Namespace to query
            collection: Collection to query
            filters: Query filters (plugin-specific)
            limit: Maximum results to return
            
        Returns:
            List of matching records
        """
        # Try query engine first, fall back to memory patterns
        query_plugin = self.get_plugin("query_engine")
        if query_plugin and hasattr(query_plugin, 'execute_query'):
            # Use advanced query engine if available
            # This would be implemented when we create the query plugin
            pass
        
        # Fall back to basic listing
        memory_plugin = self.get_plugin("memory_patterns")
        if memory_plugin:
            return await memory_plugin.list_records(
                namespace, collection, limit=limit
            )
        
        return []
    
    async def store_large_content(
        self,
        namespace: str,
        content: str,
        content_type: str = "text"
    ) -> Optional[str]:
        """Store large content using context service.
        
        Args:
            namespace: Namespace for the content
            content: Content to store
            content_type: Type of content
            
        Returns:
            Pointer ID for accessing the content
        """
        context_plugin = self.get_plugin("context_service")
        if context_plugin and hasattr(context_plugin, 'store_large_content'):
            return await context_plugin.store_large_content(
                namespace, content, content_type
            )
        
        # Fall back to regular storage for small content
        if len(content) < 10000:  # 10KB threshold
            memory_plugin = self.get_plugin("memory_patterns")
            if memory_plugin:
                return await memory_plugin.insert_record(
                    namespace, "large_content", {
                        "content": content,
                        "content_type": content_type,
                        "size": len(content),
                    }
                )
        
        return None
    
    async def get_summary(self) -> Dict[str, Any]:
        """Get a summary of the agent's database.
        
        Returns:
            Summary information
        """
        summary = {
            "agent_type": self.agent_type,
            "plugins": list(self.get_all_plugins().keys()),
            "capabilities": self.get_capabilities(),
            "stats": {
                "total_keys": len(self.list_keys()),
            }
        }
        
        # Add plugin-specific stats
        memory_plugin = self.get_plugin("memory_patterns")
        if memory_plugin and hasattr(memory_plugin, 'list_collections'):
            # This would be expanded when we have more plugin methods
            pass
        
        return summary