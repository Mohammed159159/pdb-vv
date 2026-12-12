"""Screened 2^k Binary EVA and Monte Carlo Prediction Interval / DFI engine."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
import itertools
import math
import random
import statistics
from typing import Callable
from scipy.stats import t as student_t
from sim.engines.sensitivity import ParameterSpec


def percentile_linear(sorted_vals: list[float], q: float) -> float:
    """Linearly interpolated empirical quantile."""
    pos = q * (len(sorted_vals) - 1)
    lo = int(math.floor(pos))
    hi = int(math.ceil(pos))
    if lo == hi:
        return sorted_vals[lo]
    frac = pos - lo
    return sorted_vals[lo] * (1.0 - frac) + sorted_vals[hi] * frac


def run_screened_2k(
    eval_fn: Callable[[dict[str, float], float], float],
    temp_c: float,
    bounds: dict[str, tuple[float, float]],
    oat_ranked: list[dict],
    eva_min_vec: dict[str, float],
    eva_max_vec: dict[str, float],
    top_k: int = 5,
    max_workers: int = 1,
) -> tuple[float, float]:
    """Run all 2^k combinations on the top k <= 5 sensitive parameters."""
    if top_k > 5:
        raise ValueError("Keep screened full-factorial top_k <= 5 (<= 32 runs per base).")
    top_names = [r["name"] for r in oat_ranked[: min(top_k, len(oat_ranked))]]
    rest_min = {n: eva_min_vec[n] for n in eva_min_vec if n not in top_names}
    rest_max = {n: eva_max_vec[n] for n in eva_max_vec if n not in top_names}

    vecs: list[dict[str, float]] = []
    for base_rest in (rest_min, rest_max):
        for bits in itertools.product((0, 1), repeat=len(top_names)):
            vec = dict(base_rest)
            for idx, b in enumerate(bits):
                pname = top_names[idx]
                vec[pname] = bounds[pname][b]
            vecs.append(vec)

    if max_workers > 1:
        with ThreadPoolExecutor(max_workers=max_workers) as pool:
            vals = list(pool.map(lambda v: eval_fn(v, temp_c), vecs))
    else:
        vals = [eval_fn(v, temp_c) for v in vecs]
    return min(vals), max(vals)


def run_monte_carlo(
    params: list[ParameterSpec],
    eval_fn: Callable[[dict[str, float], float], float],
    temp_c: float,
    bounds: dict[str, tuple[float, float]],
    mc_runs: int = 300,
    seed: int = 42,
    sigma_factor: float = 1.0,
    max_workers: int = 1,
) -> dict:
    """Execute N Monte Carlo samples and compute Gaussian Prediction Interval & DFI."""
    rng = random.Random(seed)
    vecs: list[dict[str, float]] = []
    for _ in range(mc_runs):
        vec: dict[str, float] = {}
        for p in params:
            lo, hi = bounds[p.name]
            if p.distribution == "uniform":
                val = rng.uniform(lo, hi)
            else:
                mid = 0.5 * (lo + hi)
                sigma = (0.5 * (hi - lo)) / 3.0
                val = rng.gauss(mid, sigma)
            vec[p.name] = val
        vecs.append(vec)

    if max_workers > 1:
        with ThreadPoolExecutor(max_workers=max_workers) as pool:
            samples = list(pool.map(lambda v: eval_fn(v, temp_c), vecs))
    else:
        samples = [eval_fn(v, temp_c) for v in vecs]

    mean = statistics.mean(samples)
    std = statistics.stdev(samples) if len(samples) > 1 else 0.0
    n = len(samples)
    kp = math.sqrt((n + 1) / n) * float(student_t.isf(0.00135, df=n - 1))
    pi_min = mean - sigma_factor * kp * std
    pi_max = mean + sigma_factor * kp * std
    sorted_s = sorted(samples)

    return {
        "mc_runs": n,
        "samples": samples,
        "mc_mean": mean,
        "mc_std": std,
        "mc_kp": kp,
        "mc_pi_min": pi_min,
        "mc_pi_max": pi_max,
        "mc_raw_min": sorted_s[0],
        "mc_raw_max": sorted_s[-1],
        "mc_dfi_p00135": percentile_linear(sorted_s, 0.00135),
        "mc_dfi_p99865": percentile_linear(sorted_s, 0.99865),
    }
