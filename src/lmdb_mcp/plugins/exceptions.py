"""Plugin system exceptions."""

from __future__ import annotations


class PluginError(Exception):
    """Base exception for plugin-related errors."""
    
    def __init__(self, message: str, plugin_name: str | None = None):
        self.plugin_name = plugin_name
        super().__init__(message)


class PluginNotFound(PluginError):
    """Raised when a required plugin is not found."""
    
    def __init__(self, plugin_name: str):
        super().__init__(f"Plugin '{plugin_name}' not found", plugin_name)


class PluginConflict(PluginError):
    """Raised when there are conflicts between plugins."""
    
    def __init__(self, plugin1: str, plugin2: str, reason: str):
        self.plugin1 = plugin1
        self.plugin2 = plugin2
        self.reason = reason
        super().__init__(
            f"Plugin conflict between '{plugin1}' and '{plugin2}': {reason}"
        )


class PluginDependencyError(PluginError):
    """Raised when plugin dependencies cannot be resolved."""
    
    def __init__(self, plugin_name: str, missing_deps: list[str]):
        self.missing_deps = missing_deps
        deps_str = ", ".join(missing_deps)
        super().__init__(
            f"Plugin '{plugin_name}' has unresolved dependencies: {deps_str}",
            plugin_name
        )


class PluginInitializationError(PluginError):
    """Raised when plugin fails to initialize."""
    
    def __init__(self, plugin_name: str, cause: Exception):
        self.cause = cause
        super().__init__(
            f"Plugin '{plugin_name}' failed to initialize: {cause}",
            plugin_name
        )


class SchemaConflictError(PluginError):
    """Raised when plugins have conflicting schema patterns."""
    
    def __init__(self, plugin1: str, plugin2: str, pattern: str):
        self.plugin1 = plugin1
        self.plugin2 = plugin2
        self.pattern = pattern
        super().__init__(
            f"Schema conflict: both '{plugin1}' and '{plugin2}' claim pattern '{pattern}'"
        )