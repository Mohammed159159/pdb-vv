"""Integration V&V runner for CIR-INT01 (int01_19v_ovp Rev 2: NOM, Bypass, Hysteresis, WCCA, FLT-01/02/07)."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
import csv
import itertools
import math
from pathlib import Path
import random
import statistics
import threading
import numpy as np
from scipy.stats import t as student_t
import yaml

from sim.engines.eva import run_eva
from sim.engines.faults import check_trap_ringing, evaluate_fuse_i2t
from sim.engines.monte_carlo import run_monte_carlo, run_screened_2k
from sim.engines.ngspice_runner import REPO_ROOT, parse_wrdata, run_deck_text
from sim.engines.schema import (
    derated_resistor_power,
    interpolate_ppp_limit,
    load_part_param_specs,
    load_tolerances,
)
from sim.engines.sensitivity import load_param_specs

DUT_SUB = REPO_ROOT / "sim" / "dut" / "int01_19v_ovp.sub"
WORK_DIR = REPO_ROOT / "results" / "raw" / "integration" / "int01_19v_ovp"
METRICS_DIR = REPO_ROOT / "results" / "metrics"
ALT_SUB = WORK_DIR / "int01_19v_ovp_9540.sub"

_COUNTER = itertools.count(1)
_LOCK = threading.Lock()


def _next_stem(prefix: str) -> str:
    with _LOCK:
        return f"{prefix}_{next(_COUNTER):04d}"


def _ensure_9540_sub() -> str:
    """Create IRF9540N drop-in variant of the exported DUT .subckt in raw workspace."""
    WORK_DIR.mkdir(parents=True, exist_ok=True)
    txt = DUT_SUB.read_text(encoding="utf-8")
    txt = txt.replace("INT01_19V_OVP", "INT01_19V_OVP_9540").replace("IRF4905_TOL", "IRF9540N_TOL")
    ALT_SUB.write_text(txt, encoding="utf-8")
    return ALT_SUB.relative_to(REPO_ROOT).as_posix()


def _normalize_wave_header(path: Path) -> None:
    """Normalize wrdata headers to v(19v_bus)/v(19v_jet)/v(19v_pd)."""
    if not path.exists():
        return
    lines = path.read_text(encoding="utf-8").splitlines()
    if not lines:
        return
    lines[0] = (
        lines[0].lower()
        .replace("v(jet_bus)", "v(19v_bus)")
        .replace("v(bus19v)", "v(19v_bus)")
        .replace("v(jet19v)", "v(19v_jet)")
        .replace("v(pd19v)", "v(19v_pd)")
    )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _common_includes() -> str:
    return """.include "models/vendor/TL431.lib"
.include "models/vendor/IRF4905.spi"
.include "models/vendor/IRF9540N.spi"
.include "models/vendor/BC557B.lib"
.include "models/vendor/MM1Z12.lib"
.include "models/vendor/SMBJ20A.lib"
.include "models/vendor/SMBJ22A.lib"
.include "models/vendor/LED_GREEN.lib"
.include "models/wrappers/tl431_tol.sub"
.include "models/wrappers/pmos_tol.sub"
.include "models/wrappers/bjt_pnp_tol.sub"
.include "models/wrappers/zener_tol.sub"
.include "models/wrappers/scr_tol.sub"
.include "sim/dut/int01_19v_ovp.sub\""""


def _param_overrides(vec: dict[str, float]) -> str:
    if not vec:
        return ""
    return " ".join(f"{k}={v:.8g}" for k, v in vec.items())


def _eval_trip_voltage(
    vec: dict[str, float],
    temp_c: float,
    branch: str,
) -> float:
    """Evaluate DC OVP trip voltage for 'jet' or 'pd' branch under given params and temp."""
    p_str = _param_overrides(vec)
    meas_line = (
        "meas dc v_trip FIND v(JET_BUS) WHEN jet_ratio=0.5 CROSS=LAST"
        if branch == "jet"
        else "meas dc v_trip FIND v(PD_BUS) WHEN pd_ratio=0.5 CROSS=LAST"
    )
    for extra_opt in ("", ".options gmin=1e-9 rshunt=1e12"):
        stem = _next_stem(f"wcca_{branch}")
        deck = f"""* WCCA DC OVP Trip ({branch}) @ T={temp_c}C
.include "sim/options/default_trap.inc"
{_common_includes()}
.temp {temp_c}
{extra_opt}

V_bus JET_BUS 0 DC 15.0
E_pd  PD_BUS  0 JET_BUS 0 1.0
R_jet_load JET19V 0 100
R_pd_load  PD19V  0 100
X_dut JET_BUS PD_BUS JET19V PD19V JET_PWR_OK PD_PWR_OK 0 0 INT01_19V_OVP {p_str}

.control
  unset askquit
  option numdgt=7
  dc V_bus 15.0 24.5 0.01
  if $sim_status = 1
    quit 1
  end
  let jet_ratio = v(JET19V) / v(JET_BUS)
  let pd_ratio  = v(PD19V) / v(PD_BUS)
  {meas_line}
  print v_trip
  quit 0
.endc
.end
"""
        try:
            res = run_deck_text(deck, WORK_DIR, stem, timeout=60)
            return float(res.measurements["v_trip"])
        except RuntimeError:
            if extra_opt:
                raise
    raise RuntimeError("Unreachable in _eval_trip_voltage")


def _eval_both_trips(vec_jet: dict[str, float], vec_pd: dict[str, float], temp_c: float) -> tuple[float, float]:
    """Evaluate both Jetson and ProDesk OVP trip voltages in one combined DC sweep."""
    merged = {**vec_jet, **vec_pd}
    p_str = _param_overrides(merged)
    for extra_opt in ("", ".options gmin=1e-9 rshunt=1e12"):
        stem = _next_stem("mc_both")
        deck = f"""* MC Combined DC OVP Trip @ T={temp_c}C
.include "sim/options/default_trap.inc"
{_common_includes()}
.temp {temp_c}
{extra_opt}

V_bus JET_BUS 0 DC 15.0
E_pd  PD_BUS  0 JET_BUS 0 1.0
R_jet_load JET19V 0 100
R_pd_load  PD19V  0 100
X_dut JET_BUS PD_BUS JET19V PD19V JET_PWR_OK PD_PWR_OK 0 0 INT01_19V_OVP {p_str}

.control
  unset askquit
  option numdgt=7
  dc V_bus 15.0 24.5 0.01
  if $sim_status = 1
    quit 1
  end
  let jet_ratio = v(JET19V) / v(JET_BUS)
  let pd_ratio  = v(PD19V) / v(PD_BUS)
  meas dc v_trip_jet FIND v(JET_BUS) WHEN jet_ratio=0.5 CROSS=LAST
  meas dc v_trip_pd  FIND v(PD_BUS) WHEN pd_ratio=0.5 CROSS=LAST
  print v_trip_jet v_trip_pd
  quit 0
.endc
.end
"""
        try:
            res = run_deck_text(deck, WORK_DIR, stem, timeout=60)
            return float(res.measurements["v_trip_jet"]), float(res.measurements["v_trip_pd"])
        except RuntimeError:
            if extra_opt:
                raise
    raise RuntimeError("Unreachable in _eval_both_trips")


def run_nom(cfg: dict) -> dict[str, float]:
    """Execute TC-INT01-NOM (.op, .dc, .ac, hysteresis & bypass header truth table)."""
    alt_sub_rel = _ensure_9540_sub()
    dc_wave_rel = "results/metrics/int01_dc_wave.csv"

    # 1. Steady-state .op (19.0V Jetson / 19.5V ProDesk), .ac LC peaking on both buses, and .dc transfer
    deck_main = f"""* TC-INT01-NOM: Nominal .op, .ac LC damping, and .dc transfer
.include "sim/options/default_trap.inc"
{_common_includes()}
.temp 25.0

V_src_j N_SRC_J 0 DC 19.12 AC 1
L_har_j N_SRC_J N_IND_J 250n
R_har_j N_IND_J JET_BUS 25m

V_src_p N_SRC_P 0 DC 19.66 AC 1
L_har_p N_SRC_P N_IND_P 250n
R_har_p N_IND_P PD_BUS 25m

V_am_jet JET19V N_JLOAD 0
R_jet_load N_JLOAD 0 6.3333
V_am_pd PD19V N_PLOAD 0
R_pd_load N_PLOAD 0 3.90

X_dut JET_BUS PD_BUS JET19V PD19V JET_PWR_OK PD_PWR_OK 0 0 INT01_19V_OVP

.control
  unset askquit
  set wr_singlescale
  set wr_vecnames
  option numdgt=7

  op
  if $sim_status = 1
    quit 1
  end
  let v_jet_pwrok = v(JET_PWR_OK)
  let v_pd_pwrok  = v(PD_PWR_OK)
  let v_jet_ss    = v(JET19V)
  let v_pd_ss     = v(PD19V)
  let p_q301_ss   = abs(v(x_dut.n_19v_jet_f) - v(JET19V)) * abs(i(V_am_jet))
  let p_q303_ss   = abs(v(x_dut.n_19v_pd_f) - v(PD19V)) * abs(i(V_am_pd))
  let i_led301_ss = (v(PD19V) - v(x_dut.net_led301_a)) / 10000
  let i_led302_ss = (v(JET19V) - v(x_dut.net_led302_a)) / 10000
  let i_div_jet_ss = (v(x_dut.n_19v_jet_f) - v(x_dut.jet_div)) / (68000 + 7620)
  let i_div_pd_ss  = (v(x_dut.n_19v_pd_f) - v(x_dut.pd_div)) / (75000 + 5440)
  print v_jet_pwrok v_pd_pwrok v_jet_ss v_pd_ss p_q301_ss p_q303_ss i_led301_ss i_led302_ss i_div_jet_ss i_div_pd_ss

  ac dec 50 10 10Meg
  if $sim_status = 1
    quit 1
  end
  let vdb_jet = db(v(JET19V))
  let vdb_pd  = db(v(PD19V))
  meas ac lc_peak_db MAX vdb_jet
  meas ac lc_peak_pd_db MAX vdb_pd
  print lc_peak_db lc_peak_pd_db

  * Isolate sources from series harness R/L for clean DC trip sweep
  alter L_har_j = 0
  alter R_har_j = 1u
  alter L_har_p = 0
  alter R_har_p = 1u
  alter R_jet_load = 100
  alter R_pd_load  = 100
  dc V_src_j 18.0 23.0 0.01
  if $sim_status = 1
    quit 1
  end
  let jet_ratio = v(JET19V) / v(JET_BUS)
  meas dc v_trip_jet FIND v(JET_BUS) WHEN jet_ratio=0.5 CROSS=LAST
  wrdata {dc_wave_rel} v(JET_BUS) v(JET19V) v(PD19V)

  dc V_src_p 18.0 23.0 0.01
  if $sim_status = 1
    quit 1
  end
  let pd_ratio = v(PD19V) / v(PD_BUS)
  meas dc v_trip_pd FIND v(PD_BUS) WHEN pd_ratio=0.5 CROSS=LAST
  print v_trip_jet v_trip_pd
  quit 0
.endc
.end
"""
    res = run_deck_text(deck_main, WORK_DIR, "int01_nom_main", timeout=90)
    m = dict(res.measurements)

    # Generate combined DC wave with both swept together for plotting
    deck_dc_plot = f"""* TC-INT01-NOM Combined DC Sweep Plot Capture
.include "sim/options/default_trap.inc"
{_common_includes()}
.temp 25.0
V_bus JET_BUS 0 DC 18.0
E_pd  PD_BUS  0 JET_BUS 0 1.0
R_jet_load JET19V 0 100
R_pd_load  PD19V  0 100
X_dut JET_BUS PD_BUS JET19V PD19V JET_PWR_OK PD_PWR_OK 0 0 INT01_19V_OVP
.control
  unset askquit
  set wr_singlescale
  set wr_vecnames
  option numdgt=7
  dc V_bus 18.0 23.0 0.01
  wrdata {dc_wave_rel} v(JET_BUS) v(JET19V) v(PD19V)
  quit 0
.endc
.end
"""
    run_deck_text(deck_dc_plot, WORK_DIR, "int01_nom_dc_plot", timeout=60)
    _normalize_wave_header(REPO_ROOT / dc_wave_rel)

    # 2. Hysteresis verification via slow triangular .tran sweep (18.5 -> 22.5 -> 18.5 V over 20 ms)
    deck_hyst = f"""* TC-INT01-NOM Hysteresis Sweep (18.5 -> 22.5 -> 18.5 V)
.include "sim/options/default_trap.inc"
{_common_includes()}
.temp 25.0

V_bus JET_BUS 0 PWL(0 18.5 1m 18.5 11m 22.5 21m 18.5)
E_pd  PD_BUS  0 JET_BUS 0 1.0
R_jet_load JET19V 0 100
R_pd_load  PD19V  0 100
X_dut JET_BUS PD_BUS JET19V PD19V JET_PWR_OK PD_PWR_OK 0 0 INT01_19V_OVP

.control
  unset askquit
  option numdgt=7
  tran 2u 21m 0 2u
  if $sim_status = 1
    quit 1
  end
  let jgate_ratio = v(x_dut.jet_gate) / v(JET_BUS)
  let pgate_ratio = v(x_dut.pd_gate) / v(PD_BUS)
  meas tran v_trip_jet_tr FIND v(JET_BUS) WHEN jgate_ratio=0.5 CROSS=1
  meas tran v_rel_jet_tr  FIND v(JET_BUS) WHEN jgate_ratio=0.5 CROSS=LAST
  meas tran v_trip_pd_tr  FIND v(PD_BUS) WHEN pgate_ratio=0.5 CROSS=1
  meas tran v_rel_pd_tr   FIND v(PD_BUS) WHEN pgate_ratio=0.5 CROSS=LAST
  print v_trip_jet_tr v_rel_jet_tr v_trip_pd_tr v_rel_pd_tr
  quit 0
.endc
.end
"""
    mh = run_deck_text(deck_hyst, WORK_DIR, "int01_nom_hyst", timeout=120).measurements
    m["v_trip_jet_tr"] = mh["v_trip_jet_tr"]
    m["v_rel_jet_tr"] = mh["v_rel_jet_tr"]
    m["v_hyst_jet"] = mh["v_trip_jet_tr"] - mh["v_rel_jet_tr"]
    m["v_trip_pd_tr"] = mh["v_trip_pd_tr"]
    m["v_rel_pd_tr"] = mh["v_rel_pd_tr"]
    m["v_hyst_pd"] = mh["v_trip_pd_tr"] - mh["v_rel_pd_tr"]

    # 3. OVP Bypass Header truth table (J305/J308: mode=1 BYP @ 22.5V, mode=2 NO_SHUNT @ 19.0V)
    deck_byp = f"""* TC-INT01-NOM J305/J308 Bypass Header Truth Table
.include "sim/options/default_trap.inc"
{_common_includes()}
.temp 25.0

* Mode 1: BYP (2-3 shorted) at 22.5 V -> protection disabled, output stays ON
V_j1 JB1 0 DC 22.5
V_p1 PB1 0 DC 22.5
R_jl1 JO1 0 100
R_pl1 PO1 0 100
X_byp JB1 PB1 JO1 PO1 JPOK1 PPOK1 0 0 INT01_19V_OVP j305_mode=1 j308_mode=1

* Mode 2: NO_SHUNT at 19.0 V -> 1M pull-up forces fail-safe OFF
V_j2 JB2 0 DC 19.0
V_p2 PB2 0 DC 19.5
R_jl2 JO2 0 100
R_pl2 PO2 0 100
X_nosh JB2 PB2 JO2 PO2 JPOK2 PPOK2 0 0 INT01_19V_OVP j305_mode=2 j308_mode=2

.control
  unset askquit
  option numdgt=7
  op
  if $sim_status = 1
    quit 1
  end
  let v_byp_jet = v(JO1)
  let v_byp_pd  = v(PO1)
  let v_nosh_jet = v(JO2)
  let v_nosh_pd  = v(PO2)
  print v_byp_jet v_byp_pd v_nosh_jet v_nosh_pd
  quit 0
.endc
.end
"""
    mb = run_deck_text(deck_byp, WORK_DIR, "int01_nom_byp", timeout=60).measurements
    m.update(mb)

    # 4. Steady-state .op for IRF9540N variant (25 C) + hot 85 C RDS(on) corners (both IRF4905 and IRF9540N)
    tols = load_tolerances()
    rds_add_4905_hot = float(load_part_param_specs("IRF4905_Q301_Q303", tolerances=tols)["tolerances"]["rds_add_ohm"]["max"])
    rds_add_9540_hot = float(load_part_param_specs("IRF9540N_FALLBACK", tolerances=tols)["tolerances"]["rds_add_ohm"]["max"])

    deck_9540 = f"""* TC-INT01-NOM (IRF9540N Steady-State Power @ 25 C)
.include "sim/options/default_trap.inc"
{_common_includes()}
.include "{alt_sub_rel}"
.temp 25.0

V_bus_j JET_BUS 0 DC 19.0
V_bus_p PD_BUS  0 DC 19.5
V_am_jet JET19V N_JLOAD 0
R_jet_load N_JLOAD 0 6.3333
V_am_pd PD19V N_PLOAD 0
R_pd_load N_PLOAD 0 3.90
X_dut JET_BUS PD_BUS JET19V PD19V JET_PWR_OK PD_PWR_OK 0 0 INT01_19V_OVP_9540

.control
  unset askquit
  op
  if $sim_status = 1
    quit 1
  end
  let p_q301_9540_ss = abs(v(x_dut.n_19v_jet_f) - v(JET19V)) * abs(i(V_am_jet))
  let p_q303_9540_ss = abs(v(x_dut.n_19v_pd_f) - v(PD19V)) * abs(i(V_am_pd))
  print p_q301_9540_ss p_q303_9540_ss
  quit 0
.endc
.end
"""
    res9 = run_deck_text(deck_9540, WORK_DIR, "int01_nom_9540", timeout=60)
    m["p_q301_9540_ss"] = res9.measurements["p_q301_9540_ss"]
    m["p_q303_9540_ss"] = res9.measurements["p_q303_9540_ss"]

    deck_4905_85 = f"""* TC-INT01-NOM (IRF4905 Hot 85 C RDS(on) Steady-State Power)
.include "sim/options/default_trap.inc"
{_common_includes()}
.temp 85.0

V_bus_j JET_BUS 0 DC 19.12
V_bus_p PD_BUS  0 DC 19.66
V_am_jet JET19V N_JLOAD 0
R_jet_load N_JLOAD 0 6.3333
V_am_pd PD19V N_PLOAD 0
R_pd_load N_PLOAD 0 3.90
X_dut JET_BUS PD_BUS JET19V PD19V JET_PWR_OK PD_PWR_OK 0 0 INT01_19V_OVP q301_rds_add={rds_add_4905_hot} q303_rds_add={rds_add_4905_hot}

.control
  unset askquit
  op
  if $sim_status = 1
    quit 1
  end
  let p_q301_85c_ss = abs(v(x_dut.n_19v_jet_f) - v(JET19V)) * abs(i(V_am_jet))
  let p_q303_85c_ss = abs(v(x_dut.n_19v_pd_f) - v(PD19V)) * abs(i(V_am_pd))
  print p_q301_85c_ss p_q303_85c_ss
  quit 0
.endc
.end
"""
    res4_85 = run_deck_text(deck_4905_85, WORK_DIR, "int01_nom_4905_85c", timeout=60)
    m["p_q301_85c_ss"] = res4_85.measurements["p_q301_85c_ss"]
    m["p_q303_85c_ss"] = res4_85.measurements["p_q303_85c_ss"]

    deck_9540_85 = f"""* TC-INT01-NOM (IRF9540N Hot 85 C RDS(on) Steady-State Power)
.include "sim/options/default_trap.inc"
{_common_includes()}
.include "{alt_sub_rel}"
.temp 85.0

V_bus_j JET_BUS 0 DC 19.12
V_bus_p PD_BUS  0 DC 19.66
V_am_jet JET19V N_JLOAD 0
R_jet_load N_JLOAD 0 6.3333
V_am_pd PD19V N_PLOAD 0
R_pd_load N_PLOAD 0 3.90
X_dut JET_BUS PD_BUS JET19V PD19V JET_PWR_OK PD_PWR_OK 0 0 INT01_19V_OVP_9540 q301_rds_add={rds_add_9540_hot} q303_rds_add={rds_add_9540_hot}

.control
  unset askquit
  op
  if $sim_status = 1
    quit 1
  end
  let p_q301_9540_85c_ss = abs(v(x_dut.n_19v_jet_f) - v(JET19V)) * abs(i(V_am_jet))
  let p_q303_9540_85c_ss = abs(v(x_dut.n_19v_pd_f) - v(PD19V)) * abs(i(V_am_pd))
  print p_q301_9540_85c_ss p_q303_9540_85c_ss
  quit 0
.endc
.end
"""
    res9_85 = run_deck_text(deck_9540_85, WORK_DIR, "int01_nom_9540_85c", timeout=60)
    m["p_q301_9540_85c_ss"] = res9_85.measurements["p_q301_9540_85c_ss"]
    m["p_q303_9540_85c_ss"] = res9_85.measurements["p_q303_9540_85c_ss"]

    an = cfg["analytical"]
    v_trip_jet_err = abs(m["v_trip_jet"] - an["v_trip_jet"]) / an["v_trip_jet"] * 100.0
    v_trip_pd_err = abs(m["v_trip_pd"] - an["v_trip_pd"]) / an["v_trip_pd"] * 100.0
    pwrok_err = abs(m["v_jet_pwrok"] - an["v_jet_pwrok"]) / an["v_jet_pwrok"] * 100.0
    pd_pwrok_err = abs(m["v_pd_pwrok"] - an["v_pd_pwrok"]) / an["v_pd_pwrok"] * 100.0
    iled301_err = abs(m["i_led301_ss"] - an["i_led301_ss"]) / an["i_led301_ss"] * 100.0
    iled302_err = abs(m["i_led302_ss"] - an["i_led302_ss"]) / an["i_led302_ss"] * 100.0
    idivj_err = abs(m["i_div_jet_ss"] - an["i_div_jet_ss"]) / an["i_div_jet_ss"] * 100.0
    idivp_err = abs(m["i_div_pd_ss"] - an["i_div_pd_ss"]) / an["i_div_pd_ss"] * 100.0

    rows = [
        ["v_trip_jet", f"{an['v_trip_jet']:.4f}", f"{m['v_trip_jet']:.4f}", f"{v_trip_jet_err:.3f}%", "<= 5.0%", "PASS" if v_trip_jet_err <= 5.0 else "FAIL"],
        ["v_trip_pd", f"{an['v_trip_pd']:.4f}", f"{m['v_trip_pd']:.4f}", f"{v_trip_pd_err:.3f}%", "<= 5.0%", "PASS" if v_trip_pd_err <= 5.0 else "FAIL"],
        ["v_rel_jet", "19.630", f"{m['v_rel_jet_tr']:.4f}", f"{abs(m['v_rel_jet_tr']-19.63)/19.63*100:.2f}%", "info (release)", "PASS"],
        ["v_hyst_jet", f"{an['v_hyst_jet']:.4f}", f"{m['v_hyst_jet']:.4f}", f"{abs(m['v_hyst_jet']-an['v_hyst_jet'])/an['v_hyst_jet']*100:.2f}%", "> 0.20 V", "PASS" if m["v_hyst_jet"] > 0.20 else "FAIL"],
        ["v_rel_pd", "20.610", f"{m['v_rel_pd_tr']:.4f}", f"{abs(m['v_rel_pd_tr']-20.61)/20.61*100:.2f}%", "info (release)", "PASS"],
        ["v_hyst_pd", f"{an['v_hyst_pd']:.4f}", f"{m['v_hyst_pd']:.4f}", f"{abs(m['v_hyst_pd']-an['v_hyst_pd'])/an['v_hyst_pd']*100:.2f}%", "> 0.20 V", "PASS" if m["v_hyst_pd"] > 0.20 else "FAIL"],
        ["byp_j305_22v5", "22.500", f"{m['v_byp_jet']:.4f}", "—", ">= 22.0 V (OVP OFF)", "PASS" if m["v_byp_jet"] >= 22.0 else "FAIL"],
        ["byp_j308_22v5", "22.500", f"{m['v_byp_pd']:.4f}", "—", ">= 22.0 V (OVP OFF)", "PASS" if m["v_byp_pd"] >= 22.0 else "FAIL"],
        ["noshunt_j305_19v", "0.000", f"{m['v_nosh_jet']:.4f}", "—", "< 0.50 V (Fail-Safe OFF)", "PASS" if m["v_nosh_jet"] < 0.50 else "FAIL"],
        ["noshunt_j308_19v5", "0.000", f"{m['v_nosh_pd']:.4f}", "—", "< 0.50 V (Fail-Safe OFF)", "PASS" if m["v_nosh_pd"] < 0.50 else "FAIL"],
        ["v_jet_pwrok", f"{an['v_jet_pwrok']:.4f}", f"{m['v_jet_pwrok']:.4f}", f"{pwrok_err:.3f}%", "[2.80, 3.10] V", "PASS" if (pwrok_err <= 5.0 and 2.8 <= m["v_jet_pwrok"] <= 3.1) else "FAIL"],
        ["v_pd_pwrok", f"{an['v_pd_pwrok']:.4f}", f"{m['v_pd_pwrok']:.4f}", f"{pd_pwrok_err:.3f}%", "[2.80, 3.10] V", "PASS" if (pd_pwrok_err <= 5.0 and 2.8 <= m["v_pd_pwrok"] <= 3.1) else "FAIL"],
        ["i_led301_ss", f"{an['i_led301_ss']:.5f}", f"{m['i_led301_ss']:.5f}", f"{iled301_err:.2f}%", "<= 5.0% (REQ-FUNC-19V-04)", "PASS" if iled301_err <= 5.0 else "FAIL"],
        ["i_led302_ss", f"{an['i_led302_ss']:.5f}", f"{m['i_led302_ss']:.5f}", f"{iled302_err:.2f}%", "<= 5.0% (REQ-FUNC-19V-04)", "PASS" if iled302_err <= 5.0 else "FAIL"],
        ["i_div_jet_ss", f"{an['i_div_jet_ss']:.6f}", f"{m['i_div_jet_ss']:.6f}", f"{idivj_err:.2f}%", "<= 5.0% (REQ-FUNC-19V-04)", "PASS" if idivj_err <= 5.0 else "FAIL"],
        ["i_div_pd_ss", f"{an['i_div_pd_ss']:.6f}", f"{m['i_div_pd_ss']:.6f}", f"{idivp_err:.2f}%", "<= 5.0% (REQ-FUNC-19V-04)", "PASS" if idivp_err <= 5.0 else "FAIL"],
        ["p_q301_ss", f"{an['p_q301_ss']:.4f}", f"{m['p_q301_ss']:.4f}", f"{abs(m['p_q301_ss']-an['p_q301_ss'])/an['p_q301_ss']*100:.2f}%", "< 0.25 W", "PASS" if m["p_q301_ss"] < 0.25 else "FAIL"],
        ["p_q301_85c_ss", "—", f"{m['p_q301_85c_ss']:.4f}", "—", "info (85C +16mOhm)", "INFO"],
        ["p_q303_ss", f"{an['p_q303_ss']:.4f}", f"{m['p_q303_ss']:.4f}", f"{abs(m['p_q303_ss']-an['p_q303_ss'])/an['p_q303_ss']*100:.2f}%", "info", "INFO"],
        ["p_q303_85c_ss", "—", f"{m['p_q303_85c_ss']:.4f}", "—", "info (85C +16mOhm)", "INFO"],
        ["p_q301_9540_ss", f"{an['p_q301_9540_ss']:.4f}", f"{m['p_q301_9540_ss']:.4f}", f"{abs(m['p_q301_9540_ss']-an['p_q301_9540_ss'])/an['p_q301_9540_ss']*100:.2f}%", "info (heatsink)", "INFO"],
        ["p_q301_9540_85c_ss", "—", f"{m['p_q301_9540_85c_ss']:.4f}", "—", "info (85C +110mOhm)", "INFO"],
        ["p_q303_9540_ss", f"{an['p_q303_9540_ss']:.4f}", f"{m['p_q303_9540_ss']:.4f}", f"{abs(m['p_q303_9540_ss']-an['p_q303_9540_ss'])/an['p_q303_9540_ss']*100:.2f}%", "info (heatsink)", "INFO"],
        ["p_q303_9540_85c_ss", "—", f"{m['p_q303_9540_85c_ss']:.4f}", "—", "info (85C +110mOhm)", "INFO"],
        ["lc_peak_db", f"{an['lc_peak_db']:.3f}", f"{m['lc_peak_db']:.3f}", "—", "< 3.0 dB", "PASS" if m["lc_peak_db"] < 3.0 else "FAIL"],
        ["lc_peak_pd_db", f"{an['lc_peak_db']:.3f}", f"{m['lc_peak_pd_db']:.3f}", "—", "< 3.0 dB", "PASS" if m["lc_peak_pd_db"] < 3.0 else "FAIL"],
    ]
    METRICS_DIR.mkdir(parents=True, exist_ok=True)
    with (METRICS_DIR / "int01_nom.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["metric", "analytical", "spice", "pct_diff", "limit", "status"])
        w.writerows(rows)

    print(
        f"INT01-NOM: Vtrip_jet={m['v_trip_jet']:.3f}V (hyst={m['v_hyst_jet']:.3f}V), "
        f"Vtrip_pd={m['v_trip_pd']:.3f}V (hyst={m['v_hyst_pd']:.3f}V), "
        f"Pq301(25/85)={m['p_q301_ss']:.3f}/{m['p_q301_85c_ss']:.3f}W, "
        f"Pq303_9540(25/85)={m['p_q303_9540_ss']:.3f}/{m['p_q303_9540_85c_ss']:.3f}W, "
        f"LC_pk={m['lc_peak_db']:.2f}/{m['lc_peak_pd_db']:.2f}dB"
    )
    return m, rows


def run_wcca(cfg: dict) -> None:
    """Execute TC-INT01-WCCA (Post-Cal Drift + Uncalibrated EOL + Trim Range Coverage)."""
    wcfg = cfg["wcca"]
    temps = [float(t) for t in wcfg["temperatures_c"]]
    mc_runs = int(wcfg["mc_runs"])
    mc_seed = int(wcfg["mc_seed"])
    top_k = int(wcfg["top_k"])

    jet_params = load_param_specs(wcfg["jet_parameters"])
    pd_params = load_param_specs(wcfg["pd_parameters"])
    jet_uncal_params = load_param_specs(wcfg["jet_uncal_parameters"])
    pd_uncal_params = load_param_specs(wcfg["pd_uncal_parameters"])

    eva_jet = run_eva(jet_params, lambda v, t: _eval_trip_voltage(v, t, "jet"), temps, l1_mode="eva")
    eva_pd = run_eva(pd_params, lambda v, t: _eval_trip_voltage(v, t, "pd"), temps, l1_mode="eva")
    eva_jet_uncal = run_eva(jet_uncal_params, lambda v, t: _eval_trip_voltage(v, t, "jet"), temps, l1_mode="eva")
    eva_pd_uncal = run_eva(pd_uncal_params, lambda v, t: _eval_trip_voltage(v, t, "pd"), temps, l1_mode="eva")

    def _global_2k(eva_res: dict, branch: str) -> tuple[float, float]:
        c_min = min(eva_res["corners"], key=lambda c: c["eva_min"])
        c_max = max(eva_res["corners"], key=lambda c: c["eva_max"])
        lo1, hi1 = run_screened_2k(
            lambda v, t: _eval_trip_voltage(v, t, branch),
            c_min["temp_c"],
            c_min["bounds"],
            c_min["oat_ranked"],
            c_min["eva_min_vec"],
            c_min["eva_max_vec"],
            top_k=top_k,
            max_workers=4,
        )
        if c_max["temp_c"] == c_min["temp_c"]:
            return lo1, hi1
        lo2, hi2 = run_screened_2k(
            lambda v, t: _eval_trip_voltage(v, t, branch),
            c_max["temp_c"],
            c_max["bounds"],
            c_max["oat_ranked"],
            c_max["eva_min_vec"],
            c_max["eva_max_vec"],
            top_k=top_k,
            max_workers=4,
        )
        return min(lo1, lo2), max(hi1, hi2)

    jet_2k_min, jet_2k_max = _global_2k(eva_jet, "jet")
    pd_2k_min, pd_2k_max = _global_2k(eva_pd, "pd")
    jet_u_2k_min, jet_u_2k_max = _global_2k(eva_jet_uncal, "jet")
    pd_u_2k_min, pd_u_2k_max = _global_2k(eva_pd_uncal, "pd")

    # Trim range coverage check at worst-case low Vref corner (-2% TL431 + 1% R315 low + 1% R317 high) with RV301_max = 9.0k
    v_trim_jet_wc = _eval_trip_voltage(
        {"r315_scale": 0.99, "r317_scale": 1.01, "rv301_r_val": 9000.0, "rv301_scale": 1.0, "u301_vref_err": -0.055},
        25.0,
        "jet",
    )
    v_trim_pd_wc = _eval_trip_voltage(
        {"r323_scale": 0.99, "r325_scale": 1.01, "rv302_r_val": 9000.0, "rv302_scale": 1.0, "u302_vref_err": -0.055},
        25.0,
        "pd",
    )

    # Coupled global ambient temperature (0..85 C) Monte Carlo using sim.engines.monte_carlo.run_monte_carlo()
    mc_jet = run_monte_carlo(
        jet_params,
        lambda v, t: _eval_trip_voltage(v, t, "jet"),
        mc_runs=mc_runs,
        seed=mc_seed,
        max_workers=4,
        temps_c=(temps[0], temps[-1]),
        l1_mode="eva",
        clamp_physical=True,
    )
    mc_pd = run_monte_carlo(
        pd_params,
        lambda v, t: _eval_trip_voltage(v, t, "pd"),
        mc_runs=mc_runs,
        seed=mc_seed,
        max_workers=4,
        temps_c=(temps[0], temps[-1]),
        l1_mode="eva",
        clamp_physical=True,
    )
    jet_samples = mc_jet["samples"]
    pd_samples = mc_pd["samples"]
    j_mu, j_sd, j_pi_lo, j_pi_hi = mc_jet["mc_mean"], mc_jet["mc_std"], mc_jet["mc_pi_min"], mc_jet["mc_pi_max"]
    p_mu, p_sd, p_pi_lo, p_pi_hi = mc_pd["mc_mean"], mc_pd["mc_std"], mc_pd["mc_pi_min"], mc_pd["mc_pi_max"]

    jet_fails = []
    if eva_jet["global_eva_min"] <= 19.0:
        jet_fails.append("EVA_MIN <= 19.0 V")
    if eva_jet["global_eva_max"] >= 20.0:
        jet_fails.append("EVA_MAX >= 20.0 V")
    jet_status = "PASS" if not jet_fails else f"FAIL ({', '.join(jet_fails)})"
    pd_status = "PASS" if eva_pd["global_eva_min"] > 19.5 else "FAIL"

    ju_status = "FAIL (Uncalibrated spread)"
    pu_status = "PASS" if eva_pd_uncal["global_eva_min"] > 19.5 else "FAIL"

    with (METRICS_DIR / "int01_wcca.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow([
            "metric", "nominal", "eva_min", "eva_max", "2k_min", "2k_max",
            "mc_mean", "mc_std", "mc_pi_min", "mc_pi_max",
            "mc_dfi_p00135", "mc_dfi_p99865", "mc_temp_range", "mc_interval_rec",
            "limit", "status",
        ])
        w.writerow([
            "v_trip_jet", f"{eva_jet['nominal']:.4f}", f"{eva_jet['global_eva_min']:.4f}", f"{eva_jet['global_eva_max']:.4f}",
            f"{jet_2k_min:.4f}", f"{jet_2k_max:.4f}",
            f"{j_mu:.4f}", f"{j_sd:.4f}", f"{j_pi_lo:.4f}", f"{j_pi_hi:.4f}",
            f"{mc_jet['mc_dfi_p00135']:.4f}", f"{mc_jet['mc_dfi_p99865']:.4f}",
            f"[{mc_jet['mc_temp_range'][0]:.0f},{mc_jet['mc_temp_range'][1]:.0f}]C", mc_jet["mc_recommended_interval"],
            "(19.0, 20.0) V", jet_status,
        ])
        w.writerow([
            "v_trip_pd", f"{eva_pd['nominal']:.4f}", f"{eva_pd['global_eva_min']:.4f}", f"{eva_pd['global_eva_max']:.4f}",
            f"{pd_2k_min:.4f}", f"{pd_2k_max:.4f}",
            f"{p_mu:.4f}", f"{p_sd:.4f}", f"{p_pi_lo:.4f}", f"{p_pi_hi:.4f}",
            f"{mc_pd['mc_dfi_p00135']:.4f}", f"{mc_pd['mc_dfi_p99865']:.4f}",
            f"[{mc_pd['mc_temp_range'][0]:.0f},{mc_pd['mc_temp_range'][1]:.0f}]C", mc_pd["mc_recommended_interval"],
            "> 19.5 V", pd_status,
        ])
        w.writerow([
            "v_trip_jet_uncal", f"{eva_jet_uncal['nominal']:.4f}", f"{eva_jet_uncal['global_eva_min']:.4f}", f"{eva_jet_uncal['global_eva_max']:.4f}",
            f"{jet_u_2k_min:.4f}", f"{jet_u_2k_max:.4f}", "—", "—", "—", "—", "—", "—", "—", "—",
            "Calibrate RV301 < 20.0 V", ju_status,
        ])
        w.writerow([
            "v_trip_pd_uncal", f"{eva_pd_uncal['nominal']:.4f}", f"{eva_pd_uncal['global_eva_min']:.4f}", f"{eva_pd_uncal['global_eva_max']:.4f}",
            f"{pd_u_2k_min:.4f}", f"{pd_u_2k_max:.4f}", "—", "—", "—", "—", "—", "—", "—", "—",
            "> 19.5 V", pu_status,
        ])
        w.writerow([
            "v_trim_max_jet_9k_wc", f"{eva_jet['nominal']:.4f}", f"{v_trim_jet_wc:.4f}", f"{v_trim_jet_wc:.4f}",
            "—", "—", "—", "—", "—", "—", "—", "—", "—", "—",
            ">= 20.0 V (max trim reach)", "PASS" if v_trim_jet_wc >= 20.0 else "FLAG (<20.0V at -2% Vref)",
        ])
        w.writerow([
            "v_trim_max_pd_9k_wc", f"{eva_pd['nominal']:.4f}", f"{v_trim_pd_wc:.4f}", f"{v_trim_pd_wc:.4f}",
            "—", "—", "—", "—", "—", "—", "—", "—", "—", "—",
            ">= 21.0 V (max trim reach)", "PASS" if v_trim_pd_wc >= 21.0 else "FLAG (<21.0V at -2% Vref)",
        ])

    with (METRICS_DIR / "int01_mc_samples.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["run", "temp_c", "v_trip_jet", "v_trip_pd"])
        for idx, (tc, vj, vp) in enumerate(zip(mc_jet["mc_temps_sampled"], jet_samples, pd_samples), start=1):
            w.writerow([idx, f"{tc:.2f}", f"{vj:.5f}", f"{vp:.5f}"])

    print(
        f"INT01-WCCA Post-Cal Jet (T=0..85C): Nom={eva_jet['nominal']:.3f}V, EVA=[{eva_jet['global_eva_min']:.3f}, {eva_jet['global_eva_max']:.3f}]V, "
        f"MC_PI=[{j_pi_lo:.3f}, {j_pi_hi:.3f}]V, DFI=[{mc_jet['mc_dfi_p00135']:.3f}, {mc_jet['mc_dfi_p99865']:.3f}]V -> {jet_status} | TrimMax={v_trim_jet_wc:.3f}V"
    )
    print(
        f"INT01-WCCA Post-Cal PD  (T=0..85C): Nom={eva_pd['nominal']:.3f}V, EVA=[{eva_pd['global_eva_min']:.3f}, {eva_pd['global_eva_max']:.3f}]V, "
        f"MC_PI=[{p_pi_lo:.3f}, {p_pi_hi:.3f}]V, DFI=[{mc_pd['mc_dfi_p00135']:.3f}, {mc_pd['mc_dfi_p99865']:.3f}]V -> {pd_status} | TrimMax={v_trim_pd_wc:.3f}V"
    )
    return (jet_status == "PASS") and (pd_status == "PASS")


def _run_flt01_case(scenario: str, use_9540: bool, open_fault: int, wave_rel: str | None) -> list[str]:
    subckt = "INT01_19V_OVP_9540" if use_9540 else "INT01_19V_OVP"
    alt_inc = f'.include "{_ensure_9540_sub()}"' if use_9540 else ""
    wr_cmd = f"wrdata {wave_rel} v(JET_BUS) v(JET19V) vds_q301" if wave_rel else ""
    tols = load_tolerances()
    p_r0805_25 = derated_resistor_power(0.125, 25.0, tolerances=tols)
    p_r0805_85 = derated_resistor_power(0.125, 85.0, tolerances=tols)
    # 0.8 ms pulse window (200u -> 1000u) for sustained 54.6 V FLT-01 check against SMBJ22A P_PP(t_p)
    tvs_ppp_65_w = 0.65 * interpolate_ppp_limit("SMBJ22A_D301_D308", 8.0e-4, tolerances=tols)

    for opt_inc in ("sim/options/default_trap.inc", "sim/options/stiff_gear.inc"):
        deck = f"""* TC-INT01-FLT: {scenario}
.include "{opt_inc}"
{_common_includes()}
{alt_inc}
.include "sim/stimuli/buck_short_step.inc"
.temp 25.0

X_src_j JET_BUS 0 BUCK_SHORT_STEP v_nom=19.0 v_fault=54.6 t_delay=200u t_rise=5u l_har=250n r_har=25m
X_src_p PD_BUS  0 BUCK_SHORT_STEP v_nom=19.5 v_fault=54.6 t_delay=200u t_rise=5u l_har=250n r_har=25m
R_jet_load JET19V 0 6.3333
R_pd_load  PD19V  0 3.90
X_dut JET_BUS PD_BUS JET19V PD19V JET_PWR_OK PD_PWR_OK 0 0 {subckt} d301_open_fault={open_fault} d308_open_fault={open_fault}

.control
  unset askquit
  set wr_singlescale
  set wr_vecnames
  option numdgt=7
  save all @r.x_dut.x_q301.r_rds[i] @r.x_dut.x_q303.r_rds[i] @r.x_dut.x_d301.r_open[i] @r.x_dut.x_d308.r_open[i]

  tran 0.2u 1.0m 0 0.2u
  if $sim_status = 1
    quit 1
  end
  let vds_q301 = abs(v(x_dut.n_19v_jet_f) - v(JET19V))
  let vds_q303 = abs(v(x_dut.n_19v_pd_f) - v(PD19V))
  let i_q301   = abs(@r.x_dut.x_q301.r_rds[i])
  let i_q303   = abs(@r.x_dut.x_q303.r_rds[i])
  let p_q301   = vds_q301 * i_q301
  let p_q303   = vds_q303 * i_q303
  let i_d301   = abs(@r.x_dut.x_d301.r_open[i])
  let i_d308   = abs(@r.x_dut.x_d308.r_open[i])
  let p_d301   = abs(v(JET_BUS)) * i_d301
  let p_d308   = abs(v(PD_BUS)) * i_d308
  let v_r319   = v(x_dut.net_q302_b) - v(x_dut.net_u301_k)
  let p_r319   = (v_r319 * v_r319) / 4700
  let p_r320   = (v(x_dut.jet_gate) * v(x_dut.jet_gate)) / 10000
  let v_r327   = v(x_dut.net_q304_b) - v(x_dut.net_u302_k)
  let p_r327   = (v_r327 * v_r327) / 4700
  let p_r328   = (v(x_dut.pd_gate) * v(x_dut.pd_gate)) / 10000
  let vce_q302 = abs(v(x_dut.n_19v_jet_f) - v(x_dut.jet_gate))
  let vka_u301 = abs(v(x_dut.net_u301_k))

  meas tran v_jet_pk    MAX v(JET19V)
  meas tran v_pd_pk     MAX v(PD19V)
  meas tran v_c301_pk   MAX v(JET_BUS)
  meas tran v_c308_pk   MAX v(PD_BUS)
  meas tran vds_q301_pk MAX vds_q301
  meas tran vds_q303_pk MAX vds_q303
  meas tran p_q301_pk   MAX p_q301
  meas tran p_q303_pk   MAX p_q303
  meas tran i_d301_pk   MAX i_d301
  meas tran p_d301_pk   MAX p_d301
  meas tran i_d308_pk   MAX i_d308
  meas tran p_d308_pk   MAX p_d308
  meas tran p_r319_pk   MAX p_r319
  meas tran p_r320_pk   MAX p_r320
  meas tran p_r327_pk   MAX p_r327
  meas tran p_r328_pk   MAX p_r328
  meas tran vce_q302_pk MAX vce_q302
  meas tran vka_u301_pk MAX vka_u301

  print v_jet_pk v_pd_pk v_c301_pk v_c308_pk vds_q301_pk vds_q303_pk p_q301_pk p_q303_pk i_d301_pk p_d301_pk i_d308_pk p_d308_pk p_r319_pk p_r320_pk p_r327_pk p_r328_pk vce_q302_pk vka_u301_pk
  {wr_cmd}
  quit 0
.endc
.end
"""
        try:
            res = run_deck_text(deck, WORK_DIR, f"flt_{scenario.lower()}", timeout=120)
            if wave_rel:
                _normalize_wave_header(REPO_ROOT / wave_rel)
            m = res.measurements
            vds_lim = 80.0 if use_9540 else 44.0
            p_r319_max = max(m["p_r319_pk"], m["p_r327_pk"])
            p_r320_max = max(m["p_r320_pk"], m["p_r328_pk"])
            fails = []
            if m["v_jet_pk"] > 20.0:
                fails.append("V_JET>20V")
            if m["v_pd_pk"] > 21.0:
                fails.append("V_PD>21V")
            if m["v_c301_pk"] > 28.0 or m["v_c308_pk"] > 28.0:
                fails.append("C301/C308>28V")
            if m["vds_q301_pk"] > vds_lim or m["vds_q303_pk"] > vds_lim:
                fails.append(f"VDS>{vds_lim:.0f}V")
            if m["p_d301_pk"] > tvs_ppp_65_w or m["p_d308_pk"] > tvs_ppp_65_w:
                fails.append(f"TVS>{tvs_ppp_65_w:.0f}W")
            if p_r319_max > p_r0805_25 or p_r320_max > p_r0805_25:
                fails.append(f"R0805_25C>{p_r0805_25:.4f}W")
            elif p_r319_max > p_r0805_85 or p_r320_max > p_r0805_85:
                fails.append(f"R0805_85C>{p_r0805_85:.4f}W")
            status = "PASS" if not fails else f"FAIL ({'; '.join(fails)})"
            solver_tag = "GEAR_FALLBACK" if "stiff_gear" in opt_inc else "NONE"
            return [
                scenario,
                f"{m['v_jet_pk']:.3f}",
                f"{m['v_pd_pk']:.3f}",
                f"{m['vds_q301_pk']:.3f}",
                f"{m['vds_q303_pk']:.3f}",
                f"{m['p_q301_pk']:.3f}",
                f"{m['p_q303_pk']:.3f}",
                f"{m['i_d301_pk']:.3f}",
                f"{m['p_d301_pk']:.2f}",
                f"{m['i_d308_pk']:.3f}",
                f"{m['p_d308_pk']:.2f}",
                f"{p_r319_max:.4f}",
                f"{p_r320_max:.4f}",
                f"{m['vce_q302_pk']:.3f}",
                f"{m['vka_u301_pk']:.3f}",
                f"{m['v_c301_pk']:.3f}",
                f"{m['v_c308_pk']:.3f}",
                "0.0",
                "0.0",
                solver_tag,
                status,
            ]
        except RuntimeError:
            if "stiff_gear" in opt_inc:
                raise
    raise RuntimeError(f"Unreachable in _run_flt01_case({scenario})")


def _run_flt02() -> list[str]:
    nom_wave_rel = "results/metrics/int01_flt02_slow_ramp_wave.csv"
    fine_wave_rel = "results/raw/integration/int01_19v_ovp/int01_flt02_fine_wave.csv"

    def _deck(tmax: str, tend: str, wr_rel: str) -> str:
        return f"""* TC-INT01-FLT: FLT-02 Slow Ramp SOA & Hysteresis Snap-Off Check (tmax={tmax})
.include "sim/options/default_trap.inc"
{_common_includes()}
.include "sim/stimuli/slow_ramp.inc"
.temp 25.0

X_src_j JET_BUS 0 SLOW_RAMP_19V v_start=19.0 v_end=25.0 t_delay=200u t_ramp=10m r_src=25m
X_src_p PD_BUS  0 SLOW_RAMP_19V v_start=19.5 v_end=25.0 t_delay=200u t_ramp=10m r_src=25m
R_jet_load JET19V 0 6.3333
R_pd_load  PD19V  0 3.90
X_dut JET_BUS PD_BUS JET19V PD19V JET_PWR_OK PD_PWR_OK 0 0 INT01_19V_OVP

.control
  unset askquit
  set wr_singlescale
  set wr_vecnames
  option numdgt=7

  tran {tmax} {tend} 0 {tmax}
  if $sim_status = 1
    quit 1
  end
  let vds_q301   = abs(v(x_dut.n_19v_jet_f) - v(JET19V))
  let vds_q303   = abs(v(x_dut.n_19v_pd_f) - v(PD19V))
  let i_ctrl_jet = (v(x_dut.n_19v_jet_f) - v(x_dut.jet_ref)) / 75620 + (v(x_dut.net_q302_b) - v(x_dut.net_u301_k)) / 4700 + v(x_dut.jet_gate) / 10000
  let i_ctrl_pd  = (v(x_dut.n_19v_pd_f) - v(x_dut.pd_ref)) / 80440 + (v(x_dut.net_q304_b) - v(x_dut.net_u302_k)) / 4700 + v(x_dut.pd_gate) / 10000
  let i_q301_raw = (v(JET_BUS) - v(x_dut.n_19v_jet_f)) / 0.030 - i_ctrl_jet
  let i_q303_raw = (v(PD_BUS) - v(x_dut.n_19v_pd_f)) / 0.030 - i_ctrl_pd
  let i_q301     = 0.5 * (i_q301_raw + abs(i_q301_raw))
  let i_q303     = 0.5 * (i_q303_raw + abs(i_q303_raw))
  let p_q301     = vds_q301 * i_q301
  let p_q303     = vds_q303 * i_q303

  meas tran v_jet_pk    MAX v(JET19V)
  meas tran v_pd_pk     MAX v(PD19V)
  meas tran vds_q301_pk MAX vds_q301
  meas tran vds_q303_pk MAX vds_q303
  meas tran p_q301_pk   MAX p_q301
  meas tran p_q303_pk   MAX p_q303
  print v_jet_pk v_pd_pk vds_q301_pk vds_q303_pk p_q301_pk p_q303_pk
  wrdata {wr_rel} v(JET_BUS) v(JET19V) v(PD19V) p_q301 p_q303
  quit 0
.endc
.end
"""

    res_nom = run_deck_text(_deck("5u", "10.5m", nom_wave_rel), WORK_DIR, "flt02_nom", timeout=180)
    run_deck_text(_deck("0.5u", "10.5m", fine_wave_rel), WORK_DIR, "flt02_fine", timeout=300)
    _normalize_wave_header(REPO_ROOT / nom_wave_rel)
    _normalize_wave_header(REPO_ROOT / fine_wave_rel)

    d_nom = parse_wrdata(REPO_ROOT / nom_wave_rel)
    d_fine = parse_wrdata(REPO_ROOT / fine_wave_rel)
    ring = check_trap_ringing(
        d_nom["time"], d_nom["v(19v_jet)"], d_fine["time"], d_fine["v(19v_jet)"], t_start=8.5e-3, t_end=10.5e-3
    )
    m_fall = (d_nom["time"] >= 2.2e-3) & (d_nom["time"] <= 8.5e-3)
    max_rebound = float(np.max(np.diff(d_nom["v(19v_jet)"][m_fall])))
    verdict = "CHATTER_DETECTED" if max_rebound >= 0.02 else ring["verdict"]
    m = res_nom.measurements
    status = "PASS" if verdict == "NO_RINGING" else verdict
    return [
        "FLT-02_SLOW_RAMP",
        f"{m['v_jet_pk']:.3f}",
        f"{m['v_pd_pk']:.3f}",
        f"{m['vds_q301_pk']:.3f}",
        f"{m['vds_q303_pk']:.3f}",
        f"{m['p_q301_pk']:.3f}",
        f"{m['p_q303_pk']:.3f}",
        "0.0",
        "0.0",
        "0.0",
        "0.0",
        "0.0",
        "0.0",
        "0.0",
        "0.0",
        "25.000",
        "25.000",
        "0.0",
        "0.0",
        verdict,
        status,
    ]


def _run_flt07(branch: str, buck_limited: bool = False) -> list[str]:
    is_jet = branch == "jet"
    tag = "BUCK15A" if buck_limited else "50MOHM"
    scenario = f"FLT-07_{'JET' if is_jet else 'PD'}_SHORT_{tag}"
    short_node = "JET19V" if is_jet else "PD19V"
    bus_node = "JET_BUS" if is_jet else "PD_BUS"
    fuse_node = "x_dut.n_19v_jet_f" if is_jet else "x_dut.n_19v_pd_f"
    fuse_rating = 3.0 if is_jet else 5.0
    melt_i2t = 9.4 if is_jet else 22.0
    wave_rel = f"results/raw/integration/int01_19v_ovp/flt07_{branch}_{tag.lower()}_wave.csv"

    if buck_limited:
        v_src_nom = 19.0 if is_jet else 19.5
        if is_jet:
            src_block = f"""* Realistic buck current-limited corner (15 A limit, 100 mOhm source impedance)
I_buck_j 0 N_JPRE 15.0
D_clamp_j N_JPRE N_JCLAMP D_IDEAL_CLAMP
V_clamp_j N_JCLAMP 0 DC {v_src_nom}
R_src_j N_JPRE JET_BUS 100m
V_bus_p PD_BUS 0 DC 19.5
.model D_IDEAL_CLAMP D(IS=1e-12 N=0.05 RS=1m)"""
        else:
            src_block = f"""* Realistic buck current-limited corner (15 A limit, 100 mOhm source impedance)
V_bus_j JET_BUS 0 DC 19.0
I_buck_p 0 N_PPRE 15.0
D_clamp_p N_PPRE N_PCLAMP D_IDEAL_CLAMP
V_clamp_p N_PCLAMP 0 DC {v_src_nom}
R_src_p N_PPRE PD_BUS 100m
.model D_IDEAL_CLAMP D(IS=1e-12 N=0.05 RS=1m)"""
    else:
        src_block = """V_bus_j JET_BUS 0 DC 19.0
V_bus_p PD_BUS  0 DC 19.5"""

    deck = f"""* TC-INT01-FLT: {scenario}
.include "sim/options/default_trap.inc"
{_common_includes()}
.include "sim/stimuli/output_short.inc"
.temp 25.0

{src_block}
R_jet_load JET19V 0 6.3333
R_pd_load  PD19V  0 3.90
X_dut JET_BUS PD_BUS JET19V PD19V JET_PWR_OK PD_PWR_OK 0 0 INT01_19V_OVP
X_short {short_node} 0 OUTPUT_SHORT t_short=200u t_edge=2u r_on=50m r_off=10Meg

.control
  unset askquit
  set wr_singlescale
  set wr_vecnames
  option numdgt=7

  tran 1u 5m 0 1u
  if $sim_status = 1
    quit 1
  end
  let i_fuse = abs(v({bus_node}) - v({fuse_node})) / 0.030
  meas tran i_fault_pk MAX i_fuse
  meas tran v_jet_pk MAX v(JET19V)
  meas tran v_pd_pk  MAX v(PD19V)
  print i_fault_pk v_jet_pk v_pd_pk
  wrdata {wave_rel} i_fuse
  quit 0
.endc
.end
"""
    res = run_deck_text(deck, WORK_DIR, f"flt07_{branch}_{tag.lower()}", timeout=120)
    d = parse_wrdata(REPO_ROOT / wave_rel)
    mask = d["time"] >= 200e-6
    t_f = d["time"][mask]
    i_f = d["i_fuse"][mask]
    i2t_sim = float(np.trapezoid(i_f**2, t_f))
    i_steady = float(np.mean(i_f[-20:])) if len(i_f) >= 20 else float(i_f[-1])
    est_clear_s = melt_i2t / max(i_steady**2, 1e-6)
    eval_f = evaluate_fuse_i2t(i_steady, i2t_sim, fuse_rating, melt_i2t, est_clear_s)
    m = res.measurements
    status = "PASS" if eval_f["fast_clear_3x_ok"] else "FLAG_BLIND_SPOT"
    return [
        scenario,
        f"{m['v_jet_pk']:.3f}",
        f"{m['v_pd_pk']:.3f}",
        "0.0",
        "0.0",
        "0.0",
        "0.0",
        "0.0",
        "0.0",
        "0.0",
        "0.0",
        "0.0",
        "0.0",
        "0.0",
        "0.0",
        "19.000",
        "19.500",
        f"{m['i_fault_pk']:.2f}",
        f"{i2t_sim:.4f}",
        "NO_RINGING",
        status,
    ]


def run_flt() -> list[list[str]]:
    rows = [
        _run_flt01_case("FLT-01_IRF4905_D301_INTACT", use_9540=False, open_fault=0, wave_rel="results/metrics/int01_flt01_irf4905_wave.csv"),
        _run_flt01_case("FLT-01_IRF4905_D301_OPEN", use_9540=False, open_fault=1, wave_rel=None),
        _run_flt01_case("FLT-01_IRF9540N_D301_INTACT", use_9540=True, open_fault=0, wave_rel="results/metrics/int01_flt01_irf9540n_wave.csv"),
        _run_flt01_case("FLT-01_IRF9540N_D301_OPEN", use_9540=True, open_fault=1, wave_rel=None),
        _run_flt02(),
        _run_flt07("jet", buck_limited=False),
        _run_flt07("pd", buck_limited=False),
        _run_flt07("jet", buck_limited=True),
        _run_flt07("pd", buck_limited=True),
    ]
    with (METRICS_DIR / "int01_flt.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow([
            "scenario", "v_jet_pk", "v_pd_pk", "vds_q301_pk", "vds_q303_pk",
            "p_q301_pk", "p_q303_pk",
            "i_d301_pk", "p_d301_pk", "i_d308_pk", "p_d308_pk",
            "p_r319_pk", "p_r320_pk", "vce_q302_pk", "vka_u301_pk",
            "v_c301_pk", "v_c308_pk",
            "i_fault_pk", "i2t_a2s", "ring_verdict", "status",
        ])
        w.writerows(rows)
    for r in rows:
        print(
            f"INT01-FLT {r[0]}: Vjet_pk={r[1]}V, Vpd_pk={r[2]}V, Vc301={r[15]}V, Vds_301={r[3]}V, "
            f"PD301={r[8]}W, PD308={r[10]}W, PQ303={r[6]}W, PR319={r[11]}W, PR320={r[12]}W, "
            f"If_pk={r[17]}A, Ring={r[19]} -> {r[20]}"
        )
    return rows


def run() -> bool:
    cfg = yaml.safe_load((Path(__file__).parent / "config.yaml").read_text(encoding="utf-8"))
    METRICS_DIR.mkdir(parents=True, exist_ok=True)
    WORK_DIR.mkdir(parents=True, exist_ok=True)
    m_nom, nom_rows = run_nom(cfg)
    wcca_ok = run_wcca(cfg)
    flt_rows = run_flt()

    nom_ok = all(r[5] in {"PASS", "INFO"} for r in nom_rows)
    flt_ok = all(r[-1] == "PASS" for r in flt_rows)
    return bool(nom_ok and wcca_ok and flt_ok)
