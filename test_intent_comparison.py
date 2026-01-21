import json
import os
import sys

# Add the current directory to path so we can import saas modules
sys.path.append(os.getcwd())

from saas.saas_chatbot import SaaSChatbot

def test_intent():
    bot = SaaSChatbot(site_id="yogateria")
    query = "they are two products maharaja yoga bag and double-sided yoga strap, so which product are best ?"
    print(f"Testing intent for: '{query}'")
    
    analysis = bot.intent_analyzer.analyze(query)
    print("\n--- INTENT ANALYSIS ---")
    print(json.dumps(analysis, indent=2))

if __name__ == "__main__":
    test_intent()
