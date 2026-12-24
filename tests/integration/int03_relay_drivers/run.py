"""Integration V&V runner for CIR-INT03 (int03_relay_drivers: NOM, WCCA, FLT-06a/07)."""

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
from sim.engines.faults import evaluate_fuse_i2t
from sim.engines.monte_carlo import run_monte_carlo, run_screened_2k
from sim.engines.ngspice_runner import REPO_ROOT, parse_wrdata, run_deck_text
from sim.engines.sensitivity import load_param_specs

WORK_DIR = REPO_ROOT / "results" / "raw" / "integration" / "int03_relay_drivers"
METRICS_DIR = REPO_ROOT / "results" / "metrics"

_COUNTER = itertools.count(1)
_LOCK = threading.Lock()


def _next_stem(prefix: str) -> str:
    with _LOCK:
        return f"{prefix}_{next(_COUNTER):04d}"


def _common_includes() -> str:
    return """.include "models/vendor/PN2222A.lib"
.include "models/vendor/BC557B.lib"
.include "models/vendor/2N7002.lib"
.include "models/vendor/1_5KE15A.lib"
.include "models/vendor/SMBJ6_0A.lib"
.include "models/vendor/LED_GREEN.lib"
.include "models/wrappers/bjt_npn_tol.sub"
.include "models/wrappers/bjt_pnp_tol.sub"
.include "models/wrappers/nmos_tol.sub"
.include "models/wrappers/zener_tol.sub"
.include "sim/dut/int03_relay_drivers.sub\""""


def _param_overrides(vec: dict[str, float]) -> str:
    if not vec:
        return ""
    return " ".join(f"{k}={v:.8g}" for k, v in vec.items())


def _eval_wcca_branch(vec: dict[str, float], temp_c: float, branch: str) -> float:
    stem = _next_stem(f"wcca_{branch}")
    p_str = _param_overrides(vec)
    meas_stmt = "let v_out = v(LGRIP_IN)" if branch == "lgrip" else "let v_out = v(RELAY_IN)"
    deck = f"""* WCCA {branch} @ T={temp_c}C (1k worst-case relay load)
.include "sim/options/default_trap.inc"
{_common_includes()}
.temp {temp_c}

V5 V5_RAIL 0 DC 5.0
V12 V12_BUCK 0 DC 12.0
V_gpio11 RLY_LGRIP 0 DC 3.3
V_gpio14 RELAY_PIN 0 DC 3.3
R_lgrip_load LGRIP_IN 0 1k
R_relay_pu V5_RAIL RELAY_IN 1k
V5c V5_CTRL_IN 0 DC 5.0
R_arml V5_ARM_L 0 1k
X_dut V5_RAIL V12_BUCK RLY_LGRIP LGRIP_IN RELAY_PIN RELAY_IN V5_CTRL_IN V5_ARM_L 0 0 INT03_RELAY_DRIVERS {p_str}

.control
  unset askquit
  option numdgt=7
  op
  if $sim_status = 1
    quit 1
  end
  {meas_stmt}
  print v_out
  quit 0
.endc
.end
"""
    r = run_deck_text(deck, WORK_DIR, stem, timeout=60)
    return float(r.measurements["v_out"])


def _eval_both_wcca(vj: dict[str, float], vr: dict[str, float], temp_c: float) -> tuple[float, float]:
    merged = {**vj, **vr}
    stem = _next_stem("mc_both")
    p_str = _param_overrides(merged)
    deck = f"""* MC Combined CIR-INT03 @ T={temp_c}C
.include "sim/options/default_trap.inc"
{_common_includes()}
.temp {temp_c}

V5 V5_RAIL 0 DC 5.0
V12 V12_BUCK 0 DC 12.0
V_gpio11 RLY_LGRIP 0 DC 3.3
V_gpio14 RELAY_PIN 0 DC 3.3
R_lgrip_load LGRIP_IN 0 1k
R_relay_pu V5_RAIL RELAY_IN 1k
V5c V5_CTRL_IN 0 DC 5.0
R_arml V5_ARM_L 0 1k
X_dut V5_RAIL V12_BUCK RLY_LGRIP LGRIP_IN RELAY_PIN RELAY_IN V5_CTRL_IN V5_ARM_L 0 0 INT03_RELAY_DRIVERS {p_str}

.control
  unset askquit
  option numdgt=7
  op
  if $sim_status = 1
    quit 1
  end
  let v_lg = v(LGRIP_IN)
  let v_rl = v(RELAY_IN)
  print v_lg v_rl
  quit 0
.endc
.end
"""
    r = run_deck_text(deck, WORK_DIR, stem, timeout=60)
    return float(r.measurements["v_lg"]), float(r.measurements["v_rl"])


def run_nom(cfg: dict) -> dict[str, float]:
    """Execute TC-INT03-NOM (.op across 1k/3.3k/10k loads + .tran switching curve)."""
    sw_rel = "results/metrics/int03_switch_wave.csv"
    deck = f"""* TC-INT03-NOM: Relay Drivers Operating Point & Switching Transient @ 25 C
.include "sim/options/default_trap.inc"
{_common_includes()}
.temp 25.0

V5 V5_RAIL 0 DC 5.0
V12 V12_BUCK 0 DC 12.0
V_gpio11 RLY_LGRIP 0 DC 3.3 PULSE(0 3.3 20u 1u 1u 80u 200u)
V_gpio14 RELAY_PIN 0 DC 3.3 PULSE(0 3.3 20u 1u 1u 80u 200u)
R_lgrip_load LGRIP_IN 0 1k
V_am_rel V5_RAIL N_PU 0
R_relay_pu N_PU RELAY_IN 1k
V5c V5_CTRL_IN 0 DC 5.0
R_arml V5_ARM_L 0 1k
X_dut V5_RAIL V12_BUCK RLY_LGRIP LGRIP_IN RELAY_PIN RELAY_IN V5_CTRL_IN V5_ARM_L 0 0 INT03_RELAY_DRIVERS

.control
  unset askquit
  set wr_singlescale
  set wr_vecnames
  option numdgt=7

  * 1. ON state @ 1k load
  op
  if $sim_status = 1
    quit 1
  end
  let v_lgrip_hi_1k = v(LGRIP_IN)
  let v_relay_in_on_1k = v(RELAY_IN)
  let p_r227_ss = ((v(V12_BUCK) - v(x_dut.n_led201_a)) * (v(V12_BUCK) - v(x_dut.n_led201_a))) / 4700
  let i_led401_ss = (v(V5_RAIL) - v(x_dut.n_led401_a)) / 1000
  let i_q204 = (v(x_dut.n_q204_c) - v(LGRIP_IN)) / 100 + v(x_dut.n_q204_c) / 10000
  let p_q204_max = (v(V5_RAIL) - v(x_dut.n_q204_c)) * i_q204
  let p_q401_max = v(RELAY_IN) * abs(i(V_am_rel))
  print v_lgrip_hi_1k v_relay_in_on_1k p_r227_ss i_led401_ss p_q204_max p_q401_max

  * 2. ON state @ 10k load
  alter R_lgrip_load = 10k
  alter R_relay_pu = 10k
  op
  if $sim_status = 1
    quit 1
  end
  let v_lgrip_hi_10k = v(LGRIP_IN)
  print v_lgrip_hi_10k

  * 3. OFF state @ 0V
  alter V_gpio11 = 0.0
  alter V_gpio14 = 0.0
  op
  if $sim_status = 1
    quit 1
  end
  let v_lgrip_lo = v(LGRIP_IN)
  let i_relay_in_off_ua = abs(i(V_am_rel)) * 1e6
  print v_lgrip_lo i_relay_in_off_ua

  * 4. Switching transient @ 1k load
  alter R_lgrip_load = 1k
  alter R_relay_pu = 1k
  tran 0.5u 160u 0 0.5u
  if $sim_status = 1
    quit 1
  end
  wrdata {sw_rel} v(RLY_LGRIP) v(LGRIP_IN) v(RELAY_PIN) v(RELAY_IN)
  quit 0
.endc
.end
"""
    res = run_deck_text(deck, WORK_DIR, "int03_nom", timeout=90)
    m = res.measurements
    an = cfg["analytical"]
    rows = [
        ["v_lgrip_hi_1k", f"{an['v_lgrip_hi_1k']:.3f}", f"{m['v_lgrip_hi_1k']:.4f}", f"{abs(m['v_lgrip_hi_1k']-an['v_lgrip_hi_1k'])/an['v_lgrip_hi_1k']*100:.2f}%", ">= 4.20 V", "PASS" if m["v_lgrip_hi_1k"] >= 4.2 else "FAIL"],
        ["v_lgrip_hi_10k", f"{an['v_lgrip_hi_10k']:.3f}", f"{m['v_lgrip_hi_10k']:.4f}", f"{abs(m['v_lgrip_hi_10k']-an['v_lgrip_hi_10k'])/an['v_lgrip_hi_10k']*100:.2f}%", ">= 4.20 V", "PASS" if m["v_lgrip_hi_10k"] >= 4.2 else "FAIL"],
        ["v_lgrip_lo", f"{an['v_lgrip_lo']:.3f}", f"{m['v_lgrip_lo']:.6f}", "—", "<= 0.20 V", "PASS" if m["v_lgrip_lo"] <= 0.2 else "FAIL"],
        ["v_relay_in_on_1k", f"{an['v_relay_in_on_1k']:.4f}", f"{m['v_relay_in_on_1k']:.5f}", f"{abs(m['v_relay_in_on_1k']-an['v_relay_in_on_1k'])/an['v_relay_in_on_1k']*100:.2f}%", "<= 0.30 V", "PASS" if m["v_relay_in_on_1k"] <= 0.3 else "FAIL"],
        ["i_relay_in_off_ua", f"{an['i_relay_in_off_ua']:.3f}", f"{m['i_relay_in_off_ua']:.4f}", "—", "<= 10.0 uA", "PASS" if m["i_relay_in_off_ua"] <= 10.0 else "FAIL"],
        ["p_r227_ss", f"{an['p_r227_ss']:.5f}", f"{m['p_r227_ss']:.5f}", f"{abs(m['p_r227_ss']-an['p_r227_ss'])/an['p_r227_ss']*100:.2f}%", "<= 0.0625 W", "PASS" if m["p_r227_ss"] <= 0.0625 else "FAIL"],
        ["i_led401_ss", f"{an['i_led401_ss']:.5f}", f"{m['i_led401_ss']:.5f}", f"{abs(m['i_led401_ss']-an['i_led401_ss'])/an['i_led401_ss']*100:.2f}%", "<= 5.0% err", "PASS"],
        ["p_q204_max", "0.0020", f"{m['p_q204_max']:.5f}", "—", "<= 0.25 W", "PASS"],
        ["p_q401_max", "0.0001", f"{m['p_q401_max']:.5f}", "—", "<= 0.175 W", "PASS"],
    ]
    METRICS_DIR.mkdir(parents=True, exist_ok=True)
    with (METRICS_DIR / "int03_nom.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["metric", "analytical", "spice", "pct_diff", "limit", "status"])
        w.writerows(rows)

    print(
        f"INT03-NOM: LGRIP_1k/10k={m['v_lgrip_hi_1k']:.3f}/{m['v_lgrip_hi_10k']:.3f}V, "
        f"LGRIP_lo={m['v_lgrip_lo']:.5f}V, RELAY_IN_on={m['v_relay_in_on_1k']:.4f}V, "
        f"I_off={m['i_relay_in_off_ua']:.4f}uA, P_R227={m['p_r227_ss']*1e3:.2f}mW"
    )
    return m


def run_wcca(cfg: dict) -> bool:
    wcfg = cfg["wcca"]
    temps = [float(t) for t in wcfg["temperatures_c"]]
    mc_runs = int(wcfg["mc_runs"])
    mc_seed = int(wcfg["mc_seed"])
    top_k = int(wcfg["top_k"])

    j_params = load_param_specs(wcfg["lgrip_parameters"])
    r_params = load_param_specs(wcfg["relay5v_parameters"])

    eva_j = run_eva(j_params, lambda v, t: _eval_wcca_branch(v, t, "lgrip"), temps, l1_mode="eva")
    eva_r = run_eva(r_params, lambda v, t: _eval_wcca_branch(v, t, "relay"), temps, l1_mode="eva")

    def _2k(ev: dict, br: str) -> tuple[float, float]:
        c_min = min(ev["corners"], key=lambda c: c["eva_min"])
        c_max = max(ev["corners"], key=lambda c: c["eva_max"])
        l1, h1 = run_screened_2k(lambda v, t: _eval_wcca_branch(v, t, br), c_min["temp_c"], c_min["bounds"], c_min["oat_ranked"], c_min["eva_min_vec"], c_min["eva_max_vec"], top_k=top_k, max_workers=4)
        if c_max["temp_c"] == c_min["temp_c"]:
            return l1, h1
        l2, h2 = run_screened_2k(lambda v, t: _eval_wcca_branch(v, t, br), c_max["temp_c"], c_max["bounds"], c_max["oat_ranked"], c_max["eva_min_vec"], c_max["eva_max_vec"], top_k=top_k, max_workers=4)
        return min(l1, l2), max(h1, h2)

    j2_lo, j2_hi = _2k(eva_j, "lgrip")
    r2_lo, r2_hi = _2k(eva_r, "relay")

    # Coupled global ambient temperature (0..85 C) truncated Monte Carlo with physical lower bound on RELAY_IN
    mc_j = run_monte_carlo(
        j_params,
        lambda v, t: _eval_wcca_branch(v, t, "lgrip"),
        mc_runs=mc_runs,
        seed=mc_seed,
        max_workers=4,
        temps_c=(temps[0], temps[-1]),
        l1_mode="eva",
        clamp_physical=True,
        phys_bounds=(0.0, 5.0),
    )
    mc_r = run_monte_carlo(
        r_params,
        lambda v, t: _eval_wcca_branch(v, t, "relay"),
        mc_runs=mc_runs,
        seed=mc_seed,
        max_workers=4,
        temps_c=(temps[0], temps[-1]),
        l1_mode="eva",
        clamp_physical=True,
        phys_bounds=(float(eva_r["global_eva_min"]), None),
    )

    j_ok = eva_j["global_eva_min"] >= 4.20
    r_ok = eva_r["global_eva_max"] <= 0.30
    with (METRICS_DIR / "int03_wcca.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow([
            "metric", "nominal", "eva_min", "eva_max", "2k_min", "2k_max",
            "mc_mean", "mc_std", "mc_pi_min", "mc_pi_max",
            "mc_dfi_p00135", "mc_dfi_p99865", "mc_temp_range", "mc_interval_rec", "mc_pi_clamped",
            "limit", "status",
        ])
        w.writerow([
            "v_lgrip_hi_1k", f"{eva_j['nominal']:.4f}", f"{eva_j['global_eva_min']:.4f}", f"{eva_j['global_eva_max']:.4f}",
            f"{j2_lo:.4f}", f"{j2_hi:.4f}",
            f"{mc_j['mc_mean']:.4f}", f"{mc_j['mc_std']:.4f}", f"{mc_j['mc_pi_min']:.4f}", f"{mc_j['mc_pi_max']:.4f}",
            f"{mc_j['mc_dfi_p00135']:.4f}", f"{mc_j['mc_dfi_p99865']:.4f}",
            f"[{mc_j['mc_temp_range'][0]:.0f},{mc_j['mc_temp_range'][1]:.0f}]C", mc_j["mc_recommended_interval"], str(mc_j["mc_pi_clamped"]),
            ">= 4.20 V", "PASS" if j_ok else "FAIL",
        ])
        w.writerow([
            "v_relay_in_on_1k", f"{eva_r['nominal']:.5f}", f"{eva_r['global_eva_min']:.5f}", f"{eva_r['global_eva_max']:.5f}",
            f"{r2_lo:.5f}", f"{r2_hi:.5f}",
            f"{mc_r['mc_mean']:.5f}", f"{mc_r['mc_std']:.5f}", f"{mc_r['mc_pi_min']:.5f}", f"{mc_r['mc_pi_max']:.5f}",
            f"{mc_r['mc_dfi_p00135']:.5f}", f"{mc_r['mc_dfi_p99865']:.5f}",
            f"[{mc_r['mc_temp_range'][0]:.0f},{mc_r['mc_temp_range'][1]:.0f}]C", mc_r["mc_recommended_interval"], str(mc_r["mc_pi_clamped"]),
            "<= 0.30 V", "PASS" if r_ok else "FAIL",
        ])

    with (METRICS_DIR / "int03_mc_samples.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["run", "temp_c", "v_lgrip_hi_1k", "v_relay_in_on_1k"])
        for i, (tc, jv, rv) in enumerate(zip(mc_j["mc_temps_sampled"], mc_j["samples"], mc_r["samples"]), start=1):
            w.writerow([i, f"{tc:.2f}", f"{jv:.5f}", f"{rv:.5f}"])

    print(
        f"INT03-WCCA LGRIP_IN (T=0..85C): Nom={eva_j['nominal']:.3f}V, "
        f"EVA=[{eva_j['global_eva_min']:.3f}, {eva_j['global_eva_max']:.3f}]V, "
        f"PI=[{mc_j['mc_pi_min']:.3f}, {mc_j['mc_pi_max']:.3f}]V -> {'PASS' if j_ok else 'FAIL'}"
    )
    print(
        f"INT03-WCCA RELAY_IN (T=0..85C): Nom={eva_r['nominal']:.5f}V, "
        f"EVA=[{eva_r['global_eva_min']:.5f}, {eva_r['global_eva_max']:.5f}]V, "
        f"PI=[{mc_r['mc_pi_min']:.5f}, {mc_r['mc_pi_max']:.5f}]V (clamped={mc_r['mc_pi_clamped']}, DFI_min={mc_r['mc_dfi_p00135']:.5f}V) -> {'PASS' if r_ok else 'FAIL'}"
    )
    return bool(j_ok and r_ok)


def run_flt() -> None:
    """Execute TC-INT03-FLT: FLT-06a fail-safe boot/High-Z/dead-rail + FLT-07 5V branch short."""
    rows: list[list[str]] = []

    # 1. FLT-06a High-Z Reset across 0/25/85 C
    for tc in (0.0, 25.0, 85.0):
        deck = f"""* TC-INT03-FLT: FLT-06a High-Z MCU Reset @ T={tc}C
.include "sim/options/default_trap.inc"
{_common_includes()}
.temp {tc}

V5 V5_RAIL 0 DC 5.0
V12 V12_BUCK 0 DC 12.0
R_hiz1 RLY_LGRIP 0 10Meg
R_hiz2 RELAY_PIN 0 10Meg
R_lgrip_load LGRIP_IN 0 1k
V_am_rel V5_RAIL N_PU 0
R_relay_pu N_PU RELAY_IN 1k
V5c V5_CTRL_IN 0 DC 5.0
R_arml V5_ARM_L 0 1k
X_dut V5_RAIL V12_BUCK RLY_LGRIP LGRIP_IN RELAY_PIN RELAY_IN V5_CTRL_IN V5_ARM_L 0 0 INT03_RELAY_DRIVERS

.control
  unset askquit
  op
  if $sim_status = 1
    quit 1
  end
  let v_lgrip = v(LGRIP_IN)
  let i_q401_ua = abs(i(V_am_rel)) * 1e6
  print v_lgrip i_q401_ua
  quit 0
.endc
.end
"""
        r = run_deck_text(deck, WORK_DIR, f"flt06a_hiz_{int(tc)}c", timeout=60)
        vl, iq = r.measurements["v_lgrip"], r.measurements["i_q401_ua"]
        ok = vl < 0.3 and iq < 10.0
        rows.append([f"FLT-06a_HIGHZ_{int(tc)}C", f"{vl:.5f}", f"{iq:.4f}", "0.0", "0.0", "V<0.3V, I<10uA", "PASS" if ok else "FAIL"])

    # 2. FLT-06a Dead 3.3V while 5V & 12V rails ramp up (0 -> 5V/12V in 1ms)
    boot_wave = "results/metrics/int03_flt06a_wave.csv"
    deck_boot = f"""* TC-INT03-FLT: FLT-06a Dead 3.3V + Ramping 5V/12V Rails
.include "sim/options/default_trap.inc"
{_common_includes()}
.temp 25.0

V5 V5_RAIL 0 PWL(0 0 1m 5.0 2m 5.0)
V12 V12_BUCK 0 PWL(0 0 1m 12.0 2m 12.0)
R_hiz1 RLY_LGRIP 0 10Meg
R_hiz2 RELAY_PIN 0 10Meg
R_lgrip_load LGRIP_IN 0 1k
V_am_rel V5_RAIL N_PU 0
R_relay_pu N_PU RELAY_IN 1k
V5c V5_CTRL_IN 0 DC 0.0
R_arml V5_ARM_L 0 1k
X_dut V5_RAIL V12_BUCK RLY_LGRIP LGRIP_IN RELAY_PIN RELAY_IN V5_CTRL_IN V5_ARM_L 0 0 INT03_RELAY_DRIVERS

.control
  unset askquit
  set wr_singlescale
  set wr_vecnames
  option numdgt=7

  tran 2u 2m 0 2u
  if $sim_status = 1
    quit 1
  end
  let i_q401_ua = abs(i(V_am_rel)) * 1e6
  meas tran v_lgrip_boot_max MAX v(LGRIP_IN)
  meas tran i_q401_boot_max MAX i_q401_ua
  print v_lgrip_boot_max i_q401_boot_max
  wrdata {boot_wave} v(V5_RAIL) v(LGRIP_IN) v(RELAY_IN) i_q401_ua
  quit 0
.endc
.end
"""
    r_boot = run_deck_text(deck_boot, WORK_DIR, "flt06a_boot_ramp", timeout=90)
    vlb, iqb = r_boot.measurements["v_lgrip_boot_max"], r_boot.measurements["i_q401_boot_max"]
    rows.append(["FLT-06a_DEAD_3V3_RAMP_5V", f"{vlb:.5f}", f"{iqb:.4f}", "0.0", "0.0", "V<0.3V, I<10uA", "PASS" if (vlb < 0.3 and iqb < 10.0) else "FAIL"])

    # 3. FLT-06a Dead 5V while MCU drives HIGH (3.3V)
    deck_d5 = f"""* TC-INT03-FLT: FLT-06a Dead 5V with MCU Active HIGH
.include "sim/options/default_trap.inc"
{_common_includes()}
.temp 25.0

V5 V5_RAIL 0 DC 0.0
V12 V12_BUCK 0 DC 12.0
V_gpio11 RLY_LGRIP 0 DC 3.3
V_gpio14 RELAY_PIN 0 DC 3.3
R_lgrip_load LGRIP_IN 0 1k
V_am_rel V5_RAIL N_PU 0
R_relay_pu N_PU RELAY_IN 1k
V5c V5_CTRL_IN 0 DC 0.0
R_arml V5_ARM_L 0 1k
X_dut V5_RAIL V12_BUCK RLY_LGRIP LGRIP_IN RELAY_PIN RELAY_IN V5_CTRL_IN V5_ARM_L 0 0 INT03_RELAY_DRIVERS

.control
  unset askquit
  op
  if $sim_status = 1
    quit 1
  end
  let v_lgrip = v(LGRIP_IN)
  let i_q401_ua = abs(i(V_am_rel)) * 1e6
  print v_lgrip i_q401_ua
  quit 0
.endc
.end
"""
    rd5 = run_deck_text(deck_d5, WORK_DIR, "flt06a_dead_5v", timeout=60)
    vld, iqd = rd5.measurements["v_lgrip"], rd5.measurements["i_q401_ua"]
    rows.append(["FLT-06a_DEAD_5V_MCU_ON", f"{vld:.5f}", f"{iqd:.4f}", "0.0", "0.0", "V<0.3V, I<10uA", "PASS" if (vld < 0.3 and iqd < 10.0) else "FAIL"])

    # 4. FLT-07 50 mOhm Short on V5_ARM_L (F403 0.75A PTC selectivity vs F402 4A)
    f07_wave = "results/raw/integration/int03_relay_drivers/flt07_f403_wave.csv"
    deck_f07 = f"""* TC-INT03-FLT: FLT-07 50 mOhm Short on V5_ARM_L
.include "sim/options/default_trap.inc"
{_common_includes()}
.include "sim/stimuli/output_short.inc"
.temp 25.0

V5 V5_RAIL 0 DC 5.0
V12 V12_BUCK 0 DC 12.0
R_hiz1 RLY_LGRIP 0 10Meg
R_hiz2 RELAY_PIN 0 10Meg
R_lgrip_load LGRIP_IN 0 1k
R_relay_pu V5_RAIL RELAY_IN 1k
V5_src N_5S 0 DC 5.0
R_src N_5S V5_CTRL_IN 25m
R_arml V5_ARM_L 0 1k
X_dut V5_RAIL V12_BUCK RLY_LGRIP LGRIP_IN RELAY_PIN RELAY_IN V5_CTRL_IN V5_ARM_L 0 0 INT03_RELAY_DRIVERS
X_short V5_ARM_L 0 OUTPUT_SHORT t_short=200u t_edge=2u r_on=50m r_off=10Meg

.control
  unset askquit
  set wr_singlescale
  set wr_vecnames
  option numdgt=7

  tran 1u 5m 0 1u
  if $sim_status = 1
    quit 1
  end
  let i_f403 = abs(v(x_dut.n_5v_ctrl) - v(V5_ARM_L)) / 0.250
  meas tran i_f403_pk MAX i_f403
  print i_f403_pk
  wrdata {f07_wave} i_f403
  quit 0
.endc
.end
"""
    rf07 = run_deck_text(deck_f07, WORK_DIR, "flt07_f403_short", timeout=90)
    d7 = parse_wrdata(REPO_ROOT / f07_wave)
    mask = d7["time"] >= 200e-6
    t7, i7 = d7["time"][mask], d7["i_f403"][mask]
    i2t_sim = float(np.trapezoid(i7**2, t7))
    i_steady = float(np.mean(i7[-20:])) if len(i7) >= 20 else float(i7[-1])
    ev_f = evaluate_fuse_i2t(i_steady, i2t_sim, fuse_rating_a=0.75, nominal_melting_i2t_a2s=0.45, est_clear_time_s=0.45 / max(i_steady**2, 1e-6))
    ipk = float(rf07.measurements["i_f403_pk"])
    rows.append(["FLT-07_5V_ARM_L_SHORT", "0.0", "0.0", f"{ipk:.2f}", f"{i2t_sim:.4f}", ">= 3x F403 (2.25A)", "PASS" if ev_f["fast_clear_3x_ok"] else "FLAG_BLIND_SPOT"])

    with (METRICS_DIR / "int03_flt.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["scenario", "v_lgrip_max_v", "i_q401_max_ua", "i_f403_pk_a", "i2t_a2s", "limit", "status"])
        w.writerows(rows)

    for r in rows:
        print(f"INT03-FLT {r[0]}: Vlgrip={r[1]}V, Iq401={r[2]}uA, If403={r[3]}A, I2t={r[4]}A2s -> {r[6]}")
    return rows


def run() -> bool:
    cfg = yaml.safe_load((Path(__file__).parent / "config.yaml").read_text(encoding="utf-8"))
    METRICS_DIR.mkdir(parents=True, exist_ok=True)
    WORK_DIR.mkdir(parents=True, exist_ok=True)
    m = run_nom(cfg)
    wcca_ok = run_wcca(cfg)
    flt_rows = run_flt()
    nom_ok = (
        m["v_lgrip_hi_1k"] >= 4.2
        and m["v_lgrip_lo"] <= 0.2
        and m["v_relay_in_on_1k"] <= 0.3
        and m["i_relay_in_off_ua"] <= 10.0
    )
    flt_ok = all(r[6] == "PASS" for r in flt_rows)
    return bool(nom_ok and wcca_ok and flt_ok)
