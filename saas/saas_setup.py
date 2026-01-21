import sys
import os
import json
import argparse
from .saas_config import SaaSConfigManager
from .saas_chatbot import SaaSChatbot
from .saas_indexer import DataManager

def setup_site(site_id, local_file=None):
    print(f"🚀 Setting up SaaS Chatbot for site: {site_id}")
    
    # 1. Load configs
    config_manager = SaaSConfigManager()
    site_config = config_manager.get_site(site_id)
    
    if not site_config:
        print(f"❌ Site '{site_id}' not found in saas_config.json")
        return

    # 2. Initialize DataManager
    # Use SaaSChatbot to get the global config
    temp_bot = SaaSChatbot(site_id=site_id)
    dm = DataManager(temp_bot.global_config)
    
    # 3. Fetch and Sync
    success = dm.fetch_and_sync(site_config, local_data_path=local_file)
    
    if success:
        print(f"✅ Successfully set up {site_config.brand_name}!")
        print(f"💡 You can now run the server and use site={site_id}")
    else:
        print(f"❌ Setup failed for {site_id}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="One-file setup for SaaS Chatbot sites")
    parser.add_argument("site", help="Site ID from saas_config.json")
    parser.add_argument("--file", help="Optional local JSON file with product data", default=None)
    
    args = parser.parse_args()
    setup_site(args.site, args.file)
