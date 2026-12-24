"""Tests for scripts/audit_traceability.py expansion and synthetic failure detection."""

from __future__ import annotations

from pathlib import Path
import sys

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scripts.audit_traceability import (
    audit_report01,
    audit_report02_bom,
    audit_report04_gaps,
    expand_bom_ref_text,
    expand_req_range,
    extract_bom_refs,
    extract_gaps,
    extract_requirements,
    find_collapsed_req_ranges,
)


def test_expand_req_range_and_detect_collapsed() -> None:
    assert expand_req_range("REQ-FUNC-SENS-02..04") == [
        "REQ-FUNC-SENS-02",
        "REQ-FUNC-SENS-03",
        "REQ-FUNC-SENS-04",
    ]
    assert expand_req_range("REQ-SAFE-DER-01..03") == [
        "REQ-SAFE-DER-01",
        "REQ-SAFE-DER-02",
        "REQ-SAFE-DER-03",
    ]
    assert find_collapsed_req_ranges("Tracks `REQ-FUNC-SENS-02..04` and `REQ-SAFE-DER-01..03`.") == [
        "REQ-FUNC-SENS-02..04",
        "REQ-SAFE-DER-01..03",
    ]
    assert find_collapsed_req_ranges("Explicit `REQ-FUNC-SENS-02`, `REQ-FUNC-SENS-03`.") == []


def test_expand_bom_ref_text() -> None:
    assert expand_bom_ref_text("`C101`–`C104`, `D301, D308`") == {
        "C101", "C102", "C103", "C104", "D301", "D308",
    }
    assert expand_bom_ref_text("`C104–106`, `R405/406`, `LED402–LED405`") == {
        "C104", "C105", "C106", "R405", "R406", "LED402", "LED403", "LED404", "LED405",
    }
    assert expand_bom_ref_text("`Q301` (alt eval)") == {"Q301"}
    assert expand_bom_ref_text("`NT101`, `RV301`, `TH101`, `TP301`–`TP303`") == {
        "NT101", "RV301", "TH101", "TP301", "TP302", "TP303",
    }


def test_repo_inventory_counts() -> None:
    reqs = extract_requirements(REPO_ROOT / "docs" / "02-requirements")
    gaps = extract_gaps(REPO_ROOT / "docs" / "02-requirements" / "gaps.md")
    bom = extract_bom_refs(REPO_ROOT / "circuits" / "PDB_MERGED" / "PDB_MERGED_BOM_safety.csv")
    assert len(reqs) == 49
    assert len(gaps) == 16
    assert len(bom) == 273
    assert "F501" in bom
    assert "C501" in bom
    assert "C503" in bom
    assert "D601" in bom
    assert "F601" in bom


def test_audit_catches_missing_collapsed_and_hil_violations(tmp_path: Path) -> None:
    reqs = {
        "REQ-FUNC-19V-01": {"method": "S + A + T", "requires_hil": True, "source": "functional.md"},
        "REQ-FUNC-19V-02": {"method": "S + A", "requires_hil": False, "source": "functional.md"},
        "REQ-FUNC-19V-03": {"method": "S + A", "requires_hil": False, "source": "functional.md"},
    }
    r01 = tmp_path / "01-traceability-wcca-matrix.md"
    r01.write_text(
        "\n".join([
            "| Req ID | Summary | Block | Method | Ana | SPICE | WC | Limit | Status | Ev |",
            "| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |",
            "| `REQ-FUNC-19V-01` | Test | `B` | `S+A+T` | 1 | 1 | 1 | 1 | **PASS** | x |",
            "| `REQ-FUNC-19V-02..03` | Collapsed | `B` | `S+A` | 1 | 1 | 1 | 1 | **PASS** | x |",
        ]),
        encoding="utf-8",
    )
    res01 = audit_report01(r01, reqs)
    assert res01["collapsed_ranges"] == ["REQ-FUNC-19V-02..03"]
    assert "REQ-FUNC-19V-02" in res01["missing"]
    assert "REQ-FUNC-19V-03" in res01["missing"]
    assert len(res01["hil_gate_violations"]) == 1

    r04 = tmp_path / "04-recommendations.md"
    r04.write_text("Covers `GAP-A-01` only.", encoding="utf-8")
    res04 = audit_report04_gaps(tmp_path, {"GAP-A-01", "GAP-A-02"})
    assert res04["covered_count"] == 1
    assert res04["missing"] == ["GAP-A-02"]

    r02 = tmp_path / "02-eee-stress-derating-audit.md"
    r02.write_text(
        "| RefDes | Value |\n| :--- | :--- |\n| `R101`–`R103` | 10k |\n",
        encoding="utf-8",
    )
    res02 = audit_report02_bom(r02, {"R101", "R102", "R103", "R104"})
    assert res02["covered_count"] == 3
    assert res02["missing"] == ["R104"]


def test_live_report04_covers_all_16_gaps() -> None:
    gaps = extract_gaps(REPO_ROOT / "docs" / "02-requirements" / "gaps.md")
    res04 = audit_report04_gaps(REPO_ROOT / "results" / "reports", gaps)
    assert res04["covered_count"] == 16
    assert res04["missing"] == []
    assert res04["orphans"] == []
