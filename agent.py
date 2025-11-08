# In local-ai-assistant/agent.py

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
def extract_json_from_string(text: str) -> str:
    """
    Extracts the first valid JSON block and cleans it of common LLM errors.
    """
    # 1. Find the JSON block
    match = re.search(r'\{.*\}', text, re.DOTALL)
    if not match:
        print(f"[Agent] No JSON block found in text: {text}")
        return ""

    json_string = match.group(0)
    
    # 2. Handle markdown
    if json_string.startswith('```json'):
        json_string = json_string[7:-3]
    
    # 3. NEW: Remove comments (// ...)
    # This fixes the "Expecting value" error.
    json_string = re.sub(r"//.*", "", json_string)
    
    # 4. NEW: Attempt to fix single-quote errors from the LLM
    # This is a common, frustrating LLM bug.
    
    # Replace single quotes in keys: 'key': -> "key":
    json_string = re.sub(r"(')(\w+)(')\s*:", r'"\2":', json_string)
    
    # Replace single quotes in values: : 'value' -> : "value"
    # This is trickier, we only do it for simple cases
    json_string = re.sub(r":\s*(')([^']*)(')", r': "\2"', json_string)
    
    # Replace 'null' with "null"
    json_string = json_string.replace("'null'", '"null"')
    json_string = json_string.replace(": null", ": \"null\"") # Handle raw nulls if they cause issues

    return json_string.strip()

# --- 3. THE "PERSONALITY" PROMPT ---
def create_chat_prompt(messages, home_location: str | None = None, profile_facts: dict | None = None):
    """
    Creates a prompt for the FINAL CHAT response, injecting all context.
    """
    location_context = "The user has not set a home location."
    if home_location:
        location_context = f"The user's home location is '{home_location}'."

    profile_context = "You have no personal information saved for this user."
    if profile_facts:
        profile_context = f"""
        You have the following facts stored about the user:
        {json.dumps(profile_facts, indent=2)}
        You MUST use this information to answer any personal questions and
        make your general responses more context-aware.
        """

    system_prompt = f"""
    You are a helpful, personal assistant.
    
    **USER PROFILE CONTEXT:**
    {profile_context}
    
    **USER'S HOME LOCATION CONTEXT:**
    {location_context}
    
    Given this context, provide a direct, helpful, and conversational response
    to the user's last message. Do not output JSON.
    """
    
    prompt_messages = [{'role': 'system', 'content': system_prompt}]
    
    for msg in messages:
        if msg['role'] != 'observation': # Don't show observations to the chat model
            prompt_messages.append(msg)
    
    return prompt_messages

# --- 4. THE "BRAIN" (TOOL-CHOOSER) PROMPT ---
def create_agent_prompt(messages, home_location: str | None = None):
    """
    Creates the system prompt for the ReAct (tool-choosing) agent.
    This prompt does NOT get the profile facts, only the rules.
    """
    
    tool_definitions = []
    for tool_name, tool_info in available_tools.items():
        tool_definitions.append(json.dumps({
            "name": tool_name,
            "description": tool_info["description"],
            "parameters": tool_info["parameters"]
        }))
    
    location_context = "The user has not set a home location."
    if home_location:
        location_context = f"The user's home location is '{home_location}'. You MUST use this as the 'context' parameter for `lookup_coordinates`."

    system_prompt = f"""
    You are a helpful assistant that functions as a ReAct (Reasoning and Acting) agent.
    Your job is to break down a user's request into a series of steps and choose the single best tool for the *next* step.
    
    **USER PROFILE CONTEXT:**
    - You will NOT be shown the user's profile facts here. Your job is ONLY to choose a tool.
    - If the user asks a personal question (like "what's my son's name?"), you must assume the 
      'CHAT' tool will have access to the facts, and you MUST choose 'CHAT'.

    You have access to the following tools:
    {tool_definitions}

    **RULES OF THOUGHT:**
    1.  **PRIORITY 1: Location Reminder:** If the request contains a task AND a location (e.g., "remind me to... near..."), your priority is the location-based workflow.
    2.  **PRIORITY 2: Standard To-Do:** If the request is a task with NO location, use `add_todo`.
    3.  **PRIORITY 3: Memory (Store):** If the request is to *store* a new fact, use `remember_fact`.
    4.  **PRIORITY 4: CHAT / PROFILE QUESTIONS:**
        - If the request is general conversation (like 'hello').
        - OR, if it's a direct question about the user's personal profile (like "what's my son's name?" or "what's my hobby?").
        - You MUST use the `CHAT` tool.
    5.  **FINAL STEP:** When the entire request is finished, you MUST use `FINAL_ANSWER`.

    **CRITICAL SEARCH STRATEGY & ERROR HANDLING:**
    - If `lookup_coordinates` returns 'Error: Location not found', your next action MUST be to try again with an EMPTY string `""` for the `context`.
    - If the *second* attempt also fails, only then should you use `FINAL_ANSWER`.

    **YOUR RESPONSE:**
    - You must respond in a single, valid JSON object, and nothing else.
    - Example (Chat):
      {{
          "thought": "The user is asking a direct question. I must use the CHAT tool.",
          "action": {{
              "tool_name": "CHAT"
          }}
      }}
    
    **USER'S HOME LOCATION CONTEXT:**
    {location_context}
    
    Begin!
    """
    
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
    This is the ReAct agent brain.
    It loops, calling tools until it has a final answer.
    """
    
    messages = list(history)
    messages.append({'role': 'user', 'content': user_input})
    
    final_response = "Error: Agent loop finished without a final answer."
    is_chat = False
    
    for _ in range(5):
        # 1. Call the "Brain" (Reasoner) prompt
        prompt = create_agent_prompt(messages, home_location)
        
        # We use a fast model for the brain's decisions
        llm_response = ask_llm(prompt, model='phi3:mini') 
        
        try:
            json_string = extract_json_from_string(llm_response)
            
            # --- THIS IS THE NEW LOGIC ---
            if not json_string:
                # The "Brain" (phi3:mini) failed to output JSON.
                # This means it's contaminated and is trying to CHAT directly.
                # We will "catch" this failure and manually force the CHAT action.
                print(f"[Agent] No JSON found. Assuming CHAT action. Raw response: {llm_response}")
                
                # --- Manually trigger the CHAT logic ---
                print("[Agent] CHAT action chosen (by failure). Fetching profile for 'Answerer'...")
                profile_facts = retrieve_all_profile_facts()
                
                # Create the *new* chat-specific prompt
                chat_prompt = create_chat_prompt(messages, home_location, profile_facts)
                
                # Call the LLM with the *full* context to get the final answer
                final_response = ask_llm(chat_prompt) # Use default (or larger) model
                is_chat = True
                break # Exit loop
            # --- END OF NEW LOGGIC ---
                
            # If JSON *was* found, proceed as normal
            decision = json.loads(json_string)
            print(f"[Agent] Decision: {json.dumps(decision, indent=2)}")
            
            thought = decision.get("thought")
            action = decision.get("action", {})
            tool_name = action.get("tool_name")
            parameters = action.get("parameters", {})

            messages.append({'role': 'assistant', 'content': json.dumps(decision, indent=2)})
            
            # 2. Check for CHAT (if the JSON was successful)
            if tool_name == "CHAT":
                print("[Agent] CHAT action chosen (by success). Fetching profile for 'Answerer'...")
                profile_facts = retrieve_all_profile_facts()
                chat_prompt = create_chat_prompt(messages, home_location, profile_facts)
                final_response = ask_llm(chat_prompt, model='phi3:medium') # Use a larger model for chat
                is_chat = True
                break # Exit loop

            # ... (Rest of the FINAL_ANSWER and tool-running logic is unchanged) ...
            if tool_name == "FINAL_ANSWER":
                final_response = thought # Default to the final thought
                for msg in reversed(messages):
                    if msg['role'] == 'observation':
                        final_response = msg['content']
                        break
                is_chat = False
                break # Exit loop

            if tool_name in available_tools:
                tool_function = available_tools[tool_name]["function"]
                try:
                    tool_result = tool_function(**parameters)
                    observation = str(tool_result)
                except TypeError as e:
                    observation = f"Error: Mismatched parameters for {tool_name}. Details: {e}"
                    print(f"[Agent] Tool Error: {observation}")
                
                messages.append({'role': 'observation', 'content': observation})
                
            else:
                observation = f"Error: Agent decided on an unknown action: {tool_name}"
                messages.append({'role': 'observation', 'content': observation})
        
        except (json.JSONDecodeError, KeyError) as e:
            print(f"[Agent] Error processing agent response: {e}\nRaw Response: {llm_response}")
            observation = "Error: Malformed JSON response from agent."
            messages.append({'role': 'observation', 'content': f"{observation}\nRaw data: {llm_response}"})

    return final_response, is_chat