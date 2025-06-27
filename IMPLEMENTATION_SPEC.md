# LMDB-MCP Plugin Architecture Implementation Specification

## 1. Plugin Interface Specification

### 1.1 Base Plugin Protocol

```python
from typing import Protocol, Dict, List, Any, Optional, Set
from abc import abstractmethod
import asyncio

class LMDBPlugin(Protocol):
    """Base protocol that all LMDB plugins must implement."""
    
    # Metadata
    name: str                          # Unique plugin identifier
    version: str                       # Semantic version
    description: str                   # Human-readable description
    author: str                        # Plugin author
    
    # Schema Definition
    schema_patterns: List[str]         # Key patterns this plugin manages
    reserved_namespaces: Set[str]      # Namespaces exclusively owned
    shared_namespaces: Set[str]        # Namespaces shared with other plugins
    
    # Dependencies
    required_plugins: List[str]        # Plugins that must be loaded
    optional_plugins: List[str]        # Plugins that enhance functionality
    conflicts_with: List[str]          # Incompatible plugins
    
    # Lifecycle Methods
    async def initialize(self, core: 'LMDBCore', config: Dict[str, Any]) -> None:
        """Initialize plugin with core instance and configuration."""
        
    async def startup(self) -> None:
        """Called after all plugins are initialized."""
        
    async def shutdown(self) -> None:
        """Clean shutdown of plugin."""
        
    # Tool Registration
    def get_mcp_tools(self) -> Dict[str, 'MCPTool']:
        """Return MCP tools provided by this plugin."""
        
    # Capability Declaration
    def get_capabilities(self) -> 'PluginCapabilities':
        """Return detailed capability information for AI agents."""
        
    # Schema Methods
    def validate_key(self, key: str) -> bool:
        """Check if a key belongs to this plugin's schema."""
        
    def get_key_metadata(self, key: str) -> Optional[Dict[str, Any]]:
        """Return metadata about a key (type, constraints, etc)."""
```

### 1.2 Plugin Capabilities

```python
@dataclass
class PluginCapabilities:
    """Describes what a plugin can do for AI agents."""
    
    # Feature flags
    features: Set[str]                 # e.g., {"search", "index", "cache"}
    
    # Performance characteristics
    performance: Dict[str, Any] = field(default_factory=dict)
    # {
    #     "read_speed": "fast",      # fast/medium/slow
    #     "write_speed": "medium",
    #     "memory_usage": "low",     # low/medium/high
    #     "disk_usage": "medium",
    # }
    
    # Data patterns
    data_patterns: List[DataPattern] = field(default_factory=list)
    
    # Operations
    operations: List[Operation] = field(default_factory=list)
    
    # Constraints
    constraints: Dict[str, Any] = field(default_factory=dict)
    # {
    #     "max_key_length": 255,
    #     "max_value_size": 10485760,  # 10MB
    #     "supports_transactions": True,
    # }

@dataclass
class DataPattern:
    """Describes a data pattern the plugin handles."""
    
    name: str                          # e.g., "task_record"
    pattern: str                       # e.g., "/tasks/{project}/{id}"
    schema: Dict[str, Any]             # JSON schema for values
    indexes: List[str]                 # Fields that can be indexed
    
@dataclass  
class Operation:
    """Describes an operation the plugin provides."""
    
    name: str                          # e.g., "search_tasks"
    description: str
    parameters: Dict[str, Any]         # JSON schema for parameters
    returns: Dict[str, Any]            # JSON schema for return value
    performance: str                   # fast/medium/slow
```

## 2. Core Plugin Specifications

### 2.1 Memory Patterns Plugin

```python
class MemoryPatternsPlugin(LMDBPlugin):
    """Provides structured memory patterns with schema validation."""
    
    name = "memory_patterns"
    version = "1.0.0"
    schema_patterns = [
        "/{namespace}/{collection}/{id}",
        "/{namespace}/index/{collection}/{field}/{value}",
        "/{namespace}/metadata/{collection}",
        "/{namespace}/schema/{collection}",
    ]
    
    async def create_collection(
        self, 
        namespace: str, 
        collection: str, 
        schema: Dict[str, Any]
    ) -> None:
        """Create a new collection with schema."""
        
    async def insert(
        self,
        namespace: str,
        collection: str,  
        id: str,
        data: Dict[str, Any]
    ) -> None:
        """Insert with schema validation."""
        
    async def update(
        self,
        namespace: str,
        collection: str,
        id: str,
        updates: Dict[str, Any],
        partial: bool = True
    ) -> None:
        """Update with validation."""
        
    async def query(
        self,
        namespace: str,
        collection: str,
        filters: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """Query collection with filters."""
```

### 2.2 Query Engine Plugin

```python
class QueryEnginePlugin(LMDBPlugin):
    """Advanced query capabilities with indexing."""
    
    name = "query_engine"
    version = "1.0.0"
    required_plugins = ["memory_patterns"]
    schema_patterns = [
        "/indices/{namespace}/{collection}/{index_name}",
        "/query_plans/{namespace}/{query_hash}",
        "/query_stats/{namespace}",
    ]
    
    async def create_index(
        self,
        namespace: str,
        collection: str,
        index_name: str,
        fields: List[str],
        unique: bool = False
    ) -> None:
        """Create an index on collection fields."""
        
    async def execute_query(
        self,
        query: 'Query'
    ) -> 'QueryResult':
        """Execute complex query with optimization."""
        
    async def explain_query(
        self,
        query: 'Query'  
    ) -> 'QueryPlan':
        """Explain query execution plan."""

@dataclass
class Query:
    """Query specification."""
    namespace: str
    collection: str
    filters: Dict[str, Any]            # MongoDB-style filters
    projection: Optional[List[str]]    # Fields to return
    sort: Optional[List[Tuple[str, str]]]  # [(field, direction)]
    skip: int = 0
    limit: Optional[int] = None
    
@dataclass
class QueryResult:
    """Query execution result."""
    data: List[Dict[str, Any]]
    count: int
    execution_time_ms: float
    index_used: Optional[str]
```

### 2.3 Cache Manager Plugin

```python
class CacheManagerPlugin(LMDBPlugin):
    """Intelligent caching with multiple eviction strategies."""
    
    name = "cache_manager"
    version = "1.0.0"
    schema_patterns = [
        "/cache/{namespace}/{cache_name}/{key}",
        "/cache/metadata/{namespace}/{cache_name}",
        "/cache/stats/{namespace}",
    ]
    
    async def create_cache(
        self,
        namespace: str,
        cache_name: str,
        strategy: 'CacheStrategy',
        config: Dict[str, Any]
    ) -> None:
        """Create a named cache with strategy."""
        
    async def get(
        self,
        namespace: str,
        cache_name: str,
        key: str,
        compute_fn: Optional[Callable] = None
    ) -> Optional[Any]:
        """Get from cache or compute."""
        
    async def invalidate(
        self,
        namespace: str,
        cache_name: str,
        pattern: Optional[str] = None
    ) -> int:
        """Invalidate cache entries."""

class CacheStrategy(Enum):
    LRU = "lru"                        # Least Recently Used
    LFU = "lfu"                        # Least Frequently Used  
    TTL = "ttl"                        # Time To Live
    SIZE = "size"                      # Size-based eviction
    HYBRID = "hybrid"                  # Combination of strategies
```

### 2.4 Snapshot Manager Plugin

```python
class SnapshotManagerPlugin(LMDBPlugin):
    """Backup and restore with incremental snapshots."""
    
    name = "snapshot_manager"
    version = "1.0.0"
    schema_patterns = [
        "/snapshots/{namespace}/full/{snapshot_id}",
        "/snapshots/{namespace}/incremental/{snapshot_id}",
        "/snapshots/{namespace}/index",
        "/snapshots/{namespace}/schedule",
    ]
    
    async def create_snapshot(
        self,
        namespace: str,
        snapshot_type: 'SnapshotType',
        metadata: Dict[str, Any]
    ) -> str:
        """Create a snapshot."""
        
    async def restore_snapshot(
        self,
        namespace: str,
        snapshot_id: str,
        target_namespace: Optional[str] = None
    ) -> None:
        """Restore from snapshot."""
        
    async def schedule_snapshots(
        self,
        namespace: str,
        schedule: 'SnapshotSchedule'
    ) -> None:
        """Schedule automatic snapshots."""

class SnapshotType(Enum):
    FULL = "full"
    INCREMENTAL = "incremental"
    DIFFERENTIAL = "differential"
```

### 2.5 Context Service Plugin

```python
class ContextServicePlugin(LMDBPlugin):
    """Large content handling with chunking and summarization."""
    
    name = "context_service"
    version = "1.0.0"
    schema_patterns = [
        "/context/{namespace}/pointers/{pointer_id}",
        "/context/{namespace}/chunks/{chunk_id}",
        "/context/{namespace}/summaries/{content_hash}",
        "/context/{namespace}/index/{category}",
    ]
    
    async def store_large_content(
        self,
        namespace: str,
        content: Union[str, bytes],
        content_type: str,
        chunking_strategy: 'ChunkingStrategy'
    ) -> str:
        """Store large content with automatic chunking."""
        
    async def get_content_window(
        self,
        namespace: str,
        pointer_id: str,
        offset: int,
        size: int,
        include_context: bool = True
    ) -> 'ContentWindow':
        """Get a window of content with context."""
        
    async def summarize_content(
        self,
        namespace: str,
        pointer_id: str,
        summary_type: 'SummaryType'
    ) -> str:
        """Generate or retrieve content summary."""

class ChunkingStrategy(Enum):
    FIXED_SIZE = "fixed_size"          # Fixed byte/char chunks
    SEMANTIC = "semantic"              # Semantic boundaries
    SLIDING_WINDOW = "sliding_window"  # Overlapping chunks
    DYNAMIC = "dynamic"                # Content-aware chunking
```

## 3. Plugin Manager Implementation

```python
class PluginManager:
    """Manages plugin discovery, loading, and composition."""
    
    def __init__(self, core: LMDBCore):
        self.core = core
        self.plugins: Dict[str, LMDBPlugin] = {}
        self.load_order: List[str] = []
        self.schema_builder = SchemaBuilder()
        
    async def discover_plugins(self) -> Dict[str, PluginMetadata]:
        """Discover available plugins via entry points."""
        plugins = {}
        
        # Discover from entry points
        for entry_point in entry_points(group='lmdb_mcp.plugins'):
            try:
                plugin_class = entry_point.load()
                metadata = PluginMetadata(
                    name=plugin_class.name,
                    version=plugin_class.version,
                    description=plugin_class.description,
                    entry_point=entry_point.name
                )
                plugins[metadata.name] = metadata
            except Exception as e:
                logger.error(f"Failed to load plugin {entry_point.name}: {e}")
                
        return plugins
        
    async def load_plugins(
        self, 
        plugin_names: List[str],
        config: Dict[str, Dict[str, Any]]
    ) -> None:
        """Load and initialize plugins with dependency resolution."""
        
        # Resolve load order with dependencies
        self.load_order = self._resolve_dependencies(plugin_names)
        
        # Load plugins in order
        for name in self.load_order:
            plugin = await self._load_plugin(name, config.get(name, {}))
            self.plugins[name] = plugin
            
        # Startup all plugins
        for plugin in self.plugins.values():
            await plugin.startup()
            
    def compose_schema(self) -> CompositeSchema:
        """Compose unified schema from all loaded plugins."""
        schema = CompositeSchema()
        
        for plugin in self.plugins.values():
            for pattern in plugin.schema_patterns:
                schema.add_pattern(pattern, plugin.name)
                
        schema.validate()
        return schema
```

## 4. AI Agent Integration

```python
class AgentDatabaseBuilder:
    """Builds customized database for AI agents."""
    
    async def build_for_agent(
        self,
        agent_spec: 'AgentSpecification'
    ) -> 'AgentDatabase':
        """Build database customized for agent needs."""
        
        # Analyze agent requirements
        required_plugins = self._analyze_requirements(agent_spec)
        
        # Create database with plugins
        db = AgentDatabase(
            path=agent_spec.workspace_path,
            map_size=agent_spec.estimated_size
        )
        
        # Load required plugins
        await db.plugin_manager.load_plugins(
            required_plugins,
            agent_spec.plugin_config
        )
        
        # Apply agent-specific schema extensions
        for pattern, description in agent_spec.schema_extensions.items():
            db.schema.add_custom_pattern(pattern, description)
            
        return db

@dataclass
class AgentSpecification:
    """AI agent's database requirements."""
    
    agent_id: str
    agent_type: str                    # coding/analysis/chat/etc
    capabilities_needed: List[str]     # Required capabilities
    workspace_path: Path
    estimated_size: int
    plugin_config: Dict[str, Dict[str, Any]]
    schema_extensions: Dict[str, str]  # Custom patterns
    performance_profile: str           # optimized for read/write/balanced
```

## 5. Migration Path

### 5.1 Backward Compatibility Layer

```python
class LegacyMemoryPatterns:
    """Compatibility wrapper for existing APEX code."""
    
    def __init__(self, agent_db: AgentDatabase):
        self.db = agent_db
        self.memory_plugin = agent_db.get_plugin("memory_patterns")
        self.query_plugin = agent_db.get_plugin("query_engine")
        
    # All existing MemoryPatterns methods implemented using plugins
    async def create_task(self, project_id: str, task_data: Dict[str, Any]) -> str:
        return await self.memory_plugin.insert(
            namespace=f"projects/{project_id}",
            collection="tasks",
            id=str(uuid.uuid4()),
            data=task_data
        )
```

### 5.2 APEX Migration Steps

1. **Phase 1**: Add plugin system to lmdb-mcp without breaking changes
2. **Phase 2**: Create plugins that mirror existing functionality  
3. **Phase 3**: Add compatibility layer
4. **Phase 4**: Gradually migrate APEX to use plugins directly
5. **Phase 5**: Remove compatibility layer

## 6. Testing Strategy

### 6.1 Plugin Testing Framework

```python
class PluginTestCase:
    """Base test case for plugin testing."""
    
    async def setup_plugin(
        self,
        plugin_class: Type[LMDBPlugin],
        config: Dict[str, Any] = None
    ) -> LMDBPlugin:
        """Setup plugin with test database."""
        
    async def test_schema_patterns(self):
        """Test all schema patterns are valid."""
        
    async def test_capabilities(self):
        """Test capability declarations."""
        
    async def test_lifecycle(self):
        """Test plugin lifecycle methods."""
```

### 6.2 Integration Testing

```python
class PluginIntegrationTest:
    """Test plugin interactions."""
    
    async def test_plugin_composition(self):
        """Test multiple plugins work together."""
        
    async def test_dependency_resolution(self):
        """Test plugin dependencies are resolved."""
        
    async def test_conflict_detection(self):
        """Test conflicting plugins are detected."""
```

## 7. Performance Considerations

### 7.1 Plugin Overhead

- Lazy loading of plugins
- Compiled schema patterns for fast matching  
- Plugin-specific connection pooling
- Async throughout for non-blocking operations

### 7.2 Optimization Strategies

```python
class PluginOptimizer:
    """Optimizes plugin execution."""
    
    def analyze_usage_patterns(self) -> UsageReport:
        """Analyze how plugins are being used."""
        
    def suggest_optimizations(self) -> List[Optimization]:
        """Suggest performance improvements."""
        
    def auto_tune(self) -> None:
        """Automatically tune plugin configurations."""
```

## 8. Documentation Requirements

### 8.1 Plugin Development Guide
- Plugin interface documentation
- Best practices
- Example plugins
- Testing guide

### 8.2 AI Agent Integration Guide  
- Capability declaration
- Schema composition
- Performance tuning
- Migration guide

### 8.3 API Reference
- Complete API documentation
- Schema pattern syntax
- Configuration options
- Troubleshooting guide