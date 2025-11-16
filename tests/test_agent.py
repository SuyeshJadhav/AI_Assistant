"""
Integration tests for the agent.
"""

import pytest
from agent import _sanitize_parameters


class TestParameterSanitization:
    """Test parameter validation and sanitization."""
    
    def test_sanitize_valid_parameters(self):
        """Test sanitization of valid parameters."""
        def sample_tool(name: str, age: int):
            pass
        
        metadata = {
            "parameters": [
                {"name": "name", "type": "string", "required": True},
                {"name": "age", "type": "integer", "required": True}
            ]
        }
        
        params = {"name": "John", "age": 30}
        result = _sanitize_parameters("sample_tool", params, sample_tool, metadata)
        
        assert result == {"name": "John", "age": 30}
    
    def test_sanitize_type_coercion_int(self):
        """Test type coercion for integer parameters."""
        def sample_tool(count: int):
            pass
        
        metadata = {
            "parameters": [
                {"name": "count", "type": "integer", "required": True}
            ]
        }
        
        params = {"count": "42"}
        result = _sanitize_parameters("sample_tool", params, sample_tool, metadata)
        
        assert result == {"count": 42}
        assert isinstance(result["count"], int)
    
    def test_sanitize_type_coercion_bool(self):
        """Test type coercion for boolean parameters."""
        def sample_tool(active: bool):
            pass
        
        metadata = {
            "parameters": [
                {"name": "active", "type": "boolean", "required": True}
            ]
        }
        
        params = {"active": "true"}
        result = _sanitize_parameters("sample_tool", params, sample_tool, metadata)
        
        assert result == {"active": True}
        assert isinstance(result["active"], bool)
    
    def test_sanitize_drops_invalid_parameters(self):
        """Test that invalid parameters are dropped."""
        def sample_tool(name: str):
            pass
        
        metadata = {
            "parameters": [
                {"name": "name", "type": "string", "required": True}
            ]
        }
        
        params = {"name": "John", "invalid_param": "value"}
        result = _sanitize_parameters("sample_tool", params, sample_tool, metadata)
        
        assert "name" in result
        assert "invalid_param" not in result
    
    def test_sanitize_handles_missing_optional(self):
        """Test handling of missing optional parameters."""
        def sample_tool(name: str, age: int = 25):
            pass
        
        metadata = {
            "parameters": [
                {"name": "name", "type": "string", "required": True},
                {"name": "age", "type": "integer", "required": False}
            ]
        }
        
        params = {"name": "John"}
        result = _sanitize_parameters("sample_tool", params, sample_tool, metadata)
        
        assert result == {"name": "John"}
