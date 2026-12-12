"""Fault-injection verification helpers: tmax/10 ringing gate and Python I^2t fuse evaluation."""

from __future__ import annotations

import numpy as np


def check_trap_ringing(
    t_nom: np.ndarray,
    v_nom: np.ndarray,
    t_fine: np.ndarray,
    v_fine: np.ndarray,
    t_start: float,
    t_end: float,
    rel_tol: float = 0.10,
) -> dict:
    """Compare peak-to-peak amplitude inside [t_start, t_end] between tmax and tmax/10."""
    m1 = (t_nom >= t_start) & (t_nom <= t_end)
    m2 = (t_fine >= t_start) & (t_fine <= t_end)
    pp_nom = float(np.ptp(v_nom[m1])) if np.any(m1) else 0.0
    pp_fine = float(np.ptp(v_fine[m2])) if np.any(m2) else 0.0

    max_pp = max(pp_nom, pp_fine)
    if max_pp < 1e-3:
        verdict = "NO_RINGING"
    elif abs(pp_nom - pp_fine) <= rel_tol * max_pp:
        verdict = "REAL_OSCILLATION"
    else:
        verdict = "NUMERICAL_TRAP_RINGING"

    return {
        "pp_nom_v": pp_nom,
        "pp_fine_v": pp_fine,
        "verdict": verdict,
    }


def evaluate_fuse_i2t(
    i_rms_or_peak_a: float,
    i2t_sim_a2s: float,
    fuse_rating_a: float,
    nominal_melting_i2t_a2s: float,
    est_clear_time_s: float,
) -> dict:
    """Evaluate SPICE-extracted fault current/I^2t against mini-blade fuse clearing curves."""
    source_ratio = i_rms_or_peak_a / fuse_rating_a
    # ECSS 6.17.3c: fault source >= 3x rated guarantees fast clearing outside blind spot
    fast_clear_ok = source_ratio >= 3.0
    return {
        "fuse_rating_a": fuse_rating_a,
        "i_fault_a": i_rms_or_peak_a,
        "source_multiple": source_ratio,
        "fast_clear_3x_ok": fast_clear_ok,
        "i2t_sim_a2s": i2t_sim_a2s,
        "fuse_melting_i2t_a2s": nominal_melting_i2t_a2s,
        "est_clear_time_s": est_clear_time_s,
    }
