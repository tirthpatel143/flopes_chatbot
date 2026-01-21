import os
import json
import re
import time
import unicodedata
from typing import Dict, Any, List
from concurrent.futures import ThreadPoolExecutor

from .saas_config import SaaSConfigManager
from .saas_db import DatabaseManager
from .saas_search import HybridSearchEngine
from .saas_intent import IntentAnalyzer

try:
    from openai import OpenAI
    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False

class SaaSChatbot:
    def __init__(self, site_id: str = "yogateria"):
        # Load global config
        self.global_config = self._load_global_config()
        self.config_manager = SaaSConfigManager()
        self.site_config = self.config_manager.get_site(site_id)
        
        self.search_engine = HybridSearchEngine(self.global_config)
        self.history = []
        
        # Initialize Database Manager
        self.db_manager = DatabaseManager(self.global_config.get("postgresql"))
        
        # Initialize LLM
        self.llm_client = None
        if OPENAI_AVAILABLE and self.global_config.get("openai_api_key"):
            self.llm_client = OpenAI(
                api_key=self.global_config["openai_api_key"],
                base_url=self.global_config.get("openai_base_url", "https://openrouter.ai/api/v1")
            )
            model_name = self.global_config.get('openai_model')
            print(f"✅ LLM initialized ({model_name})")

        self.intent_analyzer = IntentAnalyzer(self.llm_client, self.site_config, self.global_config)
        
        # Load Catalog Summary for "Brief Understanding"
        self.catalog_summary = self._load_catalog_summary()

    def _load_catalog_summary(self) -> str:
        summary_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "catalog_summary.json")
        if os.path.exists(summary_path):
            try:
                with open(summary_path, "r") as f:
                    data = json.load(f)
                    summary_text = f"CATALOG OVERVIEW:\n- Total Products: {data.get('total_products')}\n"
                    summary_text += "- Categories: " + ", ".join([f"{k} ({v})" for k, v in data.get('categories', {}).items()]) + "\n"
                    sym = self.site_config.currency_symbol
                    summary_text += f"- Price Ranges: Under {sym}50 ({{0}}), {sym}50-200 ({{1}}), {sym}200-500 ({{2}}), Above {sym}500 ({{3}})\n".format(
                        data['price_ranges']['under_50'], data['price_ranges']['50_200'], 
                        data['price_ranges']['200_500'], data['price_ranges']['over_500']
                    )
                    summary_text += "- Top Keywords: " + ", ".join(data.get('top_keywords', []))
                    return summary_text
            except Exception as e:
                print(f"⚠️ Error loading catalog summary: {e}")
        return ""

    def _load_global_config(self) -> Dict:
        # Check root and current dir
        base_dir = os.path.dirname(os.path.abspath(__file__))
        paths = [
            os.path.join(base_dir, "config.json"),
            os.path.join(base_dir, "..", "config.json"),
            "config.json"
        ]
        for p in paths:
            if os.path.exists(p):
                with open(p, "r") as f:
                    config = json.load(f)
                    # Ensure keys are present
                    if "openai_api_key" in config:
                        return config
        print("⚠️ Warning: config.json not found or missing openai_api_key")
        return {}

    def generate_response(self, query: str, session_id: str = "default") -> Dict[str, Any]:
        print("\n" + "="*50)
        print(f"🚀 GENERATE RESPONSE: {query}")
        print("="*50 + "\n")
        query_lower = query.lower()
        cleaned_query = re.sub(r'[^a-z0-9\s]', '', query_lower).strip()

        # 0. Load Past History from Database for Context (Isolated per Site)
        history_context = ""
        if self.db_manager:
            past_messages = self.db_manager.get_history(session_id, self.site_config.site_id, limit=5)
            if past_messages:
                history_context = "\n--- RECENT CONVERSATION HISTORY ---\n"
                for msg in past_messages:
                    history_context += f"User: {msg['user_query']}\nBot: {msg['bot_response']}\n"
                history_context += "--- END HISTORY ---\n"

        # 0.1 Dynamically detect intent (Greeting/Chat vs Product Search vs Off-topic)
        print(f"🧠 LLM Analyzing intent for: '{query}'")
        import sys
        sys.stdout.flush()
        analysis = self.intent_analyzer.analyze(query)
        print("📊 INTENT ANALYSIS RESULT:")
        print(json.dumps(analysis, indent=4))
        sys.stdout.flush()
        
        is_pure_greeting = analysis.get("is_pure_greeting", False)
        is_off_topic = analysis.get("is_off_topic", False)
        is_informational = analysis.get("is_informational", False)
        is_comparison = analysis.get("is_comparison", False)
        is_deep_dive_req = analysis.get("is_deep_dive_req", False)
        is_specific_question = analysis.get("is_specific_question", False)
        
        if is_off_topic:
             print(f"🚫 LLM detected OFF-TOPIC intent. Refusing to answer.")
             return {
                 "answer": f"I apologize, but I am specifically designed to assist with {self.site_config.brand_name}'s products. I cannot provide information on topics outside of this field. How can I help you regarding our products?",
                 "products": [],
                 "view_type": "list"
             }

        context_products = []
        if is_pure_greeting and not analysis.get("fetch_plan") or (is_pure_greeting and len(query) < 10):
            print(f"✨ Intent: Pure Chat. Skipping product search.")
        else:
            # 1. PLAN EXECUTION LOOP (Parallelized for Speed)
            fetch_plan = analysis.get("fetch_plan", [{"search_term": query, "limit": 20}])
            
            # LOCAL FALLBACK FOR TRANSLATION (Safety Net)
            if self.site_config.currency_symbol == "R$":
                 translation_map = {
                     "yoga met": "tapete de yoga",
                     "yoga mat": "tapete de yoga",
                     "t-shirt": "camiseta",
                     "t-shirts": "camisetas",
                     "shirt": "camiseta",
                     "mat": "tapete",
                     "mats": "tapetes",
                     "cushion": "almofada",
                     "cushions": "almofadas",
                     "bottle": "garrafa",
                     "bottles": "garrafas",
                     "bag": "bolsa",
                     "bags": "bolsas",
                     "strap": "cinto",
                     "straps": "cintos",
                     "double-sided": "2 em 1",
                     "double sided": "2 em 1",
                     "product": "", # Searching for "" is better for global queries
                     "item": "",
                     "products": "",
                     "items": ""
                 }
                 for task in fetch_plan:
                     if not isinstance(task, dict): continue
                     st = task.get("search_term", "").lower()
                     if not st: continue
                     
                     for eng, pt in translation_map.items():
                         # Use word boundaries to avoid partial matching (e.g. "mats" matching "mat")
                         pattern = r'\b' + re.escape(eng) + r'\b'
                         if re.search(pattern, st):
                             print(f"🔄 Local Translation Fallback: '{eng}' -> '{pt}' in term '{st}'")
                             st = re.sub(pattern, pt, st)
                     
                     task["search_term"] = st

            print(f"🔎 Executing Fetch Plan: {json.dumps(fetch_plan, indent=2)}")
            all_raw_hits = []
            seen_ids = set()
            
            # Category Detection to help filtering
            main_cfg = self.site_config.intent_configs.get("main_category", {})
            sec_cfg = self.site_config.intent_configs.get("secondary_category", {})
            intent_main = any(w in query_lower for w in main_cfg.get("keywords", []))
            intent_secondary = any(w in query_lower for w in sec_cfg.get("keywords", []))

            def run_search_task(task):
                st = task.get("search_term", query)
                sort = [task.get("sort")] if task.get("sort") else None
                limit = task.get("limit", 15)
                tag = task.get("intent_tag", "standard")
                
                # Apply filters from analysis if present
                task_filters = {}
                ai_filters = analysis.get("filters") or {}
                p_filter = ai_filters.get("price") or {}
                if p_filter:
                    if p_filter.get("min"): task_filters["price_min"] = p_filter["min"]
                    if p_filter.get("max"): task_filters["price_max"] = p_filter["max"]
                
                # CRITICAL: If sorting by price or asking for extremes, ensure we only get items with known prices (>0)
                is_price_sort = task.get("sort") in ["price:asc", "price:desc"]
                if (tag in ["cheapest", "expensive", "premium"] or is_price_sort) and "price_min" not in task_filters:
                    task_filters["price_min"] = 1 # Exclude 0/NULL prices only

                print(f"🔍 Parallel Task [{tag}]: Searching '{st}' (Limit: {limit})...")
                # DEBUG: Verify translation
                if st == "t-shirt": print("⚠️ WARNING: Search term is 't-shirt' (Translation Failed!)")
                if st == "camiseta": print("✅ SUCCESS: Search term Translated to 'camiseta'")
                
                print(f"⚙️ Search Filters for '{st}': {json.dumps(task_filters, indent=2)}")

                hits = self.search_engine.search(st, self.site_config, limit=limit, filters=task_filters, sort=sort)
                for h in hits: 
                    h["_intent_tag"] = tag
                    # Runtime Sanitization for Price
                    if not isinstance(h.get("price"), (int, float)):
                        h["price"] = 0
                return hits

            # Run tasks sequentially to avoid 'tokenizers' deadlock issues with threading+forking
            results = []
            for task in fetch_plan:
                results.append(run_search_task(task))
            
            for hits in results:
                for hit in hits:
                    pid = str(hit.get('id'))
                    if pid not in seen_ids:
                        all_raw_hits.append(hit)
                        seen_ids.add(pid)

            # 1.5 BROADENING FALLBACK: If we found very little, expand search
            if len(all_raw_hits) < 3:
                print(f"⚠️ Low results count ({len(all_raw_hits)}). Broadening search with brand name...")
                fallback_hits = self.search_engine.search(self.site_config.brand_name, self.site_config, limit=10)
                for hit in fallback_hits:
                    pid = str(hit.get('id'))
                    if pid not in seen_ids:
                        hit["_intent_tag"] = "fallback"
                        # Runtime Sanitization
                        if not isinstance(hit.get("price"), (int, float)):
                            hit["price"] = 0
                        all_raw_hits.append(hit)
                        seen_ids.add(pid)

            # 2. VALIDATION & FILTERING LOOP
            print(f"🧪 Validating {len(all_raw_hits)} results against site rules...")
            context_products = []
            
            # Pre-filter by completeness
            high_quality_hits = [h for h in all_raw_hits if h.get('completeness_score', 0) >= 60]
            if len(high_quality_hits) >= 3 and not is_comparison and not is_specific_question:
                print(f"💎 Found {len(high_quality_hits)} high-quality products. Filtering out low-data ones.")
                active_hits = high_quality_hits
            else:
                active_hits = all_raw_hits

            # Define is_extreme_search early to use in validation and sort logic
            is_extreme_search = any(t.get("intent_tag") in ["cheapest", "expensive", "premium"] for t in fetch_plan)

                # Helper to check if item is available and correctly categorized
            def validate_item(p):
                title = str(p.get('title', '')).lower()
                desc = str(p.get('description', '')).lower()
                specs = str(p.get('specs', '')).lower()
                tags = str(p.get('tag_list', '')).lower()
                price = p.get('price', 0)
                
                # Check for "coming soon" in all text fields
                coming_soon_keywords = ["coming soon", "available soon", "launching soon"]
                is_coming_soon = any(k in title or k in desc or k in specs or k in tags for k in coming_soon_keywords)

                # If the intent tag was "cheapest" or "expensive", we must have a price > 0 and not be coming soon
                if p.get("_intent_tag") in ["cheapest", "expensive", "premium"] and (price == 0 or is_coming_soon):
                    print(f"❌ Rejecting {title[:20]}... (Zero Price/Coming Soon for Extreme Search)")
                    return False
                
                # Always exclude coming soon products
                if is_coming_soon:
                    print(f"❌ Rejecting {title[:20]}... (Coming Soon)")
                    return False
                
                # For price-based queries, exclude 0 price items
                if is_extreme_search and price == 0:
                    print(f"❌ Rejecting {title[:20]}... (Zero Price in Extreme Search)")
                    return False

                # FILTER: If User asked for "Under X", strictly hide 0-price items
                if (analysis.get("filters") or {}).get("price", {}).get("max") and price == 0:
                     return False

                # SAAS DYNAMIC CATEGORY FILTERING:
                # Uses keywords and excludes from SiteConfig to determine accurate matches
                main_keywords = main_cfg.get("keywords", [])
                sec_keywords = sec_cfg.get("keywords", [])
                
                query_is_main = any(kw.lower() in query_lower for kw in main_keywords)
                query_is_sec = any(kw.lower() in query_lower for kw in sec_keywords)
                
                if query_is_main and not query_is_sec:
                    # Pure Main Category Query (e.g. "Printers")
                    excludes = main_cfg.get("exclude_when_searched", [])
                    has_exclude = any(ex.lower() in title for ex in excludes)
                    has_main_identity = any(kw.lower() in title for kw in main_keywords)
                    # Exclude if it's a secondary item (e.g. "Ink") and NOT also a main item (e.g. "Inkjet Printer")
                    if has_exclude and not has_main_identity:
                        print(f"❌ Rejecting {title[:20]}... (Category Filter: Excluded keyword)")
                        return False
                elif query_is_sec and not query_is_main:
                    # Pure Secondary Category Query (e.g. "Inks")
                    excludes = sec_cfg.get("exclude_when_searched", [])
                    has_exclude = any(ex.lower() in title for ex in excludes)
                    has_sec_identity = any(kw.lower() in title for kw in sec_keywords)
                    if has_exclude and not has_sec_identity:
                        print(f"❌ Rejecting {title[:20]}... (Category Filter: Excluded keyword)")
                        return False
                
                # Tech Limits Filter
                tech_filter = (analysis.get("filters") or {}).get("tech_limits") or {}
                if tech_filter and tech_filter.get("field") and tech_filter.get("min"):
                     val = p.get(tech_filter["field"], 0)
                     if isinstance(val, (int, float)) and val < tech_filter["min"]: 
                         print(f"❌ Rejecting {title[:20]}... (Tech Limit)")
                         return False

                # STRICTNESS FILTER: Exclude Kits/Combos if not explicitly asked for
                # LOOSENED: If it's an extreme search (cheapest/expensive), allow kits/combos to be seen if they are the matches
                is_extreme_tag = p.get("_intent_tag") in ["cheapest", "expensive", "premium"]
                if not is_extreme_tag:
                    restricted_words = ["kit", "combo", "conjunto", "set", "pack"]
                    title_clean = title.lower()
                    for rw in restricted_words:
                        # Use word boundary check to avoid false positives (e.g. 'set' in 'camiseta')
                        pattern = r'\b' + re.escape(rw) + r'\b'
                        if re.search(pattern, title_clean) and rw not in query_lower:
                            print(f"❌ Rejecting {title[:20]}... (Kit/Combo Exclusion)")
                            return False

                return True

            for p in active_hits:
                if validate_item(p):
                    context_products.append(p)

            # 3. VERIFY COMPARISON INTEGRITY (SaaS Range Logic)
            if is_comparison:
                # Detect if the user specifically asked for a range (e.g. cheap vs premium)
                range_requested = any(t.get("intent_tag") == "cheapest" for t in fetch_plan) and \
                                  any(t.get("intent_tag") == "premium" for t in fetch_plan)

                has_cheap = any(p.get("_intent_tag") == "cheapest" for p in context_products)
                has_premium = any(p.get("_intent_tag") == "premium" for p in context_products)

                if range_requested and not (has_cheap and has_premium):
                    print("⚠️ Context gap detected for range comparison. Finding missing extremes in raw hits...")
                    # Get all products that match the search terms from the fetch plan
                    search_terms = [t.get("search_term", "").lower() for t in fetch_plan if t.get("search_term")]
                    relevant_products = []

                    for p in all_raw_hits:
                        title = p.get('title', '').lower()
                        desc = p.get('description', '').lower()
                        # Check if any search term appears in title or description
                        if any(term in title or term in desc for term in search_terms):
                            relevant_products.append(p)

                    # If we have relevant products, find the cheapest and most expensive
                    if len(relevant_products) >= 2:
                        # Filter out products with no price or very low prices (likely invalid)
                        priced_products = [p for p in relevant_products if p.get('price', 0) > 0]
                        if len(priced_products) >= 2:
                            priced_products.sort(key=lambda x: x.get('price', 0))
                            context_products = [priced_products[0], priced_products[-1]]
                            context_products[0]["_intent_tag"] = "cheapest"
                            context_products[1]["_intent_tag"] = "premium"
                            print(f"✅ Found range extremes: {context_products[0].get('title')} vs {context_products[1].get('title')}")
                        else:
                            # Fallback: just take the first two relevant products
                            context_products = relevant_products[:2]
                            print(f"⚠️ Using first two relevant products for comparison")
                    else:
                        # Fallback: use any products from the search results
                        if len(context_products) >= 2:
                            context_products = context_products[:2]
                            print(f"⚠️ Using top 2 search results for comparison")
                        else:
                            print(f"❌ Not enough products found for comparison")
                elif is_extreme_search:
                    # If only one extreme was targeted, ensure it stays at the top of the context
                    context_products.sort(key=lambda x: 0 if x.get("_intent_tag") in ["cheapest", "premium"] else 1)

            print(f"📦 Final Context: {len(context_products)} products ready for LLM synthesis.")
            # Removal of early truncation to allow better sorting later
            
            # Further filter out "Coming Soon" regardless of query if they are detected
            context_products = [p for p in context_products if "coming soon" not in str(p.get('title', '')).lower()]

            # Final completeness filter
            # Final completeness filter: Loosened for extreme searches
            if is_extreme_search:
                final_high_quality_hits = [h for h in context_products if h.get('completeness_score', 0) >= 40]
            else:
                final_high_quality_hits = [h for h in context_products if h.get('completeness_score', 0) >= 60]
                
            if len(final_high_quality_hits) >= 3 and not is_comparison:
                print(f"💎 Using {len(final_high_quality_hits)} qualified products for final context.")
                context_products = final_high_quality_hits
            
            # Sort context products
            if is_extreme_search:
                # For price-based queries, sort by price
                if any(t.get("intent_tag") == "cheapest" for t in fetch_plan):
                    context_products.sort(key=lambda x: x.get('price', 0))
                    print("⚡️ Sorting by price: ascending (cheapest first)")
                elif any(t.get("intent_tag") in ["expensive", "premium"] for t in fetch_plan):
                    context_products.sort(key=lambda x: x.get('price', 0), reverse=True)
                    print("⚡️ Sorting by price: descending (most expensive first)")
            else:
                # Re-rank based on Title Match with Search Term to prioritize exact item types (e.g. "Camiseta" in title)
                # This fixes issues where Vector Search drifts to generic "clothing" (tops/leggings) instead of specific items.
                # Create a map for task-specific search terms to boost correctly
                tag_to_term = {t.get("intent_tag"): t.get("search_term", "").lower() for t in fetch_plan if t.get("intent_tag")}
                def normalize(text):
                    if not text: return ""
                    # Remove accents
                    text = unicodedata.normalize('NFD', text).encode('ascii', 'ignore').decode('utf-8')
                    # Remove punctuation and lowercase
                    text = re.sub(r'[^\w\s]', ' ', text).lower()
                    return ' '.join(text.split())

                def title_rank(item):
                    title = normalize(item.get('title', ''))
                    tag = item.get('_intent_tag')
                    # Base score from RRF
                    score = item.get('_rrf_score', 0)
                    
                    # Boost based on the specific term that fetched this item
                    term = normalize(tag_to_term.get(tag, ""))
                    if term:
                        if term in title or title in term:
                            score += 2.0 # Extra strong boost for task-specific match
                        
                        # Check individual words for partial match
                        term_words = term.split()
                        matches = sum(1 for w in term_words if len(w) > 2 and w in title)
                        if matches:
                            score += 0.3 * matches
                            
                    return score

                context_products.sort(key=title_rank, reverse=True)
            
            # Final take max products based on query type
            # We use balanced selection if there are multiple intent tasks
            all_tags = [t.get("intent_tag") for t in fetch_plan if t.get("intent_tag")]
            is_multi_task = len(set(all_tags)) > 1

            if is_comparison or is_multi_task:
                # Ensure we have products from different tasks if it's a multi-subject query
                if is_multi_task:
                    print(f"⚖️ Multi-subject query detected (Tags: {all_tags}). Balancing results...")
                    balanced_products = []
                    
                    # First, take the best match for EACH tag in order
                    for tag in all_tags:
                        for p in context_products:
                            if p.get("_intent_tag") == tag and p.get("id") not in [bp.get("id") for bp in balanced_products]:
                                balanced_products.append(p)
                                break
                    
                    # Fill with remaining best results
                    target_count = 3 if not is_comparison else max(len(all_tags), 2)
                    if len(balanced_products) < target_count:
                        for p in context_products:
                            if p.get("id") not in [bp.get("id") for bp in balanced_products]:
                                balanced_products.append(p)
                                if len(balanced_products) >= target_count: break
                    
                    context_products = balanced_products[:target_count]
                else:
                    context_products = context_products[:2]
            elif is_extreme_search:
                context_products = context_products[:3] 
            else:
                context_products = context_products[:3]  # Max 3 for general queries

        # 0.5 Update Search/View logic based on LLM Analysis
        # HEURISTIC: Check for specific product match
        view_type = "list"
        ui_products_list = context_products
        
        if context_products and not is_pure_greeting:
            top_product = context_products[0]
            
            # Check for brochure request
            is_brochure_req = is_deep_dive_req or any(word in query.lower() for word in ['brochure', 'pdf', 'manual', 'download', 'full details', 'all information'])

            # Only go to detail view if it's a deep dive OR one specific match was asked for
            # If several products found (like 'top 3'), always show a list
            if (is_deep_dive_req or is_brochure_req or is_specific_question) and len(context_products) == 1 and not is_comparison:
                # It's a specific product query
                ui_products_list = [top_product]
                view_type = "detail"
                # Also restrict context for LLM to just this product so it focuses on it
                context_products = [top_product]
                print(f"🎯 Targeted match: {top_product.get('title')} (Deep Dive: {is_deep_dive_req})")
            elif is_comparison or len(context_products) > 1:
                print(f"⚖️ Multi-product view ({len(context_products)} items). Using list view.")
                view_type = "list"
                ui_products_list = context_products

        # Format products for the UI
        ui_products = []
        for p in ui_products_list:
            # Use most reliable image source available
            display_image = p.get('thumbnail') or p.get('image_url')
            if not display_image and isinstance(p.get('images'), list) and len(p['images']) > 0:
                 img0 = p['images'][0]
                 display_image = img0.get('url') if isinstance(img0, dict) else img0
            
            # Final fallback to a high-quality placeholder if all else fails
            if not display_image:
                 display_image = "data:image/svg+xml;base64," + "PHN2ZyB3aWR0aD0iNDAwIiBoZWlnaHQ9IjMwMCIgeG1sbnM9Imh0dHA6Ly93d3cudzMub3JnLzIwMDAvc3ZnIj48cmVjdCB3aWR0aD0iNDAwIiBoZWlnaHQ9IjMwMCIgZmlsbD0iI2YzZjRmNiIvPjx0ZXh0IHg9IjIwMCIgeT0iMTUwIiB0ZXh0LWFuY2hvcj0ibWlkZGxlIiBmb250LWZhbWlseT0iQXJpYWwsIHNhbnMtc2VyaWYiIGZvbnQtc2l6ZT0iMTYiIGZpbGw9IiM2YjcyODAiPk5vIEltYWdlPC90ZXh0Pjwvc3ZnPg=="

            handle = p.get('handle')
            if not handle:
                title = p.get('title', '')
                handle = title.lower().replace(' ', '-')
                handle = re.sub(r'[^a-z0-9-]', '', handle)
                
            url = self.site_config.product_url_template.format(handle=handle)
            # Ensure URL is absolute by prepending website_url if needed
            if not url.startswith('http'):
                 base_url = self.site_config.website_url.rstrip('/')
                 if not url.startswith('/'):
                     url = '/' + url
                 url = base_url + url

            ui_products.append({
                "title": p.get('title', 'Unknown Product'),
                "price": f"{self.site_config.currency_symbol}{p['price']:,.2f}".replace('.00', '') if p.get('price') else "View Details",
                "image": display_image,
                "url": url,
                "description": p.get('description', ''),
                "brochure": p.get('brochure', '')
            })
        
        # 2. Build Context String
        if context_products:
            context_str = ""
            for i, p in enumerate(context_products):
                handle = p.get('handle')
                if not handle:
                    title = p.get('title', '')
                    handle = title.lower().replace(' ', '-')
                    handle = re.sub(r'[^a-z0-9-]', '', handle)
                
                # Ensure we have a direct link
                url = self.site_config.product_url_template.format(handle=handle)
                
                price_val = p.get('price', 0)
                price_str = f"{self.site_config.currency_symbol}{price_val:,.2f}".replace('.00', '') if price_val > 0 else "Contact for Quote"
                
                context_str += f"### PRODUCT_INDEX: {i}\n" # Bolded for LLM attention
                context_str += f"NAME: {p.get('title')}\n"
                context_str += f"PRICE_INFO: {price_str}\n" # Direct info for LLM
                
                # Dynamic Details: Include ALL useful fields that exist in the payload
                details = []
                
                # Exclude internal or redundant fields
                excluded_fields = {
                    'id', 'title', 'price', 'thumbnail', 'image_url', 'handle', 
                    'completeness_score', '_intent_tag', '_rrf_score', 'images', 
                    'variants', 'options', 'metadata', 'created_at', 'updated_at', 
                    'deleted_at', 'status', 'profiles', 'tags', 'tag_list'
                }
                
                # 1. Start with Title and Price (already added above)
                
                # 2. Add all other fields dynamically
                for key, val in p.items():
                    if key in excluded_fields or not val or val == "N/A" or val == "null" or val == 0:
                        continue
                    
                    # Clean up the key name for LLM
                    display_key = key.upper().replace('_', ' ')
                    
                    # Limit length of very long descriptions for context efficiency while preserving core info
                    str_val = str(val)
                    if len(str_val) > 1000:
                        val = str_val[:997] + "..."
                        
                    details.append(f"{display_key}: {val}")
                
                # 3. Explicitly add tags and technical details if available
                if p.get('technical_details'):
                    details.append(f"TECHNICAL_DETAILS: {p.get('technical_details')}")
                if p.get('tag_list'):
                    details.append(f"KEYWORDS: {p.get('tag_list')}")
                
                context_str += "\n".join(details) + "\n"
                context_str += f"EXACT_LINK: {url}\n"
                
                # Evaluate thumbnail quality for LLM
                img = p.get('thumbnail')
                is_placeholder = not img or 'placehold' in img or 'default' in img
                context_str += f"THUMBNAIL_QUALITY: {'POOR (Placeholder)' if is_placeholder else 'GOOD'}\n"
                context_str += "---\n"
                
                # CRITICAL: Token Limit Prevention
                # Only include full details for top 5 products. Stop adding context after that.
                if i >= 4: # 0-indexed, so this stops after 5th item
                    break
        else:
            context_str = "No specific products found for this query."

        # Prepare System Prompt with Context
        # Use dynamic interpolation for brand transparency
        raw_prompt = self.site_config.system_prompt
        try:
            full_system_prompt = raw_prompt.format(
                brand_name=self.site_config.brand_name,
                currency_symbol=self.site_config.currency_symbol
            )
        except:
            full_system_prompt = raw_prompt
        
        # Add Catalog Summary for "Brief Understanding" (as requested by user)
        if self.catalog_summary:
            full_system_prompt += f"\n\n--- CATALOG BRIEF UNDERSTANDING ---\n{self.catalog_summary}\n"
        
        # Add History if exists
        if history_context:
            full_system_prompt += f"\n{history_context}"

        # Add Product Context
        if not is_pure_greeting or context_products:
            context_msg = f"\n\n--- CONTEXT: AVAILABLE PRODUCTS ---\n(Use the PRODUCT_INDEX provided below for your [[PRODUCT_CARD_N]] placeholders. DO NOT guess the index.)\n{context_str}"
            full_system_prompt += context_msg
        else:
            full_system_prompt += "\n\n(No specific products found for this greeting.)"
        
        if is_pure_greeting and not context_products:
             full_system_prompt += f"\n\nINSTRUCTION: The user is engaging in general chat or greeting. Be polite and helpful. If they are just saying hello, ask how you can help with their {self.site_config.brand_name} needs. DO NOT recommend any products unless they ask for them."
        elif not context_products:
             full_system_prompt += "\n\nCRITICAL INSTRUCTION: NO PRODUCTS WERE FOUND in the context. DO NOT suggest any model names, prices, or specifications from your own memory. Politely inform the user that no matching products were found and ask for more details about their requirements (e.g. material, budget, volume)."
        
        # Grounding Enforcement
        full_system_prompt += f"\n\n--- FORCED GROUNDING ---\nONLY answer using information from the 'AVAILABLE PRODUCTS' section above. If you mention a product, you MUST use its exact name and price from the context. If the context is in Portuguese and the user asks in English, translate the information but KEEP the product data accurate. DO NOT mention mugs, canisters, or prices in Rupees (₹) unless they are in the context above."
        
        if is_comparison and len(context_products) >= 2:
             full_system_prompt += "\n\nINSTRUCTION: This is a COMPARISON between 2 products. Use [[PRODUCT_CARD_0]] and [[PRODUCT_CARD_1]] placeholders, then provide a comparison table. Do not suggest more than 2 products."
        elif is_deep_dive_req and view_type == "detail":
             full_system_prompt += f"\n\nINSTRUCTION: Provide a comprehensive technical deep-dive for {context_products[0].get('title')}. Include the brochure link."
        elif is_specific_question:
             full_system_prompt += "\n\nINSTRUCTION: Answer the specific question about the product directly. Use [[PRODUCT_CARD_0]]."
        else:
             full_system_prompt += "\n\nINSTRUCTION: This is a RECOMMENDATION. Follow the ranked list format from your instructions."

        # Add Satisfaction and Thumbnail Logic
        full_system_prompt += """
--- FINAL CHECK & SATISFACTION ---
- **Thumbnail Quality**: Evaluate if the product images provided in context are sufficient. If a product has a placeholder or poor image, mention that "High-resolution samples are available on request".
- **Satisfaction**: At the very end of your message, after your actionable exit question, add a subtle line: "Did this answer your question? Let me know if you need any more details! 😊"
"""

        print("--- FULL SYSTEM PROMPT ---")
        print(full_system_prompt)
        print("--- USER QUERY ---")
        print(query)

        # 4. Call LLM (OpenRouter)
        answer = ""
        if self.llm_client:
            try:
                messages = [
                    {"role": "system", "content": full_system_prompt},
                    {"role": "user", "content": f"USER QUERY: {query}"}
                ]
                # SaaS Optimization: Reduce max_tokens to 1500 to stay within common credit buffers
                response = self.llm_client.chat.completions.create(
                    model=self.global_config.get("openai_model", "openai/gpt-oss-120b"),
                    messages=messages,
                    temperature=0.2,
                    max_tokens=1500
                )
                
                # Support for Reasoning Models (e.g. GPT-OSS, DeepSeek R1)
                # These models often put content in 'reasoning' or 'thinking' fields if 'content' is empty
                if not response.choices:
                    print("⚠️ LLM returned no choices")
                    return {
                        "answer": "I apologize, but I received an empty response. Please try again.",
                        "products": ui_products_list,
                        "view_type": view_type,
                        "intent": analysis.get("intent_summary")
                    }

                msg = response.choices[0].message
                answer = msg.content or ""
                
                if not answer:
                    # Try to extract reasoning if it's available
                    reasoning = getattr(msg, 'reasoning', None) or getattr(msg, 'thinking', None)
                    if reasoning:
                        answer = f"*Thought Process:*\n{reasoning}\n\n(Note: The model generated thoughts but no direct response. Displaying reasoning as fallback.)"
                    else:
                        answer = "The model returned an empty response. Please try with a different query or check your model configuration."
            except Exception as e:
                print(f"❌ LLM Error: {e}")
                answer = "I apologize, but I'm currently unable to generate a deep technical analysis. However, I have retrieved the relevant products for you below."
                if "402" in str(e):
                    answer = "I'm sorry, I'm currently unable to generate a detailed comparison table due to an API quota limit. You can still see the technical details of the products I found for you below:"
        else:
            answer = "LLM not configured. Found products: " + ", ".join([p.get('title') for p in context_products])

        # log to database if session_id is provided in context (passed separately or tracked)
        # For SaaS, we use the session_id from the request
        return {
            "answer": answer,
            "products": ui_products,
            "view_type": view_type,
            "intent": analysis.get("intent_summary")
        }

    def chat(self):
        print(f"🚀 {self.site_config.brand_name} SaaS Chatbot Active (Site: {self.site_config.site_id})")
        print("Type 'exit' to quit.")
        
        while True:
            user_input = input("\nYou: ").strip()
            if user_input.lower() in ['exit', 'quit']:
                break
            
            if not user_input:
                continue
                
            print("Thinking...")
            response_data = self.generate_response(user_input)
            print(f"\nBot: {response_data['answer']}")

if __name__ == "__main__":
    # Run interactive chat when executed directly
    import sys
    site_id = sys.argv[1] if len(sys.argv) > 1 else "yogateria"
    bot = SaaSChatbot(site_id=site_id)
    bot.chat()
