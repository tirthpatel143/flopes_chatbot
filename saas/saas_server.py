from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
import os
import sys
import signal
import time
import subprocess

# Add parent directory to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from .saas_chatbot import SaaSChatbot
import inspect
print(f"📦 SaaSChatbot loaded from: {inspect.getfile(SaaSChatbot)}")
from .saas_config import SaaSConfigManager
from .saas_indexer import DataManager  # Using the new file

app = Flask(__name__, static_folder="ui/static", template_folder="ui")
CORS(app)

# Multi-tenant bot cache
bots = {}

def get_bot(site_id: str):
    if site_id not in bots:
        bots[site_id] = SaaSChatbot(site_id=site_id)
    return bots[site_id]

@app.route("/")
def index():
    return send_from_directory("ui", "index.html")

@app.route("/api/config")
def get_site_config():
    site_id = request.args.get("site", "yogateria")
    try:
        current_bot = get_bot(site_id)
        return jsonify(current_bot.site_config.to_dict())
    except Exception as e:
        return jsonify({"error": str(e)}), 404

@app.route("/chat", methods=["POST"])
def chat_endpoint():
    data = request.json
    query = data.get("query", "")
    site_id = data.get("site", "yogateria")
    session_id = data.get("session_id", "default")
    
    if not query:
        return jsonify({"error": "No query provided"}), 400
        
    try:
        current_bot = get_bot(site_id)
        if not current_bot.site_config:
             print(f"❌ Error: Site configuration not found for {site_id}")
             return jsonify({
                 "answer": "I'm sorry, I couldn't find the configuration for this site. Please check the site ID.",
                 "products": [],
                 "view_type": "list"
             })

        print(f"🗨️ Processing query: '{query}' for site: {site_id}")
        response = current_bot.generate_response(query, session_id=session_id)
        print(f"✅ Response generated for '{query}'")
        
        # Log to Database
        if current_bot.db_manager:
            try:
                current_bot.db_manager.log_interaction(
                    session_id=session_id,
                    site_id=site_id,
                    query=query,
                    response=response.get("answer", ""),
                    intent=response.get("intent")
                )
            except Exception as db_e:
                print(f"⚠️ Database Log Error: {db_e}")
            
        return jsonify(response)
    except Exception as e:
        import traceback
        error_trace = traceback.format_exc()
        print(f"❌ Server Error during chat: {e}\n{error_trace}")
        with open("debug_trace.log", "w") as f:
            f.write(f"Error: {str(e)}\n\nTraceback:\n{error_trace}")
        return jsonify({
            "error": str(e),
            "answer": "I apologize, but I encountered an internal error. Our team has been notified. Please try again in a moment.",
            "products": [],
            "view_type": "list"
        }), 500

@app.route("/api/sync", methods=["POST"])
def sync_endpoint():
    data = request.json
    site_id = data.get("site", "yogateria")
    local_file = data.get("file") # Optional local file path
    
    try:
        # Load configs fresh
        config_manager = SaaSConfigManager()
        site_config = config_manager.get_site(site_id)
        
        if not site_config:
            return jsonify({"status": "error", "message": f"Site {site_id} not found"}), 404

        # Initialize DataManager via Bot's global config
        temp_bot = SaaSChatbot(site_id=site_id)
        dm = DataManager(temp_bot.global_config)
        
        success = dm.fetch_and_sync(site_config, local_data_path=local_file)
        
        if success:
            return jsonify({
                "status": "success", 
                "message": f"Successfully synced and understood data for {site_config.brand_name}"
            })
        else:
            return jsonify({"status": "error", "message": "Sync failed. Check server logs."}), 500
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({"error": str(e)}), 500

if __name__ == "__main__":
    # Auto-kill existing process on port 5006
    if os.environ.get('WERKZEUG_RUN_MAIN') != 'true':
        try:
            output = subprocess.check_output(["lsof", "-t", "-i", ":5006"])
            pids = output.decode().strip().split("\n")
            for pid in pids:
                if pid and int(pid) != os.getpid():
                    print(f"⚠️ Port 5006 is in use by PID {pid}. Cleaning up...")
                    os.kill(int(pid), signal.SIGKILL)
            time.sleep(1) 
        except subprocess.CalledProcessError:
            pass
        except Exception as e:
            print(f"⚠️ Port cleanup failed: {e}")

    # Run Flask
    print(f"🚀 SaaS Chatbot Engine started at http://localhost:5006")
    # Disable reloader to prevent 'tokenizers' deadlocks with forking
    os.environ["TOKENIZERS_PARALLELISM"] = "false"
    app.run(host="0.0.0.0", port=5006, debug=True, use_reloader=False)
