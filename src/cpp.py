"""Chinese Postman Problem (undirected) for garbage collection — WORKFLOW.md, Phase 4.

Steps:
  1. find odd-degree vertices
  2. shortest-path distance between every pair of odd vertices
  3. minimum-weight perfect matching on those vertices
  4. duplicate the matched shortest paths (graph becomes Eulerian)
  5. Euler circuit from the depot
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from itertools import combinations

import networkx as nx

WEIGHT = "length"


@dataclass
class CPPResult:
    method: str
    circuit: list                      # [(u, v, key), ...] in driving order
    total_length: float                # length of the closed route
    network_length: float              # sum of all required edges
    odd_nodes: list
    pairs: list                        # matched odd-vertex pairs
    repeated_edges: list = field(default_factory=list)  # [(u, v, key)] driven more than once
    runtime_s: float = 0.0

    @property
    def extra_length(self) -> float:
        return self.total_length - self.network_length


def _check(G: nx.Graph):
    if G.is_directed():
        raise ValueError("CPP solver expects an undirected graph (use data_loader.to_undirected_graph).")
    if G.number_of_edges() == 0:
        raise ValueError("Graph has no edges.")
    if not nx.is_connected(G):
        raise ValueError("Graph must be connected; keep only its largest component.")


def odd_degree_nodes(G: nx.Graph) -> list:
    return [n for n, d in G.degree() if d % 2 == 1]


def _odd_pair_paths(G, odd):
    """Shortest distances and paths between every pair of odd vertices."""
    dist, paths = {}, {}
    for s in odd:
        d, p = nx.single_source_dijkstra(G, s, weight=WEIGHT)
        dist[s], paths[s] = d, p
    return dist, paths


def optimal_pairs(odd, dist) -> list:
    """Minimum-weight perfect matching of odd vertices."""
    K = nx.Graph()
    for a, b in combinations(odd, 2):
        K.add_edge(a, b, weight=dist[a][b])
    return [tuple(p) for p in nx.min_weight_matching(K, weight="weight")]


def greedy_pairs(odd, dist) -> list:
    """Baseline: pair each odd vertex with its nearest still-unpaired one (feasible, not optimal)."""
    left = list(odd)
    pairs = []
    while left:
        a = left.pop(0)
        b = min(left, key=lambda x: dist[a][x])
        left.remove(b)
        pairs.append((a, b))
    return pairs


def _cheapest_key(G, u, v):
    return min(G[u][v], key=lambda k: G[u][v][k].get(WEIGHT, 0))


def _augment(G, pairs, paths) -> nx.MultiGraph:
    H = nx.MultiGraph(G)
    for a, b in pairs:
        p = paths[a][b]
        for u, v in zip(p[:-1], p[1:]):
            k = _cheapest_key(G, u, v)
            data = dict(G[u][v][k])
            data["augmented"] = True
            data["original_key"] = k
            H.add_edge(u, v, **data)
    return H


def solve(G: nx.MultiGraph, depot=None, method: str = "optimal") -> CPPResult:
    """Solve CPP. method='optimal' (min-weight matching) or 'greedy' (baseline)."""
    _check(G)
    t0 = time.perf_counter()
    if depot is None:
        depot = next(iter(G.nodes))
    odd = odd_degree_nodes(G)
    dist, paths = _odd_pair_paths(G, odd) if odd else ({}, {})
    pairs = (optimal_pairs if method == "optimal" else greedy_pairs)(odd, dist) if odd else []
    H = _augment(G, pairs, paths)

    circuit, repeated = [], []
    for u, v, k in nx.eulerian_circuit(H, source=depot, keys=True):
        data = H[u][v][k]
        key = data.get("original_key", k)
        circuit.append((u, v, key))
        if data.get("augmented"):
            repeated.append((u, v, key))
    runtime = time.perf_counter() - t0

    network_length = sum(d.get(WEIGHT, 0) for *_, d in G.edges(data=True))
    total = sum(H[u][v][k].get(WEIGHT, 0) for u, v, k in H.edges(keys=True))
    return CPPResult(method, circuit, total, network_length, odd, pairs, repeated, runtime)


def covers_all_edges(G: nx.MultiGraph, result: CPPResult) -> bool:
    """Every required edge appears in the circuit at least once and the route is closed."""
    seen = {(min(u, v, key=str), max(u, v, key=str), k) for u, v, k in result.circuit}
    need = {(min(u, v, key=str), max(u, v, key=str), k) for u, v, k in G.edges(keys=True)}
    closed = result.circuit[0][0] == result.circuit[-1][1]
    return need <= seen and closed
