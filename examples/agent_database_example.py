#!/usr/bin/env python3
"""Example of using the LMDB-MCP plugin system for AI agents."""

import asyncio
from pathlib import Path
import tempfile

from lmdb_mcp import AgentDatabase


async def coding_agent_example():
    """Example of a coding agent using the database."""
    print("🤖 Coding Agent Database Example")
    print("=" * 50)
    
    with tempfile.TemporaryDirectory() as temp_dir:
        workspace = Path(temp_dir) / "coding_agent_workspace"
        
        # Create a database optimized for coding agents
        async with AgentDatabase(
            workspace_path=workspace,
            agent_type="coding",
            estimated_size=50_000_000  # 50MB
        ) as db:
            print(f"✅ Created coding agent database at {workspace}")
            
            # Show loaded plugins
            plugins = db.get_all_plugins()
            print(f"📦 Loaded plugins: {list(plugins.keys())}")
            
            # Create a project namespace
            await db.create_namespace("my_project")
            print("📁 Created project namespace")
            
            # Store some code-related data
            print("\n📝 Storing project data...")
            
            # Store a task
            task_id = await db.store_structured_data(
                namespace="my_project",
                collection="tasks",
                data={
                    "title": "Implement user authentication",
                    "description": "Add login/logout functionality with JWT tokens",
                    "status": "in_progress",
                    "priority": "high",
                    "assigned_to": "coding_agent",
                    "labels": ["backend", "security"],
                    "estimated_hours": 8,
                }
            )
            print(f"   📋 Created task: {task_id}")
            
            # Store a code file reference
            file_id = await db.store_structured_data(
                namespace="my_project", 
                collection="code_files",
                data={
                    "path": "src/auth/login.py",
                    "language": "python",
                    "size": 2048,
                    "last_modified": "2024-01-15T10:30:00Z",
                    "status": "modified",
                    "test_coverage": 85.5,
                }
            )
            print(f"   📄 Tracked file: {file_id}")
            
            # Store an issue
            issue_id = await db.store_structured_data(
                namespace="my_project",
                collection="issues", 
                data={
                    "title": "Memory leak in session handling",
                    "description": "Sessions are not being cleaned up properly",
                    "severity": "medium",
                    "category": "bug",
                    "file": "src/auth/sessions.py",
                    "line": 45,
                    "status": "open",
                }
            )
            print(f"   🐛 Reported issue: {issue_id}")
            
            # Query the data
            print("\n🔍 Querying stored data...")
            
            # Get all tasks
            tasks = await db.query_data("my_project", "tasks")
            print(f"   📋 Found {len(tasks)} tasks")
            for task in tasks:
                print(f"      - {task['title']} ({task['status']})")
            
            # Get all code files
            files = await db.query_data("my_project", "code_files")
            print(f"   📄 Found {len(files)} code files")
            for file in files:
                print(f"      - {file['path']} ({file['language']})")
            
            # Get all issues
            issues = await db.query_data("my_project", "issues")
            print(f"   🐛 Found {len(issues)} issues")
            for issue in issues:
                print(f"      - {issue['title']} ({issue['severity']})")
            
            # Store large content (like a large code file)
            large_code = """
def complex_algorithm(data):
    '''A complex algorithm that would be too large for normal storage.'''
    # This represents a large code file that would benefit from chunking
    result = []
    for i in range(1000):
        processed = process_complex_logic(data, i)
        result.append(processed)
    return result
""" * 100  # Make it large
            
            print(f"\n💾 Storing large content ({len(large_code)} characters)...")
            pointer_id = await db.store_large_content(
                namespace="my_project",
                content=large_code,
                content_type="python"
            )
            
            if pointer_id:
                print(f"   ✅ Stored large content with pointer: {pointer_id}")
            else:
                print(f"   ⚠️  Stored as regular content (fallback)")
            
            # Get database summary
            summary = await db.get_summary()
            print(f"\n📊 Database Summary:")
            print(f"   Agent Type: {summary['agent_type']}")
            print(f"   Plugins: {summary['plugins']}")
            print(f"   Total Keys: {summary['stats']['total_keys']}")


async def analysis_agent_example():
    """Example of an analysis agent using the database."""
    print("\n📊 Analysis Agent Database Example")
    print("=" * 50)
    
    with tempfile.TemporaryDirectory() as temp_dir:
        workspace = Path(temp_dir) / "analysis_agent_workspace"
        
        # Create a database optimized for data analysis
        async with AgentDatabase(
            workspace_path=workspace,
            agent_type="analysis",
            estimated_size=100_000_000  # 100MB for datasets
        ) as db:
            print(f"✅ Created analysis agent database at {workspace}")
            
            # Show loaded plugins (should include snapshot_manager)
            plugins = db.get_all_plugins()
            print(f"📦 Loaded plugins: {list(plugins.keys())}")
            
            # Create datasets namespace
            await db.create_namespace("datasets")
            print("📁 Created datasets namespace")
            
            # Store dataset metadata
            dataset_id = await db.store_structured_data(
                namespace="datasets",
                collection="metadata",
                data={
                    "name": "customer_transactions",
                    "description": "E-commerce transaction data for Q4 2023",
                    "format": "CSV",
                    "size_mb": 45.2,
                    "rows": 150000,
                    "columns": 12,
                    "last_updated": "2024-01-10T08:00:00Z",
                    "quality_score": 0.95,
                }
            )
            print(f"   📊 Registered dataset: {dataset_id}")
            
            # Store analysis results
            analysis_id = await db.store_structured_data(
                namespace="datasets",
                collection="analyses",
                data={
                    "dataset": "customer_transactions",
                    "analysis_type": "correlation_matrix",
                    "parameters": {"method": "pearson", "threshold": 0.5},
                    "results": {
                        "significant_correlations": 8,
                        "max_correlation": 0.87,
                        "computation_time_ms": 1250,
                    },
                    "status": "completed",
                }
            )
            print(f"   🔬 Saved analysis: {analysis_id}")
            
            # Query analyses
            analyses = await db.query_data("datasets", "analyses")
            print(f"\n🔍 Found {len(analyses)} analyses")
            for analysis in analyses:
                print(f"   - {analysis['analysis_type']} on {analysis['dataset']}")


async def custom_agent_example():
    """Example of a custom agent with specific plugin configuration."""
    print("\n⚙️  Custom Agent Configuration Example")
    print("=" * 50)
    
    with tempfile.TemporaryDirectory() as temp_dir:
        workspace = Path(temp_dir) / "custom_agent_workspace"
        
        # Create a custom agent with specific plugins and config
        async with AgentDatabase(
            workspace_path=workspace,
            agent_type="general",  # Start with general
            custom_plugins=["memory_patterns"],  # Add specific plugins
            custom_config={
                "memory_patterns": {
                    "default_namespace": "agent_workspace",
                    "auto_timestamp": True,
                }
            }
        ) as db:
            print(f"✅ Created custom agent database at {workspace}")
            
            capabilities = db.get_capabilities()
            print("\n🔧 Available capabilities:")
            for plugin_name, caps in capabilities.items():
                print(f"   {plugin_name}:")
                for feature in caps.features:
                    print(f"     - {feature}")


async def main():
    """Run all examples."""
    await coding_agent_example()
    await analysis_agent_example() 
    await custom_agent_example()
    
    print("\n🎉 All examples completed successfully!")
    print("\nNext steps:")
    print("- Create domain-specific plugins for your use case")
    print("- Customize agent configurations")
    print("- Build MCP tools that expose plugin functionality")
    print("- Scale up with more sophisticated caching and indexing")


if __name__ == "__main__":
    asyncio.run(main())