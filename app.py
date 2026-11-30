"""Jammu Smart Route Optimizer — Streamlit app.

Run:  streamlit run app.py

The whole interface is one custom component (src/ui). Python keeps the state and runs the
solvers; the browser draws the city, the setup on the map and the vehicle driving the route.
"""
from __future__ import annotations

import random

import pandas as pd
import streamlit as st

from src import tsp
from src.config import LOCALITIES, PROCESSED_DIR
from src.data_loader import download_locality, graph_path, load_graph, to_undirected_graph
from src.simulation import SPEEDS, map_data, plan_cpp, plan_tsp, ui_css, ui_js

st.set_page_config(page_title="Jammu Smart Route Optimizer", page_icon=":material/route:", layout="wide")
# shortcut: hides Streamlit's own chrome by its internal test ids; recheck after Streamlit upgrades
st.html("<style>header[data-testid='stHeader'],[data-testid='stToolbar'],[data-testid='stDecoration'],"
        "[data-testid='stStatusWidget']{display:none}"
        "[data-testid='stElementContainer']{opacity:1!important;transition:none!important}"
        "html,body{overflow:hidden}</style>")

ui = st.components.v2.component("jammu_routes", css=ui_css(), js=ui_js() + "\nexport default mount;", isolate_styles=False)


@st.cache_resource(show_spinner=False)
def get_graph(key: str):
    return to_undirected_graph(load_graph(key))


@st.cache_data(show_spinner=False)
def get_map(key: str) -> dict:
    return map_data(get_graph(key))


def default_area(task: str) -> str:
    return next(k for k, v in LOCALITIES.items() if v["module"] == task)


def default_stops(key: str, n: int = 7, seed: int = 1) -> list:
    """[node index, name] pairs: data/processed/stops_<area>.csv if present, else random intersections."""
    G = get_graph(key)
    nodes = list(G.nodes)
    csv = PROCESSED_DIR / f"stops_{key}.csv"
    if csv.exists():
        import osmnx as ox

        df = pd.read_csv(csv).dropna()
        index = {nd: i for i, nd in enumerate(nodes)}
        snapped = ox.distance.nearest_nodes(G, df["lon"].tolist(), df["lat"].tolist())
        return [[index[s], str(name)] for s, name in zip(snapped, df["name"])]
    picks = random.Random(seed).sample(range(len(nodes)), min(n + 1, len(nodes)))
    return [[i, "Hospital / base" if k == 0 else f"Stop {k}"] for k, i in enumerate(picks)]


S = st.session_state
S.setdefault("task", "cpp")
S.setdefault("area", default_area("cpp"))
S.setdefault("result", None)
S.setdefault("error", None)
S.setdefault("n", 0)


def fail(text: str):
    S.error = {"id": S.n, "text": text}


def handle(a: dict):
    """Apply one action sent by the interface."""
    S.n += 1
    kind = a.get("type")
    if kind == "mode" and a.get("task") in ("cpp", "tsp"):
        S.task, S.area, S.result, S.error = a["task"], default_area(a["task"]), None, None
    elif kind == "area" and a.get("area") in LOCALITIES:
        S.area, S.result, S.error = a["area"], None, None
    elif kind == "download":
        try:
            download_locality(S.area)
        except Exception as e:  # network or Overpass failure: report it, keep the app usable
            fail(f"Download failed: {e}")
    elif kind == "run":
        G = get_graph(S.area)
        nodes = list(G.nodes)
        try:  # the indices and names come from the browser, so check them before use
            if S.task == "cpp":
                picked, names = [int(a["depot"])], []
            else:
                picked = [int(i) for i, _ in a["stops"]]
                names = [str(name)[:40] for _, name in a["stops"]]
            if not all(0 <= i < len(nodes) for i in picked):
                raise ValueError("A chosen point is not on this road network.")
            if S.task == "cpp":
                result = plan_cpp(G, nodes[picked[0]])
            else:
                if len(picked) < 3:
                    raise ValueError("Add a base and at least two stops.")
                if a.get("method") not in tsp.SOLVERS:
                    raise ValueError("Pick one of the listed solvers.")
                result = plan_tsp(G, [nodes[i] for i in picked], names, a["method"])
        except (ValueError, KeyError, TypeError) as e:
            fail(str(e))
        else:
            S.result = {**result, "id": S.n, "setup": {"depot": a.get("depot", 0), "stops": a.get("stops"),
                                                       "method": a.get("method")}}
            S.error = None


ready = graph_path(S.area).exists()
data = {
    "task": S.task, "area": S.area, "ready": ready, "speeds": SPEEDS, "methods": list(tsp.SOLVERS),
    "areas": [{"key": k, "label": v["label"].split(" (")[0]} for k, v in LOCALITIES.items()],
    "result": S.result, "error": S.error,
}
if ready:
    setup = (S.result or {}).get("setup") or {}
    data |= get_map(S.area) | {
        "depot": setup.get("depot", 0),
        "stops": setup.get("stops") or default_stops(S.area),
        "method": setup.get("method") or next(iter(tsp.SOLVERS)),
    }

res = ui(data=data, key="ui", on_action_change=lambda: None)
if res.action:
    handle(res.action)
    st.rerun()
