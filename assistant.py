import ollama
from memory import initialize_memory, remember_fact, recall_fact

def main():
    """
    The main function to run the chat assistant.
    """
    
    # Initialize the memory database when the assistant starts
    initialize_memory()
    
    print("Local AI Assistant activated. Type 'exit' to quit.")
    
    messages = []
    
    while True:
        # Get user input from the console
        user_input = input("You: ")
        if user_input.lower() == 'exit':
            print("Goodbye!")
            break
        
        # -----------REMEMBER FACT HANDLING-----------
        # Check if the user is giving a command to remember something
        if user_input.lower().startswith("remember that "):
            # Extract the content to be remembered
            content = user_input[len("remember that "):]
            try:
                # Split the content into a key and a value at the word "is"
                key, value = content.split(" is ", 1)
                
                # Call our memory function to save the fact
                response_text = remember_fact(key.strip(), value.strip())
                print(f"Assistant: {response_text}")
            except ValueError:
                print("Assistant: I didn't understand. Please use the format: 'Remember that [key] is [value]'.")

            # Skip the LLM chat for this turn and wait for the next input
            continue        
        
        # -----------RECALL FACT HANDLING-----------
        # Extract the key the user is asking about
        if user_input.lower().startswith("what is "):
            key = user_input[len("what is "):].strip().replace("?", "")
            
            # Recall the fact from memory
            fact = recall_fact(key)
            
            if fact:
                # If the fact exists, use it to answer the question
                system_prompt = f"you are a helpful assistant. You have a fact in your memory: '{key}' is '{fact}'. Use this fact to answer the user's questions."
                
                response = ollama.chat(
                    model='llama3.2',
                    messages=[
                        {'role': 'system', 'content': system_prompt},
                        {'role': 'user', 'content': user_input}
                    ]
                )
                assistant_response = response['message']['content']
                print(f"Assistant: {assistant_response}")
            else:
                # If the fact does not exist, give a simple response
                print(f"Assistant: I'm sorry, I don't have anything in my memory about '{key}'.")
                
            # Skip the normal chat logic for this run
            continue
                        
        messages.append({'role': 'user', 'content': user_input})
        
        response = ollama.chat(model='llama3.2', messages=messages)
        
        assistant_response = response['message']['content']
        messages.append({'role': 'assistant', 'content': assistant_response})
        
        print(f"Assistant: {assistant_response}")

if __name__ == "__main__":
    main()