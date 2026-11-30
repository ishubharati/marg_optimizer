import networkx as nx
import pytest

from src import cpp


def multigraph(edges):
    G = nx.MultiGraph()
    for u, v, w in edges:
        G.add_edge(u, v, length=w)
    return G


def test_square_with_diagonal():
    # Square A-B-C-D (sides 1) + diagonal A-C (1.5): A and C are odd.
    G = multigraph([("A", "B", 1), ("B", "C", 1), ("C", "D", 1), ("D", "A", 1), ("A", "C", 1.5)])
    res = cpp.solve(G, "A")
    assert sorted(res.odd_nodes) == ["A", "C"]
    # Cheapest A–C connection is the diagonal itself (1.5 < 2), so route = 5.5 + 1.5.
    assert res.total_length == pytest.approx(7.0)
    assert cpp.covers_all_edges(G, res)
    assert res.circuit[0][0] == "A" and res.circuit[-1][1] == "A"


def test_already_eulerian_needs_no_repeats():
    G = multigraph([(0, 1, 2), (1, 2, 3), (2, 0, 4)])
    res = cpp.solve(G, 0)
    assert res.repeated_edges == []
    assert res.total_length == pytest.approx(9)


def test_optimal_never_worse_than_greedy():
    G = nx.MultiGraph(nx.grid_2d_graph(4, 5))
    for i, (u, v, k) in enumerate(G.edges(keys=True)):
        G[u][v][k]["length"] = 10 + (i * 7) % 13
    opt, base = cpp.solve(G, (0, 0)), cpp.solve(G, (0, 0), "greedy")
    assert cpp.covers_all_edges(G, opt) and cpp.covers_all_edges(G, base)
    assert opt.total_length <= base.total_length + 1e-9
    # Route length = network length + duplicated path lengths.
    assert opt.total_length == pytest.approx(
        opt.network_length + sum(G[u][v][k]["length"] for u, v, k in opt.repeated_edges)
    )


def test_disconnected_graph_rejected():
    G = multigraph([(0, 1, 1), (2, 3, 1)])
    with pytest.raises(ValueError):
        cpp.solve(G, 0)
