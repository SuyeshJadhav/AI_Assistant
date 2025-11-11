# In test_intent.py
from archive.helper import classify_intent

print("--- Intent Classification Test ---")
print("Type any sentence to see how it's classified. Type 'exit' to quit.")

while True:
    text = input("You: ")
    if text.lower() == 'exit':
        break
    
    # Call our new function
    intent = classify_intent(text)
    
    # Print the result
    print(f"--> Intent: {intent}\n")