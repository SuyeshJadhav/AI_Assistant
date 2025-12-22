"""
Tests for the tool registry and decorator system.
"""

import pytest
from core.decorators import ToolRegistry, tool


class TestToolRegistry:
    """Test the ToolRegistry singleton."""
    
    def test_singleton_pattern(self):
        """Test that ToolRegistry implements singleton pattern."""
        registry1 = ToolRegistry()
        registry2 = ToolRegistry()
        assert registry1 is registry2
    
    def test_register_tool(self):
        """Test tool registration."""
        registry = ToolRegistry()
        
        def sample_tool(param: str) -> str:
            """Sample tool for testing."""
            return f"Result: {param}"
        
        # Use actual register signature: name, function, metadata
        registry.register(
            name="test_tool",
            function=sample_tool,
            metadata={
                "name": "test_tool",
                "description": "A test tool",
                "parameters": [{"name": "param", "type": "string", "required": True}]
            }
        )
        
        tool_data = registry.get_tool("test_tool")
        assert tool_data is not None
        assert tool_data["metadata"]["name"] == "test_tool"
        assert tool_data["metadata"]["description"] == "A test tool"
    
    def test_get_nonexistent_tool(self):
        """Test getting a tool that doesn't exist."""
        registry = ToolRegistry()
        result = registry.get_tool("nonexistent_tool")
        assert result is None
    
    def test_get_all_tools(self):
        """Test getting all registered tools."""
        registry = ToolRegistry()
        all_tools = registry.get_all_tools()
        assert isinstance(all_tools, dict)
        # Should have tools from tools.py loaded


class TestToolDecorator:
    """Test the @tool decorator."""
    
    def test_decorator_registers_tool(self):
        """Test that @tool decorator registers function."""
        registry = ToolRegistry()
        
        @tool(name="decorated_tool")
        def my_tool(value: int) -> str:
            """A decorated tool for testing."""
            return str(value * 2)
        
        tool_data = registry.get_tool("decorated_tool")
        assert tool_data is not None
        # Decorator may wrap the function, so just check it's callable
        assert callable(tool_data["function"])
        # Name is stored as the key, not in metadata
        assert "metadata" in tool_data
        assert "description" in tool_data["metadata"]
    
    def test_decorator_extracts_docstring(self):
        """Test that decorator extracts function docstring."""
        registry = ToolRegistry()
        
        @tool(name="doc_tool")
        def documented_tool(x: str) -> str:
            """
            This is a documented tool.
            - x: The input parameter
            """
            return x.upper()
        
        tool_data = registry.get_tool("doc_tool")
        assert "documented tool" in tool_data["metadata"]["description"].lower()
    
    def test_decorator_infers_parameters(self):
        """Test that decorator infers parameters from type hints."""
        registry = ToolRegistry()
        
        @tool(name="typed_tool")
        def typed_tool(name: str, count: int, active: bool) -> str:
            """A tool with typed parameters."""
            return f"{name}: {count}, {active}"
        
        tool_data = registry.get_tool("typed_tool")
        params = tool_data["metadata"]["parameters"]
        
        # Check parameter extraction
        param_names = [p["name"] for p in params]
        assert "name" in param_names
        assert "count" in param_names
        assert "active" in param_names
