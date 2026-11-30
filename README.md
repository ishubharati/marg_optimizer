<div align="center">

# Jammu Smart Route Optimizer

**Graph algorithms on real Jammu roads: a garbage truck that covers every street, and an ambulance that reaches every stop, each by the shortest closed route.**

![Python](https://img.shields.io/badge/python-3.10%2B-3776AB?logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-app-FF4B4B?logo=streamlit&logoColor=white)
![NetworkX](https://img.shields.io/badge/NetworkX-graphs-2F5D8A)
![OpenStreetMap](https://img.shields.io/badge/data-OpenStreetMap-7EBC6F?logo=openstreetmap&logoColor=white)
![Tests](https://img.shields.io/badge/tests-24%20passing-1B8A5A)
![License](https://img.shields.io/badge/license-MIT-lightgrey)

<img src="docs/images/garbage_round_cpp.png" alt="Garbage truck covering every street of Old Jammu City" width="100%">

</div>

---

## Overview

Two classic routing problems, solved on road networks downloaded from OpenStreetMap and played back as an
animated simulation on the real city map.

| Module | Real-world task | Mathematical model | Algorithm |
|---|---|---|---|
| **1 · Garbage round** | Drive down **every street** at least once and return to the depot | Chinese Postman Problem (CPP) | Odd-degree vertices → minimum-weight perfect matching → Euler circuit |
| **2 · Ambulance run** | Visit **every stop** once and return to the hospital | Travelling Salesman Problem (TSP) | Held–Karp DP, brute force, nearest neighbour, 2-opt |

Every optimized route is compared against a fair baseline on the same network with the same start and end,
so the reported savings are real.

## Features

- **Real road data** for six Jammu localities, cleaned with OSMnx (largest connected component, merged intersections) and shipped with the repo, so the app runs offline.
- **Exact CPP solver** for undirected networks, plus a greedy-pairing baseline.
- **Four TSP solvers** (two exact, two heuristic) with a side-by-side distance and runtime comparison.
- **Interactive simulation**: pick a depot or stops on the map, run a solver, and watch the vehicle drive the route with a live distance and time readout, adjustable speed and playback rate.
- **Standalone HTML pages** of both simulations that open in any browser, no Python needed.
- **Unit tests** on small hand-solved graphs that check optimality, full coverage and closed tours.

## Results

Measured on the bundled data with `python scripts/demo_simulation.py`.

**CPP: Old Jammu City** (52 odd-degree intersections)

| Route | Length |
|---|---|
| Streets to collect (each driven once) | 11.32 km |
| Greedy pairing baseline | 18.16 km |
| **Optimal CPP route** | **15.90 km** (12.5 % shorter) |

**TSP: Gandhi Nagar** (hospital + 7 stops)

| Method | Length | Runtime |
|---|---|---|
| Baseline (input order) | 4.64 km | – |
| Nearest Neighbour | 4.15 km | 0.05 ms |
| Nearest Neighbour + 2-opt | 3.62 km | 0.60 ms |
| Brute force (exact) | 3.62 km | 12.8 ms |
| **Held–Karp (exact)** | **3.62 km** (21.9 % shorter) | 2.2 ms |

<img src="docs/images/ambulance_run_tsp.png" alt="Ambulance visiting seven stops in Gandhi Nagar" width="100%">

## How it works

```
OpenStreetMap ─► OSMnx download ─► clean & consolidate ─► weighted graph (.graphml)
                                                                │
                        ┌───────────────────────────────────────┴──────────────────────────┐
                        ▼                                                                  ▼
          CPP · garbage round                                               TSP · ambulance run
  find odd-degree vertices                                       snap stops to nearest intersections
  shortest paths between them (Dijkstra)                         all-pairs road distance matrix
  minimum-weight perfect matching                                Held–Karp / brute force / NN / 2-opt
  duplicate matched paths → Euler circuit                        expand stop order into road path
                        └───────────────────────────────────────┬──────────────────────────┘
                                                                ▼
                                   metrics (distance saved, % saved, runtime)
                                                                ▼
                                Streamlit app · animated vehicle on the city map
```

**Chinese Postman.** A closed walk can use every edge exactly once only when every vertex has even degree.
The solver finds the odd-degree vertices, computes shortest road distances between them, and picks the
minimum-weight perfect matching. Driving each matched path twice makes the graph Eulerian, and the Euler
circuit from the depot is the optimal route. Its length equals the network length plus the matched paths.

**Travelling Salesman.** Stops are snapped to the nearest intersection and a matrix of shortest road
distances is built. Held–Karp solves it exactly in O(n²·2ⁿ); brute force (O(n!)) cross-checks it on small
instances; nearest neighbour and 2-opt show how close a fast heuristic gets.

The full design, phase by phase, is in [WORKFLOW.md](WORKFLOW.md).

## Getting started

**Requirements:** Python 3.10 or newer.

```bash
git clone https://github.com/ishubharati/marg_optimizer.git
cd https://github.com/ishubharati/marg_optimizer
python -m venv .venv
# Windows: .venv\Scripts\activate    macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
```

Launch the app:

```bash
python -m streamlit run app.py
```

Then open http://localhost:8501, choose **Garbage round** or **Ambulance run**, pick a locality, set the
depot or click the map to add stops, and press **Plan the round** / **Plan the run**.

### Other commands

| Command | What it does |
|---|---|
| `python -m pytest -q tests` | Run the test suite |
| `python scripts/demo_simulation.py` | Solve both modules and write standalone pages to `outputs/` |
| `python scripts/benchmark_tsp.py` | Runtime vs number of stops for each TSP solver (CSV + chart in `data/processed/`) |
| `python scripts/download_data.py [locality]` | Re-download and clean road networks from OpenStreetMap |

### Custom stops

Put a `data/processed/stops_<locality>.csv` with `name,lat,lon` columns to use named places instead of
random intersections. The first row is the base (hospital or depot).

### Adding a locality

Add an entry to `LOCALITIES` in [`src/config.py`](src/config.py) with a bounding box
`(west, south, east, north)` and the module it suits, then run `python scripts/download_data.py <key>`.

## Study areas

| Key | Locality | Default module |
|---|---|---|
| `old_city` | Old Jammu City (Raghunath Bazaar, City Chowk, Purani Mandi) | CPP |
| `talab_tillo` | Talab Tillo | CPP |
| `janipur` | Janipur | CPP |
| `sarwal` | Sarwal | CPP |
| `gandhi_nagar` | Gandhi Nagar | TSP |
| `university` | University of Jammu and surroundings | TSP |

## Project structure

```
├── app.py                  # Streamlit app: state, actions, solver calls
├── src/
│   ├── config.py           # localities, bounding boxes, Overpass servers, vehicle speeds
│   ├── data_loader.py      # download, clean, save and load road graphs
│   ├── graph_utils.py      # degree stats, connectivity, path → coordinates
│   ├── cpp.py              # Chinese Postman solver + greedy baseline
│   ├── tsp.py              # distance matrix, Held–Karp, brute force, NN, 2-opt
│   ├── metrics.py          # distance saved and % saved
│   ├── simulation.py       # turns solver results into map data and standalone pages
│   └── ui/                 # front end (JS + CSS): map, controls, vehicle animation
├── scripts/                # download_data, demo_simulation, benchmark_tsp
├── tests/                  # pytest suite on hand-solved graphs
├── data/processed/         # cleaned .graphml road networks (committed)
├── docs/images/            # screenshots used in this README
└── WORKFLOW.md             # project plan and method, phase by phase
```

## Limitations

- **One-way streets are ignored for CPP.** The undirected problem is solvable exactly in polynomial time; the mixed one-way/two-way version is NP-hard.
- **Distance only.** No live traffic, turn penalties or travel-time weights.
- **Single vehicle**, no capacity limits.
- **OpenStreetMap accuracy** limits the results; small lanes may be missing or mislabelled.
- Savings are measured against the baselines described above, not against real municipal routes.

## Future work

- Mixed CPP that respects one-way streets
- Multiple vehicles and capacities (Vehicle Routing Problem)
- Travel-time weights from speed limits or traffic data
- Real bin and customer locations

## License

Released under the [MIT License](LICENSE). Map data © [OpenStreetMap](https://www.openstreetmap.org/copyright) contributors, available under the ODbL.
