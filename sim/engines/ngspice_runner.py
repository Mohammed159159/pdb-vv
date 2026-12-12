"""Ngspice CLI runner enforcing repo-root .spiceinit parity and strict error handling."""

from __future__ import annotations

import os
import re
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path
import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[2]
_FALLBACK_NGSPICE = Path(
    r"C:\Users\Mohammed Hany\AppData\Local\Programs\ngspice\Spice64\bin\ngspice_con.exe"
)

_MEAS_RE = re.compile(
    r"^\s*([A-Za-z_][A-Za-z0-9_]*)\s*=\s*([+-]?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?|nan|inf|-inf)\b",
    re.MULTILINE,
)


@dataclass
class NgspiceResult:
    returncode: int
    log_path: Path
    log_text: str
    measurements: dict[str, float]


def find_ngspice() -> Path:
    """Resolve ngspice_con.exe or ngspice on PATH or known Windows install location."""
    for name in ("ngspice_con", "ngspice_con.exe", "ngspice", "ngspice.exe"):
        found = shutil.which(name)
        if found:
            return Path(found)
    if _FALLBACK_NGSPICE.exists():
        return _FALLBACK_NGSPICE
    raise FileNotFoundError("ngspice_con.exe / ngspice not found in PATH or fallback location.")


def parse_measurements(log_text: str) -> dict[str, float]:
    """Extract .meas scalar key = value pairs from ngspice log output."""
    meas: dict[str, float] = {}
    for match in _MEAS_RE.finditer(log_text):
        key, val_str = match.group(1), match.group(2)
        if key.lower() in {"temp", "tnom"}:
            continue
        try:
            meas[key] = float(val_str)
        except ValueError:
            pass
    return meas


def parse_wrdata(path: Path) -> dict[str, np.ndarray]:
    """Load an ngspice wrdata table (with `set wr_vecnames` and `set wr_singlescale`)."""
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    if not lines:
        raise ValueError(f"Empty wrdata file: {path}")
    headers = lines[0].strip().split()
    rows = []
    for line in lines[1:]:
        s = line.strip()
        if not s:
            continue
        rows.append([float(tok) for tok in s.split()])
    if not rows:
        raise ValueError(f"No numeric data rows in wrdata file: {path}")
    arr = np.asarray(rows, dtype=float)
    if arr.shape[1] != len(headers):
        raise ValueError(
            f"Column mismatch in {path}: {len(headers)} headers vs {arr.shape[1]} data cols"
        )
    return {col.lower(): arr[:, idx] for idx, col in enumerate(headers)}


def _has_control_block(deck_text: str) -> bool:
    return bool(re.search(r"^\s*\.control\b", deck_text, re.IGNORECASE | re.MULTILINE))


def run_deck(
    deck_path: Path,
    log_path: Path,
    timeout: int = 120,
    extra_env: dict[str, str] | None = None,
) -> NgspiceResult:
    """Execute an ngspice deck with cwd=REPO_ROOT so .spiceinit loads cleanly."""
    ng_exe = find_ngspice()
    deck_text = deck_path.read_text(encoding="utf-8", errors="replace")
    log_path.parent.mkdir(parents=True, exist_ok=True)

    # Rule from docs/standards.md §6.3: NEVER pass `-b` on a deck with `.control ... .endc`
    if _has_control_block(deck_text):
        cmd = [str(ng_exe), "-o", str(log_path), str(deck_path)]
    else:
        cmd = [str(ng_exe), "-b", "-o", str(log_path), str(deck_path)]

    env = os.environ.copy()
    if extra_env:
        env.update(extra_env)

    proc = subprocess.run(
        cmd,
        cwd=str(REPO_ROOT),
        env=env,
        capture_output=True,
        text=True,
        timeout=timeout,
    )
    log_text = (
        log_path.read_text(encoding="utf-8", errors="replace")
        if log_path.exists()
        else proc.stdout + "\n" + proc.stderr
    )
    if proc.returncode != 0 or "Simulation aborted" in log_text or "Error:" in log_text:
        tail = "\n".join(log_text.splitlines()[-35:])
        raise RuntimeError(
            f"ngspice failed (rc={proc.returncode}) on {deck_path.name}:\n{tail}"
        )

    return NgspiceResult(
        returncode=proc.returncode,
        log_path=log_path,
        log_text=log_text,
        measurements=parse_measurements(log_text),
    )


def run_deck_text(
    deck_text: str,
    work_dir: Path,
    stem: str,
    timeout: int = 120,
) -> NgspiceResult:
    """Write a temporary deck into work_dir and execute it via run_deck."""
    work_dir.mkdir(parents=True, exist_ok=True)
    deck_path = work_dir / f"{stem}.cir"
    log_path = work_dir / f"{stem}.log"
    deck_path.write_text(deck_text, encoding="utf-8")
    return run_deck(deck_path, log_path, timeout=timeout)
