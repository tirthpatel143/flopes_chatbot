import json
import os
import sys

# Add the current directory to path so we can import saas modules
sys.path.append(os.getcwd())

from saas.saas_indexer import DataManager
from saas.saas_config import SaaSConfigManager

def reindex():
    config_manager = SaaSConfigManager()
    site_config = config_manager.get_site("yogateria")
    
    # Load global config
    global_config = {}
    base_dir = os.getcwd()
    config_path = os.path.join(base_dir, "config.json")
    if os.path.exists(config_path):
        with open(config_path, "r") as f:
            global_config = json.load(f)
    
    data_manager = DataManager(global_config)
    
    local_data_path = "saas/yogateria_products.json"
    print(f"Re-indexing Yogateria from {local_data_path}...")
    
    # This will preprocess and sync data to Meilisearch and Qdrant
    success = data_manager.fetch_and_sync(site_config, local_data_path=local_data_path)
    
    if success:
        print("✅ Re-indexing complete!")
    else:
        print("❌ Re-indexing failed.")

if __name__ == "__main__":
    reindex()
