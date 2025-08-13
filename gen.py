"""
Sprite Character Builder - Flask Backend
Refactored to use folder-based anchor structure from anchor_editor.py
"""

from flask import Flask, render_template, send_from_directory, jsonify, request
from flask_socketio import SocketIO, emit
from PIL import Image, ImageDraw
import os
import base64
from io import BytesIO
import json
import traceback
import time
import shutil
from pathlib import Path

# Initialize Flask app with proper static folder configuration
app = Flask(__name__, 
            static_folder='static',
            static_url_path='/static',
            template_folder='templates')

app.config['SECRET_KEY'] = 'your-secret-key-here'
socketio = SocketIO(app, cors_allowed_origins="*")

# Enable debug mode
DEBUG_MODE = True

def debug_print(message):
    """Print debug messages with formatting"""
    if DEBUG_MODE:
        print(f"[DEBUG] {message}")

# Directory configuration
BASE_DIR = Path(__file__).resolve().parent
INPUT_DIR = BASE_DIR / 'input'
TEMPLATES_DIR = INPUT_DIR / 'templates'

# Source directories (with folder structure containing anchors.json)
BODIES_DIR = TEMPLATES_DIR / 'bodies'
HEADS_DIR = TEMPLATES_DIR / 'heads'
HANDS_DIR = TEMPLATES_DIR / 'hands'  # Note: renamed from weapons to hands

OUTPUT_DIR = BASE_DIR / 'output'
PARTS_DIR = OUTPUT_DIR / 'parts'
PARTS_BODIES_DIR = PARTS_DIR / 'bodies'
PARTS_HEADS_DIR = PARTS_DIR / 'heads'
PARTS_HANDS_DIR = PARTS_DIR / 'hands'
CHARACTERS_DIR = OUTPUT_DIR / 'characters'

# Color system configuration
OUTLINE_COLOR = (0, 0, 0, 255)
FILL_COLOR = (255, 255, 255, 255)
BACKGROUND_COLOR = (255, 0, 255, 255)

# Correct plurals for metadata sections
PLURALS = {'body': 'bodies', 'head': 'heads', 'hand': 'hands'}

def migrate_metadata_file():
    """Rename legacy keys (e.g., 'bodys' -> 'bodies') once."""
    metadata_file = PARTS_DIR / 'saved_parts_metadata.json'
    if not metadata_file.exists():
        debug_print('[MIGRATE] No metadata file to migrate')
        return
    try:
        data = json.loads(metadata_file.read_text(encoding='utf-8'))
    except Exception as e:
        debug_print(f'[MIGRATE] Failed to read metadata file: {e}')
        return

    changed = False
    if 'bodys' in data:
        data.setdefault('bodies', {})
        # prefer preserving any existing 'bodies' and merging 'bodys'
        data['bodies'].update(data['bodys'])
        del data['bodys']
        changed = True
        debug_print('[MIGRATE] Found and will rename "bodys" -> "bodies"')

    if changed:
        metadata_file.write_text(json.dumps(data, indent=2), encoding='utf-8')
        debug_print('[MIGRATE] Successfully renamed "bodys" -> "bodies" in saved_parts_metadata.json')
    else:
        debug_print('[MIGRATE] No migration needed - metadata file is already correct')

def create_directory_structure():
    """Create the required directory structure"""
    directories = [
        INPUT_DIR, TEMPLATES_DIR, BODIES_DIR, HEADS_DIR, HANDS_DIR,
        OUTPUT_DIR, PARTS_DIR, PARTS_BODIES_DIR, PARTS_HEADS_DIR, 
        PARTS_HANDS_DIR, CHARACTERS_DIR,
        BASE_DIR / 'static', BASE_DIR / 'static' / 'css', 
        BASE_DIR / 'static' / 'js', BASE_DIR / 'templates'
    ]
    
    for directory in directories:
        directory.mkdir(parents=True, exist_ok=True)
        debug_print(f"Directory ensured: {directory}")

# Create directories on startup
create_directory_structure()
migrate_metadata_file()

def get_sprite_folders(part_type):
    """Get list of sprite folders for a part type"""
    if part_type == 'body':
        directory = BODIES_DIR
    elif part_type == 'head':
        directory = HEADS_DIR
    elif part_type == 'hand':
        directory = HANDS_DIR
    else:
        return []
    
    folders = []
    if directory.exists():
        for item in directory.iterdir():
            if item.is_dir():
                # Check if folder contains a PNG file
                png_files = list(item.glob('*.png'))
                if png_files:
                    folders.append(item.name)
                    debug_print(f"Found {part_type} folder: {item.name} with {len(png_files)} PNG files")
    
    debug_print(f"Total {part_type} folders found: {folders}")
    return sorted(folders)

def load_sprite_anchors(part_type, folder_name):
    """Load anchors from a sprite folder's anchors.json"""
    if part_type == 'body':
        directory = BODIES_DIR
    elif part_type == 'head':
        directory = HEADS_DIR
    elif part_type == 'hand':
        directory = HANDS_DIR
    else:
        debug_print(f"Invalid part type: {part_type}")
        return {}
    
    anchor_file = directory / folder_name / 'anchors.json'
    debug_print(f"Looking for anchor file: {anchor_file}")
    
    if anchor_file.exists():
        try:
            with open(anchor_file, 'r') as f:
                anchors = json.load(f)
                debug_print(f"Loaded anchors for {folder_name}: {anchors}")
                return anchors
        except Exception as e:
            debug_print(f"Error loading anchors from {anchor_file}: {e}")
    else:
        debug_print(f"Anchor file not found: {anchor_file}")
    
    return {}

def get_sprite_image_path(part_type, folder_name):
    """Get the PNG file path from a sprite folder"""
    if part_type == 'body':
        directory = BODIES_DIR
    elif part_type == 'head':
        directory = HEADS_DIR
    elif part_type == 'hand':
        directory = HANDS_DIR
    else:
        return None
    
    folder = directory / folder_name
    if folder.exists():
        png_files = list(folder.glob('*.png'))
        if png_files:
            return png_files[0]  # Return first PNG found
    
    return None

def get_saved_parts(part_type):
    """Get list of saved colored parts"""
    if part_type == 'body':
        directory = PARTS_BODIES_DIR
    elif part_type == 'head':
        directory = PARTS_HEADS_DIR
    elif part_type == 'hand':
        directory = PARTS_HANDS_DIR
    else:
        return []
    
    parts = []
    if directory.exists():
        parts = [f.name for f in directory.glob('*.png')]
    
    debug_print(f"Found saved {part_type} parts: {parts}")
    return sorted(parts)

def hex_to_rgba(hex_color):
    """Convert hex color to RGBA tuple"""
    hex_color = hex_color.lstrip('#')
    if len(hex_color) == 6:
        r = int(hex_color[0:2], 16)
        g = int(hex_color[2:4], 16)
        b = int(hex_color[4:6], 16)
        return (r, g, b, 255)
    return (0, 0, 0, 255)

def composite_with_color(source_path, color_hex):
    """Create composite image using three-mask system"""
    debug_print(f"Compositing sprite: {source_path} with color {color_hex}")
    
    try:
        if not source_path.exists():
            debug_print(f"Source file not found: {source_path}")
            return None
            
        template = Image.open(source_path).convert('RGBA')
        color_rgba = hex_to_rgba(color_hex)
        
        result = Image.new('RGBA', template.size, (0, 0, 0, 0))
        template_data = template.getdata()
        new_data = []
        
        for pixel in template_data:
            if (pixel[0] == OUTLINE_COLOR[0] and pixel[1] == OUTLINE_COLOR[1] and 
                pixel[2] == OUTLINE_COLOR[2] and pixel[3] == OUTLINE_COLOR[3]):
                new_data.append(OUTLINE_COLOR)
            elif (pixel[0] == FILL_COLOR[0] and pixel[1] == FILL_COLOR[1] and 
                  pixel[2] == FILL_COLOR[2] and pixel[3] == FILL_COLOR[3]):
                new_data.append(color_rgba)
            elif (pixel[0] == BACKGROUND_COLOR[0] and pixel[1] == BACKGROUND_COLOR[1] and 
                  pixel[2] == BACKGROUND_COLOR[2] and pixel[3] == BACKGROUND_COLOR[3]):
                new_data.append((0, 0, 0, 0))
            elif pixel[3] == 0:
                new_data.append((0, 0, 0, 0))
            else:
                new_data.append(pixel)
        
        result.putdata(new_data)
        debug_print(f"Composite created successfully")
        return result
        
    except Exception as e:
        debug_print(f"Error in composite_with_color: {str(e)}")
        return None

def image_to_base64(image):
    """Convert PIL Image to base64 string"""
    try:
        buffered = BytesIO()
        image.save(buffered, format="PNG")
        img_str = base64.b64encode(buffered.getvalue()).decode()
        return f"data:image/png;base64,{img_str}"
    except Exception as e:
        debug_print(f"Error in image_to_base64: {str(e)}")
        return None

def save_part_metadata(part_type, part_name, source_folder, color):
    """Save metadata about a colored part for later assembly."""
    metadata_file = PARTS_DIR / 'saved_parts_metadata.json'
    section = PLURALS.get(part_type.lower())
    if not section:
        raise ValueError(f"Invalid part_type for metadata: {part_type}")

    try:
        metadata = json.loads(metadata_file.read_text(encoding='utf-8'))
    except Exception:
        metadata = {}

    metadata.setdefault(section, {})
    metadata[section][part_name] = {
        'source_folder': source_folder,
        'color': color,
        'created': time.strftime('%Y-%m-%d %H:%M:%S'),
        'part_type': part_type.lower()
    }

    metadata_file.parent.mkdir(parents=True, exist_ok=True)
    metadata_file.write_text(json.dumps(metadata, indent=2), encoding='utf-8')
    debug_print(f"Saved metadata for {part_name}: section={section}, source_folder={source_folder}")

def _get_part_meta(saved_meta: dict, part_type: str, filename: str) -> dict:
    """Fetch per-part metadata; handles legacy 'bodys' key gracefully."""
    section = PLURALS.get(part_type.lower())
    if not section:
        debug_print(f"[_get_part_meta] No section found for part_type: {part_type}")
        return {}
    
    sec = saved_meta.get(section) or {}
    if not sec and part_type.lower() == 'body':
        # legacy fallback
        debug_print(f"[_get_part_meta] Trying legacy 'bodys' key for body part")
        sec = saved_meta.get('bodys') or {}
    
    result = sec.get(filename, {})
    debug_print(f"[_get_part_meta] Looking in section '{section}' for '{filename}', found: {bool(result)}")
    return result

def assemble_character_from_parts(part_files):
    """Assemble character from saved parts using anchor data from original folders"""
    debug_print(f"Assembling character from parts: {part_files}")
    
    try:
        # Load saved parts metadata to find their source folders
        saved_parts_metadata = {}
        metadata_file = PARTS_DIR / 'saved_parts_metadata.json'
        if metadata_file.exists():
            try:
                with open(metadata_file, 'r') as f:
                    saved_parts_metadata = json.load(f)
                    debug_print(f"Loaded metadata: {saved_parts_metadata}")
            except json.JSONDecodeError:
                debug_print(f"Error reading metadata file")
                saved_parts_metadata = {}
        else:
            debug_print(f"Metadata file not found: {metadata_file}")
        
        final_image = None
        body_anchors = {}
        
        # Process body first to set canvas size
        if part_files.get('body'):
            body_path = PARTS_BODIES_DIR / part_files['body']
            if body_path.exists():
                body_image = Image.open(body_path).convert('RGBA')
                final_image = Image.new('RGBA', body_image.size, (0, 0, 0, 0))
                final_image.paste(body_image, (0, 0), body_image)
                
                # Load body anchors from original source
                body_metadata = _get_part_meta(saved_parts_metadata, 'body', part_files['body'])
                debug_print(f"Body metadata: {body_metadata}")
                if body_metadata.get('source_folder'):
                    body_anchors = load_sprite_anchors('body', body_metadata['source_folder'])
                else:
                    debug_print(f"No source_folder found for body: {part_files['body']}")
                debug_print(f"Body anchors: {body_anchors}")
        
        if not final_image:
            debug_print("No body found - creating default canvas")
            final_image = Image.new('RGBA', (256, 256), (0, 0, 0, 0))
        
        # Add head if present
        if part_files.get('head') and 'HEAD' in body_anchors:
            head_path = PARTS_HEADS_DIR / part_files['head']
            if head_path.exists():
                head_image = Image.open(head_path).convert('RGBA')
                
                # Load head anchors
                head_metadata = _get_part_meta(saved_parts_metadata, 'head', part_files['head'])
                debug_print(f"Head metadata: {head_metadata}")
                head_anchors = {}
                if head_metadata.get('source_folder'):
                    head_anchors = load_sprite_anchors('head', head_metadata['source_folder'])
                debug_print(f"Head anchors: {head_anchors}")
                
                # Calculate position
                if 'ATTACH' in head_anchors:
                    body_anchor = body_anchors['HEAD']
                    head_anchor = head_anchors['ATTACH']
                    position = (
                        body_anchor['x'] - head_anchor['x'],
                        body_anchor['y'] - head_anchor['y']
                    )
                    debug_print(f"Positioning head at: {position}")
                    final_image.paste(head_image, position, head_image)
                else:
                    debug_print("No ATTACH anchor for head, using default position")
                    final_image.paste(head_image, (0, 0), head_image)
        elif part_files.get('head'):
            debug_print(f"Cannot place head - no HEAD anchor in body or head not found")
        
        # Add hand/weapon if present
        if part_files.get('hand') and 'HAND' in body_anchors:
            hand_path = PARTS_HANDS_DIR / part_files['hand']
            if hand_path.exists():
                hand_image = Image.open(hand_path).convert('RGBA')
                
                # Load hand anchors
                hand_metadata = _get_part_meta(saved_parts_metadata, 'hand', part_files['hand'])
                debug_print(f"Hand metadata: {hand_metadata}")
                hand_anchors = {}
                if hand_metadata.get('source_folder'):
                    hand_anchors = load_sprite_anchors('hand', hand_metadata['source_folder'])
                debug_print(f"Hand anchors: {hand_anchors}")
                
                # Calculate position
                if 'ATTACH' in hand_anchors:
                    body_anchor = body_anchors['HAND']
                    hand_anchor = hand_anchors['ATTACH']
                    position = (
                        body_anchor['x'] - hand_anchor['x'],
                        body_anchor['y'] - hand_anchor['y']
                    )
                    debug_print(f"Positioning hand at: {position}")
                    final_image.paste(hand_image, position, hand_image)
                else:
                    debug_print("No ATTACH anchor for hand, using default position")
                    final_image.paste(hand_image, (0, 0), hand_image)
        elif part_files.get('hand'):
            debug_print(f"Cannot place hand - no HAND anchor in body or hand not found")
        
        debug_print("Character assembly complete")
        return final_image
        
    except Exception as e:
        debug_print(f"Error in assemble_character_from_parts: {str(e)}")
        debug_print(f"Traceback: {traceback.format_exc()}")
        return None

# =====================================================
# FLASK ROUTES
# =====================================================

@app.route('/')
def index():
    debug_print("=== Index route accessed ===")
    
    # Default color presets
    preset_colors = [
        {'name': 'Red', 'hex': '#FF0000'},
        {'name': 'Blue', 'hex': '#0000FF'},
        {'name': 'Green', 'hex': '#00FF00'},
        {'name': 'Gold', 'hex': '#FFD700'},
        {'name': 'Silver', 'hex': '#C0C0C0'},
        {'name': 'Purple', 'hex': '#800080'},
        {'name': 'Orange', 'hex': '#FFA500'},
        {'name': 'Cyan', 'hex': '#00FFFF'},
        {'name': 'Pink', 'hex': '#FFC0CB'},
        {'name': 'Brown', 'hex': '#8B4513'},
        {'name': 'Black', 'hex': '#333333'},
        {'name': 'White', 'hex': '#FFFFFF'}
    ]
    
    return render_template('index.html', preset_colors=preset_colors)

@app.route('/api/debug')
def debug_status():
    """Debug endpoint to check system status"""
    try:
        status = {
            'working_directory': str(BASE_DIR),
            'sprite_folders': {
                'bodies': get_sprite_folders('body'),
                'heads': get_sprite_folders('head'),
                'hands': get_sprite_folders('hand')
            },
            'saved_parts': {
                'bodies': get_saved_parts('body'),
                'heads': get_saved_parts('head'),
                'hands': get_saved_parts('hand')
            },
            'debug_mode': DEBUG_MODE
        }
        
        return jsonify(status)
        
    except Exception as e:
        return jsonify({'error': str(e)})

# =====================================================
# SOCKET.IO HANDLERS
# =====================================================

@socketio.on('connect')
def handle_connect():
    debug_print(f"=== Client connected: {request.sid} ===")

@socketio.on('disconnect')
def handle_disconnect():
    debug_print(f"=== Client disconnected: {request.sid} ===")

# Individual Editor Handlers
@socketio.on('get_source_sprites')
def handle_get_source_sprites():
    """Get all source sprite folders organized by part type"""
    debug_print("=== Get source sprites request ===")
    
    try:
        sprites = {
            'bodies': get_sprite_folders('body'),
            'heads': get_sprite_folders('head'),
            'hands': get_sprite_folders('hand')
        }
        
        debug_print(f"Source sprites found: {sprites}")
        
        emit('source_sprites_result', {
            'success': True,
            'sprites': sprites
        })
        
    except Exception as e:
        debug_print(f"Error getting source sprites: {str(e)}")
        emit('source_sprites_result', {
            'success': False,
            'error': str(e)
        })

@socketio.on('load_individual_sprite')
def handle_load_individual_sprite(data):
    """Load individual sprite for color editing"""
    debug_print(f"=== Load individual sprite request: {data} ===")
    
    try:
        part_type = data.get('partType')
        folder_name = data.get('folderName')
        
        # Get sprite image path
        sprite_path = get_sprite_image_path(part_type, folder_name)
        if not sprite_path:
            raise FileNotFoundError(f"No sprite found in folder: {folder_name}")
        
        # Load and convert to base64
        image = Image.open(sprite_path).convert('RGBA')
        image_base64 = image_to_base64(image)
        
        debug_print(f"Individual sprite loaded: {folder_name}")
        
        emit('individual_sprite_loaded', {
            'success': True,
            'image': image_base64,
            'folderName': folder_name,  # Important: send back the folder name
            'partType': part_type
        })
        
    except Exception as e:
        debug_print(f"Error loading individual sprite: {str(e)}")
        emit('individual_sprite_loaded', {
            'success': False,
            'error': str(e)
        })

@socketio.on('color_individual_sprite')
def handle_color_individual_sprite(data):
    """Apply color to individual sprite"""
    debug_print(f"=== Color individual sprite request: {data} ===")
    
    try:
        part_type = data.get('partType')
        folder_name = data.get('folderName')
        color = data.get('color')
        
        # Get sprite image path
        sprite_path = get_sprite_image_path(part_type, folder_name)
        if not sprite_path:
            raise FileNotFoundError(f"No sprite found in folder: {folder_name}")
        
        # Apply color
        colored_image = composite_with_color(sprite_path, color)
        if not colored_image:
            raise Exception("Failed to apply color")
        
        image_base64 = image_to_base64(colored_image)
        
        debug_print(f"Color applied to sprite: {folder_name} -> {color}")
        
        emit('individual_sprite_colored', {
            'success': True,
            'image': image_base64,
            'folderName': folder_name,  # Important: send back the folder name
            'partType': part_type,
            'color': color
        })
        
    except Exception as e:
        debug_print(f"Error coloring individual sprite: {str(e)}")
        emit('individual_sprite_colored', {
            'success': False,
            'error': str(e)
        })

@socketio.on('save_individual_part')
def handle_save_individual_part(data):
    """Save colored part (no anchor data needed - comes from source folders)"""
    debug_print(f"=== Save individual part request ===")
    debug_print(f"Data keys received: {data.keys() if data else 'No data'}")
    
    try:
        part_type = data.get('partType')
        part_name = data.get('partName')
        folder_name = data.get('folderName')
        color = data.get('color')
        sprite_data = data.get('spriteData')
        
        debug_print(f"Parsed data - partType: {part_type}, partName: {part_name}, folderName: {folder_name}")
        
        # Validate inputs
        if not all([part_type, part_name, folder_name, color, sprite_data]):
            missing = []
            if not part_type: missing.append('partType')
            if not part_name: missing.append('partName')
            if not folder_name: missing.append('folderName')
            if not color: missing.append('color')
            if not sprite_data: missing.append('spriteData')
            error_msg = f"Missing required fields: {', '.join(missing)}"
            debug_print(f"Validation failed: {error_msg}")
            raise ValueError(error_msg)
        
        # Get output directory
        if part_type == 'body':
            output_dir = PARTS_BODIES_DIR
        elif part_type == 'head':
            output_dir = PARTS_HEADS_DIR
        elif part_type == 'hand':
            output_dir = PARTS_HANDS_DIR
        else:
            raise ValueError(f"Invalid part type: {part_type}")
        
        debug_print(f"Output directory: {output_dir}")
        
        # Ensure output directory exists
        output_dir.mkdir(parents=True, exist_ok=True)
        debug_print(f"Created/verified output directory exists")
        
        # Save sprite image
        part_filename = f"{part_name}.png"
        part_path = output_dir / part_filename
        
        debug_print(f"Will save to: {part_path}")
        debug_print(f"Sprite data starts with: {sprite_data[:50] if sprite_data else 'None'}")
        
        # Decode base64 and save
        if sprite_data.startswith('data:image/png;base64,'):
            sprite_data_parts = sprite_data.split(',')
            if len(sprite_data_parts) >= 2:
                sprite_data = sprite_data_parts[1]
            else:
                debug_print(f"ERROR: Invalid base64 format, split resulted in {len(sprite_data_parts)} parts")
                raise ValueError("Invalid base64 image format")
        
        try:
            image_data = base64.b64decode(sprite_data)
            debug_print(f"Decoded image data length: {len(image_data)} bytes")
        except Exception as e:
            debug_print(f"ERROR: Failed to decode base64: {e}")
            raise ValueError(f"Failed to decode image data: {e}")
        
        try:
            with open(part_path, 'wb') as f:
                f.write(image_data)
            debug_print(f"Image saved successfully to {part_path}")
        except Exception as e:
            debug_print(f"ERROR: Failed to write file: {e}")
            raise IOError(f"Failed to save image file: {e}")
        
        # Save metadata for assembly - THIS IS CRUCIAL
        try:
            debug_print(f"Saving metadata - part_type: {part_type}, will use section: {PLURALS.get(part_type.lower())}")
            save_part_metadata(part_type, part_filename, folder_name, color)
            debug_print(f"Metadata saved successfully")
        except Exception as e:
            debug_print(f"ERROR: Failed to save metadata: {e}")
            # Don't fail the whole operation if metadata fails
            debug_print(f"Continuing despite metadata error")
        
        debug_print(f"Individual part saved: {part_filename} (source: {folder_name})")
        
        emit('individual_part_saved', {
            'success': True,
            'partName': part_filename,
            'partType': part_type,
            'path': str(part_path)
        })
        
    except Exception as e:
        import traceback
        debug_print(f"Error saving individual part: {str(e)}")
        debug_print(f"Full traceback:\n{traceback.format_exc()}")
        emit('individual_part_saved', {
            'success': False,
            'error': str(e)
        })

# Character Assembly Handlers
@socketio.on('get_part_library')
def handle_get_part_library():
    """Get library of saved colored parts"""
    debug_print("=== Get part library request ===")
    
    try:
        parts = {
            'bodies': get_saved_parts('body'),
            'heads': get_saved_parts('head'),
            'hands': get_saved_parts('hand')
        }
        
        debug_print(f"Part library: {parts}")
        
        emit('part_library_result', {
            'success': True,
            'parts': parts
        })
        
    except Exception as e:
        debug_print(f"Error getting part library: {str(e)}")
        emit('part_library_result', {
            'success': False,
            'error': str(e)
        })

@socketio.on('assemble_character_preview')
def handle_assemble_character_preview(data):
    """Assemble character preview from saved parts"""
    debug_print(f"=== Assemble character preview request: {data} ===")
    
    try:
        # Assemble character using anchor data
        assembled_image = assemble_character_from_parts(data)
        
        if not assembled_image:
            raise Exception("Failed to assemble character")
        
        image_base64 = image_to_base64(assembled_image)
        
        debug_print("Character assembled successfully")
        
        emit('assembly_preview_result', {
            'success': True,
            'image': image_base64,
            'parts': data
        })
        
    except Exception as e:
        debug_print(f"Error assembling character: {str(e)}")
        emit('assembly_preview_result', {
            'success': False,
            'error': str(e)
        })

@socketio.on('export_final_character')
def handle_export_final_character(data):
    """Export final assembled character"""
    debug_print(f"=== Export final character request: {data} ===")
    
    try:
        character_name = data.get('characterName')
        parts = data.get('parts', {})
        
        if not character_name:
            raise ValueError("Character name is required")
        
        # Create character directory
        char_dir = CHARACTERS_DIR / character_name
        char_dir.mkdir(parents=True, exist_ok=True)
        
        # Assemble character
        assembled_image = assemble_character_from_parts(parts)
        if not assembled_image:
            raise Exception("Failed to assemble character")
        
        # Save assembled character
        char_path = char_dir / 'character.png'
        assembled_image.save(char_path)
        
        # Copy individual parts
        parts_used = []
        for part_type, part_file in parts.items():
            if not part_file:
                continue
                
            if part_type == 'body':
                src_path = PARTS_BODIES_DIR / part_file
            elif part_type == 'head':
                src_path = PARTS_HEADS_DIR / part_file
            elif part_type == 'hand':
                src_path = PARTS_HANDS_DIR / part_file
            else:
                continue
            
            if src_path.exists():
                dst_path = char_dir / f"{part_type}_{part_file}"
                shutil.copy2(src_path, dst_path)
                parts_used.append(f"{part_type}_{part_file}")
        
        # Save character metadata
        metadata = {
            'character_name': character_name,
            'parts_used': parts,
            'files': ['character.png'] + parts_used,
            'created': time.strftime('%Y-%m-%d %H:%M:%S'),
            'assembly_order': 'body -> head -> hand'
        }
        
        metadata_path = char_dir / 'character_info.json'
        with open(metadata_path, 'w') as f:
            json.dump(metadata, f, indent=2)
        
        debug_print(f"Final character exported: {character_name}")
        
        emit('final_character_exported', {
            'success': True,
            'characterName': character_name,
            'path': str(char_dir),
            'files': metadata['files']
        })
        
    except Exception as e:
        debug_print(f"Error exporting final character: {str(e)}")
        emit('final_character_exported', {
            'success': False,
            'error': str(e)
        })

if __name__ == '__main__':
    print("\n" + "="*60)
    print("SPRITE CHARACTER BUILDER - REFACTORED WITH DEBUG")
    print("="*60)
    print("WORKFLOW:")
    print("  1. Use anchor_editor.py to set anchors on sprites")
    print("  2. Individual Editor: Apply colors to sprites")
    print("  3. Character Assembly: Combine colored parts")
    print("-"*60)
    print("EXPECTED STRUCTURE:")
    print("  input/templates/")
    print("    bodies/")
    print("      sprite_name/")
    print("        sprite_name.png")
    print("        anchors.json")
    print("    heads/")
    print("      sprite_name/")
    print("        sprite_name.png")
    print("        anchors.json")
    print("    hands/")
    print("      sprite_name/")
    print("        sprite_name.png")
    print("        anchors.json")
    print("-"*60)
    print(f"Working directory: {BASE_DIR}")
    print(f"Debug mode: {DEBUG_MODE}")
    print("="*60)
    print("Starting server on http://localhost:5000")
    print("Debug API: http://localhost:5000/api/debug")
    print("Press Ctrl+C to stop")
    print("="*60 + "\n")
    
    socketio.run(app, debug=True, port=5000)