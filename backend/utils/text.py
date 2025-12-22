def normalize_entity(entity: str) -> str:
    """
    Normalizes an entity string by converting it to lower case,
    removing leading articles, and collapsing multiple spaces.
    """
    import re
    normalized_entity = entity.lower().strip()
    # Collapse multiple spaces to single space
    normalized_entity = re.sub(r'\s+', ' ', normalized_entity)
    articles = ['the ', 'a ', 'an ']
    for article in articles:
        if normalized_entity.startswith(article):
            normalized_entity = normalized_entity[len(article):]
            break
    return normalized_entity

# Note: classify_intent and analyse_fact_query from the old helper.py 
# are no longer needed because the new agent.py uses ReAct prompts to 
# handle these tasks dynamically.