"""Unit qualification runner for u03 (Slice-1 BC557B across 0/25/85 C)."""

from __future__ import annotations

import csv
from pathlib import Path
import yaml
from sim.engines.ngspice_runner import REPO_ROOT, run_deck_text

WORK_DIR = REPO_ROOT / "results" / "raw" / "unit" / "u03_bc557_pn2222a_2n7002"
OUT_CSV = REPO_ROOT / "results" / "metrics" / "u03_switches_qual.csv"


def run() -> bool:
    cfg = yaml.safe_load((Path(__file__).parent / "config.yaml").read_text(encoding="utf-8"))
    vce_max = cfg["acceptance"]["vce_sat_max"]
    rows = []
    all_ok = True

    for temp_c in (0.0, 25.0, 85.0):
        deck = f"""* TC-U03-QUAL (Slice 1): BC557B Saturation at Ic=10mA, Ib=1mA, T={temp_c}C
.include "sim/options/default_trap.inc"
.include "models/vendor/BC557B.lib"
.include "models/wrappers/bjt_pnp_tol.sub"
.temp {temp_c}

V_e E 0 DC 5.0
I_b B 0 DC 1m
I_c C 0 DC 10m
X_q C B E BC557_TOL vbe_err=0

.control
  unset askquit
  op
  if $sim_status = 1
    quit 1
  end
  let vce_sat = v(E) - v(C)
  let vbe_on  = v(E) - v(B)
  print vce_sat vbe_on
  quit 0
.endc
.end
"""
        res = run_deck_text(deck, WORK_DIR, f"u03_bc557_{int(temp_c)}c")
        vce = res.measurements["vce_sat"]
        vbe = res.measurements["vbe_on"]
        ok = 0.0 < vce <= vce_max
        if not ok:
            all_ok = False
        rows.append(["BC557B", f"{temp_c:.0f}", f"{vce:.5f}", f"{vbe:.5f}", "PASS" if ok else "FAIL"])
        print(f"u03 BC557B @ {temp_c:.0f}C: Vce(sat)={vce:.4f} V, Vbe={vbe:.4f} V")

    OUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    with OUT_CSV.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["device", "temp_c", "vce_sat_V", "vbe_on_V", "status"])
        w.writerows(rows)
    return all_ok
