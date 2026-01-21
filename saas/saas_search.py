from typing import List, Dict, Any, Optional
from .saas_config import SiteConfig

# Vector Search (Qdrant)
try:
    from qdrant_client import QdrantClient
    from qdrant_client.models import Filter, FieldCondition, MatchValue, Range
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

class HybridSearchEngine:
    """Combines Meilisearch (Keyword) and Qdrant (Vector) search using RRF"""

    def __init__(self, global_config: Dict[str, Any]):
        self.global_config = global_config

        # Initialize Meilisearch
        if MEILI_AVAILABLE:
            self.meili_client = meilisearch.Client(
                global_config.get("meilisearch_url", "http://localhost:7700"),
                global_config.get("meilisearch_api_key")
            )

        # Initialize Qdrant client (lazy loading for embeddings)
        if QDRANT_AVAILABLE:
            self.qdrant_client = QdrantClient(url=global_config.get("qdrant_url", "http://localhost:6333"))
            self._embeddings = None  # Lazy initialization

    @property
    def embeddings(self):
        """Lazy initialization of embeddings to avoid device issues on startup"""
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
                print("✅ Embeddings initialized successfully on CPU")
            except Exception as e:
                print(f"❌ Failed to initialize embeddings: {e}")
                raise
        return self._embeddings

    def search(self, query: str, site_config: SiteConfig, limit: int = 15, filters: Dict[str, Any] = None, sort: List[str] = None) -> List[Dict]:
        meili_hits = []
        qdrant_hits = []
        
        # Build Filters
        meili_filter_str = ""
        qdrant_filter = None
        
        if filters:
            for key, val in filters.items():
                if key == "price_min":
                    meili_filter_str += (" AND " if meili_filter_str else "") + f"price >= {val}"
                    if QDRANT_AVAILABLE:
                        if qdrant_filter is None: qdrant_filter = Filter(must=[])
                        qdrant_filter.must.append(FieldCondition(key="price", range=Range(gte=val)))
                elif key == "price_max":
                    meili_filter_str += (" AND " if meili_filter_str else "") + f"price <= {val}"
                    if QDRANT_AVAILABLE:
                        if qdrant_filter is None: qdrant_filter = Filter(must=[])
                        qdrant_filter.must.append(FieldCondition(key="price", range=Range(lte=val)))
                elif "min" in key:
                    field = key.replace("_min", "")
                    meili_filter_str += (" AND " if meili_filter_str else "") + f"{field} >= {val}"
                    if QDRANT_AVAILABLE:
                        if qdrant_filter is None: qdrant_filter = Filter(must=[])
                        qdrant_filter.must.append(FieldCondition(key=field, range=Range(gte=val)))
                elif "max" in key:
                    field = key.replace("_max", "")
                    meili_filter_str += (" AND " if meili_filter_str else "") + f"{field} <= {val}"
                    if QDRANT_AVAILABLE:
                        if qdrant_filter is None: qdrant_filter = Filter(must=[])
                        qdrant_filter.must.append(FieldCondition(key=field, range=Range(lte=val)))
                else:
                    # Exact match for other fields
                    meili_filter_str += (" AND " if meili_filter_str else "") + f"{key} = \"{val}\""
                    if QDRANT_AVAILABLE:
                        if qdrant_filter is None: qdrant_filter = Filter(must=[])
                        qdrant_filter.must.append(FieldCondition(key=key, match=MatchValue(value=val)))

        # 1. Meilisearch (Keyword Search)
        if MEILI_AVAILABLE:
            try:
                search_params = {"limit": limit * 2}
                if meili_filter_str:
                    search_params["filter"] = meili_filter_str

                if sort:
                    # Sanitize sort list (ensure it ends with :asc or :desc)
                    # and remove the literal instruction/placeholder 'field:order'
                    clean_sort = []
                    for s in sort:
                        if not s or 'field:order' in s or 'relevance' in s.lower():
                            continue
                        if ':' not in s:
                            # Default to desc if order missing
                            s = f"{s}:desc"
                        clean_sort.append(s)
                    
                    if clean_sort:
                        search_params["sort"] = clean_sort
                
                if not query and "sort" not in search_params:
                    search_params["sort"] = ["completeness_score:desc"]
                
                meili_res = self.meili_client.index(site_config.meili_index).search(query, search_params)
                meili_hits = meili_res['hits']
            except Exception as e:
                print(f"⚠️ Meilisearch error: {e}")

        # 2. Qdrant (Vector Search)
        if QDRANT_AVAILABLE:
            try:
                query_vector = self.embeddings.embed_query(query)
                # Use query_points (Modern Qdrant API)
                search_result = self.qdrant_client.query_points(
                    collection_name=site_config.qdrant_collection,
                    query=query_vector,
                    query_filter=qdrant_filter,
                    limit=limit * 2
                )
                qdrant_hits = [point.payload for point in search_result.points]
            except Exception as e:
                print(f"⚠️ Qdrant error: {e}")

        # 3. Reciprocal Rank Fusion (RRF)
        # RRF formula: score = sum(1 / (k + rank))
        # If we have a sort, Meilisearch results are already in correct order.
        # We should strictly follow Meilisearch order for sorted queries.
        if sort and meili_hits:
            # If sorted, we strictly follow Meilisearch order for the top results
            print(f"✅ Using sorted results from Meilisearch (sort={sort})")
            header_ids = {str(hit.get('id')) for hit in meili_hits}
            final_results = meili_hits[:limit]
            
            # Fill with Qdrant if needed (unlikely for many queries but safe)
            if len(final_results) < limit:
                for hit in qdrant_hits:
                    hit_id = str(hit.get('id'))
                    if hit_id not in header_ids:
                        final_results.append(hit)
                        header_ids.add(hit_id)
                        if len(final_results) >= limit: break
            return final_results

        k = 60
        scores = {}
        all_docs = {}

        for rank, hit in enumerate(meili_hits):
            doc_id = str(hit.get('id'))
            all_docs[doc_id] = hit
            # Weight Meilisearch higher (3.0) to prioritize exact keyword matches over vector fuzziness
            scores[doc_id] = scores.get(doc_id, 0) + 3.0 / (k + rank + 1)

        for rank, hit in enumerate(qdrant_hits):
            doc_id = str(hit.get('id'))
            if doc_id not in all_docs:
                all_docs[doc_id] = hit
            scores[doc_id] = scores.get(doc_id, 0) + 1.0 / (k + rank + 1)

        # Sort by RRF score
        sorted_ids = sorted(scores.keys(), key=lambda x: scores[x], reverse=True)
        
        final_results = []
        for doc_id in sorted_ids[:limit]:
            doc = all_docs[doc_id]
            doc['_rrf_score'] = scores[doc_id]
            final_results.append(doc)

        return final_results
