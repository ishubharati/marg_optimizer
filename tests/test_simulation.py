import networkx as nx

from src.simulation import build_simulation_html, plan_tsp


def square():
    G = nx.MultiGraph()
    for n, (x, y) in enumerate([(74.850, 32.700), (74.851, 32.700), (74.851, 32.701), (74.850, 32.701)]):
        G.add_node(n, x=x, y=y)
    for u, v in [(0, 1), (1, 2), (2, 3), (3, 0)]:
        G.add_edge(u, v, length=100.0)
    return G


def test_plan_tsp_payload_closes_the_loop():
    r = plan_tsp(square(), [0, 2, 1], ["Base", "A", "B"], "Held–Karp (exact)")
    assert r["route"][0] == r["route"][-1]
    assert r["stats"]["route_m"] == 400.0 and r["stats"]["route_m"] <= r["stats"]["baseline_m"]
    assert [s["base"] for s in r["stops"]] == [True, False, False]
    assert all(s["at_m"] >= 0 for s in r["stops"])


def test_stop_name_cannot_close_the_script():
    G = square()
    html = build_simulation_html(G, plan_tsp(G, [0, 2, 1], ["</script><b>x", "A", "B"], "Held–Karp (exact)"))
    assert "</script><b>x" not in html and html.count("</script>") == html.count("<script")


def test_chosen_solver_runs_once(monkeypatch):
    from src import tsp
    calls, solve = [], tsp.solve
    monkeypatch.setattr(tsp, "solve", lambda D, m: calls.append(m) or solve(D, m))
    r = plan_tsp(square(), [0, 2, 1], ["Base", "A", "B"], "Held–Karp (exact)")
    assert calls.count("Held–Karp (exact)") == 1
    assert [c["name"] for c in r["compare"]] == ["Baseline (input order)", *tsp.SOLVERS]


def test_heuristic_plans_past_the_held_karp_limit():
    G = nx.cycle_graph(18, create_using=nx.MultiGraph)
    for n in G.nodes:
        G.nodes[n].update(x=74.85 + n * 1e-4, y=32.70)
    for u, v, k in G.edges(keys=True):
        G.edges[u, v, k]["length"] = 10.0
    r = plan_tsp(G, list(range(17)), [f"S{i}" for i in range(17)], "Nearest Neighbour (heuristic)")
    assert r["stats"]["route_m"] == 180.0
    assert not any(c["name"].startswith(("Held", "Brute")) for c in r["compare"])
