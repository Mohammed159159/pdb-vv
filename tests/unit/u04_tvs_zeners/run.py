"""Unit qualification runner for u04 (Slice-1 MM1Z12 & SMBJ20A)."""

from __future__ import annotations

import csv
from pathlib import Path
import yaml
from sim.engines.ngspice_runner import REPO_ROOT, run_deck_text

WORK_DIR = REPO_ROOT / "results" / "raw" / "unit" / "u04_tvs_zeners"
OUT_CSV = REPO_ROOT / "results" / "metrics" / "u04_tvs_zeners_qual.csv"


def run() -> bool:
    cfg = yaml.safe_load((Path(__file__).parent / "config.yaml").read_text(encoding="utf-8"))
    acc = cfg["acceptance"]

    deck = """* TC-U04-QUAL (Slice 1): MM1Z12 (BZT52C12) & SMBJ20A Qualification
.include "sim/options/default_trap.inc"
.include "models/vendor/MM1Z12.lib"
.include "models/vendor/SMBJ20A.lib"
.include "models/wrappers/zener_tol.sub"

* 1. MM1Z12 (A=0, K driven by current source I_z)
I_z 0 K_Z DC 5m
X_z 0 K_Z MM1Z12_TOL vz_err=0

* 2. SMBJ20A standoff leakage @ 20V & reverse V-I sweep
V_tvs K_TVS 0 DC 20
X_tvs 0 K_TVS SMBJ20A_TOL open_fault=0

* 3. SMBJ20A clamping check @ 1mA and 18.6A
I_tvs 0 K_TVS_I DC 1m
X_tvs_i 0 K_TVS_I SMBJ20A_TOL open_fault=0

.control
  unset askquit
  option numdgt=7

  * MM1Z12 @ 5mA and 0.7mA
  op
  if $sim_status = 1
    quit 1
  end
  let vz_5ma = v(K_Z)
  let ir_20v = abs(i(V_tvs))
  let vbr_1ma = v(K_TVS_I)
  print vz_5ma ir_20v vbr_1ma

  alter I_z = 0.7m
  alter I_tvs = 18.6
  op
  if $sim_status = 1
    quit 1
  end
  let vz_0p7ma = v(K_Z)
  let vc_18p6a = v(K_TVS_I)
  print vz_0p7ma vc_18p6a
  quit 0
.endc
.end
"""
    res = run_deck_text(deck, WORK_DIR, "u04_slice1_qual")
    m = res.measurements
    vz_5ma = m["vz_5ma"]
    vz_0p7 = m["vz_0p7ma"]
    ir_20v = m["ir_20v"]
    vbr = m["vbr_1ma"]
    vc = m["vc_18p6a"]

    ok = (
        acc["mm1z12_min"] <= vz_5ma <= acc["mm1z12_max"]
        and ir_20v <= acc["smbj20a_ir_max"]
        and acc["smbj20a_vbr_min"] <= vbr <= acc["smbj20a_vbr_max"]
        and vc <= acc["smbj20a_vc_max"]
    )

    OUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    with OUT_CSV.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["device", "metric", "value", "limit", "status"])
        w.writerow(["MM1Z12", "Vz_5mA_V", f"{vz_5ma:.4f}", f"[{acc['mm1z12_min']}, {acc['mm1z12_max']}]", "PASS" if acc["mm1z12_min"] <= vz_5ma <= acc["mm1z12_max"] else "FAIL"])
        w.writerow(["MM1Z12", "Vz_0p7mA_V", f"{vz_0p7:.4f}", "info (in-circuit knee)", "INFO"])
        w.writerow(["SMBJ20A", "Ir_20V_A", f"{ir_20v:.4e}", f"<= {acc['smbj20a_ir_max']}", "PASS" if ir_20v <= acc["smbj20a_ir_max"] else "FAIL"])
        w.writerow(["SMBJ20A", "Vbr_1mA_V", f"{vbr:.4f}", f"[{acc['smbj20a_vbr_min']}, {acc['smbj20a_vbr_max']}]", "PASS" if acc["smbj20a_vbr_min"] <= vbr <= acc["smbj20a_vbr_max"] else "FAIL"])
        w.writerow(["SMBJ20A", "Vc_18p6A_V", f"{vc:.4f}", f"<= {acc['smbj20a_vc_max']}", "PASS" if vc <= acc["smbj20a_vc_max"] else "FAIL"])

    print(f"u04 MM1Z12 : Vz(5mA)={vz_5ma:.3f} V, Vz(0.7mA)={vz_0p7:.3f} V")
    print(f"u04 SMBJ20A: Ir(20V)={ir_20v*1e6:.3f} uA, Vbr(1mA)={vbr:.3f} V, Vc(18.6A)={vc:.3f} V")
    return ok
