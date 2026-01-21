import re
import uuid
import requests
import json
import os
from collections import Counter
from typing import List, Dict, Any, Optional
from .saas_config import SiteConfig

# Vector Search (Qdrant)
try:
    from qdrant_client import QdrantClient
    from qdrant_client.models import PointStruct, VectorParams, Distance
    from langchain_huggingface import HuggingFaceEmbeddings
    QDRANT_AVAILABLE = True
except ImportError:
    QDRANT_AVAILABLE = False
    print("⚠️ Qdrant or LangChain libraries not installed.")

# Keyword Search (Meilisearch)
try:
    import meilisearch
    MEILI_AVAILABLE = True
except ImportError:
    MEILI_AVAILABLE = False
    print("⚠️ Meilisearch library not installed.")

class DataManager:
    """Handles data ingestion and indexing for different sites"""
    def __init__(self, global_config: Dict[str, Any]):
        self.global_config = global_config
        if MEILI_AVAILABLE:
            self.meili_client = meilisearch.Client(
                global_config.get("meilisearch_url", "http://localhost:7700"),
                global_config.get("meilisearch_api_key")
            )
        
        self.qdrant_client = None
        self._embeddings = None
        if QDRANT_AVAILABLE:
            try:
                self.qdrant_client = QdrantClient(url=global_config.get("qdrant_url", "http://localhost:6333"))
            except Exception as e:
                print(f"⚠️ Failed to initialize Qdrant client in DataManager: {e}")

    @property
    def embeddings(self):
        """Lazy initialization of embeddings to avoid device issues"""
        if self._embeddings is None and QDRANT_AVAILABLE:
            try:
                # Force CPU device to avoid GPU issues
                import os
                os.environ['CUDA_VISIBLE_DEVICES'] = '-1'  # Force CPU
                self._embeddings = HuggingFaceEmbeddings(
                    model_name=self.global_config.get("embedding_model", "sentence-transformers/all-MiniLM-L6-v2"),
                    model_kwargs={'device': 'cpu'},  # Explicitly set to CPU
                    encode_kwargs={'device': 'cpu'}
                )
                print("✅ DataManager embeddings initialized successfully on CPU")
            except Exception as e:
                print(f"❌ Failed to initialize embeddings in DataManager: {e}")
                raise
        return self._embeddings

    def _preprocess_product(self, product: Dict, extraction_rules: List[Dict] = None) -> Dict:
        """Generic extraction of product data for Meilisearch/Qdrant indexing"""
        title = product.get("title", "Unknown Product")
        description = product.get("description") or ""
        metadata = product.get("metadata", {}) or {}
        
        # 1. Extract Price (Generic logic) - Handle Medusa/Generic formats
        price = 0
        if "variants" in product and product["variants"]:
            for v in product["variants"]:
                calc_price = v.get("calculated_price")
                if calc_price and calc_price.get("calculated_amount") is not None:
                    try:
                        price = float(calc_price.get("calculated_amount"))
                        break 
                    except: pass
                # Fallback variant price
                v_p = v.get("price")
                if v_p:
                    try: price = float(v_p); break
                    except: pass
        if price == 0:
            raw_p = product.get("price", 0)
            if isinstance(raw_p, (int, float)):
                 price = float(raw_p)
            elif isinstance(raw_p, str):
                 try: price = float(re.sub(r'[^\d.]', '', raw_p))
                 except: pass
            elif isinstance(raw_p, dict):
                 price = float(raw_p.get("amount", 0)) if raw_p.get("amount") else 0.0
        product["price"] = price
        
        # 2. Extract Additional Fields using Dynamic Rules
        combined_text = f"{title} {product.get('subtitle', '')} {description}"

        if extraction_rules:
            for rule in extraction_rules:
                field = rule.get("field")
                if field not in product:
                    product[field] = rule.get("default", None)

                source_key = rule.get("source", "combined_text")
                source_text = combined_text if source_key == "combined_text" else str(product.get(source_key, ""))
                
                rule_type = rule.get("type", "regex_extract")
                if rule_type == "regex_extract":
                    for pattern in rule.get("patterns", []):
                        match = re.search(pattern, source_text, re.IGNORECASE)
                        if match:
                            product[field] = match.group(1) if match.groups() else match.group(0)
                            break
                elif rule_type == "keyword_match":
                    for key, keywords in rule.get("keywords", {}).items():
                        if any(re.search(rf"\b{kw}\b", source_text, re.IGNORECASE) for kw in keywords):
                            product[field] = key
                            break

        # 3. Capture all metadata/extra details into a rich 'technical_details' field
        # This ensures the LLM gets "line by line" details as requested by user.
        extra_details = []
        excluded_keys = {'id', 'title', 'description', 'thumbnail', 'image_url', 'variants', 'options', 'metadata', 'images', 'price', '_rrf_score', 'completeness_score', 'specs'}
        
        # Add metadata fields
        if metadata:
            for k, v in metadata.items():
                if v and str(v).lower() not in ['null', 'n/a', 'none', 'false']:
                    display_k = k.replace('_', ' ').title()
                    extra_details.append(f"{display_k}: {v}")
        
        # Add other top-level fields not in excluded
        for k, v in product.items():
            if k not in excluded_keys and v and str(v).lower() not in ['null', 'n/a', 'none', 'false'] and not isinstance(v, (dict, list)):
                display_k = k.replace('_', ' ').title()
                extra_details.append(f"{display_k}: {v}")
        
        product["technical_details"] = " | ".join(extra_details)

        # 4. Clean Specs
        desc_safe = description or ""
        clean_specs = desc_safe.replace('@@tab@@', '\n').strip()
        product["specs"] = clean_specs if clean_specs else "N/A"

        # 5. Handle Image
        img_url = product.get("thumbnail") or product.get("image_url")
        if not img_url and product.get("images"):
            img = product["images"][0]
            img_url = img.get("url") if isinstance(img, dict) else img
        product["thumbnail"] = img_url
        product["image_url"] = img_url
        
        # 6. Handle Options (Variants/Colors/Sizes)
        options_summary = []
        if "options" in product and product["options"]:
            for opt in product["options"]:
                opt_title = opt.get("title", "")
                opt_values = [v.get("value") for v in opt.get("values", []) if v.get("value")]
                if opt_values:
                    options_summary.append(f"{opt_title}: {', '.join(opt_values)}")
        product["options_summary"] = " | ".join(options_summary) if options_summary else ""

        # 7. Handle Handle (Slug)
        if not product.get("handle"):
             handle = title.lower().replace(' ', '-')
             handle = re.sub(r'[^a-z0-9-]', '', handle)
             product["handle"] = handle
             
        # 8. Data Completeness Score (Generic)
        score = 0
        if product["price"] > 0: score += 30
        if product["thumbnail"]: score += 20
        if len(description) > 100: score += 20
        if extra_details: score += 30
                    
        product["completeness_score"] = int(score)

        return product

    def sync_site_data(self, site_config: SiteConfig, products: List[Dict]):
        """Index products into both Meilisearch and Qdrant for a specific site"""
        print(f"🔄 Syncing data for {site_config.brand_name}...")
        
        if not products: return
        
        # 1. Meilisearch Indexing
        processed_products = [
            self._preprocess_product(p, site_config.extraction_rules) for p in products
        ]
        
        # Ensure index exists with explicit primary key 'id' to avoid inference errors
        try:
            self.meili_client.create_index(site_config.meili_index, {'primaryKey': 'id'})
        except Exception:
            # Index might already exist, try to update it just in case
            pass
            
        index = self.meili_client.index(site_config.meili_index)
        
        # Update settings for relevance and filtering

        try:
             # Basic SaaS attributes
             filterable = ["price", "is_popular", "is_featured", "completeness_score"]
             sortable = ["price", "created_at", "completeness_score"]
             searchable = ["title", "specs", "description", "tag_list"]
             
             # Add dynamic fields from extraction_rules
             if site_config.extraction_rules:
                 for rule in site_config.extraction_rules:
                     f = rule.get("field")
                     if f:
                         filterable.append(f)
                         searchable.append(f)
             
             # We can also add fields found in the first product if not already there
             if processed_products:
                 sample = processed_products[0]
                 for k in ["category", "brand", "model_id", "type_id", "collection_id"]:
                     if k in sample: filterable.append(k)

             index.update_filterable_attributes(list(set(filterable)))
             index.update_sortable_attributes(list(set(sortable)))
             index.update_searchable_attributes(list(set(searchable)))
             
             # Prioritize products with more data
             index.update_ranking_rules([
                 "words",
                 "typo",
                 "proximity",
                 "attribute",
                 "sort",
                 "completeness_score:desc",
                 "exactness"
             ])
        except Exception as e:
             print(f"⚠️ Could not update Meilisearch settings: {e}")
             
        index.add_documents(processed_products)
        print(f"✅ Meilisearch: Indexed {len(processed_products)} products with optimized relevance.")

        # 2. Qdrant Indexing
        # Ensure collection exists
        collections = self.qdrant_client.get_collections().collections
        exists = any(c.name == site_config.qdrant_collection for c in collections)
        
        if not exists:
            self.qdrant_client.create_collection(
                collection_name=site_config.qdrant_collection,
                vectors_config=VectorParams(size=384, distance=Distance.COSINE)
            )

        points = []
        for p in processed_products:
            # Create Searchable Text (SaaS Generic)
            text_parts = [
                f"PRODUCT: {p.get('title')}",
                f"DESCRIPTION: {p.get('description')}",
                f"SPECS: {p.get('specs')}",
                f"OPTIONS: {p.get('options_summary', '')}"
            ]
            
            # Dynamically add fields defined in extraction_rules
            if site_config.extraction_rules:
                for rule in site_config.extraction_rules:
                    field = rule.get("field")
                    val = p.get(field)
                    if val and val != "N/A":
                        text_parts.append(f"{field.upper().replace('_', ' ')}: {val}")
            
            # Add Tags if available
            if p.get("tag_list"):
                text_parts.append(f"KEYWORDS: {p.get('tag_list')}")
            
            # Add Categories/Applications if inferred
            if p.get("applications"):
                text_parts.append(f"APPLICATIONS: {p.get('applications')}")

            search_text = "\n".join([t for t in text_parts if t])
            vector = self.embeddings.embed_query(search_text)
            
            # Qdrant IDs must be UUIDs or integers.
            try:
                prod_id = p.get('id', str(p.get('title', '')))
                point_id = str(uuid.uuid5(uuid.NAMESPACE_DNS, str(prod_id)))
            except:
                point_id = str(uuid.uuid4())

            
            points.append(PointStruct(
                id=point_id,
                vector=vector,
                payload=p
            ))
            
        self.qdrant_client.upsert(
            collection_name=site_config.qdrant_collection,
            points=points
        )
        print(f"✅ Qdrant: Indexed {len(products)} vectors.")

    def _generate_generic_summary(self, products: List[Dict], site_config: SiteConfig) -> Dict:
        """Generates a generic summary of the catalog for LLM grounding."""
        summary = {
            "total_products": len(products),
            "categories": {},
            "price_ranges": {
                "under_50": 0,
                "50_200": 0,
                "200_500": 0,
                "over_500": 0
            },
            "top_keywords": []
        }

        all_titles = []
        prices = []
        
        # Get category keywords from config
        main_keywords = site_config.intent_configs.get("main_category", {}).get("keywords", [])
        sec_keywords = site_config.intent_configs.get("secondary_category", {}).get("keywords", [])

        for p in products:
            title = str(p.get("title", ""))
            all_titles.append(title)
            
            # Heuristic category tracking
            matched_cat = "General"
            title_lower = title.lower()
            
            # Try to match against config keywords
            found = False
            for kw in main_keywords:
                if kw.lower() in title_lower:
                    matched_cat = kw.title()
                    found = True
                    break
            if not found:
                for kw in sec_keywords:
                    if kw.lower() in title_lower:
                        matched_cat = kw.title()
                        found = True
                        break
            
            summary["categories"][matched_cat] = summary["categories"].get(matched_cat, 0) + 1
            
            # Price extraction (reusing existing logic)
            price = p.get("price", 0)
            if price > 0:
                prices.append(price)
                if price < 50: summary["price_ranges"]["under_50"] += 1
                elif price < 200: summary["price_ranges"]["50_200"] += 1
                elif price < 500: summary["price_ranges"]["200_500"] += 1
                else: summary["price_ranges"]["over_500"] += 1

        # Keywords logic
        words = []
        stop_words = {"with", "your", "from", "that", "this", "these", "those"}
        for t in all_titles:
            words.extend([w.lower() for w in t.split() if len(w) > 3 and w.lower() not in stop_words])
        summary["top_keywords"] = [item[0] for item in Counter(words).most_common(15)]

        return summary

    def fetch_and_sync(self, site_config: SiteConfig, local_data_path: Optional[str] = None):
        """Universal Fetch: Connects to the site's API or loads a local file, indices data, and generates summary."""
        all_products = []
        
        if local_data_path and os.path.exists(local_data_path):
            print(f"📂 Loading data from local file: {local_data_path}")
            try:
                with open(local_data_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    if isinstance(data, list): all_products = data
                    elif isinstance(data, dict): all_products = data.get("products", [])
            except Exception as e:
                print(f"❌ Error loading local file: {e}")
                return False
        else:
            url = site_config.fetch_config.get("api_url")
            api_key = site_config.fetch_config.get("api_key")
            
            if not url:
                print(f"⚠️ No API URL or local file provided for {site_config.brand_name}")
                return False
                
            print(f"🌍 Fetching data for {site_config.brand_name} from {url}...")
            
            try:
                headers = {}
                if api_key: headers["x-publishable-api-key"] = api_key
                
                response = requests.get(url, headers=headers)
                response.raise_for_status()
                data = response.json()
                
                if isinstance(data, list):
                    all_products = data
                elif isinstance(data, dict):
                    all_products = data.get("products", [])
            except Exception as e:
                print(f"❌ Error during fetch for {site_config.brand_name}: {e}")
                return False

        if not all_products:
            print(f"⚠️ No products found for {site_config.brand_name}")
            return False
            
        print(f"📑 Understanding and indexing {len(all_products)} products...")
        
        # Perform Indexing
        self.sync_site_data(site_config, all_products)
        
        # Generate and save catalog summary
        summary = self._generate_generic_summary(all_products, site_config)
        
        # Save site-specific summary
        summary_filename = f"catalog_summary_{site_config.site_id}.json"
        summary_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), summary_filename)
        with open(summary_path, "w") as f:
            json.dump(summary, f, indent=2)
            
        # Also update generic one as default
        generic_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "catalog_summary.json")
        with open(generic_path, "w") as f:
            json.dump(summary, f, indent=2)
            
        print(f"📊 Catalog summary updated for {site_config.site_id} at {summary_path}")

        return True
