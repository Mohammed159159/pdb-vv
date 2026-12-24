"""Unit tests for sim/engines/schema.py and sim/engines/monte_carlo.py."""

from __future__ import annotations

import math
from pathlib import Path
import pytest

from sim.engines.monte_carlo import run_monte_carlo
from sim.engines.schema import (
    Status,
    apply_hil_gate,
    derated_resistor_power,
    interpolate_ppp_limit,
    load_tolerances,
    validate_metrics_csv,
)
from sim.engines.sensitivity import ParameterSpec


def test_status_constants() -> None:
    assert Status.PASS == "PASS"
    assert Status.FAIL == "FAIL"
    assert Status.FLAG == "FLAG"
    assert Status.SIM_PASS_HIL_PENDING == "SIM_PASS (HIL PENDING)"
    assert Status.SIM_PASS_HIL_PENDING in Status.ALL
    assert Status.PASS in Status.SIM_PASSING
    assert Status.SIM_PASS in Status.SIM_PASSING


@pytest.mark.parametrize(
    ("sim_status", "method", "hil_evidence", "expected"),
    [
        ("PASS", "T", False, Status.SIM_PASS_HIL_PENDING),
        ("PASS", "S + A + T", False, Status.SIM_PASS_HIL_PENDING),
        ("SIM_PASS", "A/T", False, Status.SIM_PASS_HIL_PENDING),
        ("PASS", "S + T", True, "PASS"),
        ("FAIL", "S + A + T", False, "FAIL"),
        ("FLAG", "S + T", False, "FLAG"),
        ("PASS", "INSPECTION", False, "PASS"),
        ("PASS", "ANALYSIS", False, "PASS"),
        ("PASS", "S + A + I", False, "PASS"),
    ],
)
def test_apply_hil_gate(sim_status: str, method: str, hil_evidence: bool, expected: str) -> None:
    assert apply_hil_gate(sim_status, method, hil_evidence=hil_evidence) == expected


def test_derated_resistor_power_curve() -> None:
    tol = load_tolerances()
    assert derated_resistor_power(0.25, 25.0, tolerances=tol) == pytest.approx(0.125, rel=1e-9)
    assert derated_resistor_power(0.25, 70.0, tolerances=tol) == pytest.approx(0.125, rel=1e-9)
    # Linear derating between 70 C and 125 C: 0.50 * (125 - 85) / (125 - 70) = 0.363636...
    assert derated_resistor_power(1.0, 85.0, tolerances=tol) == pytest.approx(0.50 * 40.0 / 55.0, rel=1e-9)
    assert derated_resistor_power(0.25, 85.0, tolerances=tol) == pytest.approx(0.25 * 0.50 * 40.0 / 55.0, rel=1e-9)
    assert derated_resistor_power(0.125, 85.0, tolerances=tol) == pytest.approx(0.125 * 0.50 * 40.0 / 55.0, rel=1e-9)
    assert derated_resistor_power(0.25, 125.0, tolerances=tol) == pytest.approx(0.0, abs=1e-12)
    assert derated_resistor_power(0.25, 150.0, tolerances=tol) == pytest.approx(0.0, abs=1e-12)

    with pytest.raises(ValueError):
        derated_resistor_power(-0.1, 25.0, tolerances=tol)
    with pytest.raises(ValueError):
        derated_resistor_power(0.25, float("nan"), tolerances=tol)


def test_interpolate_ppp_limit_log_log() -> None:
    tol = load_tolerances()
    # Exact endpoints on SMBJ22A curve: [1e-5, 1e-4, 1e-3, 1e-2] -> [4200, 1500, 600, 260]
    assert interpolate_ppp_limit("SMBJ22A_D301_D308", 1e-3, tolerances=tol) == pytest.approx(600.0, rel=1e-6)
    assert interpolate_ppp_limit("SMBJ22A_D301_D308", 1e-2, tolerances=tol) == pytest.approx(260.0, rel=1e-6)
    # Clamping beyond endpoints
    assert interpolate_ppp_limit("SMBJ22A_D301_D308", 1e-7, tolerances=tol) == pytest.approx(4200.0, rel=1e-6)
    assert interpolate_ppp_limit("SMBJ22A_D301_D308", 1.0, tolerances=tol) == pytest.approx(260.0, rel=1e-6)
    # Log-log geometric midpoint between 1e-3 (600 W) and 1e-2 (260 W) at sqrt(1e-5)
    tp_mid = math.sqrt(1e-3 * 1e-2)
    p_mid = math.sqrt(600.0 * 260.0)
    assert interpolate_ppp_limit("SMBJ22A_D301_D308", tp_mid, tolerances=tol) == pytest.approx(p_mid, rel=1e-6)

    with pytest.raises(ValueError):
        interpolate_ppp_limit("SMBJ22A_D301_D308", 0.0, tolerances=tol)
    with pytest.raises(ValueError):
        interpolate_ppp_limit("SMBJ22A_D301_D308", -1e-3, tolerances=tol)
    with pytest.raises(KeyError):
        interpolate_ppp_limit("NO_SUCH_PART", 1e-3, tolerances=tol)


def test_validate_metrics_csv(tmp_path: Path) -> None:
    missing = tmp_path / "missing.csv"
    with pytest.raises(FileNotFoundError):
        validate_metrics_csv(missing, required_columns=("a",))

    good = tmp_path / "good.csv"
    good.write_text("name,val\nx,1.25\ny,2.50\n", encoding="utf-8")
    rows = validate_metrics_csv(good, required_columns=("name", "val"), numeric_columns=("val",))
    assert len(rows) == 2

    with pytest.raises(ValueError, match="missing required columns"):
        validate_metrics_csv(good, required_columns=("name", "nope"))

    bad_nan = tmp_path / "nan.csv"
    bad_nan.write_text("name,val\nx,nan\n", encoding="utf-8")
    with pytest.raises(ValueError, match="non-finite"):
        validate_metrics_csv(bad_nan, required_columns=("name", "val"), numeric_columns=("val",), reject_nan=True)

    empty_csv = tmp_path / "empty.csv"
    empty_csv.write_text("name,val\n", encoding="utf-8")
    with pytest.raises(ValueError, match="empty"):
        validate_metrics_csv(empty_csv, required_columns=("name", "val"))
    assert validate_metrics_csv(empty_csv, required_columns=("name", "val"), allow_empty=True) == []


def test_run_monte_carlo_determinism_coupled_temp_and_clamping() -> None:
    params = [
        ParameterSpec(
            name="r1",
            nominal=1000.0,
            distribution="normal_3sigma",
            ti_neg=0.01,
            ti_pos=0.01,
            tt_ppm_per_c=200.0,
            tt_type="bias",
            phys_min=950.0,
            phys_max=1050.0,
        ),
        ParameterSpec(
            name="vref",
            nominal=2.5,
            distribution="uniform",
            ti_neg=0.02,
            ti_pos=0.02,
            tt_neg=0.006,
            tt_pos=0.006,
            tt_type="bias",
        ),
    ]

    temps_seen: list[float] = []

    def eval_fn(vec: dict[str, float], t_c: float) -> float:
        temps_seen.append(t_c)
        return vec["vref"] * (1.0 + (vec["r1"] - 1000.0) / 10000.0) + 1e-4 * (t_c - 25.0)

    r1 = run_monte_carlo(
        params,
        eval_fn,
        mc_runs=80,
        seed=12345,
        temps_c=(0.0, 85.0),
        phys_bounds=(0.0, 3.0),
    )
    r2 = run_monte_carlo(
        params,
        eval_fn,
        mc_runs=80,
        seed=12345,
        temps_c=(0.0, 85.0),
        phys_bounds=(0.0, 3.0),
    )

    # Exact reproducibility with fixed seed
    assert r1["samples"] == r2["samples"]
    assert r1["mc_temps_sampled"] == r2["mc_temps_sampled"]
    assert r1["mc_mean"] == pytest.approx(r2["mc_mean"])
    # Coupled ambient temperature stayed inside [0, 85] C and varied across trials
    assert all(0.0 <= t <= 85.0 for t in r1["mc_temps_sampled"])
    assert max(r1["mc_temps_sampled"]) > min(r1["mc_temps_sampled"])
    # Physical clamping respected
    assert r1["mc_pi_min"] >= 0.0
    assert r1["mc_pi_max"] <= 3.0
    # Ordered DFI quantiles
    assert r1["mc_dfi_p00135"] <= r1["mc_dfi_p01"] <= r1["mc_mean"] <= r1["mc_dfi_p99"] <= r1["mc_dfi_p99865"]
    assert r1["mc_recommended_interval"] in {"gaussian_pi", "dfi"}
