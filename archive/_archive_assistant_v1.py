# from helper import ask_llm, classify_intent
# from memory import initialize_memory, remember_fact, recall_fact, add_todo, get_todos

# def main():
#     """The main function to run the chat assistant."""
    
#     # Initialize the memory database when the assistant starts
#     initialize_memory()
#     print("Local AI Assistant activated. Type 'exit' to quit.")
    
#     # Store conversation history for each session
#     messages = []
    
#     # -----------NEW MAIN------------
#     while True:
#         user_input = input("You: ")
#         if user_input.lower() == 'exit':
#             print("Goodbye")
#             break
        
#         # Step 1: Classift user's intent
#         intent = classify_intent(user_input)
#         # print(f"DEBUG: Raw intent is: {repr(intent)}") # Add this line

        
#         # Step 2: Act based on the classfied intent
#         if intent == "REMEMBER_FACT":
#             entities = extract_entities(user_input)
#             if "key" in entities and "value" in entities:
#                 key = entities["key"]
#                 value = entities["value"]
#                 response_text = remember_fact(key, value)
#                 print(f"Assistant: {response_text}")
#             else:
#                 print("Assistant: I understood you want to remember something, but I couldn't figure out exactly what.")
        
#         elif intent == "RECALL_FACT":
#             # For recalling, we just need to extract the "key" form the question.
#             key_extraction_prompt = [
#                 {'role': 'system', 'content': "You are an entity extraction expert. Fromthe user's question or text, extract the main subject they are asking about. For example, from 'What is my cat's name?' extract 'my cat's name'. Respond with ONLY the subject and nothing else."},
#                 {'role': 'user', 'content': user_input}                
#             ]
#             key_to_recall = ask_llm(key_extraction_prompt)
#             fact = recall_fact(key_to_recall.strip())
            
#             if fact:
#                 print(f"Assistant: I remember you told me that '{key_to_recall}' is '{fact}'.")
#             else:
#                 print(f"Assistant: I'm sorry, I don't have a memory of '{key_to_recall}'.")
        
#         elif intent == "ADD_TODO":
#             print("Assistant: (TODO logic not implemented yet)")
        
#         elif intent == "GET_TODOS":
#             print("Assistant: (GET_TODOS logic not implemented yet)")
            
#         elif intent == "CHAT":
#             messages.append({'role': 'user', 'content': user_input})
#             assistant_response = ask_llm(messages)
#             messages.append({'role': 'assistant', 'content': assistant_response})
#             print(f"Assistant: {assistant_response}")
        
#         else:
#             print(f"Assistant: I'm not sure how to handle that. (Unknown Intent: {intent})")

# if __name__ == "__main__":
#     main()