"""Travelling Salesman Problem for local delivery — WORKFLOW.md, Phase 5.

All solvers work on a distance matrix D (list of lists, metres). Index 0 is the start (shop).
A tour is a list of indices starting and ending at 0, e.g. [0, 3, 1, 2, 0].
"""
from __future__ import annotations

import time
from itertools import permutations

import networkx as nx
import pandas as pd

WEIGHT = "length"


# ---------- distance matrix ----------

def distance_matrix(G: nx.Graph, nodes: list, labels: list | None = None):
    """Shortest road distance between every pair of nodes.

    Returns (DataFrame of distances, dict {(i, j): node path}).
    """
    n = len(nodes)
    D = [[0.0] * n for _ in range(n)]
    paths = {}
    for i, s in enumerate(nodes):
        dist, p = nx.single_source_dijkstra(G, s, weight=WEIGHT)
        for j, t in enumerate(nodes):
            if t not in dist:
                raise ValueError(f"Stop {j} is unreachable from stop {i} on this road network.")
            D[i][j] = dist[t]
            paths[(i, j)] = p[t]
    labels = labels or [str(i) for i in range(n)]
    return pd.DataFrame(D, index=labels, columns=labels), paths


def tour_length(D, tour) -> float:
    return sum(D[a][b] for a, b in zip(tour[:-1], tour[1:]))


# ---------- solvers ----------

def baseline(D) -> list:
    """Stops in the order they were entered."""
    return list(range(len(D))) + [0]


def brute_force(D) -> list:
    """Exact, O(n!). Use for n <= 9."""
    n = len(D)
    if n <= 2:
        return baseline(D)
    best, best_len = None, float("inf")
    for perm in permutations(range(1, n)):
        t = (0, *perm, 0)
        L = tour_length(D, t)
        if L < best_len:
            best, best_len = list(t), L
    return best


def held_karp(D) -> list:
    """Exact dynamic programming, O(n^2 * 2^n). Use for n <= ~16."""
    n = len(D)
    if n <= 2:
        return baseline(D)
    # C[(mask, j)] = (cost, parent): shortest path from 0 visiting set `mask` (over 1..n-1) ending at j
    C = {}
    for j in range(1, n):
        C[(1 << j, j)] = (D[0][j], 0)
    for size in range(2, n):
        for mask in range(1 << n):
            if mask & 1 or bin(mask).count("1") != size:
                continue
            for j in range(1, n):
                if not mask & (1 << j):
                    continue
                prev = mask ^ (1 << j)
                C[(mask, j)] = min(
                    (C[(prev, k)][0] + D[k][j], k) for k in range(1, n) if prev & (1 << k)
                )
    full = (1 << n) - 2
    _, last = min((C[(full, j)][0] + D[j][0], j) for j in range(1, n))
    tour, mask, j = [0], full, last
    while j != 0:
        tour.append(j)
        mask, j = mask ^ (1 << j), C[(mask, j)][1]
    tour.append(0)
    return [0] + tour[1:-1][::-1] + [0]


def nearest_neighbour(D) -> list:
    """Greedy heuristic, O(n^2). Fast, not guaranteed optimal."""
    n = len(D)
    tour, left = [0], set(range(1, n))
    while left:
        nxt = min(left, key=lambda j: D[tour[-1]][j])
        tour.append(nxt)
        left.remove(nxt)
    return tour + [0]


def two_opt(D, tour) -> list:
    """Improve a tour by reversing segments while it gets shorter."""
    best = list(tour)
    improved = True
    while improved:
        improved = False
        for i in range(1, len(best) - 2):
            for k in range(i + 1, len(best) - 1):
                cand = best[:i] + best[i:k + 1][::-1] + best[k + 1:]
                if tour_length(D, cand) < tour_length(D, best) - 1e-9:
                    best, improved = cand, True
    return best


SOLVERS = {
    "Held–Karp (exact)": held_karp,
    "Brute force (exact)": brute_force,
    "Nearest Neighbour (heuristic)": nearest_neighbour,
    "Nearest Neighbour + 2-opt": lambda D: two_opt(D, nearest_neighbour(D)),
}


def solve(D, method: str):
    """Run a solver by name. Returns (tour, length, runtime_s)."""
    if isinstance(D, pd.DataFrame):
        D = D.values.tolist()
    if method == "Brute force (exact)" and len(D) > 10:
        raise ValueError("Brute force is limited to 10 stops (10! orders already).")
    if method == "Held–Karp (exact)" and len(D) > 16:
        raise ValueError("Held–Karp is limited to 16 stops (it grows as 2^n).")
    t0 = time.perf_counter()
    tour = baseline(D) if method == "Baseline (input order)" else SOLVERS[method](D)
    return tour, tour_length(D, tour), time.perf_counter() - t0


def expand_tour(tour, paths) -> list:
    """Turn a stop order into the full list of road nodes driven."""
    nodes = []
    for a, b in zip(tour[:-1], tour[1:]):
        p = paths[(a, b)]
        nodes.extend(p if not nodes else p[1:])
    return nodes
