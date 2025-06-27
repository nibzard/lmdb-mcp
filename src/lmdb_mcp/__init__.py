"""LMDB-MCP: LMDB-based Model Context Protocol server with plugin architecture.

This package provides a high-performance MCP server implementation using LMDB
for persistent key-value storage, enhanced with a plugin system for modular
functionality.

Key features:
- Basic LMDB key-value operations
- MCP protocol server
- Plugin architecture for extensibility
- Pre-built plugins for common patterns
- Agent-optimized database configurations
"""

from .core import LMDBMCP
from .server import LMDBMCPServer
from .enhanced_core import LMDBWithPlugins, AgentDatabase
from .plugins import PluginManager, LMDBPlugin

__version__ = "0.1.0"
__all__ = [
    "LMDBMCP", 
    "LMDBMCPServer", 
    "LMDBWithPlugins", 
    "AgentDatabase",
    "PluginManager",
    "LMDBPlugin",
]