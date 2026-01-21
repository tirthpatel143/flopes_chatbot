import re
import json
import os
from typing import Dict, Any, Optional

class IntentAnalyzer:
    def __init__(self, llm_client, site_config, global_config):
        self.llm_client = llm_client
        self.site_config = site_config
        self.global_config = global_config

    def analyze(self, query: str) -> Dict[str, Any]:
        """Deep Intent Analysis: Creates a multi-step 'Fetch Plan' for any website."""
        default_res = {"is_pure_greeting": False, "is_off_topic": False, "fetch_plan": [{"search_term": query}]}
        
        # RULE-BASED FAST PATH (Only for GENERIC queries)
        # If the query is specific (e.g. "cheapest yoga mat"), let the LLM handle it to preserve the subject.
        # We define "generic" as short queries or those lacking specific nouns (heuristic).
        
        query_lower = query.lower()
        words = query_lower.split()
        is_short_query = len(words) <= 5 # Increased from 3
        
        # Check for "most expensive" / "premium" / "luxury" queries
        expensive_phrases = ["most expensive", "highest price", "priciest", "top tier", "premium", "luxury price"]
        is_expensive_query = any(phrase in query_lower for phrase in expensive_phrases)
        
        # Detect if it's a global query (e.g., "most expensive product", "cheapest items")
        global_keywords = ["product", "products", "item", "items", "website", "store", "catalog", "everything", "all", "anything"]
        is_global = any(w in words for w in global_keywords) or len(words) <= 2

        if is_expensive_query and (is_short_query or is_global):
            print("🔧 Fast Path: Detected generic 'most expensive' query")
            # For global queries, search term should be empty to search entire catalog
            search_term = "" if is_global else query.replace("most expensive", "").replace("product", "").strip()
            return {
                "is_pure_greeting": False,
                "is_off_topic": False,
                "is_comparison": False,
                "is_deep_dive_req": False,
                "is_specific_question": True,
                "intent_summary": "User wants to find the most expensive products",
                "filters": {"price": {"min": None, "max": None}, "tech_limits": None},
                "fetch_plan": [{"search_term": search_term, "sort": "price:desc", "limit": 10, "intent_tag": "premium"}],
                "extracted_models": []
            }
        
        # Check for "cheapest" / "lowest price" queries
        cheapest_phrases = ["cheapest", "lowest price", "most affordable", "best price", "budget friendly"]
        is_cheapest_query = any(phrase in query_lower for phrase in cheapest_phrases)

        # Check for comparison between cheapest and expensive
        comparison_keywords = ["vs", "versus", "compare", "comparison", "vs.", "v.s."]
        has_comparison = any(word in query_lower for word in comparison_keywords)
        has_cheapest = is_cheapest_query
        has_expensive = is_expensive_query

        if has_comparison and (has_cheapest or has_expensive):
            print("🔧 Fast Path: Detected cheapest vs expensive comparison")
            # Extract the product type from the query
            product_type = ""
            for i, word in enumerate(words):
                if any(phrase in word for phrase in cheapest_phrases + expensive_phrases):
                    remaining = words[i+1:]
                    product_candidates = []
                    for w in remaining:
                        if w not in ["vs", "versus", "compare", "comparison", "and", "with", "between"]:
                            product_candidates.append(w)
                        if len(product_candidates) >= 2:
                            break
                    product_type = " ".join(product_candidates).strip()
                    break

            if not product_type or product_type in global_keywords:
                product_type = ""

            return {
                "is_pure_greeting": False,
                "is_off_topic": False,
                "is_comparison": True,
                "is_deep_dive_req": False,
                "is_specific_question": False,
                "intent_summary": f"User wants to compare cheapest vs most expensive {product_type or 'products'}",
                "filters": {"price": {"min": None, "max": None}, "tech_limits": None},
                "fetch_plan": [
                    {"search_term": product_type, "sort": "price:asc", "limit": 5, "intent_tag": "cheapest"},
                    {"search_term": product_type, "sort": "price:desc", "limit": 5, "intent_tag": "premium"}
                ],
                "extracted_models": []
            }

        if is_cheapest_query and (is_short_query or is_global):
            print("🔧 Fast Path: Detected generic 'cheapest' query")
            search_term = "" if is_global else query.replace("cheapest", "").replace("product", "").strip()
            return {
                "is_pure_greeting": False,
                "is_off_topic": False,
                "is_comparison": False,
                "is_deep_dive_req": False,
                "is_specific_question": True,
                "intent_summary": "User wants to find the cheapest products",
                "filters": {"price": {"min": None, "max": None}, "tech_limits": None},
                "fetch_plan": [{"search_term": search_term, "sort": "price:asc", "limit": 10, "intent_tag": "cheapest"}],
                "extracted_models": []
            }

        if not self.llm_client or not self.site_config:
            return default_res
            
        brand_name = self.site_config.brand_name if self.site_config else "the"

        # Load Catalog Summary for context
        summary_text = ""
        summary_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "catalog_summary.json")
        if os.path.exists(summary_path):
            try:
                with open(summary_path, "r") as f:
                    data = json.load(f)
                    summary_text = f"Catalog Info: {data.get('total_products')} products. "
                    if data.get('categories'):
                         summary_text += "Main Categories: " + ", ".join(data.get('categories', {}).keys()) + ". "
                    if data.get('top_keywords'):
                         summary_text += "Key Topics: " + ", ".join(data.get('top_keywords', []))
            except: pass

        # Determine site language/country based on currency and brand
        site_language = "English"
        translation_examples = ""
        if self.site_config and self.site_config.currency_symbol == "R$":
            site_language = "Brazilian Portuguese"
            translation_examples = "Translate search terms to Portuguese if necessary (e.g., 't-shirt' -> 'camiseta', 'mat' -> 'tapete')."
        elif "India" in str(self.site_config.website_url if self.site_config else "") or self.site_config.currency_symbol == "₹":
            site_language = "English (India)"
            translation_examples = "Use standard English terms for industrial equipment."

        prompt = f"""Analyze this user query for the {brand_name} AI assistant: "{query}"

        Catalog Context: {summary_text}

        The assistant is a product expert for {brand_name}.
        SITE LANGUAGE: The site uses {site_language}. {translation_examples}
        
        Task:
        1. Intent Detection: Greeting, Off-topic, Comparison, Deep-dive, Recommendation, or Specific Question.
        2. Create a SEARCH PLAN:
           - Identify the core subject of the query.
           - Use the most effective search terms in the local language.
           - If user asks for "cheapest", "lowest price", etc., set sort to "price:asc" and intent_tag to "cheapest".
           - If user asks for "most expensive", "premium", "luxury", etc., set sort to "price:desc" and intent_tag to "premium".
           - For comparison (A vs B): create TWO tasks, one for each.
        3. Extract Filters: Identify price ranges or technical requirements.
        
        Output ONLY a JSON object:
        {{
            "is_pure_greeting": boolean,
            "is_off_topic": boolean,
            "is_comparison": boolean,
            "is_deep_dive_req": boolean,
            "is_specific_question": boolean (True ONLY if asking a specific technical or price question about a specific model),
            "is_recommendation": boolean (True for "suggest me", "options for", "best for" queries),
            "intent_summary": "detailed explanation of what user wants",
            "filters": {{
                "price": {{ "min": number_or_null, "max": number_or_null }},
                "tech_limits": {{ "field": "string", "min": number }}
            }},
            "fetch_plan": [
                {{ "search_term": "string", "sort": "price:asc|price:desc|null", "limit": number, "intent_tag": "string" }}
            ],
            "extracted_models": ["string"]
        }}
        
        Examples:
        - "Compare GZM3204SG and AC1602S":
          fetch_plan: [
             {{ "search_term": "GZM3204SG", "limit": 3, "intent_tag": "model_A" }},
             {{ "search_term": "AC1602S", "limit": 3, "intent_tag": "model_B" }}
          ]
        - "Cheapest yoga mat" or "lowest price yoga mat":
          fetch_plan: [
             {{ "search_term": "yoga mat", "sort": "price:asc", "limit": 20, "intent_tag": "cheapest" }}
          ]
        - "Cheapest products" or "most affordable items":
          fetch_plan: [
             {{ "search_term": "", "sort": "price:asc", "limit": 20, "intent_tag": "cheapest" }}
          ]
        (Note: search_term "" returns all products, ideal for "cheapest all" queries)
        """
        
        
        try:
            response = self.llm_client.chat.completions.create(
                model=self.global_config.get("openai_model", "openai/gpt-oss-120b"),
                messages=[{"role": "user", "content": prompt}],
                temperature=0.1,
                max_tokens=500
            )
            
            if not response.choices:
                print("⚠️ Intent LLM returned no choices")
                return default_res

            msg = response.choices[0].message
            content = msg.content or ""
            
            # Fallback to reasoning if content is empty (for reasoning models)
            if not content:
                content = getattr(msg, 'reasoning', None) or getattr(msg, 'thinking', None) or ""
            
            print(f"DEBUG: Intent LLM Raw Content: {content[:100]}...")
            
            # Improved JSON Cleaner & Parser
            def clean_and_parse(text):
                # 1. Try direct parse
                try: return json.loads(text)
                except: pass
                
                # 2. Try to find JSON block with regex
                match = re.search(r'(\{.*\})', text, re.DOTALL)
                if match:
                    json_str = match.group(1)
                    try: return json.loads(json_str)
                    except:
                        # 3. Fuzzy Fixes for common LLM errors (missing commas, trailing commas)
                        # Fix missing commas between key-value pairs
                        json_str = re.sub(r'("\s*:\s*[^",]+)(\s*")', r'\1,\2', json_str)
                        # Fix missing commas between objects/arrays
                        json_str = re.sub(r'([}\]])\s*([{"\[])', r'\1,\2', json_str)
                        # Remove trailing commas
                        json_str = re.sub(r',\s*([}\]])', r'\1', json_str)
                        try: return json.loads(json_str)
                        except: pass
                return None

            # Attempt to extract from multiple potential blocks
            start_indices = [i for i, char in enumerate(content) if char == '{']
            for start in start_indices:
                for end in range(len(content), start, -1):
                    if content[end-1] == '}':
                        res = clean_and_parse(content[start:end])
                        if res and "fetch_plan" in res:
                            return res

        except Exception as e:
            print(f"⚠️ Intent analysis error: {e}")
        
        # 4. EMERGENCY FALLBACK: Regex-based plan extraction for "A and B" queries
        # If the LLM failed or parsed poorly, but we see "A and B" or "A vs B"
        if " and " in query_lower or " vs " in query_lower or " versus " in query_lower:
            parts = re.split(r'\s+and\s+|\s+vs\s+|\s+versus\s+', query_lower)
            if len(parts) >= 2:
                print(f"🔧 Emergency Logic: Manual Multi-Task Split Detected")
                # Clean parts (remove 'they are', 'so which product...', etc)
                cleaned_parts = []
                noise = ["they are", "two products", "product", "so which", "are best", "better", "best", "recommend", "comparison", "compare"]
                for p in parts:
                    for n in noise: p = p.replace(n, "")
                    # Remove punctuation and strip
                    p = re.sub(r'[^\w\s-]', '', p).strip()
                    if p: cleaned_parts.append(p)
                
                if len(cleaned_parts) >= 2:
                    return {
                        "is_pure_greeting": False,
                        "is_off_topic": False,
                        "is_comparison": True,
                        "is_deep_dive_req": False,
                        "is_specific_question": False,
                        "intent_summary": "Emergency multi-subject detection",
                        "filters": {"price": {"min": None, "max": None}, "tech_limits": None},
                        "fetch_plan": [
                            {"search_term": cp, "intent_tag": f"product_{i+1}", "limit": 10} for i, cp in enumerate(cleaned_parts[:3])
                        ],
                        "extracted_models": cleaned_parts
                    }

        return default_res
