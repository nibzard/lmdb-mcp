# LMDB-MCP Plugin Architecture Plan

## Overview

This document outlines the plan to transform the LMDB-MCP package from a simple key-value store into a powerful, extensible database platform with plugin-based architecture. The goal is to enable AI agents to dynamically select and compose database features based on their specific needs.

## Vision

Create a modular LMDB-based system where:
- Core functionality provides basic key-value operations
- Plugins add specialized features (queries, caching, snapshots, etc.)
- AI agents can declare their requirements and get a customized database
- Domain-specific plugins can be developed independently
- Schema composition happens dynamically based on selected plugins

## Architecture Components

### 1. Core System

#### Base LMDB Wrapper (`core.py`)
- Maintain existing low-level LMDB operations
- Add plugin loading infrastructure
- Provide plugin lifecycle management

#### MCP Server (`server.py`)
- Extend to expose plugin-provided tools
- Dynamic tool registration based on loaded plugins
- Maintain backward compatibility

#### Plugin Manager (`plugins/__init__.py`)
```python
class PluginManager:
    """Discovers, loads, and manages plugins."""
    
    def discover_plugins(namespace: str) -> Dict[str, PluginMeta]
    def load_plugin(name: str) -> LMDBPlugin
    def compose_schema(plugins: List[str]) -> CompositeSchema
    def validate_dependencies(plugins: List[str]) -> bool
```

### 2. Plugin System

#### Base Plugin Interface (`plugins/base.py`)
```python
class LMDBPlugin(ABC):
    """Base interface for all LMDB plugins."""
    
    @property
    @abstractmethod
    def name(self) -> str:
        """Unique plugin identifier."""
        
    @property
    @abstractmethod
    def version(self) -> str:
        """Plugin version."""
        
    @property
    @abstractmethod
    def schema_patterns(self) -> List[str]:
        """Schema patterns this plugin manages."""
        
    @property
    @abstractmethod
    def dependencies(self) -> List[str]:
        """Other plugins this plugin depends on."""
        
    @abstractmethod
    def setup(self, core: LMDBMCP, config: Dict[str, Any]) -> None:
        """Initialize plugin with core instance."""
        
    @abstractmethod
    def get_tools(self) -> Dict[str, Tool]:
        """MCP tools provided by this plugin."""
        
    @abstractmethod
    def get_capabilities(self) -> Dict[str, Any]:
        """Capabilities description for AI agents."""
```

### 3. Core Plugins

#### Memory Patterns Plugin (`plugins/memory.py`)
- **Extracted from**: `MemoryPatterns` class
- **Features**:
  - Schema-based key formatting
  - Namespace management
  - Basic CRUD with validation
  - Transaction support
- **Schema patterns**:
  ```
  /{namespace}/{category}/{id}
  /{namespace}/index/{category}
  /{namespace}/metadata
  ```

#### Query Engine Plugin (`plugins/query.py`)
- **Extracted from**: `MemoryQuery` class
- **Features**:
  - Advanced filtering (field matching, ranges)
  - Sorting and pagination
  - Index management
  - Query optimization
- **Schema patterns**:
  ```
  /indices/{namespace}/{field}
  /query_cache/{query_hash}
  ```

#### Cache Manager Plugin (`plugins/cache.py`)
- **Extracted from**: Query caching logic
- **Features**:
  - TTL-based expiration
  - LRU eviction
  - Size limits
  - Hit rate tracking
- **Schema patterns**:
  ```
  /cache/{namespace}/{key}
  /cache/metadata/{namespace}
  ```

#### Snapshot Manager Plugin (`plugins/snapshot.py`)
- **Extracted from**: `MemorySnapshot` class
- **Features**:
  - Full snapshots
  - Incremental snapshots
  - Snapshot restoration
  - Retention policies
- **Schema patterns**:
  ```
  /snapshots/full/{snapshot_id}
  /snapshots/incremental/{snapshot_id}
  /snapshots/index
  ```

#### Cleanup Manager Plugin (`plugins/cleanup.py`)
- **Extracted from**: `MemoryCleanup` class
- **Features**:
  - Time-based cleanup
  - Size-based cleanup
  - Custom retention policies
  - Cleanup recommendations
- **Schema patterns**:
  ```
  /cleanup/policies/{namespace}
  /cleanup/history
  ```

#### Context Service Plugin (`plugins/context.py`)
- **Extracted from**: `ContextAsAService` class
- **Features**:
  - Large content chunking
  - Content deduplication
  - Summary generation
  - Pointer-based access
- **Schema patterns**:
  ```
  /context/pointers/{pointer_id}
  /context/chunks/{chunk_id}
  /context/summaries/{content_hash}
  ```

### 4. Schema System

#### Schema Builder (`schema/builder.py`)
```python
class SchemaBuilder:
    """Composes schemas from multiple plugins."""
    
    def add_plugin(plugin: LMDBPlugin) -> None
    def resolve_conflicts() -> List[SchemaConflict]
    def build() -> CompositeSchema
    def validate_key(key: str) -> bool
```

#### Schema Validator (`schema/validator.py`)
```python
class SchemaValidator:
    """Validates keys against composite schema."""
    
    def validate_pattern(key: str, pattern: str) -> bool
    def extract_variables(key: str, pattern: str) -> Dict[str, str]
    def check_permissions(key: str, plugin: str) -> bool
```

### 5. Plugin Discovery & Registration

#### Entry Points (pyproject.toml)
```toml
[project.entry-points."lmdb_mcp.plugins"]
memory_patterns = "lmdb_mcp.plugins.memory:MemoryPatternsPlugin"
query_engine = "lmdb_mcp.plugins.query:QueryEnginePlugin"
cache_manager = "lmdb_mcp.plugins.cache:CacheManagerPlugin"
snapshot_manager = "lmdb_mcp.plugins.snapshot:SnapshotManagerPlugin"
cleanup_manager = "lmdb_mcp.plugins.cleanup:CleanupManagerPlugin"
context_service = "lmdb_mcp.plugins.context:ContextServicePlugin"
```

### 6. AI Agent Integration

#### Agent Requirements Declaration
```python
# Example: Coding agent requirements
agent_spec = {
    "domain": "software_development",
    "plugins": [
        "memory_patterns",     # Basic CRUD
        "query_engine",        # Search code/tasks
        "cache_manager",       # Cache build artifacts
        "context_service",     # Handle large files
    ],
    "schema_extensions": {
        "code_files": "/code/{project_id}/{file_hash}",
        "tasks": "/tasks/{project_id}/{status}/{task_id}",
        "issues": "/issues/{project_id}/{severity}/{issue_id}",
    },
    "config": {
        "cache_ttl": 3600,
        "chunk_size": 4096,
        "snapshot_interval": 300,
    }
}
```

#### Dynamic Database Creation
```python
# AI agent creates customized database
db = LMDBWithPlugins(
    path="/tmp/agent_workspace",
    plugins=agent_spec["plugins"],
    config=agent_spec["config"]
)

# Schema is automatically composed from selected plugins
# Additional patterns from agent_spec are added
```

## Implementation Phases

### Phase 1: Core Plugin Infrastructure (Week 1)
1. Create plugin base interface and manager
2. Implement plugin discovery using entry points
3. Add plugin loading and lifecycle management
4. Create schema builder and validator
5. Update MCP server for dynamic tool registration

### Phase 2: Extract Core Plugins (Week 2)
1. Memory Patterns Plugin
   - Extract `MemoryPatterns` class
   - Convert to plugin interface
   - Add tests
2. Query Engine Plugin
   - Extract `MemoryQuery` class
   - Implement as plugin
   - Add tests
3. Cache Manager Plugin
   - Extract caching logic
   - Create standalone plugin
   - Add tests

### Phase 3: Advanced Plugins (Week 3)
1. Snapshot Manager Plugin
   - Extract `MemorySnapshot` class
   - Implement incremental snapshots
   - Add tests
2. Cleanup Manager Plugin
   - Extract `MemoryCleanup` class
   - Add policy system
   - Add tests
3. Context Service Plugin
   - Extract `ContextAsAService`
   - Improve chunking algorithms
   - Add tests

### Phase 4: Integration & Testing (Week 4)
1. Update APEX to use new plugin system
2. Create migration guide
3. Performance benchmarks
4. Documentation
5. Example domain plugins

## Migration Strategy

### For APEX
1. Update `apex/core/lmdb_mcp.py` to use plugin-based LMDB
2. Create `apex_lmdb_plugins` package with APEX-specific plugins
3. Migrate business logic to domain plugins
4. Update all imports and usages

### For Other Projects
1. Install `lmdb-mcp` with plugins
2. Select needed plugins
3. Create domain-specific plugins if needed
4. Use plugin-based API

## Benefits

1. **Modularity**: Clear separation of concerns
2. **Reusability**: Plugins can be shared across projects
3. **Performance**: Load only what's needed
4. **Flexibility**: AI agents can customize their database
5. **Maintainability**: Easier to test and debug
6. **Extensibility**: Easy to add new features as plugins

## Success Criteria

1. All existing APEX functionality works with plugin system
2. Performance is equal or better than current implementation
3. At least 3 domain-specific plugin examples
4. Comprehensive documentation
5. 90%+ test coverage for core plugins
6. AI agents can successfully compose custom schemas

## Future Enhancements

1. **Plugin Marketplace**: Registry for community plugins
2. **Plugin Composition UI**: Visual schema builder
3. **Performance Plugins**: Compression, encryption, replication
4. **Analytics Plugins**: Usage metrics, query optimization
5. **Integration Plugins**: Redis compatibility, SQL views

## Risks & Mitigation

1. **Complexity**: Mitigate with clear interfaces and documentation
2. **Performance**: Benchmark each plugin, optimize critical paths
3. **Compatibility**: Maintain backward compatibility layer
4. **Dependencies**: Minimize inter-plugin dependencies

## Next Steps

1. Review and approve this plan
2. Set up plugin infrastructure in lmdb-mcp
3. Begin Phase 1 implementation
4. Create proof-of-concept with memory patterns plugin
5. Iterate based on feedback