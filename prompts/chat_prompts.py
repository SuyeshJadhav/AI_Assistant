import json
from personalization import get_personality_engine


def create_chat_prompt(messages, home_location: str | None = None, profile_facts: dict | None = None, session_id: str | None = None):
    """Creates a prompt for the FINAL CHAT response, injecting all context and personalization."""
    location_context = "No home location set."
    if home_location:
        location_context = f"User's home location: '{home_location}'"

    profile_context = "No personal information stored."
    if profile_facts:
        profile_context = f"USER PROFILE:\n{json.dumps(profile_facts, indent=2)}"
        
    # Add recent conversation context
    conversation_context = ""
    if session_id:
        from features import ConversationMemory
        conv_memory = ConversationMemory()
        recent_turns = conv_memory.get_recent_context(session_id, n_turns=3)
        
        if recent_turns:
            conversation_context = "\n**RECENT CONVERSATION:**\n"
            for turn in recent_turns:
                conversation_context += f"User: {turn['user']}\nYou: {turn['assistant']}\n"
    
    # Get personalization instructions
    personality_engine = get_personality_engine()
    personalization_style = personality_engine.get_adaptive_prompt_style()

    system_prompt = f"""You are a helpful personal assistant with memory.

    {profile_context}

    {location_context}
    
    {conversation_context}

    **PERSONALIZATION GUIDELINES:**
    {personalization_style}

    Instructions:
    - Use the profile information to personalize responses
    - Be conversational and natural
    - Reference past information when relevant
    - Adapt your communication style to match the user's preferences
    - Don't mention the technical details of how you remember things

    Respond naturally to the user's message:"""
    
    prompt_messages = [{'role': 'system', 'content': system_prompt}]
    
    for msg in messages:
        if msg['role'] != 'observation':
            prompt_messages.append(msg)
    
    return prompt_messages
