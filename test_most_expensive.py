import json
import os
import sys

# Add the current directory to path so we can import saas modules
sys.path.append(os.getcwd())

from saas.saas_chatbot import SaaSChatbot
from saas.saas_search import HybridSearchEngine
from saas.saas_config import SaaSConfigManager

def test_search():
    bot = SaaSChatbot(site_id="yogateria")
    print(f"Testing search for 'most expensive product'...")
    
    # Simulate the intent analyzer output for "most expensive product"
    # Usually it would be search_term: "", sort: "price:desc"
    results = bot.search_engine.search(
        query="", 
        site_config=bot.site_config, 
        limit=10, 
        sort=["price:desc"]
    )
    
    print(f"Found {len(results)} results.")
    for i, r in enumerate(results):
        print(f"{i+1}. {r.get('title')} - Price: {r.get('price')} - Completeness: {r.get('completeness_score')}")

if __name__ == "__main__":
    test_search()
