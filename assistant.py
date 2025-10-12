from helper import ask_llm, classify_intent, extract_entities
from memory import initialize_memory, remember_fact, recall_fact, add_todo, get_todos

def main():
    """The main function to run the chat assistant."""
    
    # Initialize the memory database when the assistant starts
    initialize_memory()
    print("Local AI Assistant activated. Type 'exit' to quit.")
    
    # Store conversation history for each session
    messages = []
    
    # Main interaction loop that runs until the user types 'exit'
    # while True:
    #     # Get user input from the console
    #     user_input = input("You: ")
    #     if user_input.lower() == 'exit':
    #         print("Goodbye!")
    #         break
        
    #     # -----------REMEMBER FACT HANDLING-----------
    #     """
    #         Check if the user is giving a command to remember something.
    #         The expected format is: "Remember that [key] is [value]"
            
    #         For example: "Remember that my cat's name is Poki"
    #         The assistant will store "my cat's name" as the key and "Poki" as the value in memory.
    #     """
    #     if user_input.lower().startswith("remember that "):
    #         # Extract the content to be remembered
    #         content = user_input[len("remember that "):]
    #         try:
    #             # Split the content into a key and a value at the word "is"
    #             key, value = content.split(" is ", 1)
                
    #             # Call our memory function to save the fact
    #             response_text = remember_fact(key.strip(), value.strip())
    #             print(f"Assistant: {response_text}")
    #         except ValueError:
    #             print("Assistant: I didn't understand. Please use the format: 'Remember that [key] is [value]'.")

    #         continue        
        
    #     # -----------RECALL FACT HANDLING-----------
    #     """
    #         Extract the key the user is asking about. 
    #         The expected format is: "What is [key]?"
            
    #         For example: "What is my cat's name?"
    #         The assistant will look up "my cat's name" in memory and respond accordingly.
    #     """
    #     if user_input.lower().startswith("what is "):
    #         key = user_input[len("what is "):].strip().replace("?", "")
            
    #         # Recall the fact from memory
    #         fact = recall_fact(key)
            
    #         if fact:
    #             """
    #                 If the fact exists, use it to answer the question.
    #                 'system_prompt' is like a hidden instruction for the LLM.
    #             """
    #             system_prompt = f"you are a helpful assistant. You have a fact in your memory: '{key}' is '{fact}'. Use this fact to answer the user's questions."
                
    #             prompt_messages=[
    #                 {'role': 'system', 'content': system_prompt},
    #                 {'role': 'user', 'content': user_input}
    #             ]
    #             assistant_response = ask_llm(prompt_messages)
    #             print(f"Assistant: {assistant_response}")
    #         else:
    #             # If the fact does not exist, give a simple response
    #             print(f"Assistant: I'm sorry, I don't have anything in my memory about '{key}'.")
                
    #         continue
        
    #     # -----------ADD A TO-DO HANDLING-----------
    #     """
    #         Check if the user is giving a command to add a to-do item.
    #         The expected format is: "Add to-do: [task]"
            
    #         For example: "Add to-do: Buy groceries"
    #         The assistant will store "Buy groceries" as a new task in the to-do list.
    #     """
    #     if user_input.lower().startswith("add to-do: "):
    #         task = user_input[len("add to-do: "):].strip()
    #         response_text = add_todo(task)
    #         print(f"Assistant: {response_text}")
            
    #         continue
        
    #     # -----------SHOW TO-DO's HANDLING-----------
    #     """
    #         Check if the user is asking to see their to-do list.
    #         The expected inputs are: "Show my to-dos" or "What are my to-dos?"
    #     """
    #     if user_input.lower() in ["show my to-dos", "what are my to-dos?"]:
    #         tasks = get_todos()
    #         if not tasks:
    #             print("Assistant: Your to-do list is empty!")
    #         else:
    #             # Use the LLM to format the list nicely
    #             task_list_str = "\n".join(f"- {task}" for task in tasks)
    #             prompt = f"Here is a list of to-do items. Present them to the user in a clear and friendly way:\n{task_list_str}"
    #             prompt_messages=[{'role': 'user', 'content': prompt}]
                
    #             assistant_response = ask_llm(prompt_messages)
    #             print(f"Assistant: {assistant_response}")
                
    #         continue
        
    #     messages.append({'role': 'user', 'content': user_input})
        
    #     assistant_response = ask_llm(messages)
    #     messages.append({'role': 'assistant', 'content': assistant_response})
        
    #     print(f"Assistant: {assistant_response}")

    # -----------NEW MAIN------------
    while True:
        user_input = input("You: ")
        if user_input.lower() == 'exit':
            print("Goodbye")
            break
        
        # Step 1: Classift user's intent
        intent = classify_intent(user_input)
        print(f"DEBUG: Raw intent is: {repr(intent)}") # Add this line

        
        # Step 2: Act based on the classfied intent
        if intent == "REMEMBER_FACT":
            entities = extract_entities(user_input)
            if "key" in entities and "value" in entities:
                key = entities["key"]
                value = entities["value"]
                response_text = remember_fact(key, value)
                print(f"Assistant: {response_text}")
            else:
                print("Assistant: I understood you want to remember something, but I couldn't figure out exactly what.")
        
        elif intent == "RECALL_FACT":
            # For recalling, we just need to extract the "key" form the question.
            key_extraction_prompt = [
                {'role': 'system', 'content': "You are an entity extraction expert. Fromthe user's question or text, extract the main subject they are asking about. For example, from 'What is my cat's name?' extract 'my cat's name'. Respond with ONLY the subject and nothing else."},
                {'role': 'user', 'content': user_input}                
            ]
            key_to_recall = ask_llm(key_extraction_prompt)
            fact = recall_fact(key_to_recall.strip())
            
            if fact:
                print(f"Assistant: I remember you told me that '{key_to_recall}' is '{fact}'.")
            else:
                print(f"Assistant: I'm sorry, I don't have a memory of '{key_to_recall}'.")
        
        elif intent == "ADD_TODO":
            print("Assistant: (TODO logic not implemented yet)")
        
        elif intent == "GET_TODOS":
            print("Assistant: (GET_TODOS logic not implemented yet)")
            
        elif intent == "CHAT":
            messages.append({'role': 'user', 'content': user_input})
            assistant_response = ask_llm(messages)
            messages.append({'role': 'assistant', 'content': assistant_response})
            print(f"Assistant: {assistant_response}")
        
        else:
            print(f"Assistant: I'm not sure how to handle that. (Unknown Intent: {intent})")

if __name__ == "__main__":
    main()