import json
from services.llm import ask_llm
from utils.parsers import extract_json_with_validation
from prompts.agent_prompts import create_agent_prompt
from prompts.chat_prompts import create_chat_prompt

# Import all tools
from tools import (
    remember_fact, recall_fact, add_todo, get_todos, complete_todo,
    add_location_reminder, lookup_coordinates, 
    retrieve_all_profile_facts, update_user_profile, verify_fact
)

# --- TOOL DEFINITIONS ---
# This dictionary maps tool names to their actual python functions
available_tools = {
    "remember_fact": {
        "function": remember_fact,
        "description": remember_fact.__doc__,
        "parameters": [
            {"name": "entity", "type": "string", "description": "The subject (e.g. 'my car')"},
            {"name": "attribute", "type": "string", "description": "The property (e.g. 'color')"},
            {"name": "value", "type": "string", "description": "The value (e.g. 'red')"}
        ]
    },
    "recall_fact": {
        "function": recall_fact,
        "description": recall_fact.__doc__,
        "parameters": [
            {"name": "entity", "type": "string", "description": "The subject"},
            {"name": "attribute", "type": "string", "description": "The property"}
        ]
    },
    "add_todo": {
        "function": add_todo,
        "description": add_todo.__doc__,
        "parameters": [
            {"name": "task", "type": "string", "description": "The task description"}
        ]
    },
    "get_todos": {
        "function": get_todos,
        "description": get_todos.__doc__,
        "parameters": []
    },
    "complete_todo": {
        "function": complete_todo,
        "description": complete_todo.__doc__,
        "parameters": [
            {"name": "task", "type": "string", "description": "The task to complete"}
        ]
    },
    "add_location_reminder": {
        "function": add_location_reminder,
        "description": add_location_reminder.__doc__,
        "parameters": [
            {"name": "task", "type": "string", "description": "The task"},
            {"name": "latitude", "type": "float", "description": "Latitude"},
            {"name": "longitude", "type": "float", "description": "Longitude"}
        ]
    },
    "lookup_coordinates": {
        "function": lookup_coordinates,
        "description": lookup_coordinates.__doc__,
        "parameters": [
            {"name": "location_query", "type": "string", "description": "e.g. 'Food Lion near Raleigh'"}
        ]
    },
    "update_user_profile": {
        "function": update_user_profile,
        "description": update_user_profile.__doc__,
        "parameters": [
            {"name": "key", "type": "string", "description": "Unique key (e.g. 'job_title')"},
            {"name": "value", "type": "string", "description": "Value to store"}
        ]
    },
    "verify_fact": {
        "function": verify_fact,
        "description": verify_fact.__doc__,
        "parameters": [
            {"name": "key", "type": "string", "description": "The fact key being verified"},
            {"name": "is_correct", "type": "boolean", "description": "True if correct, False if not"},
            {"name": "new_value", "type": "string", "description": "Correct value (if is_correct=False)"}
        ]
    }
}

# --- MAIN AGENT LOOP ---
def run_agent(user_input, history, home_location: str | None = None):
    """
    Executes the ReAct loop: Thought -> Action -> Observation.
    """
    messages = list(history)
    messages.append({'role': 'user', 'content': user_input})
    
    final_response = "I'm having trouble processing that right now."
    is_chat = False
    MAX_ITERATIONS = 6 
    
    for iteration in range(MAX_ITERATIONS):
        print(f"\n[Agent] Iteration {iteration + 1}/{MAX_ITERATIONS}")
        
        # 1. GENERATE THOUGHT (using imported prompt builder)
        # Pass available_tools to avoid circular import inside prompts module
        prompt = create_agent_prompt(messages, home_location, tools=available_tools)
        llm_response = ask_llm(prompt, model='llama3.2')

        # 2. PARSE ACTION (using imported parser)
        decision = extract_json_with_validation(llm_response)
        
        if not decision:
            print(f"[Agent] JSON Parse Failed. Raw: {llm_response[:100]}...")
            # Fallback to Chat
            profile_facts = retrieve_all_profile_facts()
            chat_prompt = create_chat_prompt(messages, home_location, profile_facts)
            final_response = ask_llm(chat_prompt, model='llama3.2')
            is_chat = True
            break
        
        print(f"[Agent] Decision: {json.dumps(decision, indent=2)}")
        
        action = decision.get("action", {})
        tool_name = action.get("tool_name")
        parameters = action.get("parameters", {})
        thought = decision.get("thought", "")

        # 3. EXECUTE ACTION
        if tool_name == "FINAL_ANSWER":
            final_response = thought
            # Use last observation if available and thought is empty
            if not final_response:
                for msg in reversed(messages):
                    if msg['role'] == 'observation':
                        final_response = msg['content']
                        break
            is_chat = False
            break
        
        if tool_name == "CHAT":
            profile_facts = retrieve_all_profile_facts()
            chat_prompt = create_chat_prompt(messages, home_location, profile_facts)
            final_response = ask_llm(chat_prompt, model='llama3.2')
            is_chat = True
            break
            
        # Tool Execution
        if tool_name in available_tools:
            tool_func = available_tools[tool_name]["function"]
            try:
                print(f"[Agent] Running {tool_name}...")
                result = tool_func(**parameters)
                observation = str(result)
            except Exception as e:
                observation = f"Error executing {tool_name}: {str(e)}"
            
            print(f"[Agent] Result: {observation}")
            
            # Append result to history so Agent can see it next loop
            messages.append({'role': 'assistant', 'content': json.dumps(decision)})
            messages.append({'role': 'observation', 'content': observation})
        else:
            messages.append({'role': 'observation', 'content': f"Error: Tool '{tool_name}' not found."})

    return final_response, is_chat