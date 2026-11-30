"""Runtime vs number of stops for each TSP method (Phase 8 chart).

Usage:  python scripts/benchmark_tsp.py   → writes data/processed/tsp_benchmark.csv and .png
"""
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

from src import tsp  # noqa: E402
from src.config import PROCESSED_DIR  # noqa: E402


def random_matrix(n, seed):
    rnd = random.Random(seed)
    pts = [(rnd.random() * 2000, rnd.random() * 2000) for _ in range(n)]
    return [[((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2) ** 0.5 for b in pts] for a in pts]


rows = []
for n in range(4, 13):
    D = random_matrix(n, n)
    for name in tsp.SOLVERS:
        if name.startswith("Brute") and n > 9:
            continue
        _, L, rt = tsp.solve(D, name)
        rows.append({"stops": n, "method": name, "length": L, "runtime_ms": rt * 1000})
    print(f"n={n} done")

df = pd.DataFrame(rows)
PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
df.to_csv(PROCESSED_DIR / "tsp_benchmark.csv", index=False)
ax = df.pivot(index="stops", columns="method", values="runtime_ms").plot(logy=True, marker="o")
ax.set_ylabel("runtime (ms, log scale)")
ax.set_title("TSP runtime vs number of stops")
plt.tight_layout()
plt.savefig(PROCESSED_DIR / "tsp_benchmark.png", dpi=150)
print(df.pivot(index="stops", columns="method", values="runtime_ms").round(2))
