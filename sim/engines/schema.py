"""Canonical status codes, HIL gate, tolerances loader, derating, and CSV validators."""

from __future__ import annotations

import csv
import math
from pathlib import Path
import re
from typing import Any, Sequence

import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_TOLERANCES_PATH = REPO_ROOT / "models" / "tolerances.yaml"

_VERIF_TOKEN_SPLIT_RE = re.compile(r"[,/;\s+|]+")


class Status:
    """Canonical verification and traceability status strings."""

    PASS = "PASS"
    FAIL = "FAIL"
    FLAG = "FLAG"
    SIM_PASS = "SIM_PASS"
    SIM_PASS_HIL_PENDING = "SIM_PASS (HIL PENDING)"
    HIL_PASS = "HIL_PASS"
    HIL_FAIL = "HIL_FAIL"
    OPEN = "OPEN"
    NA = "N/A"

    ALL = frozenset(
        {
            PASS,
            FAIL,
            FLAG,
            SIM_PASS,
            SIM_PASS_HIL_PENDING,
            HIL_PASS,
            HIL_FAIL,
            OPEN,
            NA,
        }
    )
    SIM_PASSING = frozenset({PASS, SIM_PASS})


def apply_hil_gate(
    sim_status: str,
    verif_method: str,
    hil_evidence: bool = False,
) -> str:
    """Gate passing simulation results behind HIL when verification method requires Test (T).

    If ``sim_status`` is passing (``PASS`` or ``SIM_PASS``), ``verif_method`` contains a
    standalone ``T`` / ``TEST`` token (e.g., ``"T"``, ``"A, T"``, ``"A/T"``), and
    ``hil_evidence`` is False, returns ``"SIM_PASS (HIL PENDING)"``.
    """
    status_norm = str(sim_status).strip()
    if status_norm.upper() in {s.upper() for s in Status.SIM_PASSING}:
        tokens = {
            tok
            for tok in _VERIF_TOKEN_SPLIT_RE.split(str(verif_method).upper().strip())
            if tok
        }
        if ({"T", "TEST"} & tokens) and not hil_evidence:
            return Status.SIM_PASS_HIL_PENDING
    return status_norm


def load_tolerances(path: str | Path | None = None) -> dict[str, Any]:
    """Load and minimally validate ``models/tolerances.yaml``.

    Raises ``FileNotFoundError`` if the file does not exist and ``ValueError`` if
    the YAML structure is invalid or missing top-level ``derating_limits`` / ``parts``.
    """
    tol_path = Path(path) if path is not None else DEFAULT_TOLERANCES_PATH
    if not tol_path.exists():
        raise FileNotFoundError(f"Tolerances file not found: {tol_path}")

    data = yaml.safe_load(tol_path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"Tolerances YAML root must be a mapping: {tol_path}")
    for key in ("derating_limits", "parts"):
        if key not in data or not isinstance(data[key], dict):
            raise ValueError(f"Tolerances YAML missing required mapping '{key}': {tol_path}")
    return data


def load_part_param_specs(
    part_key: str,
    *,
    tolerances: dict[str, Any] | None = None,
    cal_mode: str | None = None,
) -> dict[str, Any]:
    """Fetch a part's tolerance and rating specification from ``tolerances.yaml``.

    Raises ``KeyError`` if ``part_key`` is absent and ``ValueError`` if ``cal_mode``
    is unrecognized or requested calibration tolerance key is missing.
    """
    tol_data = tolerances if tolerances is not None else load_tolerances()
    parts = tol_data["parts"]
    if part_key not in parts:
        raise KeyError(f"Part key '{part_key}' not found in tolerances.yaml")

    raw = parts[part_key]
    if not isinstance(raw, dict):
        raise ValueError(f"Part entry '{part_key}' must be a mapping")

    part_tols = dict(raw.get("tolerances") or {})
    if cal_mode is None:
        resolved_ti = part_tols.get("initial_ti")
    elif cal_mode in {"cal", "cal_set", "calibrated"}:
        if "cal_set_ti" not in part_tols:
            raise ValueError(
                f"Part '{part_key}' does not define 'cal_set_ti' for cal_mode={cal_mode!r}"
            )
        resolved_ti = part_tols["cal_set_ti"]
    elif cal_mode in {"uncal", "uncalibrated"}:
        if "uncal_ti" in part_tols:
            resolved_ti = part_tols["uncal_ti"]
        elif "initial_ti" in part_tols:
            resolved_ti = part_tols["initial_ti"]
        else:
            raise ValueError(
                f"Part '{part_key}' defines neither 'uncal_ti' nor 'initial_ti'"
            )
    else:
        raise ValueError(
            f"Unsupported cal_mode={cal_mode!r}; expected None, 'cal'/'cal_set', or 'uncal'"
        )

    spec: dict[str, Any] = {
        "part_key": part_key,
        "family": raw["family"],
        "package": raw.get("package"),
        "nominal": raw.get("nominal"),
        "unit": raw.get("unit"),
        "distribution": raw.get("distribution", "normal_3sigma"),
        "tolerances": part_tols,
        "resolved_initial_ti": resolved_ti,
        "ratings": dict(raw.get("ratings") or {}),
    }
    if "esr_ohm" in raw:
        spec["esr_ohm"] = dict(raw["esr_ohm"])
    return spec


def derated_resistor_power(
    p_rated_25c_w: float,
    ambient_c: float,
    *,
    tolerances: dict[str, Any] | None = None,
    family: str = "resistor_chip",
) -> float:
    """Compute IPC-9592B derated resistor power (W) at ``ambient_c``.

    Uses ``derating_limits[family]`` from ``models/tolerances.yaml``:
    ``P_allow(T) = P_rated_25C * power_rms_max_ratio * thermal_factor(T)`` where
    ``thermal_factor`` is 1.0 below ``t1_c``, 0.0 above ``t2_c``, and linear between.
    For ``resistor_chip`` (``0.50``, ``t1=70 C``, ``t2=125 C``), at 85 C the factor is
    ``0.50 * (125 - 85) / (125 - 70) = 0.363636...`` (36.36% of 25 C rating).
    """
    if p_rated_25c_w < 0.0 or not math.isfinite(p_rated_25c_w):
        raise ValueError(f"p_rated_25c_w must be finite and >= 0, got {p_rated_25c_w!r}")
    if not math.isfinite(ambient_c):
        raise ValueError(f"ambient_c must be finite, got {ambient_c!r}")

    tol_data = tolerances if tolerances is not None else load_tolerances()
    limits = tol_data["derating_limits"]
    if family not in limits:
        raise KeyError(f"Derating family '{family}' not found in tolerances.yaml")

    fam = limits[family]
    power_ratio = float(fam["power_rms_max_ratio"])
    t1_c = float(fam["t1_c"])
    t2_c = float(fam["t2_c"])
    if t2_c <= t1_c:
        raise ValueError(f"Invalid thermal derating temperatures for '{family}': t1={t1_c}, t2={t2_c}")

    if ambient_c <= t1_c:
        thermal_factor = 1.0
    elif ambient_c >= t2_c:
        thermal_factor = 0.0
    else:
        thermal_factor = (t2_c - ambient_c) / (t2_c - t1_c)

    return float(p_rated_25c_w) * power_ratio * thermal_factor


def interpolate_ppp_limit(
    part_key: str,
    tp_s: float,
    *,
    tolerances: dict[str, Any] | None = None,
) -> float:
    """Log-log interpolate TVS peak pulse power limit (W) at pulse width ``tp_s``.

    Reads ``ratings.ppp_curve_tp_s`` and ``ratings.ppp_curve_w`` for ``part_key`` from
    ``models/tolerances.yaml`` and clamps ``tp_s`` to the curve endpoints.
    """
    if tp_s <= 0.0 or not math.isfinite(tp_s):
        raise ValueError(f"tp_s must be finite and > 0, got {tp_s!r}")

    spec = load_part_param_specs(part_key, tolerances=tolerances)
    ratings = spec["ratings"]
    if "ppp_curve_tp_s" not in ratings or "ppp_curve_w" not in ratings:
        raise KeyError(
            f"Part '{part_key}' missing 'ppp_curve_tp_s' / 'ppp_curve_w' in tolerances.yaml"
        )

    tps = [float(x) for x in ratings["ppp_curve_tp_s"]]
    ps = [float(y) for y in ratings["ppp_curve_w"]]
    if len(tps) < 2 or len(tps) != len(ps):
        raise ValueError(f"Invalid Ppp curve lengths for '{part_key}': tp={len(tps)}, w={len(ps)}")
    if any(t <= 0.0 or not math.isfinite(t) for t in tps):
        raise ValueError(f"ppp_curve_tp_s must contain finite positive values for '{part_key}'")
    if any(p <= 0.0 or not math.isfinite(p) for p in ps):
        raise ValueError(f"ppp_curve_w must contain finite positive values for '{part_key}'")
    if any(tps[i] >= tps[i + 1] for i in range(len(tps) - 1)):
        raise ValueError(f"ppp_curve_tp_s must be strictly increasing for '{part_key}'")

    if tp_s <= tps[0]:
        return ps[0]
    if tp_s >= tps[-1]:
        return ps[-1]

    log_tp = math.log10(tp_s)
    for i in range(len(tps) - 1):
        if tps[i] <= tp_s <= tps[i + 1]:
            x0, x1 = math.log10(tps[i]), math.log10(tps[i + 1])
            y0, y1 = math.log10(ps[i]), math.log10(ps[i + 1])
            frac = (log_tp - x0) / (x1 - x0)
            return 10.0 ** (y0 + frac * (y1 - y0))

    raise RuntimeError(f"Interpolation failed unexpectedly for '{part_key}' at tp_s={tp_s}")


def validate_metrics_csv(
    path: str | Path,
    required_columns: Sequence[str] = (),
    *,
    allow_empty: bool = False,
    numeric_columns: Sequence[str] = (),
    reject_nan: bool = True,
) -> list[dict[str, str]]:
    """Validate a metrics CSV file strictly and return its parsed rows.

    Raises ``FileNotFoundError`` if missing, or ``ValueError`` if empty (unless
    ``allow_empty=True``), missing required/numeric columns, or containing non-numeric,
    NaN, or infinite values in ``numeric_columns``.
    """
    csv_path = Path(path)
    if not csv_path.exists():
        raise FileNotFoundError(f"Metrics CSV not found: {csv_path}")

    with csv_path.open("r", encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh)
        if not reader.fieldnames:
            raise ValueError(f"Metrics CSV has no header row: {csv_path}")
        fieldnames = list(reader.fieldnames)
        missing_req = [col for col in required_columns if col not in fieldnames]
        if missing_req:
            raise ValueError(f"Metrics CSV {csv_path} missing required columns: {missing_req}")
        missing_num = [col for col in numeric_columns if col not in fieldnames]
        if missing_num:
            raise ValueError(f"Metrics CSV {csv_path} missing numeric columns: {missing_num}")
        rows = list(reader)

    if not rows and not allow_empty:
        raise ValueError(f"Metrics CSV is empty (0 data rows): {csv_path}")

    if numeric_columns:
        for idx, row in enumerate(rows, start=2):
            for col in numeric_columns:
                raw_val = (row.get(col) or "").strip()
                if raw_val == "":
                    raise ValueError(
                        f"Metrics CSV {csv_path} line {idx} has blank value in numeric column '{col}'"
                    )
                try:
                    val = float(raw_val)
                except ValueError as exc:
                    raise ValueError(
                        f"Metrics CSV {csv_path} line {idx} column '{col}' is not numeric: {raw_val!r}"
                    ) from exc
                if reject_nan and not math.isfinite(val):
                    raise ValueError(
                        f"Metrics CSV {csv_path} line {idx} column '{col}' has non-finite value: {val!r}"
                    )

    return rows
