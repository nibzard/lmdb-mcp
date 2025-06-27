"""Base plugin interface and data structures."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Set, TYPE_CHECKING, Union
from enum import Enum

if TYPE_CHECKING:
    from ..core import LMDBMCP
    from ..server import MCPTool


@dataclass
class DataPattern:
    """Describes a data pattern that a plugin handles."""
    
    name: str
    """Unique name for this data pattern."""
    
    pattern: str
    """Key pattern using placeholders, e.g., '/tasks/{project_id}/{task_id}'."""
    
    description: str
    """Human-readable description of this pattern."""
    
    schema: Dict[str, Any] = field(default_factory=dict)
    """JSON schema for values stored with this pattern."""
    
    indexes: List[str] = field(default_factory=list)
    """Fields that should be indexed for fast queries."""
    
    constraints: Dict[str, Any] = field(default_factory=dict)
    """Additional constraints (max_size, ttl, etc.)."""


@dataclass
class Operation:
    """Describes an operation that a plugin provides."""
    
    name: str
    """Operation name, must be unique within plugin."""
    
    description: str
    """Human-readable description."""
    
    parameters: Dict[str, Any] = field(default_factory=dict)
    """JSON schema for operation parameters."""
    
    returns: Dict[str, Any] = field(default_factory=dict)
    """JSON schema for return value."""
    
    performance: str = "medium"
    """Performance characteristic: 'fast', 'medium', or 'slow'."""
    
    async_operation: bool = True
    """Whether this operation is async."""


class PerformanceLevel(Enum):
    """Performance levels for plugin operations."""
    FAST = "fast"
    MEDIUM = "medium"
    SLOW = "slow"


class ResourceUsage(Enum):
    """Resource usage levels."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


@dataclass
class PluginCapabilities:
    """Describes what a plugin can do for AI agents."""
    
    features: Set[str] = field(default_factory=set)
    """Set of feature names this plugin provides."""
    
    data_patterns: List[DataPattern] = field(default_factory=list)
    """Data patterns this plugin manages."""
    
    operations: List[Operation] = field(default_factory=list)
    """Operations this plugin provides."""
    
    performance: Dict[str, str] = field(default_factory=dict)
    """Performance characteristics."""
    
    constraints: Dict[str, Any] = field(default_factory=dict)
    """Plugin constraints and limits."""
    
    resource_usage: Dict[str, str] = field(default_factory=dict)
    """Expected resource usage."""


class LMDBPlugin(ABC):
    """Base class for all LMDB plugins.
    
    Plugins extend LMDB functionality by providing:
    - Schema patterns for structured data
    - MCP tools for agent interaction  
    - Business logic for domain-specific operations
    - Performance optimizations
    """
    
    # Plugin Metadata (must be defined by subclasses)
    name: str = ""
    """Unique plugin identifier."""
    
    version: str = "1.0.0"
    """Plugin version following semantic versioning."""
    
    description: str = ""
    """Human-readable plugin description."""
    
    author: str = ""
    """Plugin author or organization."""
    
    # Schema Definition
    schema_patterns: List[str] = []
    """Key patterns this plugin manages."""
    
    reserved_namespaces: Set[str] = set()
    """Namespaces exclusively owned by this plugin."""
    
    shared_namespaces: Set[str] = set()
    """Namespaces shared with other plugins."""
    
    # Dependencies
    required_plugins: List[str] = []
    """Plugins that must be loaded before this one."""
    
    optional_plugins: List[str] = []
    """Plugins that enhance this plugin's functionality."""
    
    conflicts_with: List[str] = []
    """Plugins that cannot be loaded with this one."""
    
    def __init__(self):
        """Initialize plugin instance."""
        self.core: Optional[LMDBMCP] = None
        self.config: Dict[str, Any] = {}
        self.is_initialized = False
        self.is_started = False
    
    # Lifecycle Methods
    
    @abstractmethod
    async def initialize(self, core: LMDBMCP, config: Dict[str, Any]) -> None:
        """Initialize plugin with core instance and configuration.
        
        Args:
            core: LMDB core instance
            config: Plugin-specific configuration
        """
        self.core = core
        self.config = config
        self.is_initialized = True
    
    async def startup(self) -> None:
        """Called after all plugins are initialized.
        
        Use this to perform operations that depend on other plugins.
        """
        self.is_started = True
    
    async def shutdown(self) -> None:
        """Clean shutdown of plugin.
        
        Perform cleanup operations like closing connections,
        saving state, etc.
        """
        self.is_started = False
    
    # Tool Registration
    
    def get_mcp_tools(self) -> Dict[str, 'MCPTool']:
        """Return MCP tools provided by this plugin.
        
        Returns:
            Dictionary mapping tool names to MCPTool instances.
        """
        return {}
    
    # Capability Declaration
    
    @abstractmethod
    def get_capabilities(self) -> PluginCapabilities:
        """Return detailed capability information for AI agents.
        
        This information helps AI agents understand what the plugin
        can do and how to use it effectively.
        """
        pass
    
    # Schema Methods
    
    def validate_key(self, key: str) -> bool:
        """Check if a key belongs to this plugin's schema.
        
        Args:
            key: Key to validate
            
        Returns:
            True if this plugin handles the key
        """
        for pattern in self.schema_patterns:
            if self._matches_pattern(key, pattern):
                return True
        return False
    
    def get_key_metadata(self, key: str) -> Optional[Dict[str, Any]]:
        """Return metadata about a key.
        
        Args:
            key: Key to get metadata for
            
        Returns:
            Metadata dictionary or None if key not handled
        """
        if self.validate_key(key):
            return {
                "plugin": self.name,
                "version": self.version,
                "pattern": self._get_matching_pattern(key),
            }
        return None
    
    # Utility Methods
    
    def _matches_pattern(self, key: str, pattern: str) -> bool:
        """Check if key matches a pattern with placeholders.
        
        Args:
            key: Key to check
            pattern: Pattern with {placeholder} syntax
            
        Returns:
            True if key matches pattern
        """
        import re
        
        # Convert pattern to regex
        # Replace {placeholder} with ([^/]+)
        regex_pattern = re.sub(r'\{[^}]+\}', r'([^/]+)', pattern)
        regex_pattern = f"^{regex_pattern}$"
        
        return bool(re.match(regex_pattern, key))
    
    def _get_matching_pattern(self, key: str) -> Optional[str]:
        """Get the pattern that matches a key.
        
        Args:
            key: Key to find pattern for
            
        Returns:
            Matching pattern or None
        """
        for pattern in self.schema_patterns:
            if self._matches_pattern(key, pattern):
                return pattern
        return None
    
    def _extract_variables(self, key: str, pattern: str) -> Dict[str, str]:
        """Extract variable values from a key using a pattern.
        
        Args:
            key: Key to extract from
            pattern: Pattern with {var_name} placeholders
            
        Returns:
            Dictionary mapping variable names to values
        """
        import re
        
        # Find all variable names in pattern
        var_names = re.findall(r'\{([^}]+)\}', pattern)
        
        # Convert pattern to regex with named groups
        regex_pattern = pattern
        for var_name in var_names:
            regex_pattern = regex_pattern.replace(
                f'{{{var_name}}}', f'(?P<{var_name}>[^/]+)'
            )
        
        match = re.match(f"^{regex_pattern}$", key)
        if match:
            return match.groupdict()
        
        return {}
    
    # Configuration
    
    def get_config(self, key: str, default: Any = None) -> Any:
        """Get configuration value.
        
        Args:
            key: Configuration key (supports dot notation)
            default: Default value if key not found
            
        Returns:
            Configuration value
        """
        keys = key.split('.')
        value = self.config
        
        for k in keys:
            if isinstance(value, dict) and k in value:
                value = value[k]
            else:
                return default
                
        return value
    
    # State Management
    
    async def get_plugin_state(self) -> Dict[str, Any]:
        """Get plugin's persistent state.
        
        Returns:
            State dictionary
        """
        if not self.core:
            return {}
            
        state_key = f"/plugins/{self.name}/state"
        state_data = self.core.read(state_key)
        
        if state_data:
            import json
            return json.loads(state_data.decode())
        
        return {}
    
    async def set_plugin_state(self, state: Dict[str, Any]) -> None:
        """Set plugin's persistent state.
        
        Args:
            state: State dictionary to save
        """
        if not self.core:
            return
            
        state_key = f"/plugins/{self.name}/state"
        import json
        self.core.write(state_key, json.dumps(state).encode())
    
    # String representation
    
    def __str__(self) -> str:
        return f"{self.name} v{self.version}"
    
    def __repr__(self) -> str:
        return f"<{self.__class__.__name__}: {self.name} v{self.version}>"