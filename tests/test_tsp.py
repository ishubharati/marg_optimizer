import random

import networkx as nx
import pytest

from src import tsp


def rand_matrix(n, seed):
    r = random.Random(seed)
    pts = [(r.random(), r.random()) for _ in range(n)]
    return [[((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2) ** 0.5 for b in pts] for a in pts]


def valid(tour, n):
    return tour[0] == 0 and tour[-1] == 0 and sorted(tour[:-1]) == list(range(n))


@pytest.mark.parametrize("seed", range(8))
def test_held_karp_matches_brute_force(seed):
    D = rand_matrix(7, seed)
    bf, hk = tsp.brute_force(D), tsp.held_karp(D)
    assert valid(bf, 7) and valid(hk, 7)
    assert tsp.tour_length(D, hk) == pytest.approx(tsp.tour_length(D, bf))


@pytest.mark.parametrize("seed", range(5))
def test_heuristics_valid_and_not_better_than_optimal(seed):
    D = rand_matrix(9, seed)
    opt = tsp.tour_length(D, tsp.held_karp(D))
    nn = tsp.nearest_neighbour(D)
    imp = tsp.two_opt(D, nn)
    assert valid(nn, 9) and valid(imp, 9)
    assert tsp.tour_length(D, nn) >= opt - 1e-9
    assert opt - 1e-9 <= tsp.tour_length(D, imp) <= tsp.tour_length(D, nn) + 1e-9


@pytest.mark.parametrize("method, n", [("Brute force (exact)", 11), ("Held–Karp (exact)", 17)])
def test_solve_rejects_too_many_stops(method, n):
    with pytest.raises(ValueError):
        tsp.solve(rand_matrix(n, 0), method)


def test_distance_matrix_and_expand_on_road_graph():
    G = nx.MultiDiGraph()
    for u, v, w in [(0, 1, 1), (1, 2, 1), (2, 3, 1), (3, 0, 1)]:
        G.add_edge(u, v, length=w)
        G.add_edge(v, u, length=w)
    D, paths = tsp.distance_matrix(G, [0, 2, 3])
    assert D.iloc[0, 1] == 2 and D.iloc[0, 2] == 1
    tour, L, _ = tsp.solve(D, "Held–Karp (exact)")
    assert L == pytest.approx(4)
    nodes = tsp.expand_tour(tour, paths)
    assert nodes[0] == nodes[-1] == 0
