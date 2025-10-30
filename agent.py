import json
from helper import ask_llm
import re
from tools import (
	remember_fact, recall_fact, add_todo, get_todos, complete_todo
)

# 1. Define the available tools for the LLM
# We use the funtion's own docstring(__doc__) to tell the LLM what it does
available_tools = {
    "remember_fact": {
		"function": remember_fact,
		"description": remember_fact.__doc__,
		"parameters": [
			{"name": "entity", "type": "string", "description": "The main subject (e.g. 'my car')"},
			{"name": "attribute", "type": "string", "description": "The property of the entity (e.g. 'color')"},
			{"name": "value", "type": "string", "description": "The data to be stored (e.g., 'red')"}
		]
	},
    "recall_fact": {
		"function": recall_fact,
		"description": recall_fact.__doc__,
		"parameters": [
			{"name": "entity", "type": "string", "description": "The main subject you are asking about."},
			{"name": "attribute", "type": "string", "description": "The specific property of the entity you want to know."}
		]
	},
	"add_todo": {
		"function": add_todo,
		"description": add_todo.__doc__,
		"parameters": [
			{"name": "task", "type": "string", "description": "The full description of the task."}
		]
	},
	"get_todos": {
		"function": get_todos,
		"description": get_todos.__doc__,
		"parameters": [] # this tool takes no parameters
	}, 
	"complete_todo": {
		"function": complete_todo,
		"description": complete_todo.__doc__,
		"parameters": [
			{"name": "task_id", "type": "integer", "description": "The exact (or very  similar) text of the task to complete"}
		]
	}
}

def extract_json_from_string(text: str) -> str:
    """
    Extracts the first valid JSON block (starting with { and ending with })
    from a string, even if it's wrapped in markdown or other text.
    """
    # re.DOTALL makes '.' match newlines
    match = re.search(r'\{.*\}', text, re.DOTALL)
    if match:
        json_string = match.group(0)
        # Handle cases where the JSON is wrapped in markdown
        if json_string.startswith('```json'):
            json_string = json_string[7:-3] # Remove ```json and ```
        return json_string.strip()
    print(f"[Agent] No JSON block found in text: {text}")
    return "" # Return empty string if no JSON is found

def create_agent_prompt(user_input, history):
    """
	Creates the system prompt for the tool-choosing agent.
	"""
    # Convert tool definitions to a JSON-like string for the prompt
    tool_definitions = []
    for tool_name, tool_info in available_tools.items():
        tool_definitions.append(json.dumps({
			"name": tool_name,
			"description": tool_info["description"],
			"parameters": tool_info["parameters"]
		}))
        
    system_prompt = f"""
    You are a helpful assistant. Your job is to choose the best tool to respond to the user's request.
    You have access to the following tools:
    
    {tool_definitions}
    
    You must respond in one of two ways:
    
    1.  If the user's request is a general conversation (like a greeting, small talk, or a general question that doesn't fit a tool),
        you must respond with a JSON object containing a "CHAT" action.
        Example:
        {{"action": "CHAT"}}
        
    2.  If the user's request maps to one of your tools, you must respond with a JSON object
        containing the "action" (the tool name) and the "parameters" for that tool.
        Example:
        {{"action": "add_todo", "parameters": {{"task": "buy milk"}}}}

    Do not include any other text, explanations, or conversational back-and-forth.
    You must respond with only the JSON object.
    
    Here is the conversation history (for context):
    {history}
    """
    messages = [
		{"role": "system", "content": system_prompt},
		{"role": "user", "content": user_input}
	]
    
    return messages

def run_agent(user_input, history):
    """
	This is the main "brian" function.
	1. Creates a prompt for the LLM.
	2. Gets the LLM's decision (which tool to use).
	3. Calls the chosen tool and returns its output.
	"""
    # 1. Let the LLM "reason" and choose a tool
    messages = create_agent_prompt(user_input, history)
    
    # Use a fast, smart model for this. phi3:mini
    llm_response = ask_llm(messages, model="phi3:mini")
    
    try:
        # Extract JSON from the (potentially "chatty") LLM  response
        json_string = extract_json_from_string(llm_response)
        
        if not json_string:
            print(f"[Agent] Error: Could not extract JSON from LLM response: {llm_response}")
            return "Error: Could not extract JSON from LLM response.", False
        
        # 2. Parse the LLM's JSON decision
        decision = json.loads(json_string)
        print(f"[Agent] Decision: {decision}")
        
        action = decision.get("action")
        parameters = decision.get("parameters", {})
        
        if action == "CHAT":
            # 3a. If it's a chat, we need to call the LLM *again* for a real answer
            chat_messages = history + [{'role': 'user', 'content': user_input}]
            chat_response = ask_llm(chat_messages)
            return chat_response, True # True indicates this was a chat response
        
        elif action in available_tools:
            # 3b. If it's a tool, call the corresponding python function
            tool_function = available_tools[action]["function"]
            
            # Use **parameters to "unpack" the dict into function arguments
            tool_response = tool_function(**parameters)
            return tool_response, False # False indicates this was a tool response
        
        else:
            return "Error: Agent decided on an unknown action.", False
    
    except json.JSONDecodeError:
        print(f"[Agent] Error: Could not decode LLM response: {llm_response}")
        return "Error: The agent's brain had a problem.", False
    except TypeError as e:
        print(f"[Agent] Error: Mismatched parameters: {e}")
        return "Error: The agent's brain tried to use a tool incorrectly.", False
    