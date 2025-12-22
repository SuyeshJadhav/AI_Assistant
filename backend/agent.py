"""
Agent orchestration for the Personal AI Assistant.
Uses automatic tool registration via decorator system.
"""

import json
import inspect

from config import MAX_AGENT_ITERATIONS, AGENT_LLM_MODEL, CHAT_LLM_MODEL
from services.llm import ask_llm
from utils.parsers import extract_json_with_validation
from utils.logger import agent_logger as logger
from prompts.agent_prompts import create_agent_prompt
from prompts.chat_prompts import create_chat_prompt
from core.decorators import get_registry
from core.intent_classifier import classify_intent, get_suggested_tool
from personalization import get_preference_learner, get_personality_engine

# Import tools module to trigger decorator registration
import tools  # This registers all @tool decorated functions

# Get tool registry
tool_registry = get_registry()
available_tools = tool_registry.get_all_tools()

# Initialize personalization components
preference_learner = get_preference_learner()
personality_engine = get_personality_engine()


# --- HELPER FUNCTIONS ---
def _sanitize_parameters(tool_name: str, parameters: dict, tool_function, tool_metadata: dict) -> dict:
    """
    Validate and clean parameters for tool execution.
    Returns only valid parameters with correct types.
    """
    sig = inspect.signature(tool_function)
    valid_keys = set(sig.parameters.keys()) - {'self', 'cls'}
    
    clean_params = {}
    required_params = {p['name'] for p in tool_metadata['parameters'] if p.get('required', True)}
    
    # Extract valid parameters
    for key, value in parameters.items():
        if key in valid_keys:
            # Type coercion if needed
            param_info = next((p for p in tool_metadata['parameters'] if p['name'] == key), None)
            if param_info:
                try:
                    if param_info['type'] == 'integer' and isinstance(value, str):
                        value = int(value)
                    elif param_info['type'] == 'float' and isinstance(value, str):
                        value = float(value)
                    elif param_info['type'] == 'boolean':
                        value = str(value).lower() in ('true', '1', 'yes')
                except (ValueError, TypeError):
                    logger.warning(f"Could not convert '{value}' to {param_info['type']}")
            
            clean_params[key] = value
        else:
            logger.warning(f"Dropping invalid parameter '{key}' for tool '{tool_name}'")
    
    # Check for missing required parameters
    missing = required_params - set(clean_params.keys())
    if missing:
        logger.warning(f"Missing required parameters for {tool_name}: {missing}")
    
    return clean_params


# --- MAIN AGENT LOOP ---
def run_agent(user_input, history, home_location: str | None = None, session_id: str | None = None, current_lat: float | None = None, current_lon: float | None = None):
    messages = list(history)
    messages.append({'role': 'user', 'content': user_input})
    
    # Store GPS context for location-based tools
    gps_context = {
        'current_lat': current_lat,
        'current_lon': current_lon,
        'home_location': home_location
    }
    
    # Learn from user's communication style
    comm_style = personality_engine.analyze_communication_style(user_input)
    verbosity = personality_engine.analyze_verbosity(user_input)
    topics = personality_engine.extract_topics(user_input)
    
    logger.debug(f"User style: {comm_style}, verbosity: {verbosity}, topics: {topics}")
    
    # Quick intent classification
    intent = classify_intent(user_input)
    suggested_tool = get_suggested_tool(intent) if intent else None
    
    if suggested_tool:
        logger.info(f"Intent: {intent} → Suggested tool: {suggested_tool}")
    
    final_response = "I encountered an error."
    is_chat = False
    tool_used = None 
    last_observations = []  # Track recent observations to detect loops
    
    # Fetch recent conversation context from ChromaDB for persistent memory
    recent_context = None
    try:
        from services.memory import memory_manager
        # Search for recent conversations (semantic search works well here)
        recent_memories = memory_manager.search_memories("recent conversation user assistant", n_results=25)
        if recent_memories:
            context_lines = []
            for mem in recent_memories:
                # Only include conversation-type memories
                if mem.get('metadata', {}).get('type') in ['conversation', 'voice_conversation']:
                    context_lines.append(mem['content'])
            if context_lines:
                recent_context = "\n---\n".join(context_lines[-25:])  # Last 25 conversations
                logger.info(f"Loaded {len(context_lines)} past conversations into context")
    except Exception as e:
        logger.warning(f"Could not load recent context: {e}")
    
    for iteration in range(MAX_AGENT_ITERATIONS):
        logger.info(f"Iteration {iteration + 1}/{MAX_AGENT_ITERATIONS}")
        
        # Force final answer on last iteration
        if iteration == MAX_AGENT_ITERATIONS - 1:
            logger.warning("Max iterations reached. Forcing FINAL_ANSWER.")
            # Collect all observations and create a summary
            observations = [msg['content'] for msg in messages if msg['role'] == 'observation']
            if observations:
                final_response = observations[-1]  # Use the most recent observation
            else:
                final_response = "I've gathered the information but need to provide a response."
            is_chat = False
            break
        
        # Get tool definitions for prompt
        tool_definitions = tool_registry.get_tool_definitions()
        prompt = create_agent_prompt(
            messages, 
            home_location, 
            tools=tool_definitions,
            intent_hint=intent if iteration == 0 else None,  # Pass intent on first iteration
            recent_context=recent_context if iteration == 0 else None  # Pass context only on first iteration
        )
        llm_response = ask_llm(prompt, model=AGENT_LLM_MODEL)
        logger.debug(f"LLM Response (iteration {iteration + 1}): {llm_response[:200]}...")

        decision = extract_json_with_validation(llm_response)
        
        if not decision:
            logger.error(f"JSON Parse Failed. Raw: {llm_response[:100]}...")
            # Fallback to CHAT
            try:
                profile_tool = tool_registry.get_tool("retrieve_all_profile_facts")
                profile_facts = profile_tool["function"]() if profile_tool else {}
            except:
                profile_facts = {}
                
            chat_prompt = create_chat_prompt(messages, home_location, profile_facts)
            final_response = ask_llm(chat_prompt, model='llama3.2')
            is_chat = True
            break
        
        logger.debug(f"Decision: {json.dumps(decision, indent=2)}")
        
        action = decision.get("action", {})
        tool_name = action.get("tool_name")
        parameters = action.get("parameters", {})
        
        # Auto-fix: Detect and correct tool/parameter mismatches
        if tool_name and parameters:
            tool_data = tool_registry.get_tool(tool_name)
            if tool_data and "metadata" in tool_data:
                expected_params = tool_data["metadata"].get("parameters", [])
                param_keys = set(parameters.keys()) - {"parameters"}  # Exclude nested params
                expected_keys = {p["name"] for p in expected_params}
                
                # If parameters don't match, try to find the correct tool
                if param_keys and not param_keys.issubset(expected_keys):
                    logger.warning(f"Tool mismatch detected: '{tool_name}' with params {list(param_keys)}")
                    
                    # Search all tools for best match
                    best_match = None
                    best_score = 0
                    for t_name, t_data in tool_registry.get_all_tools().items():
                        if "metadata" in t_data:
                            t_params = {p["name"] for p in t_data["metadata"].get("parameters", [])}
                            # Calculate how many parameters match
                            match_score = len(param_keys & t_params)
                            if match_score > best_score and match_score > 0:
                                best_score = match_score
                                best_match = t_name
                    
                    if best_match and best_match != tool_name:
                        logger.info(f"Auto-correcting: '{tool_name}' → '{best_match}' (matched {best_score} params)")
                        tool_name = best_match
                        action["tool_name"] = best_match
        thought = decision.get("thought", "")
        
        # Handle empty or missing tool_name - treat as CHAT
        if not tool_name or tool_name.strip() == "":
            logger.warning("Empty tool_name detected, defaulting to CHAT")
            tool_name = "CHAT"

        # Handle FINAL_ANSWER
        if tool_name == "FINAL_ANSWER":
            # Check if thought contains the actual response or just reasoning
            # If thought is reasoning (contains phrases like "now present", "I have"), get from observations
            reasoning_phrases = ["now present", "I have", "I should", "let me", "I will", "parsed via"]
            if thought and not any(phrase in thought.lower() for phrase in reasoning_phrases):
                final_response = thought
            else:
                # Get the last observation as it contains the actual data
                observation_data = None
                for msg in reversed(messages):
                    if msg['role'] == 'observation':
                        observation_data = msg['content']
                        break
                
                # If observation is raw JSON/dict, format it nicely with LLM
                if observation_data and (observation_data.startswith('{') or observation_data.startswith('[')):
                    try:
                        # Use chat model to format the data nicely
                        format_prompt = [
                            {'role': 'system', 'content': 'You are a helpful assistant. Present information naturally in a conversational way. Only include the key facts, not technical metadata like "source", "confidence", "last_verified_at", etc.'},
                            {'role': 'user', 'content': f"Tell the user about themselves based on this data. Be natural and conversational, only mentioning the actual facts (like name, hobbies, preferences), not the technical details:\n{observation_data}"}
                        ]
                        final_response = ask_llm(format_prompt, model=CHAT_LLM_MODEL)
                    except:
                        final_response = observation_data
                else:
                    final_response = observation_data or thought or "I don't have enough information to answer that."
            is_chat = False
            break
        
        # Handle CHAT
        if tool_name == "CHAT":
            profile_tool = tool_registry.get_tool("retrieve_all_profile_facts")
            profile_facts = profile_tool["function"]() if profile_tool else {}
            chat_prompt = create_chat_prompt(messages, home_location, profile_facts)
            final_response = ask_llm(chat_prompt, model=CHAT_LLM_MODEL)
            is_chat = True
            break
            
        # Handle Tool Execution
        tool_data = tool_registry.get_tool(tool_name)
        if tool_data:
            tool_function = tool_data["function"]
            tool_metadata = tool_data["metadata"]
            tool_used = tool_name  # Track for learning
            
            try:
                # 1. Flatten nested parameters (LLM hallucination fix)
                if "parameters" in parameters and isinstance(parameters["parameters"], dict):
                     parameters = parameters["parameters"]
                
                # 2. Validate and sanitize parameters
                clean_params = _sanitize_parameters(
                    tool_name, 
                    parameters, 
                    tool_function,
                    tool_metadata
                )

                # 3. Inject GPS coordinates for lookup_coordinates (location disambiguation)
                if tool_name == "lookup_coordinates":
                    if gps_context.get('current_lat') is not None:
                        clean_params['current_lat'] = gps_context['current_lat']
                        clean_params['current_lon'] = gps_context['current_lon']
                    logger.info(f"GPS context injected: lat={gps_context.get('current_lat')}, lon={gps_context.get('current_lon')}")

                logger.info(f"Executing {tool_name} with params: {clean_params}")
                tool_result = tool_function(**clean_params)
                observation = str(tool_result)
                
            except TypeError as e:
                observation = f"Error: Invalid parameters for {tool_name}. {str(e)}"
                logger.error(observation)
            except Exception as e:
                observation = f"Error executing {tool_name}: {str(e)}"
                logger.error(observation)
            
            messages.append({'role': 'assistant', 'content': json.dumps(decision)})
            messages.append({'role': 'observation', 'content': observation})
            
            # Track observations to detect loops
            last_observations.append(observation)
            if len(last_observations) > 3:
                last_observations.pop(0)
            
            # Detect if agent is looping (same observation repeated)
            if len(last_observations) >= 3 and len(set(last_observations)) == 1:
                logger.warning(f"Loop detected: {tool_name} producing same result. Forcing exit.")
                final_response = observation
                is_chat = False
                break
        else:
            observation = f"Error: Unknown tool '{tool_name}'"
            messages.append({'role': 'observation', 'content': observation})
            logger.error(observation)
    
    # Log interaction for learning (after agent completes)
    if session_id and tool_used:
        response_length = len(final_response)
        preference_learner.log_interaction(session_id, intent or "unknown", tool_used, response_length)
    
    return final_response, is_chat