"""Unit qualification runner for u03 (BC557B, PN2222A, and 2N7002 across 0/25/85 C)."""

from __future__ import annotations

import csv
from pathlib import Path
import yaml
from sim.engines.ngspice_runner import REPO_ROOT, run_deck_text

WORK_DIR = REPO_ROOT / "results" / "raw" / "unit" / "u03_bc557_pn2222a_2n7002"
OUT_CSV = REPO_ROOT / "results" / "metrics" / "u03_switches_qual.csv"


def run() -> bool:
    cfg = yaml.safe_load((Path(__file__).parent / "config.yaml").read_text(encoding="utf-8"))
    acc = cfg["acceptance"]
    vce_max = acc["vce_sat_max"]
    rows = []
    all_ok = True

    for temp_c in (0.0, 25.0, 85.0):
        # 1. BC557B (PNP) & PN2222A (NPN) @ Ic=10mA, Ib=1mA
        deck_bjt = f"""* TC-U03-QUAL: BC557B & PN2222A Saturation @ Ic=10mA, Ib=1mA, T={temp_c}C
.include "sim/options/default_trap.inc"
.include "models/vendor/BC557B.lib"
.include "models/vendor/PN2222A.lib"
.include "models/wrappers/bjt_pnp_tol.sub"
.include "models/wrappers/bjt_npn_tol.sub"
.temp {temp_c}

* BC557B (E=5V, Ib=1mA, Ic=10mA)
V_e_p EP 0 DC 5.0
I_b_p BP 0 DC 1m
I_c_p CP 0 DC 10m
X_pnp CP BP EP BC557_TOL vbe_err=0

* PN2222A (E=0V, Ib=1mA into B, Ic=10mA into C)
I_b_n 0 BN DC 1m
I_c_n 0 CN DC 10m
X_npn CN BN 0 PN2222A_TOL vbe_err=0

.control
  unset askquit
  op
  if $sim_status = 1
    quit 1
  end
  let vce_pnp = v(EP) - v(CP)
  let vbe_pnp = v(EP) - v(BP)
  let vce_npn = v(CN)
  let vbe_npn = v(BN)
  print vce_pnp vbe_pnp vce_npn vbe_npn
  quit 0
.endc
.end
"""
        rb = run_deck_text(deck_bjt, WORK_DIR, f"u03_bjts_{int(temp_c)}c")
        m_b = rb.measurements
        for dev, vce, vbe in (
            ("BC557B", m_b["vce_pnp"], m_b["vbe_pnp"]),
            ("PN2222A", m_b["vce_npn"], m_b["vbe_npn"]),
        ):
            ok = 0.0 < vce <= vce_max
            if not ok:
                all_ok = False
            rows.append([dev, f"{temp_c:.0f}", f"{vce:.5f}", f"{vbe:.5f}", f"Vce<={vce_max}V", "PASS" if ok else "FAIL"])
            print(f"u03 {dev:7s} @ {temp_c:2.0f}C: Vce(sat)={vce:.4f} V, Vbe={vbe:.4f} V")

        # 2. 2N7002 (NMOS) Vgs_th @ Id=250uA, Rds(on) @ Vgs=3.3V, Id=100mA, and Idss @ Vgs=0, Vds=25V
        deck_fet = f"""* TC-U03-QUAL: 2N7002 Transfer & Rds(on) @ T={temp_c}C
.include "sim/options/default_trap.inc"
.include "models/vendor/2N7002.lib"
.include "models/wrappers/nmos_tol.sub"
.temp {temp_c}

V_ds D_N 0 DC 5.0
V_am D_N D 0
V_gs G 0 DC 0.0
X_n D G 0 NMOS_2N7002_TOL vth_err=0 rds_add=1u

.control
  unset askquit
  option numdgt=7

  * Vth @ Id=250uA (Vds=5V)
  dc V_gs 0 5.0 0.02
  if $sim_status = 1
    quit 1
  end
  meas dc vgs_th FIND v(G) WHEN i(V_am)=0.00025
  print vgs_th

  * Rds(on) @ Vgs=3.3V, Vds=0.1V
  alter V_gs = 3.3
  alter V_ds = 0.1
  op
  if $sim_status = 1
    quit 1
  end
  let rds_on = 0.1 / max(i(V_am), 1e-12)
  print rds_on

  * Idss @ Vgs=0V, Vds=25V
  alter V_gs = 0.0
  alter V_ds = 25.0
  op
  if $sim_status = 1
    quit 1
  end
  let idss = i(V_am)
  print idss
  quit 0
.endc
.end
"""
        rf = run_deck_text(deck_fet, WORK_DIR, f"u03_2n7002_{int(temp_c)}c")
        m_f = rf.measurements
        vth = m_f["vgs_th"]
        rds = m_f["rds_on"]
        idss = m_f["idss"]
        ok_f = (
            acc["nmos_vth_min"] <= vth <= acc["nmos_vth_max"]
            and rds <= acc["nmos_rds_3v3_max"]
            and idss <= acc["nmos_idss_max"]
        )
        if not ok_f:
            all_ok = False
        rows.append(["2N7002", f"{temp_c:.0f}", f"{rds:.4f} (Rds)", f"{vth:.4f} (Vth), Idss={idss:.2e}", f"Rds<={acc['nmos_rds_3v3_max']}", "PASS" if ok_f else "FAIL"])
        print(f"u03 2N7002  @ {temp_c:2.0f}C: Vth={vth:.3f} V, Rds(3.3V)={rds:.3f} Ohm, Idss={idss:.3e} A")

    OUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    with OUT_CSV.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["device", "temp_c", "primary_val", "secondary_val", "limit", "status"])
        w.writerows(rows)
    return all_ok
