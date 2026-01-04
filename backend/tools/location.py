"""
Location tools - GPS-based reminders and coordinate lookup.
"""

import datetime
import json
import math
import requests

from config import NOMINATIM_USER_AGENT
from database.connection import get_db_connection
from utils.logger import tools_logger as logger
from core.decorators import tool


# ============================================================
# HELPER FUNCTIONS (Private, not registered as tools)
# ============================================================

def _haversine_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """
    Calculate the great-circle distance between two points on Earth using Haversine formula.
    Returns distance in kilometers.
    """
    R = 6371  # Earth's radius in kilometers
    
    lat1_rad = math.radians(lat1)
    lat2_rad = math.radians(lat2)
    delta_lat = math.radians(lat2 - lat1)
    delta_lon = math.radians(lon2 - lon1)
    
    a = math.sin(delta_lat / 2) ** 2 + \
        math.cos(lat1_rad) * math.cos(lat2_rad) * math.sin(delta_lon / 2) ** 2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    
    return R * c


def _get_saved_place(name: str) -> dict | None:
    """Check if we have a saved place with this name."""
    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT latitude, longitude, display_name FROM saved_places WHERE LOWER(name) = LOWER(?) ORDER BY usage_count DESC LIMIT 1",
                (name.strip(),)
            )
            row = cursor.fetchone()
            if row:
                return {"latitude": row[0], "longitude": row[1], "display_name": row[2]}
    except Exception as e:
        logger.error(f"Error checking saved places: {e}")
    return None


def _save_place(name: str, latitude: float, longitude: float, display_name: str = None):
    """Save or update a place in the cache."""
    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            now = datetime.datetime.now()
            
            # Check if exists
            cursor.execute("SELECT id, usage_count FROM saved_places WHERE LOWER(name) = LOWER(?)", (name.strip(),))
            existing = cursor.fetchone()
            
            if existing:
                # Update usage count
                cursor.execute(
                    "UPDATE saved_places SET usage_count = ?, last_used_at = ? WHERE id = ?",
                    (existing[1] + 1, now, existing[0])
                )
            else:
                # Insert new
                cursor.execute(
                    "INSERT INTO saved_places (name, display_name, latitude, longitude, last_used_at) VALUES (?, ?, ?, ?, ?)",
                    (name.strip(), display_name, latitude, longitude, now)
                )
            conn.commit()
            logger.info(f"Saved place cached: '{name}' at ({latitude}, {longitude})")
    except Exception as e:
        logger.error(f"Error saving place: {e}")


# ============================================================
# TOOL FUNCTIONS
# ============================================================

@tool(name="add_location_reminder")
def add_location_reminder(task: str, latitude: float, longitude: float) -> str:
    """
    Store a reminder that triggers at a specific location.
    - task: The full description of the task (e.g. 'get milk').
    - latitude: The latitude of the location.
    - longitude: The longitude of the location.
    Returns a confirmation message.
    """
    sql = "INSERT INTO location_reminders (task, latitude, longitude, created_at) VALUES (?, ?, ?, ?)"
    timestamp = datetime.datetime.now()

    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(sql, (task, latitude, longitude, timestamp))
            conn.commit()
        return f"Reminder saved: '{task}' at location ({latitude}, {longitude})."
    except Exception as e:
        logger.error(f"Database error adding location reminder: {e}")
        return f"Error adding location reminder: {e}"


@tool(name="lookup_coordinates")
def lookup_coordinates(
    location_query: str,
    current_lat: float = None,
    current_lon: float = None,
    home_lat: float = None,
    home_lon: float = None
) -> str:
    """
    Find GPS coordinates with smart disambiguation.
    Uses proximity to current/home location to pick the best match.
    
    - location_query: The search string (e.g., "Walmart", "CVS near downtown").
    - current_lat, current_lon: User's current GPS location (optional, highest priority for proximity).
    - home_lat, home_lon: User's home location (optional, fallback for proximity).
    
    Returns a JSON string with latitude and longitude of the best match.
    """
    if not location_query or not location_query.strip():
        return "Error: Empty location query."
    
    query_clean = location_query.strip()
    logger.info(f"Looking up coordinates for: {query_clean}")
    
    # Determine reference location for proximity (prefer current, fall back to home)
    ref_lat = current_lat if current_lat is not None else home_lat
    ref_lon = current_lon if current_lon is not None else home_lon
    
    # 1. Check saved places cache first (only for simple place names)
    simple_name = query_clean.split(" near ")[0].split(",")[0].strip()
    saved = _get_saved_place(simple_name)
    if saved:
        logger.info(f"Found cached location for '{simple_name}': {saved}")
        _save_place(simple_name, saved["latitude"], saved["longitude"], saved.get("display_name"))
        return json.dumps({"latitude": saved["latitude"], "longitude": saved["longitude"]})
    
    # 2. Query Nominatim with limit=5 to get multiple candidates
    url = "https://nominatim.openstreetmap.org/search"
    params = {'q': query_clean, 'format': 'json', 'limit': 5, 'addressdetails': 1}
    headers = {'User-Agent': NOMINATIM_USER_AGENT}
    
    try:
        response = requests.get(url, params=params, headers=headers, timeout=10)
        response.raise_for_status()
        candidates = response.json()
        
        if not candidates:
            return "Error: Location not found."
        
        # 3. If we have a reference location, score by proximity
        if ref_lat is not None and ref_lon is not None:
            for candidate in candidates:
                cand_lat = float(candidate['lat'])
                cand_lon = float(candidate['lon'])
                candidate['_distance'] = _haversine_distance(ref_lat, ref_lon, cand_lat, cand_lon)
            
            # Sort by distance (closest first)
            candidates.sort(key=lambda x: x['_distance'])
            best = candidates[0]
            logger.info(f"Selected closest location: {best.get('display_name', 'Unknown')} ({best['_distance']:.1f} km away)")
        else:
            # No reference location, use first result (Nominatim's default ranking)
            best = candidates[0]
            logger.info(f"No reference location, using first result: {best.get('display_name', 'Unknown')}")
        
        lat = float(best['lat'])
        lon = float(best['lon'])
        display_name = best.get('display_name', '')
        
        # 4. Cache this location for future use
        _save_place(simple_name, lat, lon, display_name)
        
        return json.dumps({"latitude": lat, "longitude": lon})
        
    except requests.exceptions.RequestException as e:
        return f"Error: Could not connect to location service: {e}"
    except (KeyError, ValueError) as e:
        return f"Error: Unexpected response from location service: {e}"
