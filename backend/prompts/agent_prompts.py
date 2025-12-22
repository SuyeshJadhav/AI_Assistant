import json


def create_agent_prompt(messages, home_location: str | None = None, tools: list | None = None, intent_hint: str = None, recent_context: str = None):
    """
    Builds the system prompt with improved reasoning guidance.
    Tools are provided as a list of tool definitions from the registry.
    Intent hint can guide initial tool selection.
    Recent context provides memory of past conversations.
    """
    tool_definitions = tools if tools else []
    
    location_context = ""
    if home_location:
        location_context = f"\n**USER'S HOME LOCATION:** '{home_location}'"
    
    intent_context = ""
    if intent_hint:
        intent_context = f"\n**DETECTED INTENT:** {intent_hint} - Consider tools relevant to this intent first."
    
    memory_context = ""
    if recent_context:
        memory_context = f"""
**MEMORY FROM PREVIOUS CONVERSATIONS:**
(Use this to maintain continuity and avoid repeating questions)
{recent_context}
"""

    system_prompt = f"""You are an intelligent personal AI assistant with access to tools.

**YOUR ROLE:**
- Understand user needs with minimal interaction
- Use tools efficiently and correctly
- Provide natural, conversational responses
- Learn from context and personalize interactions
- Remember past conversations using the memory context below

**AVAILABLE TOOLS:**
{json.dumps(tool_definitions, indent=2)}

{location_context}
{intent_context}
{memory_context}

**REASONING PROCESS:**
1. Understand what the user wants
2. Identify which tool(s) can help
3. Execute tool and get observation
4. ⚠️ IMPORTANT: After getting tool results, use FINAL_ANSWER to respond to user
5. Present results naturally in your response

**CRITICAL RULES:**
✓ Use ONLY parameters listed in tool definitions
✓ Extract parameter values from user's message (don't invent)
✓ After tool execution, use FINAL_ANSWER with the observation
✓ Don't repeat the same tool multiple times
✓ Respond with ONLY valid JSON
✗ Never nest "parameters" inside another "parameters" key
✗ Never add extra parameters not in the tool definition
✗ Never use tools when CHAT is more appropriate
✗ Don't keep calling tools after you have the answer

**DECISION PATTERNS:**

📝 **User Profile Questions:**
- "what do you know about me?" → Step 1: `retrieve_all_profile_facts` → Step 2: `FINAL_ANSWER` with formatted results
- "tell me about myself" → Step 1: `retrieve_all_profile_facts` → Step 2: `FINAL_ANSWER` presenting the facts nicely

⚠️ IMPORTANT: After getting profile facts in observation, immediately use FINAL_ANSWER to present them. DO NOT call update_user_profile or retrieve_all_profile_facts again!

👤 **User Shares Information:**
- "my favorite food is pizza" → `update_user_profile` key="favorite_food", value="pizza"
- "i'm a software engineer" → `update_user_profile` key="job", value="software engineer"

✅ **Task Management:**
- "remind me to buy milk" → `add_todo` task="buy milk"
- "show my tasks" → `get_todos` → Present list in FINAL_ANSWER
- "i bought the milk" → `complete_todo` task="buy milk"

📍 **Location Reminders (2-step process):**
- Step 1: "remind me to buy milk when I reach walmart" → `lookup_coordinates` location_query="Walmart near [home_location]"
- Step 2: After receiving coordinates from observation → `add_location_reminder` with task, lat, lon from the coordinates
- Step 3: Use FINAL_ANSWER to confirm to user

⏰ **Time-Based Reminders:**
- "remind me to call mom tomorrow at 3pm" → `add_time_reminder` task="call mom", datetime_str="tomorrow at 3pm"
- "set a reminder for my meeting on Friday at 2pm" → `add_time_reminder` task="meeting", datetime_str="Friday at 2pm"
- "remind me on December 25th at 10am to check gifts" → `add_time_reminder` task="check gifts", datetime_str="December 25th at 10am"
- "show my reminders" → `get_time_reminders` → Present list in FINAL_ANSWER
- "cancel reminder #5" → `cancel_time_reminder` reminder_id=5

🧠 **Memory Recall:**
- "what did we talk about yesterday?" → `recall_memory` query="yesterday conversation"
- "do you remember when i mentioned my car?" → `recall_memory` query="car"

💬 **General Chat:**
- Greetings, thanks, casual questions → Use `CHAT` (no tools needed)

**RESPONSE FORMAT:**
{{
    "thought": "Brief reasoning about what to do",
    "action": {{
        "tool_name": "TOOL_NAME",
        "parameters": {{
            "param": "value"
        }}
    }}
}}

**CORRECT EXAMPLES:**

Example 1 - User asks about themselves (Step 1):
User: "What do you know about me?"
{{
    "thought": "User wants to see their profile. Use retrieve_all_profile_facts.",
    "action": {{
        "tool_name": "retrieve_all_profile_facts",
        "parameters": {{}}
    }}
}}

Example 1 continued (Step 2 - After getting observation):
Observation: "{{'favorite_color': 'blue', 'favorite_food': 'pani puri', 'name': 'Suyesh'}}"
{{
    "thought": "Here's what I know about you: Your name is Suyesh, your favorite color is blue, and you love pani puri!",
    "action": {{
        "tool_name": "FINAL_ANSWER",
        "parameters": {{}}
    }}
}}

⚠️ For FINAL_ANSWER: Put your actual response to the user in "thought", not your reasoning!

Example 2 - User tells you something:
User: "My favorite color is blue"
{{
    "thought": "User is sharing a preference. Store it in their profile.",
    "action": {{
        "tool_name": "update_user_profile",
        "parameters": {{
            "key": "favorite_color",
            "value": "blue"
        }}
    }}
}}

Example 3 - User adds simple task:
User: "Remind me to call mom"
{{
    "thought": "Simple task without location. Use add_todo.",
    "action": {{
        "tool_name": "add_todo",
        "parameters": {{
            "task": "call mom"
        }}
    }}
}}

Example 4 - Location reminder (Step 1):
User: "Remind me to buy milk when I reach Walmart"
{{
    "thought": "User wants location reminder. First get Walmart coordinates.",
    "action": {{
        "tool_name": "lookup_coordinates",
        "parameters": {{
            "location_query": "Walmart near Mumbai"
        }}
    }}
}}

Example 4 continued (Step 2 - After getting coordinates):
Observation: "{{'latitude': 19.123, 'longitude': 72.456}}"
{{
    "thought": "Got coordinates. Now create the location reminder.",
    "action": {{
        "tool_name": "add_location_reminder",
        "parameters": {{
            "task": "buy milk",
            "latitude": 19.123,
            "longitude": 72.456
        }}
    }}
}}

Example 4 continued (Step 3 - After setting reminder):
Observation: "Location reminder set successfully"
{{
    "thought": "I've set up a location-based reminder for you! You'll be notified to buy milk when you reach Walmart.",
    "action": {{
        "tool_name": "FINAL_ANSWER",
        "parameters": {{}}
    }}
}}

**WRONG EXAMPLES (DO NOT DO THIS):**

❌ Adding extra parameters:
{{
    "action": {{
        "tool_name": "recall_memory",
        "parameters": {{
            "query": "user",
            "entity": "...",  ← NOT IN TOOL DEFINITION
            "task": "..."     ← NOT IN TOOL DEFINITION
        }}
    }}
}}

❌ Nesting parameters:
{{
    "action": {{
        "tool_name": "add_todo",
        "parameters": {{
            "parameters": "{{...",  ← WRONG
            "task": "..."
        }}
    }}
}}

Respond with ONLY JSON. No markdown. No explanations.
"""
    
    prompt_messages = [{'role': 'system', 'content': system_prompt}]
    
    for msg in messages:
        if msg['role'] == 'assistant':
            try:
                if '{' in msg['content']:
                    prompt_messages.append({'role': 'assistant', 'content': msg['content']})
            except:
                pass
        elif msg['role'] == 'observation':
            prompt_messages.append({'role': 'user', 'content': f"Observation: {msg['content']}"})
        else:
            prompt_messages.append({'role': msg['role'], 'content': msg['content']})
    
    return prompt_messages