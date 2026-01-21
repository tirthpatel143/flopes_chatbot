import json
import os
import sys

# Add the current directory to path so we can import saas modules
sys.path.append(os.getcwd())

from saas.saas_chatbot import SaaSChatbot

def test_search():
    bot = SaaSChatbot(site_id="yogateria")
    term = "cinta de yoga dupla face"
    print(f"Testing search for: '{term}'")
    
    hits = bot.search_engine.search(term, bot.site_config, limit=5)
    print(f"Found {len(hits)} hits.")
    for i, h in enumerate(hits):
        print(f"  {i+1}. {h.get('title')} - Price: {h.get('price')} - Handle: {h.get('handle')} - Score: {h.get('completeness_score')}")

if __name__ == "__main__":
    test_search()
