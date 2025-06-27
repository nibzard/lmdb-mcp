"""Entry point for LMDB MCP server."""

import sys
import asyncio
import os


def main():
    """Main entry point."""
    # Support --help argument
    if len(sys.argv) > 1 and sys.argv[1] in ('--help', '-h'):
        print_help()
        return
    
    # Handle nested event loops for compatibility
    try:
        import nest_asyncio
        nest_asyncio.apply()
    except ImportError:
        pass
    
    from .server import main as server_main
    
    try:
        asyncio.run(server_main())
    except KeyboardInterrupt:
        sys.exit(0)
    except Exception as e:
        print(f"Error running LMDB MCP server: {e}", file=sys.stderr)
        sys.exit(1)


def print_help():
    """Print help information."""
    print("""LMDB MCP Server - High-performance key-value storage via Model Context Protocol

Usage: lmdb-mcp [options]

Options:
  -h, --help    Show this help message and exit

Environment Variables:
  LMDB_PATH         Path to LMDB database file (default: ./lmdb.db)
  LMDB_MAP_SIZE     Maximum database size in bytes (default: 1073741824)
  LMDB_TRANSPORT    Transport type: stdio or sse (default: stdio)
  LMDB_TOOL_PREFIX  Prefix for tool names (default: mcp__lmdb__)

Examples:
  # Run with default settings
  lmdb-mcp

  # Run with custom database path
  LMDB_PATH=/path/to/data.db lmdb-mcp

  # Run with larger database size (5GB)
  LMDB_MAP_SIZE=5368709120 lmdb-mcp

Configuration for Claude Code (.claude/mcp.json):
{
  "mcpServers": {
    "lmdb": {
      "command": "lmdb-mcp",
      "env": {
        "LMDB_PATH": "./my-data.db",
        "LMDB_MAP_SIZE": "1073741824"
      }
    }
  }
}

Available Tools:
  mcp__lmdb__read         - Read value by key
  mcp__lmdb__write        - Write value to key
  mcp__lmdb__list         - List keys with optional prefix
  mcp__lmdb__delete       - Delete a key
  mcp__lmdb__watch        - Watch for changes to keys
  mcp__lmdb__cursor_scan  - Scan range of keys
  mcp__lmdb__transaction  - Execute multiple operations atomically
  mcp__lmdb__stat         - Get database statistics
""")


if __name__ == "__main__":
    main()