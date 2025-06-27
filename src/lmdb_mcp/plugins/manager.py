"""Plugin manager for discovering, loading, and managing plugins."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Set, Type, TYPE_CHECKING
from importlib.metadata import entry_points

from .base import LMDBPlugin
from .exceptions import (
    PluginError,
    PluginNotFound,
    PluginConflict, 
    PluginDependencyError,
    PluginInitializationError,
    SchemaConflictError,
)

if TYPE_CHECKING:
    from ..core import LMDBMCP

logger = logging.getLogger(__name__)


@dataclass
class PluginMetadata:
    """Metadata about a discovered plugin."""
    
    name: str
    version: str
    description: str
    author: str
    entry_point: str
    plugin_class: Optional[Type[LMDBPlugin]] = None


class DependencyResolver:
    """Resolves plugin dependencies and determines load order."""
    
    def __init__(self, plugins: Dict[str, PluginMetadata]):
        self.plugins = plugins
    
    def resolve(self, requested_plugins: List[str]) -> List[str]:
        """Resolve dependencies and return load order.
        
        Args:
            requested_plugins: List of plugin names to load
            
        Returns:
            List of plugin names in dependency order
            
        Raises:
            PluginNotFound: If required plugin is not available
            PluginDependencyError: If dependencies cannot be resolved
            PluginConflict: If plugins conflict with each other
        """
        # Check all requested plugins exist
        for name in requested_plugins:
            if name not in self.plugins:
                raise PluginNotFound(name)
        
        # Get all dependencies recursively
        all_plugins = set()
        self._collect_dependencies(requested_plugins, all_plugins)
        
        # Check for conflicts
        self._check_conflicts(all_plugins)
        
        # Topological sort for load order
        return self._topological_sort(all_plugins)
    
    def _collect_dependencies(self, plugins: List[str], collected: Set[str]) -> None:
        """Recursively collect all dependencies."""
        for plugin_name in plugins:
            if plugin_name in collected:
                continue
                
            if plugin_name not in self.plugins:
                raise PluginNotFound(plugin_name)
            
            collected.add(plugin_name)
            
            # Load plugin class to get dependencies
            plugin_class = self._load_plugin_class(plugin_name)
            
            # Collect required dependencies
            self._collect_dependencies(plugin_class.required_plugins, collected)
            
            # Collect optional dependencies that are available
            available_optional = [
                dep for dep in plugin_class.optional_plugins
                if dep in self.plugins
            ]
            self._collect_dependencies(available_optional, collected)
    
    def _check_conflicts(self, plugins: Set[str]) -> None:
        """Check for conflicts between plugins."""
        plugin_classes = {
            name: self._load_plugin_class(name) for name in plugins
        }
        
        for name1, class1 in plugin_classes.items():
            for name2 in plugins:
                if name1 != name2 and name2 in class1.conflicts_with:
                    raise PluginConflict(
                        name1, name2, f"{name1} conflicts with {name2}"
                    )
    
    def _topological_sort(self, plugins: Set[str]) -> List[str]:
        """Sort plugins by dependencies (topological sort)."""
        plugin_classes = {
            name: self._load_plugin_class(name) for name in plugins
        }
        
        # Build dependency graph
        graph = {}
        in_degree = {}
        
        for name in plugins:
            graph[name] = []
            in_degree[name] = 0
        
        for name, plugin_class in plugin_classes.items():
            for dep in plugin_class.required_plugins:
                if dep in plugins:
                    graph[dep].append(name)
                    in_degree[name] += 1
            
            for dep in plugin_class.optional_plugins:
                if dep in plugins:
                    graph[dep].append(name)
                    in_degree[name] += 1
        
        # Kahn's algorithm
        queue = [name for name in plugins if in_degree[name] == 0]
        result = []
        
        while queue:
            current = queue.pop(0)
            result.append(current)
            
            for neighbor in graph[current]:
                in_degree[neighbor] -= 1
                if in_degree[neighbor] == 0:
                    queue.append(neighbor)
        
        if len(result) != len(plugins):
            # Circular dependency detected
            remaining = plugins - set(result)
            raise PluginDependencyError(
                "circular", list(remaining)
            )
        
        return result
    
    def _load_plugin_class(self, name: str) -> Type[LMDBPlugin]:
        """Load plugin class from metadata."""
        metadata = self.plugins[name]
        if metadata.plugin_class is None:
            # Load from entry point
            for ep in entry_points(group='lmdb_mcp.plugins'):
                if ep.name == metadata.entry_point:
                    metadata.plugin_class = ep.load()
                    break
            
            if metadata.plugin_class is None:
                raise PluginError(f"Could not load plugin class for {name}")
        
        return metadata.plugin_class


class SchemaValidator:
    """Validates schema patterns across plugins."""
    
    def __init__(self):
        self.pattern_owners: Dict[str, str] = {}
        self.reserved_namespaces: Dict[str, str] = {}
    
    def validate_plugins(self, plugins: Dict[str, LMDBPlugin]) -> None:
        """Validate schemas across all plugins.
        
        Args:
            plugins: Dictionary of plugin instances
            
        Raises:
            SchemaConflictError: If schema conflicts are detected
        """
        self.pattern_owners.clear()
        self.reserved_namespaces.clear()
        
        # Check reserved namespaces
        for name, plugin in plugins.items():
            for namespace in plugin.reserved_namespaces:
                if namespace in self.reserved_namespaces:
                    existing_owner = self.reserved_namespaces[namespace]
                    raise SchemaConflictError(
                        existing_owner, name, f"namespace /{namespace}/"
                    )
                self.reserved_namespaces[namespace] = name
        
        # Check pattern conflicts
        for name, plugin in plugins.items():
            for pattern in plugin.schema_patterns:
                # Check if pattern conflicts with reserved namespaces
                self._check_namespace_conflicts(pattern, name, plugins)
                
                # Check if pattern conflicts with existing patterns
                self._check_pattern_conflicts(pattern, name)
                
                self.pattern_owners[pattern] = name
    
    def _check_namespace_conflicts(
        self, 
        pattern: str, 
        plugin_name: str, 
        plugins: Dict[str, LMDBPlugin]
    ) -> None:
        """Check if pattern conflicts with reserved namespaces."""
        # Extract first namespace from pattern
        parts = pattern.strip('/').split('/')
        if not parts:
            return
            
        first_part = parts[0]
        # Remove {placeholder} syntax
        if first_part.startswith('{') and first_part.endswith('}'):
            return  # Dynamic namespace, skip check
        
        if first_part in self.reserved_namespaces:
            existing_owner = self.reserved_namespaces[first_part]
            if existing_owner != plugin_name:
                # Check if current plugin has shared access
                current_plugin = plugins[plugin_name]
                if first_part not in current_plugin.shared_namespaces:
                    raise SchemaConflictError(
                        existing_owner, plugin_name, f"namespace /{first_part}/"
                    )
    
    def _check_pattern_conflicts(self, pattern: str, plugin_name: str) -> None:
        """Check if pattern conflicts with existing patterns."""
        # For now, we allow pattern overlap
        # In the future, we could implement more sophisticated conflict detection
        pass


class PluginManager:
    """Manages plugin discovery, loading, and lifecycle."""
    
    def __init__(self, core: LMDBMCP):
        self.core = core
        self.plugins: Dict[str, LMDBPlugin] = {}
        self.load_order: List[str] = []
        self.available_plugins: Dict[str, PluginMetadata] = {}
        self.schema_validator = SchemaValidator()
    
    async def discover_plugins(self) -> Dict[str, PluginMetadata]:
        """Discover available plugins via entry points.
        
        Returns:
            Dictionary mapping plugin names to metadata
        """
        plugins = {}
        
        # Discover from entry points
        for entry_point in entry_points(group='lmdb_mcp.plugins'):
            try:
                plugin_class = entry_point.load()
                
                # Validate plugin class
                if not issubclass(plugin_class, LMDBPlugin):
                    logger.warning(
                        f"Plugin {entry_point.name} does not inherit from LMDBPlugin"
                    )
                    continue
                
                # Create metadata
                metadata = PluginMetadata(
                    name=plugin_class.name or entry_point.name,
                    version=plugin_class.version,
                    description=plugin_class.description,
                    author=plugin_class.author,
                    entry_point=entry_point.name,
                    plugin_class=plugin_class
                )
                
                plugins[metadata.name] = metadata
                logger.info(f"Discovered plugin: {metadata.name} v{metadata.version}")
                
            except Exception as e:
                logger.error(f"Failed to load plugin {entry_point.name}: {e}")
        
        self.available_plugins = plugins
        return plugins
    
    async def load_plugins(
        self, 
        plugin_names: List[str],
        config: Dict[str, Dict[str, Any]] | None = None
    ) -> None:
        """Load and initialize plugins with dependency resolution.
        
        Args:
            plugin_names: List of plugin names to load
            config: Configuration for each plugin
            
        Raises:
            PluginError: If plugin loading fails
        """
        config = config or {}
        
        # Ensure plugins are discovered
        if not self.available_plugins:
            await self.discover_plugins()
        
        # Resolve dependencies and get load order
        resolver = DependencyResolver(self.available_plugins)
        self.load_order = resolver.resolve(plugin_names)
        
        logger.info(f"Loading plugins in order: {self.load_order}")
        
        # Load plugins in dependency order
        for name in self.load_order:
            try:
                await self._load_plugin(name, config.get(name, {}))
                logger.info(f"Loaded plugin: {name}")
            except Exception as e:
                logger.error(f"Failed to load plugin {name}: {e}")
                # Cleanup already loaded plugins
                await self._cleanup_plugins()
                raise PluginInitializationError(name, e)
        
        # Validate schemas
        self.schema_validator.validate_plugins(self.plugins)
        
        # Start all plugins
        for plugin in self.plugins.values():
            try:
                await plugin.startup()
                logger.info(f"Started plugin: {plugin.name}")
            except Exception as e:
                logger.error(f"Failed to start plugin {plugin.name}: {e}")
                await self._cleanup_plugins()
                raise PluginInitializationError(plugin.name, e)
        
        logger.info(f"Successfully loaded {len(self.plugins)} plugins")
    
    async def _load_plugin(self, name: str, config: Dict[str, Any]) -> None:
        """Load a single plugin.
        
        Args:
            name: Plugin name
            config: Plugin configuration
        """
        metadata = self.available_plugins[name]
        
        # Create plugin instance
        plugin = metadata.plugin_class()
        
        # Initialize plugin
        await plugin.initialize(self.core, config)
        
        # Store plugin
        self.plugins[name] = plugin
    
    async def _cleanup_plugins(self) -> None:
        """Cleanup loaded plugins on error."""
        for plugin in reversed(list(self.plugins.values())):
            try:
                await plugin.shutdown()
            except Exception as e:
                logger.error(f"Error shutting down plugin {plugin.name}: {e}")
        
        self.plugins.clear()
        self.load_order.clear()
    
    async def shutdown_plugins(self) -> None:
        """Shutdown all plugins gracefully."""
        logger.info("Shutting down plugins...")
        
        # Shutdown in reverse order
        for name in reversed(self.load_order):
            if name in self.plugins:
                try:
                    await self.plugins[name].shutdown()
                    logger.info(f"Shutdown plugin: {name}")
                except Exception as e:
                    logger.error(f"Error shutting down plugin {name}: {e}")
        
        self.plugins.clear()
        self.load_order.clear()
    
    def get_plugin(self, name: str) -> Optional[LMDBPlugin]:
        """Get a loaded plugin by name.
        
        Args:
            name: Plugin name
            
        Returns:
            Plugin instance or None if not loaded
        """
        return self.plugins.get(name)
    
    def get_all_plugins(self) -> Dict[str, LMDBPlugin]:
        """Get all loaded plugins.
        
        Returns:
            Dictionary of all loaded plugins
        """
        return self.plugins.copy()
    
    def get_plugin_for_key(self, key: str) -> Optional[LMDBPlugin]:
        """Find the plugin that handles a specific key.
        
        Args:
            key: Key to find plugin for
            
        Returns:
            Plugin that handles the key or None
        """
        for plugin in self.plugins.values():
            if plugin.validate_key(key):
                return plugin
        return None
    
    def get_all_mcp_tools(self) -> Dict[str, Any]:
        """Get all MCP tools from all loaded plugins.
        
        Returns:
            Dictionary mapping tool names to tool implementations
        """
        all_tools = {}
        
        for plugin in self.plugins.values():
            plugin_tools = plugin.get_mcp_tools()
            for tool_name, tool in plugin_tools.items():
                # Prefix tool name with plugin name to avoid conflicts
                prefixed_name = f"{plugin.name}__{tool_name}"
                all_tools[prefixed_name] = tool
        
        return all_tools
    
    def get_plugin_capabilities(self) -> Dict[str, Any]:
        """Get capabilities of all loaded plugins.
        
        Returns:
            Dictionary mapping plugin names to capabilities
        """
        return {
            name: plugin.get_capabilities()
            for name, plugin in self.plugins.items()
        }