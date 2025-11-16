"""
Decorator-based tool registration system.
Automatically extracts docstrings, type hints, and parameter information.
"""

import inspect
from typing import Callable, Any, get_type_hints
from functools import wraps


class ToolRegistry:
    """Central registry for all assistant tools."""
    
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._tools = {}
        return cls._instance
    
    def register(self, name: str, function: Callable, metadata: dict):
        """Register a tool with its metadata."""
        self._tools[name] = {
            "function": function,
            "metadata": metadata
        }
    
    def get_tool(self, name: str):
        """Get a tool by name."""
        return self._tools.get(name)
    
    def get_all_tools(self) -> dict:
        """Get all registered tools."""
        return self._tools
    
    def get_tool_definitions(self) -> list:
        """Get tool definitions in agent-friendly format."""
        definitions = []
        for name, tool_data in self._tools.items():
            definitions.append({
                "name": name,
                "description": tool_data["metadata"]["description"],
                "parameters": tool_data["metadata"]["parameters"]
            })
        return definitions


# Singleton instance
_registry = ToolRegistry()


def tool(name: str = None, description: str = None):
    """
    Decorator to register a function as a tool.
    
    Automatically extracts:
    - Function name (if not provided)
    - Docstring as description (if not provided)
    - Type hints as parameter types
    - Parameter names and defaults
    
    Example:
        @tool(name="remember_fact")
        def remember_fact(entity: str, attribute: str, value: str) -> str:
            '''Stores a fact about an entity.'''
            ...
    """
    def decorator(func: Callable) -> Callable:
        # Extract metadata
        tool_name = name or func.__name__
        tool_description = description or (func.__doc__ or "No description provided").strip()
        
        # Extract parameters from function signature
        sig = inspect.signature(func)
        type_hints = get_type_hints(func)
        
        parameters = []
        for param_name, param in sig.parameters.items():
            if param_name in ['self', 'cls']:  # Skip self/cls for methods
                continue
            
            param_type = type_hints.get(param_name, Any)
            
            # Convert Python types to string representations
            type_str = "string"  # default
            if param_type == int:
                type_str = "integer"
            elif param_type == float:
                type_str = "float"
            elif param_type == bool:
                type_str = "boolean"
            elif param_type == str:
                type_str = "string"
            elif param_type == list:
                type_str = "array"
            elif param_type == dict:
                type_str = "object"
            
            param_info = {
                "name": param_name,
                "type": type_str,
                "description": f"Parameter: {param_name}",
                "required": param.default == inspect.Parameter.empty
            }
            parameters.append(param_info)
        
        # Register the tool
        metadata = {
            "description": tool_description,
            "parameters": parameters,
            "return_type": type_hints.get('return', str)
        }
        
        _registry.register(tool_name, func, metadata)
        
        # Wrapper to add logging (optional)
        @wraps(func)
        def wrapper(*args, **kwargs):
            print(f"[Tool] Executing {tool_name}...")
            result = func(*args, **kwargs)
            return result
        
        return wrapper
    
    return decorator


def get_registry() -> ToolRegistry:
    """Get the global tool registry."""
    return _registry
