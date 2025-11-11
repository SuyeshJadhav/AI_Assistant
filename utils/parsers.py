import re
import json

def extract_json_with_validation(text: str) -> dict | None:
    """Extracts and fixes JSON from LLM text."""
    match = re.search(r'\{.*\}', text, re.DOTALL)
    if not match:
        return None
    
    json_string = match.group(0)
    # Remove markdown code blocks
    json_string = re.sub(r'^```json?\s*|\s*```$', '', json_string, flags=re.MULTILINE)
    # Remove comments
    json_string = re.sub(r'//.*|/\*.*?\*/', '', json_string, flags=re.DOTALL)
    
    try:
        return json.loads(json_string)
    except json.JSONDecodeError:
        # Try simple fix for single quotes
        try:
            fixed = re.sub(r"(?<!\w)'|'(?!\w)", '"', json_string)
            return json.loads(fixed)
        except:
            return None