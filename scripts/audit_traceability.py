"""Audit end-to-end traceability across requirements, tests, reports, BOM, and metrics CSVs.

Usage:
    uv run python scripts/audit_traceability.py
    uv run python scripts/audit_traceability.py --strict
    uv run python scripts/audit_traceability.py --strict --json
"""

from __future__ import annotations

import argparse
import csv
import json
import math
from pathlib import Path
import re
import sys
from typing import Any

import yaml

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from sim.engines.schema import Status, load_tolerances, validate_metrics_csv

REQ_ID_RE = re.compile(r"\b(REQ-(?:FUNC|SAFE)-[A-Z0-9]+-\d+)\b")
REQ_RANGE_RE = re.compile(r"\b(REQ-(?:FUNC|SAFE)-[A-Z0-9]+-)(\d+)\s*(?:\.\.|[–—-])\s*(\d+)\b")
GAP_ID_RE = re.compile(r"\b(GAP-[A-Z]-\d+)\b")
VERIF_TOKEN_SPLIT_RE = re.compile(r"[,/;\s+|]+")

# Token patterns for RefDes expansion in Report 02 tables.
_REF_FULL_RANGE_RE = re.compile(r"\b([A-Z]+)(\d+)\s*(?:[–—-]|\.\.)\s*([A-Z]+)(\d+)\b")
_REF_SHORT_RANGE_RE = re.compile(r"\b([A-Z]+)(\d+)\s*(?:[–—-]|\.\.)\s*(\d+)\b")
_REF_SINGLE_RE = re.compile(r"\b([A-Z]+)(\d+)\b")
_VALID_PREFIXES = frozenset({"C", "D", "F", "J", "LED", "NT", "Q", "R", "RV", "TH", "TP", "U"})

# Summary CSV schema contracts: filename -> (required_columns, strict_numeric_columns, allow_inf_na_columns)
SUMMARY_CSV_SCHEMAS: dict[str, tuple[tuple[str, ...], tuple[str, ...], tuple[str, ...]]] = {
    "u01_tl431_qual.csv": (("metric", "value", "limit", "status"), ("value",), ()),
    "u02_pmos_qual.csv": (("device", "vgs_th_V", "rds_on_3a_ohm", "i_body_1V_A", "status"), ("vgs_th_V", "rds_on_3a_ohm", "i_body_1V_A"), ()),
    "u03_switches_qual.csv": (("device", "temp_c", "primary_val", "secondary_val", "limit", "status"), ("temp_c",), ()),
    "u04_tvs_zeners_qual.csv": (("device", "metric", "value", "limit", "status"), ("value",), ()),
    "u05_ams1117_qual.csv": (("metric", "value", "limit", "status"), ("value",), ()),
    "u05_ams1117_esr_sweep.csv": (("esr_ohm", "fc_hz", "phase_margin_deg", "gain_margin_db", "in_tantalum_band", "status"), ("esr_ohm", "fc_hz", "phase_margin_deg", "gain_margin_db"), ()),
    "int01_nom.csv": (("metric", "analytical", "spice", "pct_diff", "limit", "status"), ("spice",), ()),
    "int01_wcca.csv": (("metric", "nominal", "eva_min", "eva_max", "limit", "status"), ("nominal", "eva_min", "eva_max"), ()),
    "int01_flt.csv": (("scenario", "v_jet_pk", "v_pd_pk", "vds_q301_pk", "vds_q303_pk", "p_q301_pk", "p_r319_pk", "p_r320_pk", "vce_q302_pk", "vka_u301_pk", "v_c301_pk", "v_c308_pk", "i_fault_pk", "i2t_a2s", "ring_verdict", "status"), ("v_jet_pk", "v_pd_pk", "vds_q301_pk", "vds_q303_pk", "p_r319_pk", "p_r320_pk", "v_c301_pk", "v_c308_pk"), ()),
    "int02_nom.csv": (("metric", "analytical", "spice", "pct_diff", "limit", "status"), ("spice",), ()),
    "int02_wcca.csv": (("metric", "nominal", "eva_min", "eva_max", "mc_mean", "mc_std", "mc_pi_min", "mc_pi_max", "limit", "status"), ("nominal", "eva_min", "eva_max", "mc_mean", "mc_std", "mc_pi_min", "mc_pi_max"), ()),
    "int02_flt.csv": (("scenario", "target_pin", "v_thevenin_v", "v_pin_clamped_v", "i_esd_ua", "v_r109_pk_v", "p_r109_pk_w", "limit", "status"), ("v_thevenin_v", "v_pin_clamped_v", "i_esd_ua", "v_r109_pk_v", "p_r109_pk_w"), ()),
    "int03_nom.csv": (("metric", "analytical", "spice", "pct_diff", "limit", "status"), ("spice",), ()),
    "int03_wcca.csv": (("metric", "nominal", "eva_min", "eva_max", "mc_mean", "mc_std", "mc_pi_min", "mc_pi_max", "limit", "status"), ("nominal", "eva_min", "eva_max", "mc_mean", "mc_std", "mc_pi_min", "mc_pi_max"), ()),
    "int03_flt.csv": (("scenario", "v_lgrip_max_v", "i_q401_max_ua", "i_f403_pk_a", "i2t_a2s", "limit", "status"), ("v_lgrip_max_v", "i_q401_max_ua", "i_f403_pk_a", "i2t_a2s"), ()),
    "int04_nom.csv": (("metric", "analytical", "spice", "pct_diff", "limit", "status"), (), ()),
    "int04_esr_bode.csv": (("temp_c", "esr_ohm", "fz_ana_hz", "fc_hz", "pm_deg", "gm_db", "in_tantalum_band", "status"), ("temp_c", "esr_ohm", "fz_ana_hz", "fc_hz", "pm_deg", "gm_db"), ()),
    "int04_flt.csv": (("scenario", "v3v3_peak_v", "v3v3_crowbar_v", "i_f501_fault_a", "p_q501_fault_w", "f501_clear_s", "i2t_f501_a2s", "e_q501_j", "i_gpio_pullup_max_ma", "i_pu_agg_ma", "c501_50v_pct", "c503_16v_pct", "status"), ("v3v3_peak_v", "v3v3_crowbar_v", "i_f501_fault_a", "p_q501_fault_w", "i_gpio_pullup_max_ma", "i_pu_agg_ma"), ("f501_clear_s", "i2t_f501_a2s", "e_q501_j")),
    "int05_nom.csv": (("metric", "analytical", "spice", "pct_diff", "limit", "status"), ("spice",), ()),
    "int05_flt.csv": (("scenario", "v_48v_pk", "v_larm_pk", "i_inrush_pk", "p_d103_pk", "p_d101_pk", "e_tvs_tot_mj", "ppp_65pct_w", "p_r112_pk_w", "ring_verdict", "status"), ("v_48v_pk", "v_larm_pk", "i_inrush_pk", "p_d103_pk", "p_d101_pk", "e_tvs_tot_mj", "p_r112_pk_w"), ("ppp_65pct_w",)),
    "sys01_gnd_coupling.csv": (("scenario", "v_gnd_diff_pk_v", "v_gnda_shift_pk_mv", "i_q401_false_pk_ua", "v_relay_in_drop_v", "v_lgrip_in_bounce_pk_v", "v_19v_jet_droop_min_v", "i_nt101_pk_a", "status"), ("v_gnd_diff_pk_v", "i_q401_false_pk_ua", "v_relay_in_drop_v", "v_lgrip_in_bounce_pk_v", "v_19v_jet_droop_min_v", "i_nt101_pk_a"), ()),
    "sys02_sequencing.csv": (("scenario", "temp_c", "solver", "v_lgrip_seq_max_v", "i_q401_seq_max_ua", "v_gpio_unpowered_max_v", "i_esd_seq_max_ma", "status"), ("temp_c", "v_lgrip_seq_max_v", "i_q401_seq_max_ua", "v_gpio_unpowered_max_v", "i_esd_seq_max_ma"), ()),
    "sys03_fault_prop.csv": (("scenario", "v_3v3_peak_v", "v_bus_voltage_pk_v", "v_estop_ok_pk_v", "v_adcv19_pk_v", "i_esd_gpio15_pk_ma", "i_esd_gpio6_pk_ma", "i_esd_ads1115_pk_ma", "status"), ("v_3v3_peak_v", "v_bus_voltage_pk_v", "v_estop_ok_pk_v", "v_adcv19_pk_v", "i_esd_gpio15_pk_ma", "i_esd_gpio6_pk_ma", "i_esd_ads1115_pk_ma"), ()),
}


def method_requires_hil(verif_method: str) -> bool:
    """Return True if a verification method string includes a standalone T/TEST token."""
    tokens = {
        tok
        for tok in VERIF_TOKEN_SPLIT_RE.split(str(verif_method).upper().strip())
        if tok
    }
    return bool({"T", "TEST"} & tokens)


def find_collapsed_req_ranges(text: str) -> list[str]:
    """Return any collapsed REQ-*-XX..YY ranges found in ``text``."""
    return [m.group(0) for m in REQ_RANGE_RE.finditer(text)]


def expand_req_range(token: str) -> list[str]:
    """Expand a collapsed range like ``REQ-FUNC-SENS-02..04`` into explicit IDs."""
    m = REQ_RANGE_RE.fullmatch(token.strip().strip("`"))
    if not m:
        return REQ_ID_RE.findall(token)
    prefix, start_s, end_s = m.group(1), m.group(2), m.group(3)
    width = len(start_s)
    start_i, end_i = int(start_s), int(end_s)
    if end_i < start_i:
        return []
    return [f"{prefix}{i:0{width}d}" for i in range(start_i, end_i + 1)]


def expand_bom_ref_text(text: str) -> set[str]:
    """Expand a RefDes cell like ``R101–R108, R110/111, D301, D308`` into individual RefDes."""
    # Remove parenthetical notes like "(x11)", "(alt)", "(4x)" so digits aren't misparsed.
    cleaned = re.sub(r"\([^)]*\)", " ", text.replace("`", " "))
    refs: set[str] = set()

    # Handle comma / semicolon / 'and' separated segments while carrying last prefix across slash lists.
    for seg in re.split(r"[,;]+|\band\b", cleaned):
        seg = seg.strip()
        if not seg:
            continue
        # Slash-separated short lists: e.g., R204/R210, R405/406, C104/105/106
        parts = [p.strip() for p in seg.split("/") if p.strip()]
        last_prefix: str | None = None
        for part in parts:
            # First expand full ranges like C101-C104 or D105–D107
            consumed = part
            for m in _REF_FULL_RANGE_RE.finditer(part):
                p1, n1_s, p2, n2_s = m.group(1), m.group(2), m.group(3), m.group(4)
                if p1 in _VALID_PREFIXES and p1 == p2:
                    n1, n2 = int(n1_s), int(n2_s)
                    if n1 <= n2 and (n2 - n1) <= 200:
                        for idx in range(n1, n2 + 1):
                            refs.add(f"{p1}{idx}")
                        last_prefix = p1
                    consumed = consumed.replace(m.group(0), " ")
            # Then short ranges like C104–106 or R331-334
            for m in _REF_SHORT_RANGE_RE.finditer(consumed):
                p1, n1_s, n2_s = m.group(1), m.group(2), m.group(3)
                if p1 in _VALID_PREFIXES:
                    n1, n2 = int(n1_s), int(n2_s)
                    if n1 <= n2 and (n2 - n1) <= 200:
                        for idx in range(n1, n2 + 1):
                            refs.add(f"{p1}{idx}")
                        last_prefix = p1
                    consumed = consumed.replace(m.group(0), " ")
            # Then single refs like R109, LED401, TP301
            found_single = False
            for m in _REF_SINGLE_RE.finditer(consumed):
                pfx, num_s = m.group(1), m.group(2)
                if pfx in _VALID_PREFIXES:
                    refs.add(f"{pfx}{int(num_s)}")
                    last_prefix = pfx
                    found_single = True
            # Handle bare trailing number after slash, e.g. "R405/406"
            if not found_single and last_prefix and re.fullmatch(r"\d+", consumed.strip()):
                refs.add(f"{last_prefix}{int(consumed.strip())}")
    return refs


def extract_requirements(req_dir: Path) -> dict[str, dict[str, Any]]:
    """Parse all normative ``REQ-*`` table rows from ``docs/02-requirements/*.md``."""
    reqs: dict[str, dict[str, Any]] = {}
    for fname, method_idx in (("functional.md", 4), ("performance-safety.md", 5)):
        path = req_dir / fname
        if not path.exists():
            continue
        for line in path.read_text(encoding="utf-8").splitlines():
            m = re.match(r"^\|\s*\*\*`(REQ-[A-Z0-9-]+)`\*\*\s*\|", line)
            if not m:
                continue
            rid = m.group(1)
            cols = [c.strip() for c in line.strip().strip("|").split("|")]
            if len(cols) <= method_idx:
                raise ValueError(f"Malformed requirement row in {path}: {line}")
            method = cols[method_idx].strip("` ")
            reqs[rid] = {
                "method": method,
                "requires_hil": method_requires_hil(method),
                "source": fname,
            }
    return reqs


def extract_gaps(gaps_path: Path) -> set[str]:
    """Parse all ``GAP-*`` IDs defined in ``docs/02-requirements/gaps.md``."""
    if not gaps_path.exists():
        return set()
    gaps: set[str] = set()
    for line in gaps_path.read_text(encoding="utf-8").splitlines():
        m = re.match(r"^\|\s*\*\*`(GAP-[A-Z]-\d+)`\*\*\s*\|", line)
        if m:
            gaps.add(m.group(1))
    return gaps


def extract_bom_refs(bom_path: Path) -> set[str]:
    """Parse all unique non-power RefDes strings from ``PDB_MERGED_BOM_safety.csv``."""
    refs: set[str] = set()
    with bom_path.open("r", encoding="utf-8-sig", newline="") as fh:
        for row in csv.DictReader(fh):
            raw = row.get("Reference") or ""
            for token in raw.split(","):
                tok = token.strip()
                if tok:
                    refs.add(tok)
    return refs


def extract_test_doc_verifies(tests_doc_dir: Path) -> tuple[set[str], list[str]]:
    """Extract explicit REQ-* IDs and any collapsed ranges from ``Verifies:`` lines."""
    found: set[str] = set()
    collapsed: list[str] = []
    for path in sorted(tests_doc_dir.glob("*.md")):
        for line in path.read_text(encoding="utf-8").splitlines():
            if "Verifies:" not in line:
                continue
            collapsed.extend(f"{path.name}: {tok}" for tok in find_collapsed_req_ranges(line))
            line_no_ranges = REQ_RANGE_RE.sub(" ", line)
            found.update(REQ_ID_RE.findall(line_no_ranges))
    return found, collapsed


def extract_config_verifies(tests_dir: Path) -> tuple[set[str], dict[str, list[str]]]:
    """Extract ``verifies:`` lists from ``tests/{integration,system}/*/config.yaml``."""
    found: set[str] = set()
    per_block: dict[str, list[str]] = {}
    for sub in ("integration", "system"):
        sub_dir = tests_dir / sub
        if not sub_dir.exists():
            continue
        for cfg in sorted(sub_dir.glob("*/config.yaml")):
            data = yaml.safe_load(cfg.read_text(encoding="utf-8")) or {}
            verifies = list(data.get("verifies") or [])
            per_block[cfg.parent.name] = [str(v) for v in verifies]
            found.update(str(v) for v in verifies)
    return found, per_block


def audit_report01(
    report01_path: Path,
    reqs: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    """Verify all REQ-* IDs appear explicitly in Report 01 and honor the HIL gate."""
    if not report01_path.exists():
        return {
            "exists": False,
            "found_count": 0,
            "missing": sorted(reqs.keys()),
            "orphans": [],
            "collapsed_ranges": [],
            "hil_gate_violations": [],
        }

    text = report01_path.read_text(encoding="utf-8")
    collapsed = find_collapsed_req_ranges(text)

    found: set[str] = set()
    hil_violations: list[str] = []
    for line in text.splitlines():
        if not line.lstrip().startswith("|"):
            continue
        cols = [c.strip() for c in line.strip().strip("|").split("|")]
        if not cols or cols[0].startswith(":---") or cols[0].lower().startswith("req id"):
            continue
        row_col0_no_ranges = REQ_RANGE_RE.sub(" ", cols[0])
        row_reqs = REQ_ID_RE.findall(row_col0_no_ranges)
        if not row_reqs:
            continue
        found.update(row_reqs)
        # Find Status column (second-to-last column in the unified 10-col table, or header-matched)
        status_cell = cols[-2] if len(cols) >= 2 else ""
        status_upper = status_cell.upper().replace("*", "").strip()
        for rid in row_reqs:
            meta = reqs.get(rid)
            if meta and meta["requires_hil"]:
                # Violation if the status claims bare PASS / SIM_PASS without HIL PENDING or HIL_PASS.
                is_bare_pass = (
                    status_upper == Status.PASS
                    or status_upper == Status.SIM_PASS
                    or (
                        status_upper.startswith("PASS")
                        and "HIL PENDING" not in status_upper
                        and "HIL_PASS" not in status_upper
                    )
                )
                if is_bare_pass:
                    hil_violations.append(f"{rid}: {status_cell}")

    expected = set(reqs.keys())
    return {
        "exists": True,
        "found_count": len(found & expected),
        "missing": sorted(expected - found),
        "orphans": sorted(found - expected),
        "collapsed_ranges": collapsed,
        "hil_gate_violations": hil_violations,
    }


def audit_report02_bom(report02_path: Path, bom_refs: set[str]) -> dict[str, Any]:
    """Verify all BOM RefDes appear in ``02-eee-stress-derating-audit.md`` tables."""
    if not report02_path.exists():
        return {
            "exists": False,
            "covered_count": 0,
            "bom_total": len(bom_refs),
            "missing": sorted(bom_refs),
            "extra_tokens": [],
        }

    found_refs: set[str] = set()
    for line in report02_path.read_text(encoding="utf-8").splitlines():
        if not line.lstrip().startswith("|"):
            continue
        cols = [c.strip() for c in line.strip().strip("|").split("|")]
        if not cols or cols[0].startswith(":---"):
            continue
        first_col_low = cols[0].lower()
        if any(k in first_col_low for k in ("refdes", "boundary", "sheet", "category", "summary")):
            continue
        found_refs.update(expand_bom_ref_text(cols[0]))

    covered = found_refs & bom_refs
    missing = sorted(bom_refs - found_refs)
    extra = sorted(found_refs - bom_refs)
    return {
        "exists": True,
        "covered_count": len(covered),
        "bom_total": len(bom_refs),
        "missing": missing,
        "extra_tokens": extra,
    }


def audit_report04_gaps(
    reports_dir: Path,
    gaps: set[str],
    *,
    prefer_report04_only: bool = True,
) -> dict[str, Any]:
    """Verify every ``GAP-*`` ID appears in Report 04 (or Reports 01–04 if disabled)."""
    r04 = reports_dir / "04-recommendations.md"
    if not r04.exists():
        return {
            "exists": False,
            "covered_count": 0,
            "total": len(gaps),
            "missing": sorted(gaps),
            "orphans": [],
        }
    if prefer_report04_only:
        text = r04.read_text(encoding="utf-8")
    else:
        text = "\n".join(p.read_text(encoding="utf-8") for p in sorted(reports_dir.glob("*.md")))
    found = set(GAP_ID_RE.findall(text))
    return {
        "exists": True,
        "covered_count": len(found & gaps),
        "total": len(gaps),
        "missing": sorted(gaps - found),
        "orphans": sorted(found - gaps),
    }


def audit_metrics_csvs(metrics_dir: Path) -> dict[str, Any]:
    """Validate schemas and numeric integrity of all summary CSVs in ``results/metrics/``."""
    checked = 0
    errors: list[str] = []
    warnings: list[str] = []

    for fname, (req_cols, num_cols, flex_cols) in sorted(SUMMARY_CSV_SCHEMAS.items()):
        path = metrics_dir / fname
        if not path.exists():
            errors.append(f"Missing metrics CSV: {fname}")
            continue
        checked += 1
        try:
            rows = validate_metrics_csv(
                path,
                required_columns=req_cols,
                numeric_columns=num_cols,
                reject_nan=True,
            )
        except (FileNotFoundError, ValueError) as exc:
            errors.append(str(exc))
            continue

        # Validate flexible numeric columns (allow INF, blank, or N/A note strings when documented).
        if flex_cols:
            with path.open("r", encoding="utf-8-sig", newline="") as fh:
                hdr = csv.DictReader(fh).fieldnames or []
            missing_flex = [c for c in flex_cols if c not in hdr]
            if missing_flex:
                errors.append(f"Metrics CSV {fname} missing columns: {missing_flex}")
            else:
                for idx, row in enumerate(rows, start=2):
                    for col in flex_cols:
                        raw = (row.get(col) or "").strip()
                        if raw == "" or raw.upper().startswith("N/A") or raw.upper() == "INF":
                            continue
                        try:
                            val = float(raw)
                        except ValueError:
                            errors.append(f"{fname} line {idx} col '{col}' unexpected token: {raw!r}")
                            continue
                        if math.isnan(val):
                            errors.append(f"{fname} line {idx} col '{col}' is NaN")

    # Flag any unexpected non-wave, non-mc summary CSV files we don't know about.
    for path in sorted(metrics_dir.glob("*.csv")):
        name = path.name
        if name.endswith("_wave.csv") or name.endswith("_mc_samples.csv"):
            continue
        if name not in SUMMARY_CSV_SCHEMAS:
            warnings.append(f"Unregistered summary CSV (no schema contract): {name}")

    return {"checked": checked, "errors": errors, "warnings": warnings}


def run_audit(
    *,
    repo_root: Path = REPO_ROOT,
    reports_dir: Path | None = None,
    metrics_dir: Path | None = None,
    docs_dir: Path | None = None,
    bom_path: Path | None = None,
    tests_dir: Path | None = None,
) -> dict[str, Any]:
    """Execute the full traceability audit and return a structured dictionary."""
    docs_root = docs_dir or (repo_root / "docs")
    rep_dir = reports_dir or (repo_root / "results" / "reports")
    met_dir = metrics_dir or (repo_root / "results" / "metrics")
    bom_file = bom_path or (repo_root / "circuits" / "PDB_MERGED" / "PDB_MERGED_BOM_safety.csv")
    t_dir = tests_dir or (repo_root / "tests")

    tol_ok = True
    tol_error: str | None = None
    try:
        load_tolerances(repo_root / "models" / "tolerances.yaml")
    except Exception as exc:
        tol_ok = False
        tol_error = str(exc)

    reqs = extract_requirements(docs_root / "02-requirements")
    gaps = extract_gaps(docs_root / "02-requirements" / "gaps.md")
    bom_refs = extract_bom_refs(bom_file) if bom_file.exists() else set()

    doc_verifies, doc_collapsed = extract_test_doc_verifies(docs_root / "03-tests")
    cfg_verifies, cfg_per_block = extract_config_verifies(t_dir)
    expected_reqs = set(reqs.keys())

    # Integration + system requirements (exclude unit-only REQ-FUNC-UNIT-* from config.yaml check)
    int_sys_reqs = {r for r in expected_reqs if not r.startswith("REQ-FUNC-UNIT-")}

    r01 = audit_report01(rep_dir / "01-traceability-wcca-matrix.md", reqs)
    r02 = audit_report02_bom(rep_dir / "02-eee-stress-derating-audit.md", bom_refs)
    r04 = audit_report04_gaps(rep_dir, gaps, prefer_report04_only=True)
    csv_audit = audit_metrics_csvs(met_dir)

    errors: list[str] = []
    if not tol_ok:
        errors.append(f"tolerances.yaml failed validation: {tol_error}")
    if doc_collapsed:
        errors.append(f"Collapsed REQ ranges in docs/03-tests: {doc_collapsed}")
    missing_doc_verifies = sorted(expected_reqs - doc_verifies)
    orphan_doc_verifies = sorted(doc_verifies - expected_reqs)
    if missing_doc_verifies:
        errors.append(f"REQ-* missing from docs/03-tests Verifies lines: {missing_doc_verifies}")
    if orphan_doc_verifies:
        errors.append(f"Orphan REQ-* in docs/03-tests Verifies lines: {orphan_doc_verifies}")

    missing_cfg_verifies = sorted(int_sys_reqs - cfg_verifies)
    orphan_cfg_verifies = sorted(cfg_verifies - expected_reqs)
    if missing_cfg_verifies:
        errors.append(f"Integration/system REQ-* missing from config.yaml verifies: {missing_cfg_verifies}")
    if orphan_cfg_verifies:
        errors.append(f"Orphan REQ-* in config.yaml verifies: {orphan_cfg_verifies}")

    if not r01["exists"]:
        errors.append("Missing results/reports/01-traceability-wcca-matrix.md")
    if r01["missing"]:
        errors.append(f"REQ-* missing from Report 01: {r01['missing']}")
    if r01["orphans"]:
        errors.append(f"Orphan REQ-* in Report 01: {r01['orphans']}")
    if r01["collapsed_ranges"]:
        errors.append(f"Collapsed REQ ranges in Report 01: {r01['collapsed_ranges']}")
    if r01["hil_gate_violations"]:
        errors.append(f"HIL-gate violations (bare PASS on T-method REQ) in Report 01: {r01['hil_gate_violations']}")

    if not r04["exists"]:
        errors.append("Missing results/reports/04-recommendations.md")
    if r04["missing"]:
        errors.append(f"GAP-* missing from Report 04: {r04['missing']}")
    if r04["orphans"]:
        errors.append(f"Orphan GAP-* in Report 04: {r04['orphans']}")

    if not bom_file.exists():
        errors.append(f"Missing BOM CSV: {bom_file}")
    if not r02["exists"]:
        errors.append("Missing results/reports/02-eee-stress-derating-audit.md")
    if r02["missing"]:
        errors.append(f"BOM RefDes missing from Report 02 ({len(r02['missing'])}): {r02['missing'][:20]}")

    errors.extend(csv_audit["errors"])

    return {
        "tolerances_ok": tol_ok,
        "req_total": len(expected_reqs),
        "req_t_method_total": sum(1 for m in reqs.values() if m["requires_hil"]),
        "docs_tests_verifies": {
            "covered": len(doc_verifies & expected_reqs),
            "missing": missing_doc_verifies,
            "orphans": orphan_doc_verifies,
            "collapsed_ranges": doc_collapsed,
        },
        "config_yaml_verifies": {
            "covered_int_sys": len(cfg_verifies & int_sys_reqs),
            "total_int_sys": len(int_sys_reqs),
            "missing": missing_cfg_verifies,
            "orphans": orphan_cfg_verifies,
            "blocks": len(cfg_per_block),
        },
        "report01": r01,
        "report02_bom": r02,
        "report04_gaps": r04,
        "metrics_csv": csv_audit,
        "error_count": len(errors),
        "errors": errors,
        "ok": len(errors) == 0,
    }


def _print_human_summary(res: dict[str, Any]) -> None:
    print("=== PDB Traceability & Schema Audit ===")
    print(f"tolerances.yaml : {'OK' if res['tolerances_ok'] else 'FAIL'}")
    print(
        f"REQ-* total     : {res['req_total']} "
        f"(T-method requiring HIL gate: {res['req_t_method_total']})"
    )
    dt = res["docs_tests_verifies"]
    print(f"docs/03-tests   : {dt['covered']}/{res['req_total']} REQ-* covered")
    cfg = res["config_yaml_verifies"]
    print(
        f"config.yaml     : {cfg['covered_int_sys']}/{cfg['total_int_sys']} "
        f"int/sys REQ-* covered across {cfg['blocks']} blocks"
    )
    r01 = res["report01"]
    print(
        f"Report 01       : {r01['found_count']}/{res['req_total']} REQ-* explicit | "
        f"collapsed={len(r01['collapsed_ranges'])} | hil_violations={len(r01['hil_gate_violations'])}"
    )
    r04 = res["report04_gaps"]
    print(f"Report 04 GAP-* : {r04['covered_count']}/{r04['total']} GAP-* covered")
    r02 = res["report02_bom"]
    extra_note = f" (extra tokens: {len(r02['extra_tokens'])})" if r02["extra_tokens"] else ""
    print(f"Report 02 BOM   : {r02['covered_count']}/{r02['bom_total']} RefDes covered{extra_note}")
    mc = res["metrics_csv"]
    print(
        f"Metrics CSVs    : {mc['checked']} checked | "
        f"errors={len(mc['errors'])} | warnings={len(mc['warnings'])}"
    )
    if mc["warnings"]:
        for w in mc["warnings"]:
            print(f"  WARN: {w}")
    if res["errors"]:
        print(f"\nFAILED ({res['error_count']} issue(s)):")
        for err in res["errors"]:
            print(f"  ERROR: {err}")
    else:
        print("\nALL TRACEABILITY & SCHEMA CHECKS PASSED.")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Audit PDB traceability, BOM coverage, and CSV schemas.")
    parser.add_argument("--strict", action="store_true", help="Exit non-zero on any error/missing coverage.")
    parser.add_argument("--json", action="store_true", help="Print JSON summary instead of human text.")
    parser.add_argument("--reports-dir", type=Path, default=None, help="Override results/reports directory.")
    parser.add_argument("--metrics-dir", type=Path, default=None, help="Override results/metrics directory.")
    args = parser.parse_args(argv)

    result = run_audit(reports_dir=args.reports_dir, metrics_dir=args.metrics_dir)
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        _print_human_summary(result)

    if args.strict and not result["ok"]:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
