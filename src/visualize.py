"""Street lines of a road network, for drawing it on a map."""
from __future__ import annotations

from .graph_utils import edge_coords


def network_lines(G) -> list[list[tuple[float, float]]]:
    keys = G.is_multigraph()
    edges = G.edges(keys=True) if keys else G.edges()
    return [edge_coords(G, *e) for e in edges]
