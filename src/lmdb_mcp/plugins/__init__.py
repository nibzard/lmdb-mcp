"""Plugin system for LMDB-MCP.

This module provides the plugin architecture that allows modular extension
of LMDB functionality. Plugins can provide additional features like queries,
caching, snapshots, and domain-specific patterns.
"""

from .base import LMDBPlugin, PluginCapabilities, DataPattern, Operation
from .manager import PluginManager
from .exceptions import PluginError, PluginNotFound, PluginConflict

__all__ = [
    "LMDBPlugin",
    "PluginCapabilities", 
    "DataPattern",
    "Operation",
    "PluginManager",
    "PluginError",
    "PluginNotFound", 
    "PluginConflict",
]