"""Study areas and project-wide settings.

Bounding boxes are (west, south, east, north) in degrees, the order OSMnx 2.x expects.
Adjust them after checking map coverage (WORKFLOW.md, Phase 2).
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "data" / "raw"
PROCESSED_DIR = ROOT / "data" / "processed"

LOCALITIES = {
    "old_city": {
        "label": "Old Jammu City (Raghunath Bazaar / City Chowk / Purani Mandi)",
        "bbox": (74.8600, 32.7255, 74.8690, 32.7330),
        "module": "cpp",
    },
    "gandhi_nagar": {
        "label": "Gandhi Nagar",
        "bbox": (74.8530, 32.7040, 74.8640, 32.7130),
        "module": "tsp",
    },
    # Boxes below are ~1 km around each place's OpenStreetMap (Nominatim) location; the University
    # box covers the campus plus ~400 m.
    "talab_tillo": {
        "label": "Talab Tillo",
        "bbox": (74.8243, 32.7335, 74.8353, 32.7425),
        "module": "cpp",
    },
    "janipur": {
        "label": "Janipur",
        "bbox": (74.8465, 32.7530, 74.8575, 32.7620),
        "module": "cpp",
    },
    "sarwal": {
        "label": "Sarwal",
        "bbox": (74.8480, 32.7425, 74.8590, 32.7515),
        "module": "cpp",
    },
    "university": {
        "label": "University of Jammu (campus and surroundings)",
        "bbox": (74.8610, 32.7110, 74.8780, 32.7260),
        "module": "tsp",
    },
}

# Network type passed to OSMnx. "drive_service" keeps highway=service lanes (campus roads, colony
# back lanes) that "drive" drops; parking aisles, driveways and private roads stay out.
NETWORK_TYPE = "drive_service"

# Overpass (OpenStreetMap query) servers, tried in order if one is down or unreachable.
OVERPASS_URLS = [
    "https://overpass-api.de/api",
    "https://maps.mail.ru/osm/tools/overpass/api",
    "https://overpass.kumi.systems/api",
]

# Merge intersection nodes closer than this (metres) to get a cleaner graph.
CONSOLIDATE_TOLERANCE_M = 15

# Simulation defaults: the garbage truck (CPP) crawls while collecting, the ambulance (TSP) drives.
AMBULANCE_SPEED_KMH = 30
TRUCK_SPEED_KMH = 15
