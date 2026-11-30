"""Route planning payloads and the standalone simulation page.

The Streamlit app and the pages written by scripts/demo_simulation.py render the same
front end (src/ui): the city map on which the vehicle drives the optimized route,
a garbage truck for CPP and an ambulance for TSP. This module turns solver results
into the plain data that front end draws.
"""
from __future__ import annotations

import json
from pathlib import Path

from . import cpp, tsp
from .config import AMBULANCE_SPEED_KMH, TRUCK_SPEED_KMH
from .graph_utils import edges_to_coords, graph_stats, haversine_m, node_latlon, path_to_coords
from .metrics import distance_saved
from .visualize import network_lines

UI = Path(__file__).parent / "ui"
SPEEDS = {"cpp": TRUCK_SPEED_KMH, "tsp": AMBULANCE_SPEED_KMH}


def ui_css() -> str:
    return (UI / "app.css").read_text(encoding="utf-8")


def ui_js() -> str:
    return (UI / "app.js").read_text(encoding="utf-8")


def _pt(p):
    return [round(p[0], 6), round(p[1], 6)]


def _line(pts):
    return [_pt(p) for p in pts]


def map_data(G) -> dict:
    """Streets, intersections (referred to by index) and headline facts for one area."""
    s = graph_stats(G)
    return {
        "network": [_line(l) for l in network_lines(G)],
        "nodes": [_pt(node_latlon(G, n)) for n in G.nodes],
        "facts": {"vertices": s["vertices"], "edges": s["edges"], "length_m": s["total_length_m"], "odd": s["odd_vertices"]},
    }


def _nearest_index_after(coords, point, start):
    best, best_d = start, float("inf")
    for i in range(start, len(coords)):
        d = (coords[i][0] - point[0]) ** 2 + (coords[i][1] - point[1]) ** 2
        if d < best_d:
            best, best_d = i, d
            if d == 0:
                break
    return best


def _with_progress(route, stops):
    """Add at_m: how far along the route (map metres) each stop is reached, in visiting order."""
    cum = [0.0]
    for a, b in zip(route[:-1], route[1:]):
        cum.append(cum[-1] + haversine_m(a, b))
    i, out = 0, []
    for s in stops:
        if s.get("base"):
            out.append({**s, "at_m": 0.0})
            continue
        i = _nearest_index_after(route, (s["lat"], s["lon"]), i)
        out.append({**s, "at_m": cum[i]})
    return out


def plan_cpp(G, depot) -> dict:
    """Optimal and greedy CPP routes from depot, as the payload the front end draws."""
    opt, base = cpp.solve(G, depot, "optimal"), cpp.solve(G, depot, "greedy")
    route = edges_to_coords(G, opt.circuit)
    lat, lon = node_latlon(G, depot)
    m = distance_saved(base.total_length, opt.total_length)
    return {
        "task": "cpp",
        "route": _line(route),
        "stops": _with_progress(route, [{"name": "Depot", "lat": lat, "lon": lon, "label": "D", "base": True}]),
        "repeated": [_line(edges_to_coords(G, [e])) for e in opt.repeated_edges],
        "baseline": None,
        "stats": {
            "route_m": opt.total_length, "baseline_m": base.total_length, "baseline_name": "Greedy pairing",
            "saved_m": m["saved_m"], "saved_pct": m["saved_pct"],
            "network_m": opt.network_length, "repeated_m": opt.extra_length,
            "repeated_count": len(opt.repeated_edges), "odd": len(opt.odd_nodes),
            "runtime_ms": opt.runtime_s * 1000, "baseline_runtime_ms": base.runtime_s * 1000,
            "covered": cpp.covers_all_edges(G, opt),
        },
    }


def plan_tsp(G, nodes: list, names: list, method: str) -> dict:
    """TSP tour over nodes (first = base) with every solver compared. Raises ValueError like tsp.solve."""
    D, paths = tsp.distance_matrix(G, nodes, names)
    tour, length, rt = tsp.solve(D, method)
    btour, blen, _ = tsp.solve(D, "Baseline (input order)")
    compare = [{"name": "Baseline (input order)", "m": blen, "ms": 0.0}]
    for name in tsp.SOLVERS:
        if name == method:  # already solved above
            L, r = length, rt
        elif (name.startswith("Brute") and len(D) > 9) or (name.startswith("Held") and len(D) > 16):
            continue  # over their limits (9! orders is already slow in a live app)
        else:
            _, L, r = tsp.solve(D, name)
        compare.append({"name": name, "m": L, "ms": r * 1000})
    route = path_to_coords(G, tsp.expand_tour(tour, paths))
    stops = []
    for order, i in enumerate(tour[:-1]):
        lat, lon = node_latlon(G, nodes[i])
        stops.append({"name": names[i], "lat": lat, "lon": lon, "label": "H" if i == 0 else str(order), "base": i == 0})
    m = distance_saved(blen, length)
    return {
        "task": "tsp",
        "route": _line(route),
        "stops": _with_progress(route, stops),
        "repeated": [],
        "baseline": _line(path_to_coords(G, tsp.expand_tour(btour, paths))),
        "stats": {
            "route_m": length, "baseline_m": blen, "baseline_name": "Input order",
            "saved_m": m["saved_m"], "saved_pct": m["saved_pct"], "runtime_ms": rt * 1000, "method": method,
        },
        "compare": compare,
        "matrix": {"names": list(names), "km": (D / 1000).round(3).values.tolist()},
    }


_PAGE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>__TITLE__</title>
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Overpass:wght@400;500;600&display=swap">
<style>html,body{margin:0;height:100%}
__CSS__</style></head>
<body><div id="root"></div>
<script type="module">
__JS__
mount({parentElement: document.getElementById("root"), data: __DATA__});
</script></body></html>"""


def build_simulation_html(G, result: dict, area_label: str = "") -> str:
    """A standalone page that plays one planned route (no Python needed to view it)."""
    data = {"static": True, "task": result["task"], "area": "area", "ready": True, "speeds": SPEEDS,
            "areas": [{"key": "area", "label": area_label}], "result": {**result, "id": 1}, **map_data(G)}
    payload = json.dumps(data).replace("</", "<\\/")  # a "</script>" in a stop name can't end the script
    title = "Garbage round" if result["task"] == "cpp" else "Ambulance run"
    return (_PAGE.replace("__TITLE__", f"{title}, {area_label}" if area_label else title)
            .replace("__CSS__", ui_css()).replace("__JS__", ui_js()).replace("__DATA__", payload))
