import json
import re
from helper import ask_llm
from tools import (
    remember_fact, recall_fact, add_todo, get_todos, complete_todo,
    add_location_reminder, lookup_coordinates, 
    retrieve_all_profile_facts, update_user_profile # Make sure all tools are imported
)

# --- 1. TOOL DICTIONARY ---
available_tools = {
    "remember_fact": {
        "function": remember_fact,
        "description": remember_fact.__doc__,
        "parameters": [
            {"name": "entity", "type": "string", "description": "The main subject (e.g., 'my car')"},
            {"name": "attribute", "type": "string", "description": "The property of the entity (e.g., 'color')"},
            {"name": "value", "type": "string", "description": "The data to be stored (e.g., 'red')"}
        ]
    },
    "recall_fact": {
        "function": recall_fact,
        "description": recall_fact.__doc__,
        "parameters": [
            {"name": "entity", "type": "string", "description": "The main subject you are asking about"},
            {"name": "attribute", "type": "string", "description": "The specific property you want to know"}
        ]
    },
    "add_todo": {
        "function": add_todo,
        "description": add_todo.__doc__,
        "parameters": [
            {"name": "task", "type": "string", "description": "The full description of the task"}
        ]
    },
    "get_todos": {
        "function": get_todos,
        "description": get_todos.__doc__,
        "parameters": [] # This tool takes no parameters
    },
    "complete_todo": {
        "function": complete_todo,
        "description": complete_todo.__doc__,
        "parameters": [
            {"name": "task", "type": "string", "description": "The exact (or very similar) text of the task to complete"}
        ]
    },
    "add_location_reminder": {
        "function": add_location_reminder,
        "description": add_location_reminder.__doc__,
        "parameters": [
            {"name": "task", "type": "string", "description": "The full description of the task"},
            {"name": "latitude", "type": "float", "description": "The latitude of the location"},
            {"name": "longitude", "type": "float", "description": "The longitude of the location"}
        ]
    },
    "lookup_coordinates": {
        "function": lookup_coordinates,
        "description": lookup_coordinates.__doc__,
        "parameters": [
            {"name": "location_query", "type": "string", "description": "The full search query, e.g., 'Food Lion near Raleigh, NC'"}
        ]
    },
    "update_user_profile": {
        "function": update_user_profile,
        "description": update_user_profile.__doc__,
        "parameters": [
            {"name": "key", "type": "string", "description": "The unique name of the fact (e.g., 'job_title')"},
            {"name": "value", "type": "string", "description": "The data to be stored"}
        ]
    }
}

# --- 2. JSON EXTRACTOR ---
def extract_json_with_validation(text: str) -> dict | None:
    """
    Enhanced JSON extraction with validation and repair attempts.
    """
    # Try to find JSON block
    match = re.search(r'\{.*\}', text, re.DOTALL)
    if not match:
        return None
    
    json_string = match.group(0)
    
    # Remove markdown
    if json_string.startswith('```'):
        json_string = re.sub(r'^```json?\s*|\s*```$', '', json_string, flags=re.MULTILINE)
    
    # Remove comments
    json_string = re.sub(r'//.*|/\*.*?\*/', '', json_string, flags=re.DOTALL)
    
    # Fix common issues
    json_string = json_string.strip()
    
    try:
        return json.loads(json_string)
    except json.JSONDecodeError as e:
        # Try to fix single quotes
        try:
            fixed = re.sub(r"(?<!\w)'|'(?!\w)", '"', json_string)
            return json.loads(fixed)
        except:
            print(f"[Agent] Failed to parse JSON: {e}")
            return None

# --- 3. THE "PERSONALITY" PROMPT ---
def create_chat_prompt(messages, home_location: str | None = None, profile_facts: dict | None = None, session_id: str | None = None):
    """Creates a prompt for the FINAL CHAT response, injecting all context."""
    location_context = "No home location set."
    if home_location:
        location_context = f"User's home location: '{home_location}'"

    profile_context = "No personal information stored."
    if profile_facts:
        profile_context = f"USER PROFILE:\n{json.dumps(profile_facts, indent=2)}"
        
    # NEW: Add recent conversation context
    conversation_context = ""
    if session_id:
        from features import ConversationMemory
        conv_memory = ConversationMemory()
        recent_turns = conv_memory.get_recent_context(session_id, n_turns=3)
        
        if recent_turns:
            conversation_context = "\n**RECENT CONVERSATION:**\n"
            for turn in recent_turns:
                conversation_context += f"User: {turn['user']}\nYou: {turn['assistant']}\n"
    

    system_prompt = f"""You are a helpful personal assistant with memory.

    {profile_context}

    {location_context}

    Instructions:
    - Use the profile information to personalize responses
    - Be conversational and natural
    - Reference past information when relevant
    - Don't mention the technical details of how you remember things

    Respond naturally to the user's message:"""
    
    prompt_messages = [{'role': 'system', 'content': system_prompt}]
    
    for msg in messages:
        if msg['role'] != 'observation':
            prompt_messages.append(msg)
    
    return prompt_messages

# --- 4. THE "BRAIN" (TOOL-CHOOSER) PROMPT ---
def create_agent_prompt(messages, home_location: str | None = None):
    """
    IMPROVED: More explicit JSON formatting instructions with examples.
    """
    
    tool_definitions = []
    for tool_name, tool_info in available_tools.items():
        tool_definitions.append({
            "name": tool_name,
            "description": tool_info["description"],
            "parameters": tool_info["parameters"]
        })
    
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
4. Add task WITH location → Use "lookup_coordinates" then "add_location_reminder"
5. Done with all steps → Use "FINAL_ANSWER"

**CRITICAL:** If lookup_coordinates returns "Error: Location not found", retry with empty string "" for context.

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

Example 3 - Add todo:
{{
    "thought": "User wants to add a task. No location mentioned. Use add_todo.",
    "action": {{
        "tool_name": "add_todo",
        "parameters": {{"task": "buy groceries"}}
    }}
}}

Example 4 - Location reminder:
{{
    "thought": "Task has location. First I need coordinates. Use lookup_coordinates.",
    "action": {{
        "tool_name": "lookup_coordinates", 
        "parameters": {{"location_query": "Food Lion near Raleigh, NC"}}
    }}
}}

RESPOND WITH JSON ONLY. NO MARKDOWN. NO EXPLANATION."""
    
    prompt_messages = [{'role': 'system', 'content': system_prompt}]
    
    for msg in messages:
        if msg['role'] == 'assistant':
            prompt_messages.append({'role': 'assistant', 'content': msg['content']})
        elif msg['role'] == 'observation':
            prompt_messages.append({'role': 'user', 'content': f"Observation: {msg['content']}"})
        else:
            prompt_messages.append({'role': msg['role'], 'content': msg['content']})
    
    return prompt_messages

# --- 5. THE MAIN AGENT LOOP ---
def run_agent(user_input, history, home_location: str | None = None):
    """
    Enhanced ReAct agent with better error handling.
    """
    messages = list(history)
    messages.append({'role': 'user', 'content': user_input})
    
    final_response = "I encountered an error processing your request."
    is_chat = False
    
    MAX_ITERATIONS = 6  # Increased for complex tasks
    
    for iteration in range(MAX_ITERATIONS):
        print(f"\n[Agent] Iteration {iteration + 1}/{MAX_ITERATIONS}")
        
        # Get agent decision
        prompt = create_agent_prompt(messages, home_location)
        llm_response = ask_llm(prompt, model='phi3:mini')
        
        # Parse decision
        decision = extract_json_with_validation(llm_response)
        
        if not decision:
            print(f"[Agent] Failed to parse JSON. Raw: {llm_response[:200]}")
            # Fallback to CHAT
            print("[Agent] Falling back to CHAT mode")
            profile_facts = retrieve_all_profile_facts()
            chat_prompt = create_chat_prompt(messages, home_location, profile_facts)
            final_response = ask_llm(chat_prompt, model='llama3.2')
            is_chat = True
            break
        
        print(f"[Agent] Decision: {json.dumps(decision, indent=2)}")
        
        thought = decision.get("thought", "")
        action = decision.get("action", {})
        tool_name = action.get("tool_name")
        parameters = action.get("parameters", {})
        
        messages.append({'role': 'assistant', 'content': json.dumps(decision, indent=2)})
        
        # Handle CHAT
        if tool_name == "CHAT":
            print("[Agent] CHAT action. Loading profile...")
            profile_facts = retrieve_all_profile_facts()
            chat_prompt = create_chat_prompt(messages, home_location, profile_facts)
            final_response = ask_llm(chat_prompt, model='llama3.2')
            is_chat = True
            break
        
        # Handle FINAL_ANSWER
        if tool_name == "FINAL_ANSWER":
            final_response = thought
            # Get the last observation if available
            for msg in reversed(messages):
                if msg['role'] == 'observation':
                    final_response = msg['content']
                    break
            is_chat = False
            break
        
        # Execute tool
        if tool_name in available_tools:
            tool_function = available_tools[tool_name]["function"]
            try:
                print(f"[Agent] Executing {tool_name} with params: {parameters}")
                tool_result = tool_function(**parameters)
                observation = str(tool_result)
                print(f"[Agent] Tool result: {observation}")
            except TypeError as e:
                observation = f"Error: Invalid parameters for {tool_name}. {str(e)}"
                print(f"[Agent] {observation}")
            except Exception as e:
                observation = f"Error executing {tool_name}: {str(e)}"
                print(f"[Agent] {observation}")
            
            messages.append({'role': 'observation', 'content': observation})
        else:
            observation = f"Error: Unknown tool '{tool_name}'"
            messages.append({'role': 'observation', 'content': observation})
            print(f"[Agent] {observation}")
    
    if iteration == MAX_ITERATIONS - 1:
        print("[Agent] WARNING: Reached max iterations")
    
    return final_response, is_chat