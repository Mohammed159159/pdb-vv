"""Idempotency test for scripts/build_reports.py (reads live metrics read-only into tmp_path)."""

from __future__ import annotations

from pathlib import Path
import subprocess
import sys

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scripts.audit_traceability import run_audit


def test_build_reports_is_byte_for_byte_idempotent(tmp_path: Path) -> None:
    out1 = tmp_path / "run1"
    out2 = tmp_path / "run2"
    cmd = [
        sys.executable,
        str(REPO_ROOT / "scripts" / "build_reports.py"),
        "--reports-only",
        "--skip-trace-audit",
        "--metrics-dir",
        str(REPO_ROOT / "results" / "metrics"),
    ]
    r1 = subprocess.run([*cmd, "--out-dir", str(out1)], capture_output=True, text=True, check=False)
    assert r1.returncode == 0, f"Run 1 failed:\n{r1.stdout}\n{r1.stderr}"
    r2 = subprocess.run([*cmd, "--out-dir", str(out2)], capture_output=True, text=True, check=False)
    assert r2.returncode == 0, f"Run 2 failed:\n{r2.stdout}\n{r2.stderr}"

    for fname in ("01-traceability-wcca-matrix.md", "02-eee-stress-derating-audit.md"):
        b1 = (out1 / "reports" / fname).read_bytes()
        b2 = (out2 / "reports" / fname).read_bytes()
        assert b1 == b2, f"Report {fname} is not idempotent across repeated runs!"

    # Also copy live Report 04 into out1/reports and verify strict traceability passes cleanly!
    (out1 / "reports" / "04-recommendations.md").write_bytes(
        (REPO_ROOT / "results" / "reports" / "04-recommendations.md").read_bytes()
    )
    audit = run_audit(
        repo_root=REPO_ROOT,
        reports_dir=out1 / "reports",
        metrics_dir=REPO_ROOT / "results" / "metrics",
    )
    assert audit["ok"], f"Traceability audit failed on generated reports:\n{audit['errors']}"
    assert audit["report01"]["found_count"] == 49
    assert audit["report01"]["collapsed_ranges"] == []
    assert audit["report01"]["hil_gate_violations"] == []
    assert audit["report02_bom"]["covered_count"] == 273
    assert audit["report04_gaps"]["covered_count"] == 16
