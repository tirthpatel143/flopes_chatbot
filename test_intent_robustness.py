import json
import os
import sys
import re

# Add the current directory to path so we can import saas modules
sys.path.append(os.getcwd())

from saas.saas_intent import IntentAnalyzer

class MockLLM:
    def chat(self, *args, **kwargs):
        return self
    @property
    def completions(self): return self
    def create(self, *args, **kwargs):
        class Message:
            content = '{ "is_comparison": true, "fetch_plan": [ { "search_term": "A" } { "search_term": "B" } ] }' # MISSING COMMA
        class Choice:
            message = Message()
        class Response:
            choices = [Choice()]
        return Response()

from saas.saas_config import SiteConfig

def test_intent_fallback():
    site_cfg = SiteConfig("test", {"brand_name": "Test"})
    analyzer = IntentAnalyzer(site_config=site_cfg, global_config={}, llm_client=None)
    analyzer.llm_client = MockLLM()
    
    query = "they are two products maharaja yoga bag and double-sided yoga strap, so which product are best ?"
    print(f"Testing intent fallback for: '{query}'")
    
    # Try to catch any exceptions or errors
    try:
        analysis = analyzer.analyze(query)
        print("\n--- INTENT ANALYSIS ---")
        print(json.dumps(analysis, indent=2))
        
        # Check if emergency fallback was used
        if analysis.get("fetch_plan") and len(analysis["fetch_plan"]) > 1:
            print("✅ Emergency Fallback/Multiple Tasks detected!")
            for i, task in enumerate(analysis["fetch_plan"]):
                print(f"  Task {i+1}: {task['search_term']}")
        else:
            print("❌ Only one task found.")
    except Exception as e:
        print(f"🔥 Test failed with exception: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_intent_fallback()
