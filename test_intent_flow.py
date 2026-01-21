import json
import os
import sys

# Add the current directory to path so we can import saas modules
sys.path.append(os.getcwd())

from saas.saas_chatbot import SaaSChatbot

def test_chatbot_intent():
    bot = SaaSChatbot(site_id="yogateria")
    query = "most expensive product in your website?"
    print(f"Testing chatbot generate_response for: '{query}'")
    
    # We don't want to call the LLM for this test, just see the intent analysis and fetch plan
    analysis = bot.intent_analyzer.analyze(query)
    print("\n--- INTENT ANALYSIS ---")
    print(json.dumps(analysis, indent=2))
    
    # Check what products would be fetched
    fetch_plan = analysis.get("fetch_plan", [])
    for task in fetch_plan:
        st = task.get("search_term", "")
        sort = [task.get("sort")] if task.get("sort") else None
        print(f"\nExecuting task: {task}")
        hits = bot.search_engine.search(st, bot.site_config, limit=10, sort=sort)
        print(f"Found {len(hits)} hits.")
        for i, h in enumerate(hits[:5]):
            print(f"  {i+1}. {h.get('title')} - Price: {h.get('price')} - Tag: {h.get('_intent_tag', 'N/A')}")

if __name__ == "__main__":
    test_chatbot_intent()
