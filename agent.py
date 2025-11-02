import json
from helper import ask_llm
import re
from tools import (
	add_location_reminder, lookup_coordinates, remember_fact, recall_fact, add_todo, get_todos, complete_todo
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
	},
    "add_location_reminder": {
        "function": add_location_reminder,
        "description": add_location_reminder.__doc__,
        "parameters": [
            {"name": "task", "type": "string", "description": "The full description of the task."},
            {"name": "latitude", "type": "float", "description": "The latitude of the location."},
            {"name": "longitude", "type": "float", "description": "The longitude of the location."}
        ]
    },
    "lookup_coordinates": {
        "function": lookup_coordinates,
        "description": lookup_coordinates.__doc__,
        "parameters": [
            {"name": "location_name", "type": "string", "description": "The name or address of the location to look up."}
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

def create_agent_prompt(messages):
    """
	Creates the system prompt for the ReAct agent.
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
    You are a helpful assistant that functions as a ReAct (Reasoning and Acting) agent.
    Your job is to break down a user's request into a series of steps.
    You will be given a conversation history (User, Assistant, Observation) and you must
    respond with your next "Thought" and "Action" in a single JSON object.

    You have access to the following tools:
    {tool_definitions}

    **RULES:**
    - You must respond in the following JSON format:
      {{
          "thought": "Your reasoning about what to do next. Be concise.",
          "action": {{
              "tool_name": "name_of_the_tool_to_use",
              "parameters": {{ "arg1": "value1", "arg2": "value2" }}
          }}
      }}
    - **Use the "Observation" from the previous step to inform your next "Thought".**
    - If a tool returns coordinates, you MUST use those exact coordinates in your next action.
    - If the user's request is a general conversation, use the tool "CHAT".
    - If you have all the information needed to give a final answer, use the tool "FINAL_ANSWER".
    - Do not output anything other than the single, valid JSON object.
    """
    
    # We build the prompt history. The last message is always the user input.
    # We will inject "Observation" messages between turns.
    prompt_messages = [{"role": "system", "content": system_prompt}]
    
    # Add the rest of the history
    for msg in messages:
        # We re-format the assistant/observation messages for the LLM
        if msg['role'] == 'assistant':
            prompt_messages.append({'role': 'assistant', 'content': msg['content']}) # The agent's JSON
        elif msg['role'] == 'observation':
            # This is key. We explicitly label the tool output for the LLM
            prompt_messages.append({'role': 'user', 'content': f"Observation: {msg['content']}"})
        else:
            prompt_messages.append({'role': msg['role'], 'content': msg['content']})
        
    return prompt_messages

def run_agent(user_input, history):
    """
	This is the new ReAct agent brain.
    It loops, calling tools until it has a final answer.
	"""
    # 1. Set up message history 
    messages = list(history) # creates a copy
    messages.append({'role': 'user', 'content': user_input})
    
    # This will hold the final response
    final_response = "Error: Agent loop finished without a final answer."
    is_chat = False
    
    # 2. Start the ReAct loop 
    for _ in range(5):
        # 3. Create the prompt for this iteration
        prompt = create_agent_prompt(messages) 

        # 4. Thought + Action 
        llm_response = ask_llm(prompt, model="phi3:medium")
    
        try:
            # Extract JSON from the (potentially "chatty") LLM  response
            json_string = extract_json_from_string(llm_response)
            if not json_string:
                print(f"[Agent] Error: No JSON found in LLM response: {llm_response}")
                final_response = "Error: The agent's brain had a problem."
                break
            
            decision = json.loads(json_string)
            print(f"[Agent] Decision: {json.dumps(decision, indent=2)}")
            
            thought = decision.get("thought")
            action = decision.get("action", {})
            tool_name = action.get("tool_name")
            parameters = action.get("parameters", {})
            
            # 5. Add the agent's JSON decision to the message history
            messages.append({'role': 'assistant', 'content': json.dumps(decision, indent=2)})
                        
            # 6. CHECK FOR END OF LOOP
            if tool_name == "CHAT":
                chat_messages = history + [{'role': 'user', 'content': user_input}]
                final_response = ask_llm(chat_messages) # Use default model for chat
                is_chat = True
                break
            
            if tool_name == "FINAL_ANSWER":
                # The agent is done. Find the last tool observation to return to the user.
                final_response = thought # Default to the final thought
                for msg in reversed(messages):
                    if msg['role'] == 'observation':
                        final_response = msg['content']
                        break
                is_chat = False
                break
            
            # 7. OBSERVATION (Run the tool)
            if tool_name in available_tools:
                tool_function = available_tools[tool_name]["function"]
                
                try:
                    tool_result = tool_function(**parameters)
                    observation = str(tool_result)
                except TypeError as e:
                    observation = f"Error: Mismatched parameters for {tool_name}. Details: {e}"
                
                # Add the observation to the history for the next loop
                messages.append({'role': 'observation', 'content': observation})
                
            else:
                observation = f"Error: Agent decided on an unknown action: {tool_name}"
                messages.append({'role': 'observation', 'content': observation})
        
        except (json.JSONDecodeError, KeyError) as e:
            print(f"[Agent] Error processing agent response: {e}\nRaw Response: {llm_response}")
            observation = "Error: Malformed JSON response from agent."
            messages.append({'role': 'observation', 'content': f"{observation}\nRaw data: {llm_response}"})

    # 8. Return the final result
    return final_response, is_chat