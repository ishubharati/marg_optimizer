"""Download, clean, save and load road networks (WORKFLOW.md, Phases 2–3)."""
from __future__ import annotations

import networkx as nx

from .config import (CONSOLIDATE_TOLERANCE_M, LOCALITIES, NETWORK_TYPE, OVERPASS_URLS,
                     PROCESSED_DIR, RAW_DIR)


def graph_path(key: str, processed: bool = True):
    folder = PROCESSED_DIR if processed else RAW_DIR
    return folder / f"{key}.graphml"


def download_locality(key: str, network_type: str = NETWORK_TYPE, tolerance: float = CONSOLIDATE_TOLERANCE_M):
    """Download a locality from OpenStreetMap, clean it and save raw + processed graphs."""
    import osmnx as ox

    bbox = LOCALITIES[key]["bbox"]
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

    G, errors = None, []
    ox.settings.requests_timeout = 60
    for url in OVERPASS_URLS:
        ox.settings.overpass_url = url
        try:
            G = ox.graph_from_bbox(bbox, network_type=network_type, simplify=True, retain_all=False)
            break
        except Exception as e:  # server down / unreachable → try the next mirror
            errors.append(f"{url}: {type(e).__name__}")
    if G is None:
        raise ConnectionError("All Overpass servers failed:\n  " + "\n  ".join(errors))
    ox.save_graphml(G, graph_path(key, processed=False))

    # Merge clustered intersection nodes (needs a projected graph, metres).
    Gp = ox.project_graph(G)
    Gc = ox.consolidate_intersections(Gp, tolerance=tolerance, rebuild_graph=True, dead_ends=True)
    Gc = ox.project_graph(Gc, to_latlong=True)
    Gc = ox.truncate.largest_component(Gc, strongly=False)
    ox.save_graphml(Gc, graph_path(key, processed=True))
    return Gc


def load_graph(key: str) -> nx.MultiDiGraph:
    """Load the processed graph for a locality (run scripts/download_data.py first)."""
    import osmnx as ox

    path = graph_path(key)
    if not path.exists():
        raise FileNotFoundError(
            f"{path} not found. Run:  python scripts/download_data.py {key}"
        )
    return ox.load_graphml(path)


def to_undirected_graph(G: nx.MultiDiGraph) -> nx.MultiGraph:
    """Undirected version for CPP. One-way restrictions are ignored (documented limitation)."""
    import osmnx as ox

    return ox.convert.to_undirected(G)
