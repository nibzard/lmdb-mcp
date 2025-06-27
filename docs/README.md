# LMDB-MCP Documentation

## Overview

LMDB-MCP is a standalone, high-performance Model Context Protocol (MCP) server that provides persistent key-value storage using LMDB (Lightning Memory-Mapped Database). It was extracted from the APEX project to be a reusable component.

## Features

- **High Performance**: Built on LMDB for lightning-fast read/write operations
- **MCP Compliant**: Full compatibility with the Model Context Protocol specification  
- **Multiple Transports**: Supports both stdio (for Claude Code) and SSE transports
- **ACID Compliant**: Full transaction support with ACID guarantees
- **Flexible Configuration**: Environment variable based configuration
- **Comprehensive Tools**: Read, write, list, delete, watch, cursor scan, and transaction operations

## Installation

### As a Standalone Package

```bash
pip install lmdb-mcp
```

### For Development

```bash
git clone https://github.com/nibzard/lmdb-mcp.git
cd lmdb-mcp
pip install -e ".[dev]"
```

## Usage

### Standalone Usage

#### Command Line

```bash
# Run with default settings
lmdb-mcp

# Show help
lmdb-mcp --help

# Run with custom configuration
LMDB_PATH=/path/to/data.db LMDB_MAP_SIZE=5368709120 lmdb-mcp
```

#### Claude Code Integration

Add to your `.claude/mcp.json`:

```json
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
```

#### Python Library

```python
from lmdb_mcp.core import LMDBMCP

# Create a simple LMDB wrapper
with LMDBMCP("./my-data.db", map_size=1_048_576) as db:
    # Write and read data
    db.write("key1", b"value1")
    value = db.read("key1")
    
    # List keys with prefix
    keys = db.list_keys("prefix_")
    
    # Scan cursor
    results = db.cursor_scan(start="a", end="z", limit=10)
```

### MCP Server Integration

```python
from lmdb_mcp.server import LMDBMCPServer
import asyncio

async def main():
    server = LMDBMCPServer("./data.db", map_size=1_073_741_824)
    try:
        await server.run(transport="stdio")
    finally:
        server.close()

asyncio.run(main())
```

## Configuration

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `LMDB_PATH` | Path to LMDB database file | `./lmdb.db` |
| `LMDB_MAP_SIZE` | Maximum database size in bytes | `1073741824` (1GB) |
| `LMDB_TRANSPORT` | Transport type (`stdio` or `sse`) | `stdio` |
| `LMDB_TOOL_PREFIX` | Prefix for tool names | `mcp__lmdb__` |

### Map Size Guidelines

- **Development**: 1GB (1073741824 bytes)
- **Small Production**: 5GB (5368709120 bytes)  
- **Large Production**: 10GB+ (10737418240+ bytes)

## Available MCP Tools

### Basic Operations

- **`mcp__lmdb__read`**: Read a value by key
- **`mcp__lmdb__write`**: Write a value to a key
- **`mcp__lmdb__list`**: List keys with optional prefix filtering
- **`mcp__lmdb__delete`**: Delete a key

### Advanced Operations

- **`mcp__lmdb__watch`**: Watch for changes to keys matching a pattern
- **`mcp__lmdb__cursor_scan`**: Scan a range of keys using a cursor
- **`mcp__lmdb__transaction`**: Execute multiple operations atomically
- **`mcp__lmdb__stat`**: Get database statistics

### Tool Examples

#### Reading and Writing

```python
# Write a value
await mcp__lmdb__write(key="user:123", value='{"name": "Alice", "age": 30}')

# Read a value
result = await mcp__lmdb__read(key="user:123")
# Returns: {"name": "Alice", "age": 30}
```

#### Listing Keys

```python
# List all keys
all_keys = await mcp__lmdb__list()

# List keys with prefix
user_keys = await mcp__lmdb__list(prefix="user:")
# Returns: ["user:123", "user:456", ...]
```

#### Transactions

```python
# Execute multiple operations atomically
operations = [
    {"type": "write", "key": "counter", "value": "1"},
    {"type": "write", "key": "status", "value": "active"},
    {"type": "read", "key": "counter"}
]
result = await mcp__lmdb__transaction(operations=json.dumps(operations))
```

#### Cursor Scanning

```python
# Scan a range of keys
result = await mcp__lmdb__cursor_scan(start="user:", end="user;", limit=50)
# Returns: [{"key": "user:1", "value": "..."}, ...]
```

#### Watching for Changes

```python
# Watch for changes to keys with prefix "events:"
result = await mcp__lmdb__watch(pattern="events:", timeout=30)
# Returns: {"changes": [...], "timeout": false}
```

## Architecture

### Core Components

1. **Core Module** (`lmdb_mcp.core`)
   - `LMDBMCP`: Direct LMDB wrapper for programmatic access
   - Provides basic read, write, list, delete operations
   - Context manager support

2. **Server Module** (`lmdb_mcp.server`)
   - `LMDBMCPServer`: Full MCP server implementation
   - FastMCP-based with async operation support
   - Configurable tool prefixes and transports

3. **CLI Module** (`lmdb_mcp.__main__`)
   - Command-line entry point
   - Environment variable configuration
   - Help and usage information

### Data Storage

LMDB stores data in a memory-mapped file with the following characteristics:

- **ACID Compliant**: Full transaction support
- **Memory Mapped**: Extremely fast access
- **Concurrent Reads**: Multiple readers, single writer
- **Crash Safe**: Automatic recovery from crashes
- **Cross Platform**: Works on Linux, macOS, Windows

## Performance

### Benchmarks

- **Read Operations**: ~1-10 million ops/sec (depending on data size)
- **Write Operations**: ~100k-1M ops/sec (depending on data size)
- **Database Size**: Up to several terabytes (limited by available disk space)
- **Memory Usage**: Minimal - only active pages are loaded

### Best Practices

1. **Set Appropriate Map Size**: Start with 1GB, scale up as needed
2. **Use Transactions**: Batch multiple operations for better performance
3. **Prefix Organization**: Use consistent key prefixes for efficient scanning
4. **Monitor Stats**: Use the `stat` tool to monitor database health

## Integration with APEX

LMDB-MCP was originally developed as part of the APEX project. APEX still uses this package but with additional APEX-specific functionality:

### APEX-Specific Extensions

- **Project Status Tool**: Provides project-specific status aggregation
- **Agent Integration**: Specialized tools for APEX agent communication
- **Memory Patterns**: Higher-level abstractions for APEX workflows

### Migration from APEX

If you were using APEX's internal LMDB implementation:

```python
# Old APEX code
from apex.core.lmdb_mcp import LMDBMCP

# New standalone code  
from lmdb_mcp.core import LMDBMCP
```

The API remains compatible, so existing code should work without changes.

## Development

### Running Tests

```bash
# Install development dependencies
pip install -e ".[dev]"

# Run tests
pytest

# Run with coverage
pytest --cov=lmdb_mcp
```

### Code Quality

```bash
# Format code
black src tests

# Lint code  
ruff check --fix src tests

# Type checking
mypy src
```

## Troubleshooting

### Common Issues

1. **"No space left on device"**: Increase `LMDB_MAP_SIZE`
2. **"Permission denied"**: Check file/directory permissions
3. **"Database corrupted"**: Usually indicates interrupted write; restore from backup
4. **"Too many readers"**: Close unused connections or increase max_readers

### Debug Mode

Enable debug logging:

```bash
export LMDB_DEBUG=1
lmdb-mcp
```

### Database Recovery

If the database becomes corrupted:

```bash
# Create backup of existing database
cp -r ./data.db ./data.db.backup

# Remove lock file
rm ./data.db/lock.mdb

# Restart server - LMDB will attempt recovery
lmdb-mcp
```

## Contributing

Contributions are welcome! Please:

1. Fork the repository
2. Create a feature branch
3. Add tests for new functionality  
4. Ensure all tests pass
5. Submit a pull request

## License

Apache License 2.0 - see LICENSE file for details.

## Acknowledgments

- [LMDB](https://github.com/LMDB/lmdb) - Lightning Memory-Mapped Database
- [MCP](https://modelcontextprotocol.com) - Model Context Protocol
- [FastMCP](https://github.com/modelcontextprotocol/fastmcp) - FastMCP framework
- [APEX](https://github.com/nibzard/apex) - Original project that spawned this package