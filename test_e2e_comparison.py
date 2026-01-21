import json
import os
import sys

# Add the current directory to path so we can import saas modules
sys.path.append(os.getcwd())

from saas.saas_chatbot import SaaSChatbot

def test_full_flow():
    bot = SaaSChatbot(site_id="yogateria")
    query = "they are two products maharaja yoga bag and double-sided yoga strap, so which product are best ?"
    print(f"Testing full flow for: '{query}'")
    
    response = bot.generate_response(query)
    print("\n--- BOT RESPONSE ---")
    print(response['answer'])
    
    print("\n--- PRODUCTS INCLUDED ---")
    for i, p in enumerate(response['products']):
        print(f"{i}. {p['title']} - Price: {p['price']}")

if __name__ == "__main__":
    test_full_flow()
