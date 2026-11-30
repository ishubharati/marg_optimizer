"""Performance measures — WORKFLOW.md, Phase 8."""
from __future__ import annotations


def distance_saved(original: float, optimized: float) -> dict:
    saved = original - optimized
    pct = (saved / original * 100) if original else 0.0
    return {"original_m": original, "optimized_m": optimized, "saved_m": saved, "saved_pct": pct}

