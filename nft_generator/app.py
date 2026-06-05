"""
app.py — NFT Collection Generator Web Dashboard
A beautiful Flask-based GUI to configure, preview, and launch batch NFT generation.
"""

import os
import json
import threading
import webbrowser
from datetime import datetime
from flask import Flask, render_template, request, jsonify, send_from_directory
from generator import NFTGenerator

app = Flask(__name__)
app.secret_key = "nft_generator_secret"

CONFIG_PATH = "config.json"
_generator_instance = None
_generation_thread = None


def load_config():
    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def save_config(config):
    with open(CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump(config, f, indent=2, ensure_ascii=False)


# ─── Routes ───────────────────────────────────────────────────────────────────

@app.route("/")
def index():
    config = load_config()
    return render_template("index.html", config=config)


@app.route("/api/config", methods=["GET"])
def get_config():
    return jsonify(load_config())


@app.route("/api/config", methods=["POST"])
def update_config():
    data = request.get_json()
    config = load_config()
    # Update top-level fields
    for key in ["collection_name", "collection_description", "collection_symbol",
                "total_supply", "art_style", "base_prompt_prefix", "base_prompt_suffix",
                "negative_prompt", "image_width", "image_height", "fooocus_api_url"]:
        if key in data:
            config[key] = data[key]
    save_config(config)
    return jsonify({"status": "ok", "message": "Config saved!"})


@app.route("/api/traits", methods=["GET"])
def get_traits():
    config = load_config()
    return jsonify(config.get("traits", {}))


@app.route("/api/traits", methods=["POST"])
def update_traits():
    data = request.get_json()
    config = load_config()
    config["traits"] = data
    save_config(config)
    return jsonify({"status": "ok", "message": "Traits saved!"})


@app.route("/api/generate", methods=["POST"])
def start_generation():
    global _generator_instance, _generation_thread

    if _generation_thread and _generation_thread.is_alive():
        return jsonify({"status": "error", "message": "Generation already running!"}), 400

    data = request.get_json() or {}
    count = int(data.get("count", load_config().get("total_supply", 10)))

    _generator_instance = NFTGenerator(CONFIG_PATH)

    def run():
        try:
            _generator_instance.generate_collection(count=count)
        except Exception as e:
            _generator_instance.log(f"Fatal error: {e}")
            _generator_instance.progress["status"] = "error"

    _generation_thread = threading.Thread(target=run, daemon=True)
    _generation_thread.start()

    return jsonify({"status": "ok", "message": f"Started generating {count} NFTs!"})


@app.route("/api/stop", methods=["POST"])
def stop_generation():
    global _generator_instance
    if _generator_instance:
        _generator_instance.stop()
        return jsonify({"status": "ok", "message": "Stop signal sent."})
    return jsonify({"status": "error", "message": "No generation running."}), 400


@app.route("/api/progress", methods=["GET"])
def get_progress():
    global _generator_instance
    if not _generator_instance:
        return jsonify({
            "total": 0, "completed": 0, "failed": 0,
            "status": "idle", "current_token": None, "log": []
        })
    return jsonify(_generator_instance.progress)


@app.route("/api/preview-prompt", methods=["POST"])
def preview_prompt():
    """Generate a sample prompt for the current trait config without generating an image."""
    from traits import TraitSystem
    config = load_config()
    ts = TraitSystem(config)
    combo = ts.generate_combination()
    prompt = ts.build_prompt(combo, config)
    score = ts.calculate_rarity_score(combo)
    tier = ts.get_rarity_tier(score)
    traits_display = {k: v["name"] for k, v in combo.items() if not k.startswith("_")}
    return jsonify({
        "prompt": prompt,
        "traits": traits_display,
        "rarity_score": score,
        "rarity_tier": tier,
    })


@app.route("/api/fooocus-status", methods=["GET"])
def fooocus_status():
    from fooocus_api import FooocusAPI
    config = load_config()
    api = FooocusAPI(config.get("fooocus_api_url", "http://localhost:7865"))
    running = api.is_running()
    return jsonify({"running": running, "url": config.get("fooocus_api_url")})


@app.route("/api/collections", methods=["GET"])
def list_collections():
    """List all generated collections."""
    base_dir = load_config().get("output_dir", "collections")
    if not os.path.exists(base_dir):
        return jsonify([])
    collections = []
    for folder in sorted(os.listdir(base_dir), reverse=True):
        folder_path = os.path.join(base_dir, folder)
        if not os.path.isdir(folder_path):
            continue
        images_dir = os.path.join(folder_path, "images")
        metadata_dir = os.path.join(folder_path, "metadata")
        image_count = len(os.listdir(images_dir)) if os.path.exists(images_dir) else 0
        manifest_path = os.path.join(folder_path, "_collection_manifest.json")
        manifest = {}
        if os.path.exists(manifest_path):
            with open(manifest_path) as mf:
                manifest = json.load(mf)
        collections.append({
            "folder": folder,
            "path": folder_path,
            "image_count": image_count,
            "name": manifest.get("name", folder),
            "total_supply": manifest.get("total_supply", image_count),
            "generated_at": manifest.get("generated_at", ""),
        })
    return jsonify(collections)


@app.route("/collections/<path:filename>")
def serve_collection_file(filename):
    base_dir = load_config().get("output_dir", "collections")
    return send_from_directory(base_dir, filename)


if __name__ == "__main__":
    port = 5050
    print(f"\n{'='*55}")
    print(f"  NFT COLLECTION GENERATOR")
    print(f"  Dashboard → http://localhost:{port}")
    print(f"  Make sure Fooocus is running at http://localhost:7865")
    print(f"{'='*55}\n")
    threading.Timer(1.5, lambda: webbrowser.open(f"http://localhost:{port}")).start()
    app.run(host="0.0.0.0", port=port, debug=False)
