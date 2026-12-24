"""Screened 2^k Binary EVA and Monte Carlo Prediction Interval / DFI engine."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
import itertools
import math
import random
import statistics
from typing import Callable

from scipy.stats import normaltest, skew, t as student_t

from sim.engines.sensitivity import ParameterSpec


def percentile_linear(sorted_vals: list[float], q: float) -> float:
    """Linearly interpolated empirical quantile."""
    if not sorted_vals:
        raise ValueError("percentile_linear requires a non-empty list")
    if q < 0.0 or q > 1.0:
        raise ValueError(f"Quantile q must be in [0, 1], got {q!r}")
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


def _sample_param(
    rng: random.Random,
    param: ParameterSpec,
    lo: float,
    hi: float,
    clamp_physical: bool,
) -> float:
    """Draw one parameter sample from uniform or truncated normal_3sigma bounds."""
    if lo > hi:
        raise ValueError(f"Invalid bounds for '{param.name}': lo={lo} > hi={hi}")
    if param.distribution == "uniform":
        val = rng.uniform(lo, hi)
    else:
        mid = 0.5 * (lo + hi)
        sigma = (0.5 * (hi - lo)) / 3.0
        val = rng.gauss(mid, sigma) if sigma > 0.0 else mid
        if clamp_physical:
            val = max(lo, min(hi, val))
    if clamp_physical:
        val = param.clamp_physical(val)
    return float(val)


def run_monte_carlo(
    params: list[ParameterSpec],
    eval_fn: Callable[[dict[str, float], float], float],
    temp_c: float = 25.0,
    bounds: dict[str, tuple[float, float]] | None = None,
    mc_runs: int = 300,
    seed: int = 42,
    sigma_factor: float = 1.0,
    max_workers: int = 1,
    *,
    temps_c: tuple[float, float] | None = (0.0, 85.0),
    l1_mode: str = "eva",
    clamp_physical: bool = True,
    phys_bounds: tuple[float | None, float | None] | None = None,
) -> dict:
    """Execute N Monte Carlo samples with coupled ambient temperature, clamping, and normality check.

    When ``temps_c=(t_min, t_max)`` is provided (default ``(0.0, 85.0)``), each trial draws
    one shared ambient temperature ``T_trial ~ U(t_min, t_max)`` applied across all
    temperature-sensitive parameters and passed to ``eval_fn(vec, T_trial)``. Pass
    ``temps_c=None`` to lock every trial at ``temp_c``.
    """
    if mc_runs < 2:
        raise ValueError(f"mc_runs must be >= 2 for prediction intervals, got {mc_runs}")

    if temps_c is not None:
        t_lo, t_hi = float(temps_c[0]), float(temps_c[1])
        if t_lo > t_hi:
            raise ValueError(f"Invalid temps_c range: {temps_c!r} (min > max)")
        temp_range = [t_lo, t_hi]
    else:
        t_lo = t_hi = float(temp_c)
        temp_range = [t_lo, t_hi]

    rng = random.Random(seed)
    jobs: list[tuple[dict[str, float], float]] = []
    temps_sampled: list[float] = []

    for _ in range(mc_runs):
        t_trial = rng.uniform(t_lo, t_hi) if temps_c is not None else float(temp_c)
        temps_sampled.append(t_trial)
        vec: dict[str, float] = {}
        for p in params:
            if bounds is None or (temps_c is not None and p.is_temp_sensitive):
                lo, hi = p.eol_bounds(t_trial, l1_mode=l1_mode)
            else:
                if p.name not in bounds:
                    raise KeyError(f"Parameter '{p.name}' missing from bounds dict")
                lo, hi = bounds[p.name]
            vec[p.name] = _sample_param(rng, p, lo, hi, clamp_physical=clamp_physical)
        jobs.append((vec, t_trial))

    if max_workers > 1:
        with ThreadPoolExecutor(max_workers=max_workers) as pool:
            samples = list(pool.map(lambda jt: eval_fn(jt[0], jt[1]), jobs))
    else:
        samples = [eval_fn(v, t) for v, t in jobs]

    mean = statistics.mean(samples)
    std = statistics.stdev(samples) if len(samples) > 1 else 0.0
    n = len(samples)
    kp = math.sqrt((n + 1) / n) * float(student_t.isf(0.00135, df=n - 1))
    pi_min_raw = mean - sigma_factor * kp * std
    pi_max_raw = mean + sigma_factor * kp * std

    pi_min = pi_min_raw
    pi_max = pi_max_raw
    pi_clamped = False
    if phys_bounds is not None:
        pb_lo, pb_hi = phys_bounds
        if pb_lo is not None and pi_min < pb_lo:
            pi_min = float(pb_lo)
            pi_clamped = True
        if pb_hi is not None and pi_max > pb_hi:
            pi_max = float(pb_hi)
            pi_clamped = True

    sorted_s = sorted(samples)

    if n >= 8 and std > 0.0:
        mc_skew = float(skew(samples))
        nt_stat, nt_p = normaltest(samples)
        mc_normaltest_stat: float | None = float(nt_stat)
        mc_normaltest_p: float | None = float(nt_p)
        mc_is_normal: bool | None = bool(nt_p >= 0.05)
    else:
        mc_skew = 0.0 if std == 0.0 else float(skew(samples))
        mc_normaltest_stat = None
        mc_normaltest_p = None
        mc_is_normal = None

    return {
        "mc_runs": n,
        "samples": samples,
        "mc_mean": mean,
        "mc_std": std,
        "mc_kp": kp,
        "mc_pi_min": pi_min,
        "mc_pi_max": pi_max,
        "mc_pi_min_raw": pi_min_raw,
        "mc_pi_max_raw": pi_max_raw,
        "mc_pi_clamped": pi_clamped,
        "mc_raw_min": sorted_s[0],
        "mc_raw_max": sorted_s[-1],
        "mc_dfi_p00135": percentile_linear(sorted_s, 0.00135),
        "mc_dfi_p99865": percentile_linear(sorted_s, 0.99865),
        "mc_dfi_p01": percentile_linear(sorted_s, 0.01),
        "mc_dfi_p99": percentile_linear(sorted_s, 0.99),
        "mc_skew": mc_skew,
        "mc_normaltest_stat": mc_normaltest_stat,
        "mc_normaltest_p": mc_normaltest_p,
        "mc_is_normal": mc_is_normal,
        "mc_recommended_interval": "gaussian_pi" if mc_is_normal is True else "dfi",
        "mc_temp_range": temp_range,
        "mc_temps_sampled": temps_sampled,
    }
