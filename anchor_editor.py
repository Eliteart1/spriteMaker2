# anchor_editor.py
# Flask + Socket.IO tool to set anchors for sprites.
# - Lists ONLY incomplete images in input/templates/Raw for the selected part type
# - BODY requires HEAD + HAND anchors
# - HEAD and HAND each require one anchor: ATTACH
# - Export creates a folder for each sprite with the PNG and its anchors.json

import base64
import json
import shutil
from io import BytesIO
from pathlib import Path

from flask import Flask, render_template, send_from_directory
from flask_socketio import SocketIO, emit
from PIL import Image

# --------------------------
# Configuration
# --------------------------
BASE_DIR = Path(__file__).resolve().parent

# Use relative paths instead of hardcoded ones
INPUT_TEMPLATES_DIR = BASE_DIR / "input" / "templates"
RAW_DIR = INPUT_TEMPLATES_DIR / "Raw"               # where new PNGs are dropped
OUTPUT_DIR = BASE_DIR / "output" / "parts"
ANCHOR_JSON = OUTPUT_DIR / "anchors.json"  # temporary anchors while editing

STATIC_DIR = BASE_DIR / "static"
TEMPLATES_DIR = BASE_DIR / "templates"

# Required anchors per part type
PART_TYPES = {
    "BODY": ["HEAD", "HAND"],
    "HEAD": ["ATTACH"],
    "HAND": ["ATTACH"],
}

# Where to export PNGs by part type
DEST_MAP = {
    "BODY": INPUT_TEMPLATES_DIR / "bodies",
    "HEAD": INPUT_TEMPLATES_DIR / "heads",
    "HAND": INPUT_TEMPLATES_DIR / "hands",
}

# --------------------------
# App
# --------------------------
app = Flask(__name__, static_folder=str(STATIC_DIR), template_folder=str(TEMPLATES_DIR))
app.config["SECRET_KEY"] = "dev"
socketio = SocketIO(app, cors_allowed_origins="*")

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
DEST_MAP["BODY"].mkdir(parents=True, exist_ok=True)
DEST_MAP["HEAD"].mkdir(parents=True, exist_ok=True)
DEST_MAP["HAND"].mkdir(parents=True, exist_ok=True)
RAW_DIR.mkdir(parents=True, exist_ok=True)

if not ANCHOR_JSON.exists() or ANCHOR_JSON.stat().st_size == 0:
    ANCHOR_JSON.write_text("{}", encoding="utf-8")

# --------------------------
# Helpers
# --------------------------
def read_anchors() -> dict:
    """Read temporary anchors for files still in Raw/"""
    try:
        return json.loads(ANCHOR_JSON.read_text(encoding="utf-8"))
    except Exception:
        return {}

def write_anchors(db: dict):
    """Write temporary anchors for files still in Raw/"""
    ANCHOR_JSON.write_text(json.dumps(db, indent=2), encoding="utf-8")

def load_image_as_data_uri(rel_path: str):
    """Read template image (relative to INPUT_TEMPLATES_DIR) and return data URI + size."""
    fp = INPUT_TEMPLATES_DIR / rel_path
    if not fp.exists():
        return {"success": False, "error": f"Not found: {rel_path}"}
    with Image.open(fp) as im:
        w, h = im.size
        buf = BytesIO()
        im.save(buf, format="PNG")
    data_uri = "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("ascii")
    return {"success": True, "image": data_uri, "width": w, "height": h}

def anchors_for(rel: str, db: dict) -> dict:
    """Return anchors dict for a rel path or {}."""
    obj = db.get(rel)
    return obj if isinstance(obj, dict) else {}

def is_complete_for_part(rel: str, part_type: str, db: dict) -> bool:
    """Check if a file has all required anchors for the given part type."""
    req = PART_TYPES.get(part_type, [])
    a = anchors_for(rel, db)
    for name in req:
        if name not in a or not isinstance(a[name], dict):
            return False
        try:
            int(a[name]["x"])
            int(a[name]["y"])
        except Exception:
            return False
    return True

def list_raw_incomplete(part_type: str):
    """List Raw/* images that are NOT complete for this part_type."""
    files = []
    db = read_anchors()
    
    print(f"Looking for files in: {RAW_DIR}")
    print(f"RAW_DIR exists: {RAW_DIR.exists()}")
    
    if RAW_DIR.exists():
        for p in RAW_DIR.rglob("*"):
            if p.suffix.lower() in {".png", ".webp"}:
                rel = str(p.relative_to(INPUT_TEMPLATES_DIR)).replace("\\", "/")
                if not is_complete_for_part(rel, part_type, db):
                    files.append(rel)
    
    files.sort()
    return {"root": str(RAW_DIR), "files": files}

def unique_folder_name(parent_dir: Path, base_name: str) -> Path:
    """Generate a unique folder name to avoid conflicts."""
    candidate = parent_dir / base_name
    if not candidate.exists():
        return candidate
    
    i = 2
    while True:
        c = parent_dir / f"{base_name}_{i}"
        if not c.exists():
            return c
        i += 1

def export_anchors_to_json(anchors: dict, output_file: Path):
    """Export anchors to a JSON file in the sprite's folder."""
    # Clean up the anchors data - remove part_type field if present
    clean_anchors = {}
    for name, data in anchors.items():
        if isinstance(data, dict):
            clean_anchors[name] = {
                "x": data.get("x", 0),
                "y": data.get("y", 0)
            }
    
    output_file.write_text(json.dumps(clean_anchors, indent=2), encoding="utf-8")

# --------------------------
# Routes
# --------------------------
@app.route("/")
def index():
    return render_template("anchor_editor.html")

@app.route("/static/<path:path>")
def static_passthrough(path):
    return send_from_directory(STATIC_DIR, path)

# --------------------------
# Socket.IO
# --------------------------
@socketio.on("get_templates")
def on_get_templates(data=None):
    part_type = (data or {}).get("part_type", "BODY").upper()
    if part_type not in PART_TYPES:
        part_type = "BODY"
    emit("templates_list", {"part_type": part_type, **list_raw_incomplete(part_type)})

@socketio.on("load_template_image")
def on_load_template_image(data):
    rel = (data or {}).get("rel_path", "")
    emit("template_image", load_image_as_data_uri(rel))

@socketio.on("get_saved_anchors")
def on_get_saved_anchors(data):
    rel = (data or {}).get("rel_path", "")
    part_type = (data or {}).get("part_type", "BODY").upper()
    req = PART_TYPES.get(part_type, [])
    db = read_anchors()
    cur = anchors_for(rel, db)
    sanitized = {}
    for name in req:
        if name in cur and isinstance(cur[name], dict):
            try:
                x = int(cur[name]["x"])
                y = int(cur[name]["y"])
                sanitized[name] = {"x": x, "y": y}
            except Exception:
                pass
    emit("saved_anchors", {"success": True, "anchors": sanitized, "required": req})

@socketio.on("save_anchor")
def on_save_anchor(data):
    """
    Save anchor to temporary storage while image is still in Raw/
    {
      "rel_path": "Raw/foo.png",
      "part_type": "BODY" | "HEAD" | "HAND",
      "anchor_name": "HEAD"|"HAND" (BODY) or "ATTACH" (HEAD/HAND),
      "x": 120, "y": 34
    }
    """
    try:
        rel = data["rel_path"]
        part_type = str(data["part_type"]).upper()
        name = str(data["anchor_name"]).upper()
        if part_type not in PART_TYPES:
            raise ValueError("Invalid part type")
        if name not in PART_TYPES[part_type]:
            raise ValueError(f"Invalid anchor '{name}' for part {part_type}")
        x = int(data["x"])
        y = int(data["y"])
    except Exception as e:
        emit("anchor_saved", {"success": False, "error": f"Invalid payload: {e}"})
        return

    db = read_anchors()
    row = db.get(rel) or {}
    row[name] = {"x": x, "y": y, "part_type": part_type}
    db[rel] = row
    write_anchors(db)
    emit("anchor_saved", {"success": True, "rel_path": rel, "name": name, "x": x, "y": y, "part_type": part_type})

@socketio.on("delete_anchor")
def on_delete_anchor(data):
    rel = (data or {}).get("rel_path", "")
    part_type = str((data or {}).get("part_type", "BODY")).upper()
    name = str((data or {}).get("anchor_name", "")).upper()
    if part_type not in PART_TYPES or name not in PART_TYPES[part_type]:
        emit("anchor_deleted", {"success": False, "error": "Invalid part/anchor"})
        return
    db = read_anchors()
    if rel in db and name in db[rel]:
        del db[rel][name]
        write_anchors(db)
        emit("anchor_deleted", {"success": True, "rel_path": rel, "name": name})
    else:
        emit("anchor_deleted", {"success": False, "error": "Anchor not found"})

@socketio.on("export_template")
def on_export_template(data):
    """
    Export workflow:
    1. Create a folder named after the PNG (without extension) in the appropriate directory
    2. Move the PNG file into this folder
    3. Create an anchors.json file in the same folder with the anchor coordinates
    4. Remove the temporary anchor data from the main anchors.json
    
    Example structure:
    bodies/
      t1/
        t1.png
        anchors.json
    heads/
      head1/
        head1.png
        anchors.json
    """
    try:
        rel = data["rel_path"]          # e.g. Raw/foo.png
        part_type = str(data["part_type"]).upper()
        if part_type not in PART_TYPES:
            raise ValueError("Invalid part type")
    except Exception as e:
        emit("export_result", {"success": False, "error": f"Invalid payload: {e}"})
        return

    db = read_anchors()
    if not is_complete_for_part(rel, part_type, db):
        emit("export_result", {"success": False, "error": "Anchors incomplete for this part"})
        return

    # Source file
    src = INPUT_TEMPLATES_DIR / rel
    if not src.exists():
        emit("export_result", {"success": False, "error": f"Source not found: {rel}"})
        return

    # Create folder structure
    dest_parent = DEST_MAP[part_type]
    dest_parent.mkdir(parents=True, exist_ok=True)
    
    # Folder name based on file stem (name without extension)
    folder_name = src.stem
    sprite_folder = unique_folder_name(dest_parent, folder_name)
    sprite_folder.mkdir(parents=True, exist_ok=True)
    
    # Destination paths
    dest_png = sprite_folder / src.name
    dest_json = sprite_folder / "anchors.json"
    
    # Move PNG file
    shutil.move(str(src), str(dest_png))
    
    # Export anchors to JSON in the sprite folder
    sprite_anchors = db.get(rel, {})
    export_anchors_to_json(sprite_anchors, dest_json)
    
    # Clean up temporary anchors
    if rel in db:
        del db[rel]
    write_anchors(db)
    
    # Report the new location
    new_rel = str(dest_png.relative_to(INPUT_TEMPLATES_DIR)).replace("\\", "/")
    
    emit("export_result", {
        "success": True, 
        "old_rel": rel, 
        "new_rel": new_rel, 
        "part_type": part_type,
        "folder": str(sprite_folder.relative_to(INPUT_TEMPLATES_DIR)).replace("\\", "/")
    })

# --------------------------
# Entrypoint
# --------------------------
if __name__ == "__main__":
    print("=" * 50)
    print("Anchor Setter at http://127.0.0.1:5051")
    print(f"Looking for files in: {RAW_DIR}")
    print(f"Raw directory exists: {RAW_DIR.exists()}")
    if RAW_DIR.exists():
        png_files = list(RAW_DIR.glob("*.png"))
        print(f"PNG files in Raw: {[f.name for f in png_files]}")
    print("=" * 50)
    socketio.run(app, host="127.0.0.1", port=5051, debug=True)