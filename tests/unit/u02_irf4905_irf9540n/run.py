"""Unit qualification runner for u02_irf4905_irf9540n (TC-U02-QUAL)."""

from __future__ import annotations

import csv
from pathlib import Path
import yaml
from sim.engines.ngspice_runner import REPO_ROOT, run_deck_text

WORK_DIR = REPO_ROOT / "results" / "raw" / "unit" / "u02_irf4905_irf9540n"
OUT_CSV = REPO_ROOT / "results" / "metrics" / "u02_pmos_qual.csv"


def _qual_device(model_subckt: str, wave_name: str) -> dict[str, float]:
    wave_path = f"results/metrics/{wave_name}"
    deck = f"""* TC-U02-QUAL: {model_subckt} Curve Tracer
.include "sim/options/default_trap.inc"
.include "models/vendor/IRF4905.spi"
.include "models/vendor/IRF9540N.spi"
.include "models/wrappers/pmos_tol.sub"

* Transfer & body-diode circuit (S=0)
V_gate G 0 DC -12
V_drain N_D 0 DC -10
V_meas N_D D 0
X_fet D G 0 {model_subckt} vth_err=0 rds_add=1u

.control
  unset askquit
  set wr_singlescale
  set wr_vecnames
  option numdgt=7

  * 1. Transfer sweep Vgs: 0 -> -12V at Vds=-10V
  dc V_gate 0 -12 -0.05
  if $sim_status = 1
    quit 1
  end
  let id_abs = abs(i(V_meas))
  meas dc vgs_th FIND v(G) WHEN id_abs=0.00025
  print vgs_th
  wrdata {wave_path} v(G) i(V_drain)

  * 2. Rds(on) at Vgs=-12V, Id=3.0A (sweep Vds 0 -> -1.5V)
  alter V_gate = -12
  dc V_drain 0 -1.5 -0.005
  if $sim_status = 1
    quit 1
  end
  let id_on = abs(i(V_meas))
  meas dc vds_at_3a FIND v(D) WHEN id_on=3.0
  let rds_on_3a = abs(vds_at_3a) / 3.0
  print rds_on_3a

  * 3. Body diode forward check (Vds=+1.0V, Vgs=0V -> current flows D -> S)
  alter V_gate = 0
  alter V_drain = 1.0
  op
  if $sim_status = 1
    quit 1
  end
  let i_body_fwd = i(V_meas)
  print i_body_fwd
  quit 0
.endc
.end
"""
    res = run_deck_text(deck, WORK_DIR, f"u02_{model_subckt.lower()}")
    return res.measurements


def run() -> bool:
    cfg = yaml.safe_load((Path(__file__).parent / "config.yaml").read_text(encoding="utf-8"))
    acc = cfg["acceptance"]

    m4905 = _qual_device("IRF4905_TOL", "u02_irf4905_wave.csv")
    m9540 = _qual_device("IRF9540N_TOL", "u02_irf9540n_wave.csv")

    ok = (
        acc["vth_min"] <= m4905["vgs_th"] <= acc["vth_max"]
        and acc["vth_min"] <= m9540["vgs_th"] <= acc["vth_max"]
        and 0.005 < m4905["rds_on_3a"] <= acc["rds_irf4905_max"]
        and 0.050 < m9540["rds_on_3a"] <= acc["rds_irf9540n_max"]
        and m4905["i_body_fwd"] > 0.1
        and m9540["i_body_fwd"] > 0.1
    )

    OUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    with OUT_CSV.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["device", "vgs_th_V", "rds_on_3a_ohm", "i_body_1V_A", "status"])
        w.writerow(["IRF4905", f"{m4905['vgs_th']:.4f}", f"{m4905['rds_on_3a']:.5f}", f"{m4905['i_body_fwd']:.4f}", "PASS" if m4905["rds_on_3a"] <= acc["rds_irf4905_max"] else "FAIL"])
        w.writerow(["IRF9540N", f"{m9540['vgs_th']:.4f}", f"{m9540['rds_on_3a']:.5f}", f"{m9540['i_body_fwd']:.4f}", "PASS" if m9540["rds_on_3a"] <= acc["rds_irf9540n_max"] else "FAIL"])

    print(f"u02 IRF4905 : Vth={m4905['vgs_th']:.3f} V, Rds(on)@3A={m4905['rds_on_3a']*1e3:.2f} mOhm, I_body@1V={m4905['i_body_fwd']:.2f} A")
    print(f"u02 IRF9540N: Vth={m9540['vgs_th']:.3f} V, Rds(on)@3A={m9540['rds_on_3a']*1e3:.2f} mOhm, I_body@1V={m9540['i_body_fwd']:.2f} A")
    return ok
