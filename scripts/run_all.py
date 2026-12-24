"""CLI test runner for unit, integration, and system testbenches.

Separates execution success (simulation ran cleanly and produced valid, finite CSVs)
from design compliance (all electrical/derating/fault PASS gates met).
Use ``--strict-compliance`` to return a non-zero exit code on compliance failures.
"""

from __future__ import annotations

import argparse
import importlib.util
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from sim.engines.schema import validate_metrics_csv

METRICS_DIR = REPO_ROOT / "results" / "metrics"

# Expected metric CSV contracts per target: (filename, required_columns, numeric_columns)
TARGET_CSV_CONTRACTS: dict[str, list[tuple[str, tuple[str, ...], tuple[str, ...]]]] = {
    "u01_tl431": [("u01_tl431_qual.csv", ("metric", "value", "status"), ())],
    "u02_irf4905_irf9540n": [("u02_pmos_qual.csv", ("device", "vgs_th_V", "rds_on_3a_ohm", "i_body_1V_A", "status"), ("vgs_th_V", "rds_on_3a_ohm", "i_body_1V_A"))],
    "u03_bc557_pn2222a_2n7002": [("u03_switches_qual.csv", ("device", "temp_c", "primary_val", "secondary_val", "limit", "status"), ("temp_c",))],
    "u04_tvs_zeners": [("u04_tvs_zeners_qual.csv", ("metric", "value", "status"), ())],
    "u05_ams1117": [
        ("u05_ams1117_qual.csv", ("metric", "value", "status"), ("value",)),
        ("u05_ams1117_esr_sweep.csv", ("esr_ohm", "phase_margin_deg", "status"), ("esr_ohm", "phase_margin_deg")),
    ],
    "int01_19v_ovp": [
        ("int01_nom.csv", ("metric", "analytical", "spice", "status"), ()),
        ("int01_wcca.csv", ("metric", "nominal", "eva_min", "eva_max", "status"), ("nominal", "eva_min", "eva_max")),
        ("int01_mc_samples.csv", ("run", "temp_c", "v_trip_jet", "v_trip_pd"), ("run", "temp_c", "v_trip_jet", "v_trip_pd")),
        (
            "int01_flt.csv",
            ("scenario", "v_jet_pk", "v_pd_pk", "vds_q301_pk", "vds_q303_pk", "p_q301_pk", "p_q303_pk", "p_d301_pk", "p_d308_pk", "status"),
            ("v_jet_pk", "v_pd_pk", "vds_q301_pk", "vds_q303_pk", "p_q301_pk", "p_q303_pk", "p_d301_pk", "p_d308_pk"),
        ),
    ],
    "int02_adc_estop_clamps": [
        ("int02_nom.csv", ("metric", "analytical", "spice", "status"), ("analytical", "spice")),
        ("int02_wcca.csv", ("metric", "nominal", "eva_min", "eva_max", "status"), ("nominal", "eva_min", "eva_max", "mc_mean", "mc_std", "mc_pi_min", "mc_pi_max")),
        ("int02_mc_samples.csv", ("run", "temp_c", "v_bus_v_54v6", "v_estop_ok_12v", "v_adcv19_19v", "v_act_i_2v5", "v_12i_2v5", "v_adcv5_5v"), ("run", "temp_c", "v_bus_v_54v6", "v_estop_ok_12v", "v_adcv19_19v", "v_act_i_2v5", "v_12i_2v5", "v_adcv5_5v")),
        ("int02_flt.csv", ("scenario", "v_thevenin_v", "v_pin_clamped_v", "i_esd_ua", "p_r109_pk_w", "status"), ("v_thevenin_v", "v_pin_clamped_v", "i_esd_ua", "p_r109_pk_w")),
    ],
    "int03_relay_drivers": [
        ("int03_nom.csv", ("metric", "analytical", "spice", "status"), ("analytical", "spice")),
        ("int03_wcca.csv", ("metric", "nominal", "eva_min", "eva_max", "status"), ("nominal", "eva_min", "eva_max", "mc_mean", "mc_std", "mc_pi_min", "mc_pi_max")),
        ("int03_mc_samples.csv", ("run", "temp_c", "v_lgrip_hi_1k", "v_relay_in_on_1k"), ("run", "temp_c", "v_lgrip_hi_1k", "v_relay_in_on_1k")),
        ("int03_flt.csv", ("scenario", "v_lgrip_max_v", "i_q401_max_ua", "i_f403_pk_a", "i2t_a2s", "status"), ("v_lgrip_max_v", "i_q401_max_ua", "i_f403_pk_a", "i2t_a2s")),
    ],
    "int04_3v3_ldo_crowbar": [
        ("int04_nom.csv", ("metric", "analytical", "spice", "status"), ()),
        ("int04_esr_bode.csv", ("temp_c", "esr_ohm", "pm_deg", "gm_db", "status"), ("temp_c", "esr_ohm", "pm_deg", "gm_db")),
        ("int04_flt.csv", ("scenario", "v3v3_peak_v", "v_ldo_peak_v", "i_f501_fault_a", "p_q501_fault_w", "status"), ("v3v3_peak_v", "v_ldo_peak_v", "i_f501_fault_a", "p_q501_fault_w")),
    ],
    "int05_48v_hotplug_tvs": [
        ("int05_nom.csv", ("metric", "analytical", "spice", "status"), ("spice",)),
        (
            "int05_flt.csv",
            ("scenario", "v_48v_pk", "v_larm_pk", "p_d103_pk", "p_d101_pk", "p_r112_pk_w", "e_r112_j", "tvs_status", "status"),
            ("v_48v_pk", "v_larm_pk", "i_inrush_pk", "p_d103_pk", "p_d101_pk", "e_tvs_tot_mj", "p_r112_pk_w", "e_r112_j"),
        ),
    ],
    "sys01_star_ground_coupling": [
        ("sys01_gnd_coupling.csv", ("scenario", "v_gnd_diff_pk_v", "i_q401_false_pk_ua", "i_nt101_pk_a", "status"), ("v_gnd_diff_pk_v", "i_q401_false_pk_ua", "i_nt101_pk_a")),
    ],
    "sys02_brownout_sequencing": [
        ("sys02_sequencing.csv", ("scenario", "v_lgrip_seq_max_v", "i_q401_seq_max_ua", "v_gpio_unpowered_max_v", "i_esd_seq_max_ma", "status"), ("v_lgrip_seq_max_v", "i_q401_seq_max_ua", "v_gpio_unpowered_max_v", "i_esd_seq_max_ma")),
    ],
    "sys03_fault_propagation": [
        ("sys03_fault_prop.csv", ("scenario", "v_3v3_peak_v", "v_bus_voltage_pk_v", "v_estop_ok_pk_v", "v_adcv19_pk_v", "status"), ("v_3v3_peak_v", "v_bus_voltage_pk_v", "v_estop_ok_pk_v", "v_adcv19_pk_v")),
    ],
}


def validate_target_csvs(target: str) -> tuple[bool, list[str]]:
    errors: list[str] = []
    for fname, req_cols, num_cols in TARGET_CSV_CONTRACTS.get(target, []):
        fpath = METRICS_DIR / fname
        try:
            validate_metrics_csv(fpath, required_columns=req_cols, numeric_columns=num_cols, reject_nan=True)
        except Exception as exc:  # noqa: BLE001
            errors.append(f"{fname}: {exc}")
    return (len(errors) == 0), errors


def run_target(scope: str, target: str) -> tuple[bool, bool, str]:
    """Return ``(exec_ok, compliance_ok, note)`` for a single target."""
    test_dir = REPO_ROOT / "tests" / scope / target
    runner_py = test_dir / "run.py"
    if not runner_py.exists():
        return False, False, f"Missing test runner: {runner_py}"

    try:
        spec = importlib.util.spec_from_file_location(f"tests.{scope}.{target}.run", runner_py)
        if spec is None or spec.loader is None:
            return False, False, f"Cannot load {runner_py}"
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        compliance_ok = bool(mod.run())
    except Exception as exc:  # noqa: BLE001
        return False, False, f"Execution error: {exc}"

    csv_ok, csv_errs = validate_target_csvs(target)
    if not csv_ok:
        return False, compliance_ok, "CSV validation failed: " + "; ".join(csv_errs)
    return True, compliance_ok, "OK" if compliance_ok else "Design compliance gate(s) FAIL/FLAG"


def discover_targets(scope: str) -> list[str]:
    scope_dir = REPO_ROOT / "tests" / scope
    return sorted(
        d.name for d in scope_dir.iterdir() if d.is_dir() and (d / "run.py").exists()
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Run Larry PDB V&V SPICE tests")
    parser.add_argument("--scope", required=True, choices=["unit", "integration", "system"])
    parser.add_argument("--target", default="all", help="Comma-separated target(s) or 'all'")
    parser.add_argument(
        "--strict-compliance",
        action="store_true",
        help="Exit non-zero if any design compliance gate reports FAIL/FLAG (default exits 0 on clean execution + valid CSVs)",
    )
    args = parser.parse_args()

    targets = (
        discover_targets(args.scope)
        if args.target.strip().lower() == "all"
        else [t.strip() for t in args.target.split(",") if t.strip()]
    )
    if not targets:
        raise SystemExit(f"No runnable targets found in tests/{args.scope}/")

    summary: list[tuple[str, bool, bool, str]] = []
    for tgt in targets:
        print(f"\n=== Running {args.scope}/{tgt} ===")
        exec_ok, compliance_ok, note = run_target(args.scope, tgt)
        exec_tag = "EXEC_OK" if exec_ok else "EXEC_FAIL"
        comp_tag = "COMPLIANCE_PASS" if compliance_ok else "COMPLIANCE_FAIL"
        print(f"=== {args.scope}/{tgt}: {exec_tag} | {comp_tag} ({note}) ===")
        summary.append((tgt, exec_ok, compliance_ok, note))

    print(f"\n--- Summary ({args.scope}) ---")
    print(f"{'Target':<28} {'Execution':<12} {'Compliance':<18} Note")
    for tgt, exec_ok, comp_ok, note in summary:
        print(
            f"{tgt:<28} {'EXEC_OK' if exec_ok else 'EXEC_FAIL':<12} "
            f"{'COMPLIANCE_PASS' if comp_ok else 'COMPLIANCE_FAIL':<18} {note}"
        )

    all_exec_ok = all(r[1] for r in summary)
    all_comp_ok = all(r[2] for r in summary)
    if not all_exec_ok:
        raise SystemExit(1)
    if args.strict_compliance and not all_comp_ok:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
