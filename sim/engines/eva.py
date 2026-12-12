"""Deterministic Extreme Value Analysis (Option 1 EVA) across temperature corners."""

from __future__ import annotations

from typing import Callable
from sim.engines.sensitivity import ParameterSpec, run_oat


def run_eva(
    params: list[ParameterSpec],
    eval_fn: Callable[[dict[str, float], float], float],
    temps_c: list[float],
    l1_mode: str = "eva",
) -> dict:
    """Run OAT + deterministic EVA min/max corners at every temperature in temps_c."""
    corners = []
    y_nom_25 = None

    for temp_c in temps_c:
        y_nom, bounds, oat_rows = run_oat(params, eval_fn, temp_c, l1_mode=l1_mode)
        if temp_c == 25.0 or y_nom_25 is None:
            y_nom_25 = y_nom

        eva_min_vec = {}
        eva_max_vec = {}
        for row in oat_rows:
            name = row["name"]
            lo, hi = bounds[name]
            if row["sign_for_max"] >= 0:
                eva_max_vec[name] = hi
                eva_min_vec[name] = lo
            else:
                eva_max_vec[name] = lo
                eva_min_vec[name] = hi

        y_eva_min = eval_fn(eva_min_vec, temp_c)
        y_eva_max = eval_fn(eva_max_vec, temp_c)
        corners.append(
            {
                "temp_c": temp_c,
                "y_nom": y_nom,
                "bounds": bounds,
                "oat_ranked": oat_rows,
                "eva_min_vec": eva_min_vec,
                "eva_max_vec": eva_max_vec,
                "eva_min": min(y_eva_min, y_eva_max),
                "eva_max": max(y_eva_min, y_eva_max),
            }
        )

    return {
        "nominal": y_nom_25,
        "l1_mode": l1_mode,
        "global_eva_min": min(c["eva_min"] for c in corners),
        "global_eva_max": max(c["eva_max"] for c in corners),
        "corners": corners,
    }
