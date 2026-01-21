import os
import json
from typing import Dict, Any

class SiteConfig:
    """Configuration for a specific tenant/site"""
    def __init__(self, site_id: str, config_data: Dict[str, Any]):
        self.site_id = site_id
        self.brand_name = config_data.get("brand_name", "AI Assistant")
        self.logo_text = config_data.get("logo_text", self.brand_name[:2].upper())
        self.primary_color = config_data.get("primary_color", "#0ea5e9")
        self.currency_symbol = config_data.get("currency_symbol", "₹")
        self.welcome_title = config_data.get("welcome_title", f"How can {self.brand_name} help you today?")
        self.welcome_subtitle = config_data.get("welcome_subtitle", "Your AI assistant.")
        self.placeholder = config_data.get("placeholder", f"Message {self.brand_name}...")
        self.quick_actions = config_data.get("quick_actions", [])
        
        self.system_prompt = config_data.get("system_prompt", f"You are a helpful assistant for {self.brand_name}.")
        self.meili_index = config_data.get("meili_index", f"{site_id}_products")
        self.qdrant_collection = config_data.get("qdrant_collection", "universal_products")
        self.website_url = config_data.get("website_url", "")
        self.product_url_template = config_data.get("product_url_template", "/products/{handle}")
        self.fetch_config = config_data.get("fetch_config", {})
        
        # Niche-specific intent filtering (Dynamic for SaaS)
        self.intent_configs = config_data.get("intent_configs", {
            "main_category": {"keywords": [], "exclude_when_searched": []},
            "secondary_category": {"keywords": [], "exclude_when_searched": []}
        })
        
        self.extraction_rules = config_data.get("extraction_rules", [])
        
        self.raw_data = config_data # Keep for API

    def to_dict(self):
        return {
            "site_id": self.site_id,
            "brand_name": self.brand_name,
            "logo_text": self.logo_text,
            "primary_color": self.primary_color,
            "welcome_title": self.welcome_title,
            "welcome_subtitle": self.welcome_subtitle,
            "placeholder": self.placeholder,
            "quick_actions": self.quick_actions
        }

class SaaSConfigManager:
    """Manages configurations for multiple sites"""
    def __init__(self, config_path: str = None):
        if config_path is None:
            # Look in the same directory as the script
            base_dir = os.path.dirname(os.path.abspath(__file__))
            config_path = os.path.join(base_dir, "saas_config.json")
            
        self.config_path = config_path
        self.sites: Dict[str, SiteConfig] = {}
        self.load_configs()

    def load_configs(self):
        if os.path.exists(self.config_path):
            with open(self.config_path, "r") as f:
                data = json.load(f)
                for site_id, site_data in data.get("sites", {}).items():
                    self.sites[site_id] = SiteConfig(site_id, site_data)
        else:
            print(f"⚠️ SaaS Config not found at {self.config_path}")
        
        # Default fallback handled by get_site

    def get_site(self, site_id: str) -> SiteConfig:
        return self.sites.get(site_id, self.sites.get("yogateria"))
