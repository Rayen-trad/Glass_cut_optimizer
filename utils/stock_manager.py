# utils/stock_manager.py
import sqlite3
import json
import numpy as np
from scipy.ndimage import label
from utils.database import get_connection

# --- STOCK MANAGEMENT ---

def load_stock():
    """
    Load all stock items with optional shape data.
    Returns list of dicts with 'shape_data' parsed if available.
    """
    conn = get_connection()
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute("SELECT id, width, height, material, type, shape FROM stock ORDER BY width * height DESC")
    rows = cursor.fetchall()
    conn.close()

    stock = []
    for row in rows:
        item = dict(row)
        if item['shape']:
            try:
                item['shape_data'] = json.loads(item['shape'])
            except (json.JSONDecodeError, TypeError):
                item['shape_data'] = None
        else:
            item['shape_data'] = None
        stock.append(item)
    return stock

def add_stock(width, height, material, type_, source, shape=None):
    """
    Add a stock piece (can be regular or irregular)
    shape: JSON string of geometry (optional)
    """
    import random
    stock_id = f"S{random.randint(1000, 9999)}"
    conn = get_connection()
    try:
        conn.execute(
            "INSERT INTO stock (id, width, height, material, type, source, shape) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (stock_id, width, height, material, type_, source, shape)
        )
        conn.commit()
        print(f"✅ Added {width}x{height} {material} as {stock_id}")
    except Exception as e:
        print(f"❌ DB Error: {e}")
    finally:
        conn.close()

def save_offcut(width, height, material, source, shape=None):
    """
    Save an offcut, with optional shape data.
    If shape is provided, it's an irregular offcut.
    """
    min_size = 300  # Minimum dimension in mm
    if width < min_size or height < min_size:
        return  # Too small to save
    add_stock(width, height, material, "offcut", f"from_{source}", shape)

# --- OFFCUT DETECTION ---

def extract_offcuts_from_bin(bin, material, sheet_id):
    """
    Extract usable offcuts as rectangles:
    - Right strip (vertical leftover)
    - Top strip (horizontal leftover)
    Returns list of (width, height, description)
    """
    # Find how much space is used
    used_width = 0
    used_height = 0
    for rect in bin:
        used_width = max(used_width, rect.x + rect.width)
        used_height = max(used_height, rect.y + rect.height)

    offcuts = []
    bin_width, bin_height = bin.width, bin.height
    min_size = 300  # Minimum dimension to save

    # 1. Right Strip: unused vertical strip on the right
    right_width = bin_width - used_width
    if right_width >= min_size and bin_height >= min_size:
        offcuts.append((right_width, bin_height, f"right_{sheet_id}"))

    # 2. Top Strip: unused horizontal strip on top
    top_height = bin_height - used_height
    if top_height >= min_size and used_width >= min_size:
        offcuts.append((used_width, top_height, f"top_{sheet_id}"))

    return offcuts  # List of (w, h, src) tuples

    """
    Detect all unused regions after packing using grid analysis.
    Returns list of (width, height, src) tuples — but from true connected regions.
    """
    import numpy as np
    from scipy.ndimage import label

    grid_size = 10  # 10mm grid resolution
    bin_width, bin_height = bin.width, bin.height
    grid = np.zeros((bin_height // grid_size, bin_width // grid_size), dtype=bool)

    # Mark used areas
    for rect in bin:
        x_start = rect.x // grid_size
        y_start = rect.y // grid_size
        x_end = (rect.x + rect.width) // grid_size
        y_end = (rect.y + rect.height) // grid_size
        grid[y_start:y_end, x_start:x_end] = True

    # Find connected unused regions
    labeled_array, num_features = label(~grid)

    offcuts = []
    for label_id in range(1, num_features + 1):
        region = np.argwhere(labeled_array == label_id)
        if len(region) == 0:
            continue

        min_y, min_x = region.min(axis=0)
        max_y, max_x = region.max(axis=0)
        width = (max_x + 1 - min_x) * grid_size
        height = (max_y + 1 - min_y) * grid_size

        # Only save if large enough
        if width >= 300 and height >= 300:
            description = f"region_{label_id}_from_{sheet_id}"
            offcuts.append((int(width), int(height), description))

    return offcuts  # ← List of (w, h, src) tuples

# --- ADVANCED: For Future Use (Irregular Shapes) ---

def extract_offcuts_from_bin_advanced(bin, material, sheet_id):
    """
    Advanced version: Detect true irregular shapes using grid analysis.
    Returns list of dicts with full geometry.
    Use this when you're ready to fully support irregular offcuts.
    """
    grid_size = 10  # 10mm resolution
    bin_width, bin_height = bin.width, bin.height
    grid = np.zeros((bin_height // grid_size, bin_width // grid_size), dtype=bool)

    # Mark used areas
    for rect in bin:
        x_start = rect.x // grid_size
        y_start = rect.y // grid_size
        x_end = (rect.x + rect.width) // grid_size
        y_end = (rect.y + rect.height) // grid_size
        grid[y_start:y_end, x_start:x_end] = True

    # Find connected unused regions
    labeled_array, num_features = label(~grid)

    offcuts = []
    for label_id in range(1, num_features + 1):
        region = np.argwhere(labeled_array == label_id)
        if len(region) == 0:
            continue

        min_y, min_x = region.min(axis=0)
        max_y, max_x = region.max(axis=0)
        width = (max_x + 1 - min_x) * grid_size
        height = (max_y + 1 - min_y) * grid_size

        if width >= 300 and height >= 300:
            bounding_box = {
                "width": int(width),
                "height": int(height),
                "x": int(min_x * grid_size),
                "y": int(min_y * grid_size)
            }
            points = (region[:, ::-1] * grid_size).tolist()  # (x, y)
            shape_data = {
                "type": "polygon",
                "source_sheet": sheet_id,
                "bounding_box": bounding_box,
                "points": points
            }

            offcuts.append({
                "width": bounding_box["width"],
                "height": bounding_box["height"],
                "material": material,
                "source": f"from_{sheet_id}",
                "shape": json.dumps(shape_data)
            })

    return offcuts