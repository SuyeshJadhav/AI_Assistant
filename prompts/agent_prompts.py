import json

def create_agent_prompt(messages, home_location: str | None = None, tools: dict | None = None):
    """
    IMPROVED: More explicit JSON formatting instructions with examples.
    Accepts `tools` (the available_tools mapping) to avoid circular imports.
    """
    
    tool_definitions = []
    if tools:
        for tool_name, tool_info in tools.items():
            tool_definitions.append({
                "name": tool_name,
                "description": tool_info.get("description"),
                "parameters": tool_info.get("parameters", [])
            })
    else:
        # Fallback: empty list (agent must pass tools)
        tool_definitions = []
    
    location_context = ""
    if home_location:
        location_context = f"\n**USER'S HOME LOCATION:** '{home_location}'\nWhen searching for locations, use this as context."

    system_prompt = f"""You are a ReAct agent. You MUST respond with ONLY valid JSON. NO other text.

    **AVAILABLE TOOLS:**
    {json.dumps(tool_definitions, indent=2)}

    **DECISION RULES:**
    1. Personal questions (about user's family, preferences, etc.) → Use "CHAT"
    2. Store new fact → Use "remember_fact" 
    3. Add task WITHOUT location → Use "add_todo"
    4. Add task WITH location → EXTRACT FULL LOCATION from user message, then use "lookup_coordinates", then "add_location_reminder"
    5. Done with all steps → Use "FINAL_ANSWER"

    **CRITICAL LOCATION HANDLING:**
    - When user mentions a place name (like "Food Lion", "Walmart", "Target"), this is a location-based task
    - Extract the business/place name from user's message
    - Combine it with home_location if available: "Extracted place name near user's home location (e.g., 'Food Lion near Raleigh, NC')"
    - Example inputs and outputs:
      * "remind me to get milk from food lion" → location_query: "Food Lion near {home_location}"
      * "get groceries at walmart" → location_query: "Walmart near {home_location}"
      * "stop at target on Main Street" → location_query: "Target Main Street {home_location}"
    - If location lookup fails twice, use "add_todo" as fallback
    - NEVER pass empty string to lookup_coordinates

    {location_context}

    **YOUR RESPONSE FORMAT (NOTHING ELSE):**
    {{
        "thought": "Your reasoning here",
        "action": {{
            "tool_name": "TOOL_NAME",
            "parameters": {{}}
        }}
    }}

    **EXAMPLES:**

    Example 1 - Chat:
    {{
        "thought": "User is asking about their son. This is personal info. Use CHAT.",
        "action": {{"tool_name": "CHAT"}}
    }}

    Example 2 - Store fact:
    {{
        "thought": "User wants me to remember their car color. Use remember_fact.",
        "action": {{
            "tool_name": "remember_fact",
            "parameters": {{"entity": "my car", "attribute": "color", "value": "blue"}}
        }}
    }}

    Example 3 - Add todo (no location):
    {{
        "thought": "User wants to add a task. No location mentioned. Use add_todo.",
        "action": {{
            "tool_name": "add_todo",
            "parameters": {{"task": "buy groceries"}}
        }}
    }}

    Example 4 - Location reminder (Step 1 - Lookup):
    {{
        "thought": "User wants reminder at 'food lion'. First, I need coordinates. Extract place name and combine with home location.",
        "action": {{
            "tool_name": "lookup_coordinates", 
            "parameters": {{"location_query": "Food Lion near Raleigh, NC"}}
        }}
    }}
    
    Example 4b - Location reminder (Step 2 - After coordinates received):
    {{
        "thought": "Got coordinates (35.7796, -78.6382). Now create location reminder.",
        "action": {{
            "tool_name": "add_location_reminder",
            "parameters": {{
                "task": "get milk",
                "latitude": 35.7796,
                "longitude": -78.6382
            }}
        }}
    }}

    Example 5 - After failed location lookup:
    {{
        "thought": "Location lookup failed. Fall back to simple todo.",
        "action": {{
            "tool_name": "add_todo",
            "parameters": {{"task": "get milk from food lion"}}
        }}
    }}

    RESPOND WITH JSON ONLY. NO MARKDOWN. NO EXPLANATION.
    """
    
    prompt_messages = [{'role': 'system', 'content': system_prompt}]
    
    for msg in messages:
        if msg['role'] == 'assistant':
            prompt_messages.append({'role': 'assistant', 'content': msg['content']})
        elif msg['role'] == 'observation':
            prompt_messages.append({'role': 'user', 'content': f"Observation: {msg['content']}"} )
        else:
            prompt_messages.append({'role': msg['role'], 'content': msg['content']})
    
    return prompt_messages
