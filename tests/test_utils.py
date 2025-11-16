"""
Tests for utility functions.
"""

import pytest
from utils.text import normalize_entity
from utils.parsers import extract_json_with_validation


class TestTextUtils:
    """Test text utility functions."""
    
    def test_normalize_entity_lowercase(self):
        """Test that entities are normalized to lowercase."""
        assert normalize_entity("John Doe") == "john doe"
        assert normalize_entity("SHOUTING") == "shouting"
    
    def test_normalize_entity_strips_whitespace(self):
        """Test that extra whitespace is removed."""
        assert normalize_entity("  spaces  ") == "spaces"
        assert normalize_entity("multiple   spaces") == "multiple spaces"
    
    def test_normalize_entity_empty(self):
        """Test handling of empty strings."""
        assert normalize_entity("") == ""
        assert normalize_entity("   ") == ""


class TestParsers:
    """Test JSON parsing utilities."""
    
    def test_extract_json_valid(self):
        """Test extraction of valid JSON."""
        text = '{"key": "value", "number": 42}'
        result = extract_json_with_validation(text)
        assert result == {"key": "value", "number": 42}
    
    def test_extract_json_with_markdown(self):
        """Test extraction from markdown code blocks."""
        text = '''```json
        {"key": "value"}
        ```'''
        result = extract_json_with_validation(text)
        assert result == {"key": "value"}
    
    def test_extract_json_invalid(self):
        """Test handling of invalid JSON - parser has failsafe."""
        text = "not json at all"
        result = extract_json_with_validation(text)
        # Parser has a failsafe that treats non-JSON as FINAL_ANSWER
        assert result is not None
        assert result["action"]["tool_name"] == "FINAL_ANSWER"
    
    def test_extract_json_embedded(self):
        """Test extraction of JSON embedded in text."""
        text = 'Some text before {"key": "value"} and after'
        result = extract_json_with_validation(text)
        assert result == {"key": "value"}
