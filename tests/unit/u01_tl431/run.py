"""Unit qualification runner for u01_tl431 (TC-U01-QUAL)."""

from __future__ import annotations

import csv
from pathlib import Path
import yaml
from sim.engines.ngspice_runner import REPO_ROOT, run_deck_text

WORK_DIR = REPO_ROOT / "results" / "raw" / "unit" / "u01_tl431"
OUT_CSV = REPO_ROOT / "results" / "metrics" / "u01_tl431_qual.csv"


def run() -> bool:
    cfg = yaml.safe_load((Path(__file__).parent / "config.yaml").read_text(encoding="utf-8"))
    acc = cfg["acceptance"]

    deck = """* TC-U01-QUAL: TI TL431 Unit Qualification & Wrapper Verification
.include "sim/options/default_trap.inc"
.include "models/vendor/TL431.lib"
.include "models/wrappers/tl431_tol.sub"

* 1. Shunt regulator curve tracer (K tied to REF)
V_src N_SRC 0 DC 0
V_ik  N_SRC N_R 0
R_bias N_R K_SHUNT 1k
X_shunt K_SHUNT 0 K_SHUNT TL431_TOL vref_err=0

* 2. Open-loop comparator mode (19V pull-up 4.7k)
V_19 N_19 0 DC 19
R_pu N_19 K_CMP 4.7k
V_ref_in REF_CMP 0 DC 2.6
X_cmp K_CMP 0 REF_CMP TL431_TOL vref_err=0

* 3. Wrapper offset verification (+25 mV)
V_src_off N_SRCO 0 DC 12
R_bias_off N_SRCO K_OFF 1k
X_off K_OFF 0 K_OFF TL431_TOL vref_err=0.025

.control
  unset askquit
  set wr_singlescale
  set wr_vecnames
  option numdgt=7

  op
  if $sim_status = 1
    quit 1
  end
  let v_ka_sat_val = v(K_CMP)
  let v_ref_plus25 = v(K_OFF)
  print v_ka_sat_val v_ref_plus25

  dc V_src 0 36 0.05
  if $sim_status = 1
    quit 1
  end
  let ik_ma = abs(i(V_ik))
  meas dc v_ref_25c FIND v(K_SHUNT) WHEN ik_ma=0.01
  let v99 = 0.99 * v_ref_25c
  meas dc ik_knee FIND ik_ma WHEN v(K_SHUNT)=v99 RISE=1

  print v_ref_25c ik_knee
  quit 0
.endc
.end
"""
    res = run_deck_text(deck, WORK_DIR, "u01_tl431_qual")
    m = res.measurements
    vref = m["v_ref_25c"]
    ik_knee = m["ik_knee"]
    vkasat = m["v_ka_sat_val"]
    vplus = m["v_ref_plus25"]
    shift = vplus - vref

    ok = (
        acc["v_ref_25c_min"] <= vref <= acc["v_ref_25c_max"]
        and ik_knee <= acc["ik_knee_max"]
        and vkasat <= acc["v_ka_sat_max"]
        and abs(shift - 0.025) < 0.005
    )

    OUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    with OUT_CSV.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["metric", "value", "limit", "status"])
        w.writerow(["v_ref_25c_V", f"{vref:.6f}", f"[{acc['v_ref_25c_min']}, {acc['v_ref_25c_max']}]", "PASS" if acc["v_ref_25c_min"] <= vref <= acc["v_ref_25c_max"] else "FAIL"])
        w.writerow(["ik_knee_A", f"{ik_knee:.6e}", f"<= {acc['ik_knee_max']}", "PASS" if ik_knee <= acc["ik_knee_max"] else "FAIL"])
        w.writerow(["v_ka_sat_V", f"{vkasat:.6f}", f"<= {acc['v_ka_sat_max']}", "PASS" if vkasat <= acc["v_ka_sat_max"] else "FAIL"])
        w.writerow(["wrapper_shift_V", f"{shift:.6f}", "0.025 +/- 0.005", "PASS" if abs(shift - 0.025) < 0.005 else "FAIL"])
    print(f"u01_tl431: Vref={vref:.4f} V, Ik_knee={ik_knee*1e3:.3f} mA, Vka_sat={vkasat:.3f} V, +25mV_shift={shift*1e3:.2f} mV")
    return ok
