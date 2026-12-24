"""Reusable ngspice execution and WCCA/fault analysis engines for Larry PDB V&V."""

from sim.engines.ngspice_runner import (
    REPO_ROOT,
    find_ngspice,
    parse_measurements,
    parse_wrdata,
    run_deck,
    run_deck_text,
)
from sim.engines.sensitivity import ParameterSpec, load_param_specs, run_oat
from sim.engines.eva import run_eva
from sim.engines.monte_carlo import run_monte_carlo, run_screened_2k
from sim.engines.faults import check_trap_ringing, evaluate_fuse_i2t
from sim.engines.schema import (
    Status,
    apply_hil_gate,
    derated_resistor_power,
    interpolate_ppp_limit,
    load_part_param_specs,
    load_tolerances,
    validate_metrics_csv,
)

__all__ = [
    "REPO_ROOT",
    "ParameterSpec",
    "Status",
    "apply_hil_gate",
    "check_trap_ringing",
    "derated_resistor_power",
    "evaluate_fuse_i2t",
    "find_ngspice",
    "interpolate_ppp_limit",
    "load_part_param_specs",
    "load_param_specs",
    "load_tolerances",
    "parse_measurements",
    "parse_wrdata",
    "run_deck",
    "run_deck_text",
    "run_eva",
    "run_monte_carlo",
    "run_oat",
    "run_screened_2k",
    "validate_metrics_csv",
]
