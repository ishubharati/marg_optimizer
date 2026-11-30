"""Run CPP and TSP on the downloaded data and write standalone simulation pages.

Usage:  python scripts/demo_simulation.py   → outputs/garbage_round_cpp.html, outputs/ambulance_run_tsp.html
"""
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.data_loader import load_graph, to_undirected_graph  # noqa: E402
from src.simulation import build_simulation_html, plan_cpp, plan_tsp  # noqa: E402

out = ROOT / "outputs"
out.mkdir(exist_ok=True)

# --- CPP: the garbage truck covers every street of the Old City ---
G = to_undirected_graph(load_graph("old_city"))
r = plan_cpp(G, next(iter(G.nodes)))
s = r["stats"]
assert s["covered"]
print(f"CPP  network {s['network_m']/1000:.2f} km | optimal {s['route_m']/1000:.2f} km | "
      f"greedy baseline {s['baseline_m']/1000:.2f} km | saved {s['saved_pct']:.1f}% | {s['runtime_ms']:.0f} ms")
(out / "garbage_round_cpp.html").write_text(build_simulation_html(G, r, "Old Jammu City"), encoding="utf-8")

# --- TSP: the ambulance visits 7 stops in Gandhi Nagar ---
G = to_undirected_graph(load_graph("gandhi_nagar"))
nodes = random.Random(1).sample(list(G.nodes), 8)
names = ["Hospital / base"] + [f"Stop {i}" for i in range(1, 8)]
r = plan_tsp(G, nodes, names, "Held–Karp (exact)")
for c in r["compare"]:
    print(f"TSP  {c['name']:32s} {c['m']/1000:.3f} km  {c['ms']:8.2f} ms")
(out / "ambulance_run_tsp.html").write_text(build_simulation_html(G, r, "Gandhi Nagar"), encoding="utf-8")
print("Wrote", out / "garbage_round_cpp.html", "and", out / "ambulance_run_tsp.html")
