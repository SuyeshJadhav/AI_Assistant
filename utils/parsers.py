import re
import json

def extract_json_with_validation(text: str) -> dict | None:
    """
    Robust JSON extractor. Returns a dictionary or None.
    """
    # 1. CLEANUP
    clean_text = re.sub(r'^```(json|yaml|python)?\s*|\s*```$', '', text.strip(), flags=re.MULTILINE)
    
    # 2. TRY STANDARD JSON
    match = re.search(r'\{.*\}', clean_text, re.DOTALL)
    if match:
        try:
            # Fix common single-quote issues before parsing
            fixed_json = match.group(0).replace("'", '"').replace("None", "null").replace("True", "true").replace("False", "false")
            parsed = json.loads(fixed_json)
            # Handle empty action (LLM wants to use FINAL_ANSWER)
            if "action" in parsed and not parsed["action"]:
                parsed["action"] = {"tool_name": "FINAL_ANSWER", "parameters": {}}
            # Ensure we have the required structure
            if "action" in parsed and "tool_name" in parsed["action"]:
                return parsed
            # If we just have thought/action at top level, restructure
            if "thought" in parsed or "tool_name" in parsed:
                return parsed
            return parsed  # Return whatever we got
        except Exception as e:
            pass

    # 3. FALLBACK: REGEX PARSING
    try:
        # Look for tool name
        tool_match = re.search(r'(?:tool_name|Action)["\']?\s*:\s*["\']?(\w+)["\']?', text, re.IGNORECASE)
        if tool_match:
            tool_name = tool_match.group(1)
            params = {}
            
            # Extract parameters
            # This regex looks for any key-value pair, which is why we need sanitization later
            param_matches = re.finditer(r'["\']?(\w+)["\']?\s*:\s*["\']?([^"\n,}]+)["\']?', text)
            for m in param_matches:
                key = m.group(1)
                val = m.group(2).strip()
                if key not in ['tool_name', 'action', 'thought']: 
                    if val.lower() == 'true': val = True
                    elif val.lower() == 'false': val = False
                    params[key] = val

            return {
                "thought": "Parsed via fallback mechanism",
                "action": {
                    "tool_name": tool_name,
                    "parameters": params
                }
            }
    except:
        pass
    
    # 4. FAILSAFE
    if len(text) > 0 and "{" not in text:
         return {
            "thought": text,
            "action": {
                "tool_name": "FINAL_ANSWER",
                "parameters": {}
            }
        }
    return None