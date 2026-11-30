"""Download and clean road networks for the study areas.

Usage:
    python scripts/download_data.py            # all localities
    python scripts/download_data.py old_city   # one locality
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.config import LOCALITIES  # noqa: E402
from src.data_loader import download_locality, to_undirected_graph  # noqa: E402
from src.graph_utils import graph_stats  # noqa: E402

keys = sys.argv[1:] or list(LOCALITIES)
for key in keys:
    print(f"Downloading {LOCALITIES[key]['label']} …")
    G = download_locality(key)
    s = graph_stats(to_undirected_graph(G))
    print(f"  {s['vertices']} vertices, {s['edges']} edges, {s['total_length_m']/1000:.2f} km, "
          f"{s['odd_vertices']} odd-degree, connected={s['connected']}")
