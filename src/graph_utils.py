"""Graph statistics and conversion of routes into map coordinates."""
from __future__ import annotations

import math

import networkx as nx


def graph_stats(G: nx.Graph) -> dict:
    """Numbers for the report: |V|, |E|, total length, odd-degree vertices."""
    degrees = dict(G.degree())
    odd = [n for n, d in degrees.items() if d % 2 == 1]
    return {
        "vertices": G.number_of_nodes(),
        "edges": G.number_of_edges(),
        "total_length_m": sum(d.get("length", 0) for *_, d in G.edges(data=True)),
        "odd_vertices": len(odd),
        "connected": nx.is_connected(G) if not G.is_directed() else nx.is_weakly_connected(G),
    }


def node_latlon(G: nx.Graph, n) -> tuple[float, float]:
    return float(G.nodes[n]["y"]), float(G.nodes[n]["x"])


def _sq(a, b):
    return (a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2


def edge_coords(G: nx.Graph, u, v, key=None) -> list[tuple[float, float]]:
    """(lat, lon) points along edge u→v, following the road geometry when present."""
    if G.is_multigraph():
        data = G.get_edge_data(u, v, key) if key is not None else min(
            G.get_edge_data(u, v).values(), key=lambda d: d.get("length", 0)
        )
    else:
        data = G.get_edge_data(u, v)
    start, end = node_latlon(G, u), node_latlon(G, v)
    geom = data.get("geometry") if data else None
    if geom is None:
        return [start, end]
    pts = [(lat, lon) for lon, lat in geom.coords]
    # Undirected edges may store geometry in the opposite direction.
    if _sq(pts[0], start) > _sq(pts[-1], start):
        pts.reverse()
    return pts


def edges_to_coords(G: nx.Graph, edges) -> list[tuple[float, float]]:
    """Coordinates for a sequence of (u, v) or (u, v, key) edges, joined into one line."""
    coords: list[tuple[float, float]] = []
    for e in edges:
        pts = edge_coords(G, *e)
        coords.extend(pts if not coords else pts[1:])
    return coords


def path_to_coords(G: nx.Graph, nodes: list) -> list[tuple[float, float]]:
    """Coordinates for a node path, using the shortest parallel edge between each pair."""
    return edges_to_coords(G, list(zip(nodes[:-1], nodes[1:])))


def haversine_m(a: tuple[float, float], b: tuple[float, float]) -> float:
    r = 6371000.0
    la1, lo1, la2, lo2 = map(math.radians, (*a, *b))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 2 * r * math.asin(math.sqrt(h))
