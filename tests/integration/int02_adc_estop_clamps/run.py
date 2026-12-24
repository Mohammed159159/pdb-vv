"""Integration V&V runner for CIR-INT02 (int02_adc_estop_clamps: NOM, WCCA, FLT-03/04/09/ADC_V19)."""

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
from sim.engines.monte_carlo import run_monte_carlo, run_screened_2k
from sim.engines.ngspice_runner import REPO_ROOT, run_deck_text
from sim.engines.schema import derated_resistor_power, load_tolerances
from sim.engines.sensitivity import load_param_specs

WORK_DIR = REPO_ROOT / "results" / "raw" / "integration" / "int02_adc_estop_clamps"
METRICS_DIR = REPO_ROOT / "results" / "metrics"

_COUNTER = itertools.count(1)
_LOCK = threading.Lock()


def _next_stem(prefix: str) -> str:
    with _LOCK:
        return f"{prefix}_{next(_COUNTER):04d}"


def _common_includes() -> str:
    return """.include "models/vendor/BAT54S.lib"
.include "models/vendor/LED_GREEN.lib"
.include "models/wrappers/zener_tol.sub"
.include "models/wrappers/ntc_tol.sub"
.include "sim/stimuli/adc_pin_esd.inc"
.include "sim/dut/int02_adc_estop_clamps.sub\""""


def _esd_terminations() -> str:
    """Terminate every single sense port into ADC_PIN_ESD via 0V sense ammeters."""
    ports = [
        ("BUS_VOLTAGE", "bus"),
        ("ESTOP_OK", "estop"),
        ("ADC_V19", "adcv19"),
        ("ADC_V5", "adcv5"),
        ("ACT_I", "acti"),
        ("V12_I", "v12i"),
        ("V19_I", "v19i"),
        ("V5_I", "v5i"),
        ("NTC_48V", "ntc"),
        ("ON_OFF_BTN", "btn"),
    ]
    lines = []
    for pnode, tag in ports:
        lines.append(f"V_esd_{tag} {pnode} PIN_{tag} 0")
        lines.append(f"X_esd_{tag} PIN_{tag} V3V3_RAIL 0 ADC_PIN_ESD")
    return "\n".join(lines)


def _param_overrides(vec: dict[str, float]) -> str:
    if not vec:
        return ""
    return " ".join(f"{k}={v:.8g}" for k, v in vec.items())


def _eval_wcca_node(vec: dict[str, float], temp_c: float, metric: str) -> float:
    stem = _next_stem(f"wcca_{metric}")
    p_str = _param_overrides(vec)
    node_map = {
        "bus_v": "v(BUS_VOLTAGE)",
        "estop": "v(ESTOP_OK)",
        "adcv19": "v(ADC_V19)",
        "act_i": "v(ACT_I)",
        "v12_i": "v(V12_I)",
        "adcv5": "v(ADC_V5)",
    }
    v_expr = node_map[metric]
    deck = f"""* WCCA DC Divider Output ({metric}) @ T={temp_c}C
.include "sim/options/default_trap.inc"
{_common_includes()}
.temp {temp_c}

V48_s V48_ACT 0 DC 54.6
V19_s V19_BUS 0 DC 19.0
Vestop_s ESTOP_LOOP 0 DC 12.0
V5_s V5_RAIL 0 DC 5.0
V33_s V3V3_RAIL 0 DC 3.3
Vi48 VSNS_48I 0 DC 2.5
Vi12 VSNS_12I 0 DC 2.5
Vi19 VSNS_19I 0 DC 2.5
Vi5  VSNS_5I  0 DC 2.5
R_btn BTN_IN 0 1G

X_dut V48_ACT V19_BUS ESTOP_LOOP V5_RAIL V3V3_RAIL VSNS_48I VSNS_12I VSNS_19I VSNS_5I BTN_IN BUS_VOLTAGE ESTOP_OK ADC_V19 ADC_V5 ACT_I V12_I V19_I V5_I NTC_48V ON_OFF_BTN 0 0 INT02_ADC_ESTOP_CLAMPS {p_str}
{_esd_terminations()}

.control
  unset askquit
  option numdgt=7
  op
  if $sim_status = 1
    quit 1
  end
  let v_out = {v_expr}
  print v_out
  quit 0
.endc
.end
"""
    res = run_deck_text(deck, WORK_DIR, stem, timeout=60)
    return float(res.measurements["v_out"])


def _eval_wcca_all_three(
    v_bus: dict[str, float], v_estop: dict[str, float], v_adcv19: dict[str, float], temp_c: float
) -> tuple[float, float, float]:
    merged = {**v_bus, **v_estop, **v_adcv19}
    stem = _next_stem("mc_all3")
    p_str = _param_overrides(merged)
    deck = f"""* MC Combined CIR-INT02 DC Sense @ T={temp_c}C
.include "sim/options/default_trap.inc"
{_common_includes()}
.temp {temp_c}

V48_s V48_ACT 0 DC 54.6
V19_s V19_BUS 0 DC 19.0
Vestop_s ESTOP_LOOP 0 DC 12.0
V5_s V5_RAIL 0 DC 5.0
V33_s V3V3_RAIL 0 DC 3.3
Vi48 VSNS_48I 0 DC 2.5
Vi12 VSNS_12I 0 DC 2.5
Vi19 VSNS_19I 0 DC 2.5
Vi5  VSNS_5I  0 DC 2.5
R_btn BTN_IN 0 1G

X_dut V48_ACT V19_BUS ESTOP_LOOP V5_RAIL V3V3_RAIL VSNS_48I VSNS_12I VSNS_19I VSNS_5I BTN_IN BUS_VOLTAGE ESTOP_OK ADC_V19 ADC_V5 ACT_I V12_I V19_I V5_I NTC_48V ON_OFF_BTN 0 0 INT02_ADC_ESTOP_CLAMPS {p_str}
{_esd_terminations()}

.control
  unset askquit
  option numdgt=7
  op
  if $sim_status = 1
    quit 1
  end
  let o_bus = v(BUS_VOLTAGE)
  let o_estop = v(ESTOP_OK)
  let o_adcv19 = v(ADC_V19)
  print o_bus o_estop o_adcv19
  quit 0
.endc
.end
"""
    res = run_deck_text(deck, WORK_DIR, stem, timeout=60)
    m = res.measurements
    return float(m["o_bus"]), float(m["o_estop"]), float(m["o_adcv19"])


def run_nom(cfg: dict) -> dict[str, float]:
    """Execute TC-INT02-NOM (.op @ 25C & 85C + button press + .ac anti-aliasing Bode cutoffs)."""
    bode_rel = "results/metrics/int02_bode_wave.csv"
    deck_25 = f"""* TC-INT02-NOM: 25C Operating Point, Gains, R111 Power & AC Cutoffs
.include "sim/options/default_trap.inc"
{_common_includes()}
.temp 25.0

V48_s V48_ACT 0 DC 54.6 AC 1
V19_s V19_BUS 0 DC 19.0 AC 1
Vestop_s ESTOP_LOOP 0 DC 12.0 AC 1
V5_s V5_RAIL 0 DC 5.0 AC 1
V33_s V3V3_RAIL 0 DC 3.3
Vi48 VSNS_48I 0 DC 2.5 AC 1
Vi12 VSNS_12I 0 DC 2.5 AC 1
Vi19 VSNS_19I 0 DC 2.5 AC 1
Vi5  VSNS_5I  0 DC 2.5 AC 1
R_btn BTN_IN 0 1G

X_dut V48_ACT V19_BUS ESTOP_LOOP V5_RAIL V3V3_RAIL VSNS_48I VSNS_12I VSNS_19I VSNS_5I BTN_IN BUS_VOLTAGE ESTOP_OK ADC_V19 ADC_V5 ACT_I V12_I V19_I V5_I NTC_48V ON_OFF_BTN 0 0 INT02_ADC_ESTOP_CLAMPS
{_esd_terminations()}

.control
  unset askquit
  set wr_singlescale
  set wr_vecnames
  option numdgt=7

  op
  if $sim_status = 1
    quit 1
  end
  let gain_bus_v = v(BUS_VOLTAGE) / 54.6
  let gain_act_i = v(ACT_I) / 2.5
  let gain_v12_i = v(V12_I) / 2.5
  let gain_v19_i = v(V19_I) / 2.5
  let gain_v5_i  = v(V5_I) / 2.5
  let gain_adcv19 = v(ADC_V19) / 19.0
  let gain_adcv5  = v(ADC_V5) / 5.0
  let gain_estop_ok = v(ESTOP_OK) / 12.0
  let v_ntc_25c = v(NTC_48V)
  let v_btn_rel = v(ON_OFF_BTN)
  let p_r111_54v6 = ((v(V48_ACT) - v(x_dut.net__led101_a_)) * (v(V48_ACT) - v(x_dut.net__led101_a_))) / 33000
  print gain_bus_v gain_act_i gain_v12_i gain_v19_i gain_v5_i gain_adcv19 gain_adcv5 gain_estop_ok v_ntc_25c v_btn_rel p_r111_54v6

  alter R_btn = 1m
  op
  if $sim_status = 1
    quit 1
  end
  let v_btn_pressed = v(ON_OFF_BTN)
  print v_btn_pressed
  alter R_btn = 1G

  ac dec 60 1 100k
  if $sim_status = 1
    quit 1
  end
  let n_bus   = db(v(BUS_VOLTAGE)) - db(v(BUS_VOLTAGE))[0]
  let n_acti  = db(v(ACT_I)) - db(v(ACT_I))[0]
  let n_v12i  = db(v(V12_I)) - db(v(V12_I))[0]
  let n_v19i  = db(v(V19_I)) - db(v(V19_I))[0]
  let n_v5i   = db(v(V5_I)) - db(v(V5_I))[0]
  let n_adc19 = db(v(ADC_V19)) - db(v(ADC_V19))[0]
  let n_adc5  = db(v(ADC_V5)) - db(v(ADC_V5))[0]
  let n_estop = db(v(ESTOP_OK)) - db(v(ESTOP_OK))[0]

  meas ac fc_bus_v FIND frequency WHEN n_bus=-3.0 FALL=1
  meas ac fc_act_i FIND frequency WHEN n_acti=-3.0 FALL=1
  meas ac fc_v12_i FIND frequency WHEN n_v12i=-3.0 FALL=1
  meas ac fc_v19_i FIND frequency WHEN n_v19i=-3.0 FALL=1
  meas ac fc_v5_i  FIND frequency WHEN n_v5i=-3.0 FALL=1
  meas ac fc_adcv19 FIND frequency WHEN n_adc19=-3.0 FALL=1
  meas ac fc_adcv5  FIND frequency WHEN n_adc5=-3.0 FALL=1
  meas ac fc_estop_ok FIND frequency WHEN n_estop=-3.0 FALL=1
  print fc_bus_v fc_act_i fc_v12_i fc_v19_i fc_v5_i fc_adcv19 fc_adcv5 fc_estop_ok
  wrdata {bode_rel} n_bus n_acti n_v12i n_adc19 n_estop
  quit 0
.endc
.end
"""
    res25 = run_deck_text(deck_25, WORK_DIR, "int02_nom_25c", timeout=90)
    m = dict(res25.measurements)

    # Hot NTC check at 85 C
    deck_85 = f"""* TC-INT02-NOM: 85C NTC Voltage Check
.include "sim/options/default_trap.inc"
{_common_includes()}
.temp 85.0

V48_s V48_ACT 0 DC 54.6
V19_s V19_BUS 0 DC 19.0
Vestop_s ESTOP_LOOP 0 DC 12.0
V5_s V5_RAIL 0 DC 5.0
V33_s V3V3_RAIL 0 DC 3.3
Vi48 VSNS_48I 0 DC 2.5
Vi12 VSNS_12I 0 DC 2.5
Vi19 VSNS_19I 0 DC 2.5
Vi5  VSNS_5I  0 DC 2.5
R_btn BTN_IN 0 1G

X_dut V48_ACT V19_BUS ESTOP_LOOP V5_RAIL V3V3_RAIL VSNS_48I VSNS_12I VSNS_19I VSNS_5I BTN_IN BUS_VOLTAGE ESTOP_OK ADC_V19 ADC_V5 ACT_I V12_I V19_I V5_I NTC_48V ON_OFF_BTN 0 0 INT02_ADC_ESTOP_CLAMPS
{_esd_terminations()}

.control
  unset askquit
  op
  if $sim_status = 1
    quit 1
  end
  let v_ntc_85c = v(NTC_48V)
  print v_ntc_85c
  quit 0
.endc
.end
"""
    res85 = run_deck_text(deck_85, WORK_DIR, "int02_nom_85c", timeout=60)
    m["v_ntc_85c"] = res85.measurements["v_ntc_85c"]

    an = cfg["analytical"]
    gain_keys = [
        ("gain_bus_v", "<= 2.0%", 2.0),
        ("gain_act_i", "<= 2.0%", 2.0),
        ("gain_v12_i", "<= 2.0%", 2.0),
        ("gain_v19_i", "<= 2.0%", 2.0),
        ("gain_v5_i", "<= 2.0%", 2.0),
        ("gain_adcv19", "<= 2.0%", 2.0),
        ("gain_adcv5", "<= 2.0%", 2.0),
        ("gain_estop_ok", "<= 3.0%", 3.0),
        ("v_ntc_25c", "<= 2.0%", 2.0),
        ("v_ntc_85c", "<= 5.0%", 5.0),
    ]
    fc_keys = [
        ("fc_bus_v", "<= 5.0%", 5.0),
        ("fc_act_i", "<= 5.0%", 5.0),
        ("fc_v12_i", "<= 5.0%", 5.0),
        ("fc_v19_i", "<= 5.0%", 5.0),
        ("fc_v5_i", "<= 5.0%", 5.0),
        ("fc_adcv19", "<= 5.0%", 5.0),
        ("fc_adcv5", "<= 5.0%", 5.0),
        ("fc_estop_ok", "<= 5.0%", 5.0),
    ]

    rows = []
    for k, lim_str, tol_pct in gain_keys + fc_keys:
        a = float(an[k])
        s = float(m[k])
        err = abs(s - a) / a * 100.0
        rows.append([k, f"{a:.6g}", f"{s:.6g}", f"{err:.3f}%", lim_str, "PASS" if err <= tol_pct else "FAIL"])

    rows.append(["v_btn_rel", "3.300", f"{m['v_btn_rel']:.4f}", f"{abs(m['v_btn_rel']-3.3)/3.3*100:.2f}%", ">= 3.0 V", "PASS" if m["v_btn_rel"] >= 3.0 else "FAIL"])
    rows.append(["v_btn_pressed", "0.300", f"{m['v_btn_pressed']:.4f}", f"{abs(m['v_btn_pressed']-0.3)/0.3*100:.2f}%", "<= 0.4 V", "PASS" if m["v_btn_pressed"] <= 0.4 else "FAIL"])
    p_r111 = float(m["p_r111_54v6"])
    p_err = abs(p_r111 - an["p_r111_54v6"]) / an["p_r111_54v6"] * 100.0
    rows.append(["p_r111_54v6", f"{an['p_r111_54v6']:.4f}", f"{p_r111:.4f}", f"{p_err:.2f}%", "<= 0.125 W (50% 1206)", "FAIL_DERATING" if p_r111 > 0.125 else "PASS"])

    METRICS_DIR.mkdir(parents=True, exist_ok=True)
    with (METRICS_DIR / "int02_nom.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["metric", "analytical", "spice", "pct_diff", "limit", "status"])
        w.writerows(rows)

    print(
        f"INT02-NOM: G_bus={m['gain_bus_v']:.5f} (fc={m['fc_bus_v']:.1f}Hz), "
        f"G_estop={m['gain_estop_ok']:.5f} (fc={m['fc_estop_ok']:.1f}Hz), "
        f"NTC(25/85)={m['v_ntc_25c']:.3f}/{m['v_ntc_85c']:.3f}V, P_R111={p_r111:.4f}W"
    )
    return m


def run_wcca(cfg: dict) -> bool:
    """Execute 3-step WCCA on BUS_VOLTAGE, ESTOP_OK, ADC_V19, ACT_I, 12V_I, and ADC_V5."""
    wcfg = cfg["wcca"]
    temps = [float(t) for t in wcfg["temperatures_c"]]
    mc_runs = int(wcfg["mc_runs"])
    mc_seed = int(wcfg["mc_seed"])
    top_k = int(wcfg["top_k"])

    specs_map = {
        "bus_v": ("v_bus_v_54v6", load_param_specs(wcfg["bus_v_parameters"]), "<= 2.66 V", lambda lo, hi: hi <= 2.66),
        "estop": ("v_estop_ok_12v", load_param_specs(wcfg["estop_parameters"]), "[2.65, 2.95] V", lambda lo, hi: lo >= 2.65 and hi <= 2.95),
        "adcv19": ("v_adcv19_19v", load_param_specs(wcfg["adcv19_parameters"]), "[1.99, 2.08] V", lambda lo, hi: lo >= 1.99 and hi <= 2.08),
        "act_i": ("v_act_i_2v5", load_param_specs(wcfg["act_i_parameters"]), "[1.20, 1.30] V", lambda lo, hi: lo >= 1.20 and hi <= 1.30),
        "v12_i": ("v_12i_2v5", load_param_specs(wcfg["v12_i_parameters"]), "[1.60, 1.73] V", lambda lo, hi: lo >= 1.60 and hi <= 1.73),
        "adcv5": ("v_adcv5_5v", load_param_specs(wcfg["adcv5_parameters"]), "[2.42, 2.58] V", lambda lo, hi: lo >= 2.42 and hi <= 2.58),
    }

    eva_results: dict[str, dict] = {}
    k2_results: dict[str, tuple[float, float]] = {}
    mc_results: dict[str, dict] = {}
    for key, (_, pspecs, _, _) in specs_map.items():
        ev = run_eva(pspecs, lambda v, t, m=key: _eval_wcca_node(v, t, m), temps, l1_mode="eva")
        eva_results[key] = ev
        c_min = min(ev["corners"], key=lambda c: c["eva_min"])
        c_max = max(ev["corners"], key=lambda c: c["eva_max"])
        lo1, hi1 = run_screened_2k(
            lambda v, t, m=key: _eval_wcca_node(v, t, m),
            c_min["temp_c"],
            c_min["bounds"],
            c_min["oat_ranked"],
            c_min["eva_min_vec"],
            c_min["eva_max_vec"],
            top_k=top_k,
            max_workers=4,
        )
        if c_max["temp_c"] == c_min["temp_c"]:
            k2_results[key] = (lo1, hi1)
        else:
            lo2, hi2 = run_screened_2k(
                lambda v, t, m=key: _eval_wcca_node(v, t, m),
                c_max["temp_c"],
                c_max["bounds"],
                c_max["oat_ranked"],
                c_max["eva_min_vec"],
                c_max["eva_max_vec"],
                top_k=top_k,
                max_workers=4,
            )
            k2_results[key] = (min(lo1, lo2), max(hi1, hi2))

        mc_results[key] = run_monte_carlo(
            pspecs,
            lambda v, t, m=key: _eval_wcca_node(v, t, m),
            mc_runs=mc_runs,
            seed=mc_seed,
            max_workers=4,
            temps_c=(temps[0], temps[-1]),
            l1_mode="eva",
            clamp_physical=True,
            phys_bounds=(0.0, None),
        )

    wcca_rows = []
    all_ok = True
    for key, (metric_name, _, lim_str, check_fn) in specs_map.items():
        mc = mc_results[key]
        ev = eva_results[key]
        k2_lo, k2_hi = k2_results[key]
        ok = check_fn(ev["global_eva_min"], ev["global_eva_max"])
        if not ok:
            all_ok = False
        status = "PASS" if ok else "FLAG"
        wcca_rows.append([
            metric_name, f"{ev['nominal']:.5f}", f"{ev['global_eva_min']:.5f}", f"{ev['global_eva_max']:.5f}",
            f"{k2_lo:.5f}", f"{k2_hi:.5f}",
            f"{mc['mc_mean']:.5f}", f"{mc['mc_std']:.5f}",
            f"{mc['mc_pi_min']:.5f}", f"{mc['mc_pi_max']:.5f}",
            f"{mc['mc_dfi_p00135']:.5f}", f"{mc['mc_dfi_p99865']:.5f}",
            f"[{mc['mc_temp_range'][0]:.0f},{mc['mc_temp_range'][1]:.0f}]C",
            lim_str, status,
        ])
        print(
            f"INT02-WCCA {metric_name} (T=0..85C): Nom={ev['nominal']:.4f}V, "
            f"EVA=[{ev['global_eva_min']:.4f}, {ev['global_eva_max']:.4f}]V, "
            f"PI=[{mc['mc_pi_min']:.4f}, {mc['mc_pi_max']:.4f}]V -> {status}"
        )

    with (METRICS_DIR / "int02_wcca.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow([
            "metric", "nominal", "eva_min", "eva_max", "2k_min", "2k_max",
            "mc_mean", "mc_std", "mc_pi_min", "mc_pi_max",
            "mc_dfi_p00135", "mc_dfi_p99865", "mc_temp_range", "limit", "status",
        ])
        w.writerows(wcca_rows)

    with (METRICS_DIR / "int02_mc_samples.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["run", "temp_c", "v_bus_v_54v6", "v_estop_ok_12v", "v_adcv19_19v", "v_act_i_2v5", "v_12i_2v5", "v_adcv5_5v"])
        for i in range(mc_runs):
            w.writerow([
                i + 1,
                f"{mc_results['bus_v']['mc_temps_sampled'][i]:.2f}",
                f"{mc_results['bus_v']['samples'][i]:.5f}",
                f"{mc_results['estop']['samples'][i]:.5f}",
                f"{mc_results['adcv19']['samples'][i]:.5f}",
                f"{mc_results['act_i']['samples'][i]:.5f}",
                f"{mc_results['v12_i']['samples'][i]:.5f}",
                f"{mc_results['adcv5']['samples'][i]:.5f}",
            ])
    return all_ok


def run_flt() -> None:
    """Execute TC-INT02-FLT (FLT-04 surge, FLT-03 unclamped + BAT54S fix, FLT-09 open ground, ADC_V19)."""
    rows: list[list[str]] = []

    # 1. FLT-04: 94V 48V Surge into BUS_VOLTAGE (D104 BAT54S + ADC_PIN_ESD)
    flt_wave_rel = "results/metrics/int02_flt_wave.csv"
    deck_f04 = f"""* TC-INT02-FLT: FLT-04 94V Surge into BUS_VOLTAGE (BAT54S + ADC_PIN_ESD)
.include "sim/options/default_trap.inc"
{_common_includes()}
.temp 25.0

V48_s V48_ACT 0 PWL(0 54.6 50u 54.6 51u 94.0 1m 94.0)
V19_s V19_BUS 0 DC 19.0
Vestop_s ESTOP_LOOP 0 DC 12.0
V5_s V5_RAIL 0 DC 5.0
V33_s V3V3_RAIL 0 DC 3.3
Vi48 VSNS_48I 0 DC 2.5
Vi12 VSNS_12I 0 DC 2.5
Vi19 VSNS_19I 0 DC 2.5
Vi5  VSNS_5I  0 DC 2.5
R_btn BTN_IN 0 1G

X_dut V48_ACT V19_BUS ESTOP_LOOP V5_RAIL V3V3_RAIL VSNS_48I VSNS_12I VSNS_19I VSNS_5I BTN_IN BUS_VOLTAGE ESTOP_OK ADC_V19 ADC_V5 ACT_I V12_I V19_I V5_I NTC_48V ON_OFF_BTN 0 0 INT02_ADC_ESTOP_CLAMPS
{_esd_terminations()}

.control
  unset askquit
  set wr_singlescale
  set wr_vecnames
  option numdgt=7

  tran 1u 1m 0 1u
  if $sim_status = 1
    quit 1
  end
  let i_esd_bus = abs(i(V_esd_bus))
  let v_r109 = abs(v(V48_ACT) - v(BUS_VOLTAGE))
  let p_r109 = (v_r109 * v_r109) / 200000
  meas tran v_pin_pk MAX v(BUS_VOLTAGE)
  meas tran i_esd_pk MAX i_esd_bus
  meas tran v_r109_pk MAX v_r109
  meas tran p_r109_pk MAX p_r109
  print v_pin_pk i_esd_pk v_r109_pk p_r109_pk
  wrdata {flt_wave_rel} v(V48_ACT) v(BUS_VOLTAGE) i_esd_bus
  quit 0
.endc
.end
"""
    r04 = run_deck_text(deck_f04, WORK_DIR, "flt04_surge_94v", timeout=90)
    m04 = r04.measurements
    tols = load_tolerances()
    p_r109_25_lim = derated_resistor_power(0.125, 25.0, tolerances=tols)
    p_r109_85_lim = derated_resistor_power(0.125, 85.0, tolerances=tols)
    p_r109_pk = float(m04["p_r109_pk"])
    r109_ok_25 = p_r109_pk <= p_r109_25_lim
    r109_ok_85 = p_r109_pk <= p_r109_85_lim
    f04_status = (
        "PASS"
        if (m04["v_pin_pk"] <= 3.60 and m04["i_esd_pk"] < 1e-4 and r109_ok_85)
        else (
            "FAIL_R109_85C_DERATING"
            if (m04["v_pin_pk"] <= 3.60 and m04["i_esd_pk"] < 1e-4 and r109_ok_25)
            else "FAIL"
        )
    )
    rows.append([
        "FLT-04_BUS_SURGE_94V", "BUS_VOLTAGE (AIN3)", "4.476", f"{m04['v_pin_pk']:.4f}",
        f"{m04['i_esd_pk']*1e6:.2f}", f"{m04['v_r109_pk']:.3f}", f"{p_r109_pk:.5f}",
        f"<= 3.60 V, P_R109 <= {p_r109_85_lim:.4f}W(85C)/{p_r109_25_lim:.4f}W(25C)",
        f04_status,
    ])

    # 2. Helper for static DC fault scenarios (FLT-03, FLT-09, ADC_V19 cross-check)
    def _dc_fault(
        stem: str,
        scenario: str,
        target_pin: str,
        pin_node: str,
        ammeter: str,
        v_thevenin: float,
        extra_params: str = "",
        v19: float = 19.0,
        vestop: float = 12.0,
        vi48: float = 2.5,
        vi19: float = 2.5,
        vi12: float = 2.5,
        extra_ckt: str = "",
    ) -> list[str]:
        deck = f"""* TC-INT02-FLT: {scenario}
.include "sim/options/default_trap.inc"
{_common_includes()}
.temp 25.0

V48_s V48_ACT 0 DC 54.6
V19_s V19_BUS 0 DC {v19}
Vestop_s ESTOP_LOOP 0 DC {vestop}
V5_s V5_RAIL 0 DC 5.0
V33_s V3V3_RAIL 0 DC 3.3
Vi48 VSNS_48I 0 DC {vi48}
Vi12 VSNS_12I 0 DC {vi12}
Vi19 VSNS_19I 0 DC {vi19}
Vi5  VSNS_5I  0 DC 2.5
R_btn BTN_IN 0 1G

X_dut V48_ACT V19_BUS ESTOP_LOOP V5_RAIL V3V3_RAIL VSNS_48I VSNS_12I VSNS_19I VSNS_5I BTN_IN BUS_VOLTAGE ESTOP_OK ADC_V19 ADC_V5 ACT_I V12_I V19_I V5_I NTC_48V ON_OFF_BTN 0 0 INT02_ADC_ESTOP_CLAMPS {extra_params}
{extra_ckt}
{_esd_terminations()}

.control
  unset askquit
  option numdgt=7
  op
  if $sim_status = 1
    quit 1
  end
  let v_pin = v({pin_node})
  let i_esd = abs(i({ammeter}))
  print v_pin i_esd
  quit 0
.endc
.end
"""
        r = run_deck_text(deck, WORK_DIR, stem, timeout=60)
        vp = float(r.measurements["v_pin"])
        ie = float(r.measurements["i_esd"])
        status = "PASS" if (vp <= 3.60 and ie < 5e-4) else "FAIL_AMR_EXCEEDED"
        return [
            scenario, target_pin, f"{v_thevenin:.3f}", f"{vp:.4f}",
            f"{ie*1e6:.2f}", "0.0", "0.0", "<= 3.60 V, << 10 mA", status,
        ]

    rows.append(_dc_fault("flt03_21v", "FLT-03_ESTOP_21V", "ESTOP_OK (GPIO15, D202)", "ESTOP_OK", "V_esd_estop", 21.0 * 10.0 / 43.0, vestop=21.0))
    rows.append(_dc_fault("flt03_25v", "FLT-03_ESTOP_25V", "ESTOP_OK (GPIO15, D202)", "ESTOP_OK", "V_esd_estop", 25.0 * 10.0 / 43.0, vestop=25.0))
    rows.append(_dc_fault(
        "flt09_open_2v5", "FLT-09_ACS758_OPEN_2V5", "ACT_I (AIN0, D105)", "ACT_I", "V_esd_acti", 2.5,
        extra_params="r108_scale=1e5", vi48=2.5,
    ))
    rows.append(_dc_fault(
        "flt09_open_4v5", "FLT-09_ACS758_OPEN_4V5", "ACT_I (AIN0, D105)", "ACT_I", "V_esd_acti", 4.5,
        extra_params="r108_scale=1e5", vi48=4.5,
    ))
    rows.append(_dc_fault(
        "flt09_ijet_4v5", "FLT-09_ADC_I_JET_OPEN_4V5", "V19_I (GPIO5, D305)", "V19_I", "V_esd_v19i", 4.5,
        extra_params="r314_scale=1e5", vi19=4.5,
    ))
    rows.append(_dc_fault(
        "flt09_v12i_4v5", "FLT-09_V12_I_OPEN_4V5", "V12_I (GPIO8, D203)", "V12_I", "V_esd_v12i", 4.5,
        extra_params="r206_scale=1e5", vi12=4.5,
    ))
    rows.append(_dc_fault(
        "flt01_adcv19_54v6", "FLT-01_ADCV19_54V6", "ADC_V19 (GPIO6, D304)", "ADC_V19", "V_esd_adcv19", 54.6 * 12.0 / 112.0,
        v19=54.6,
    ))

    with (METRICS_DIR / "int02_flt.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["scenario", "target_pin", "v_thevenin_v", "v_pin_clamped_v", "i_esd_ua", "v_r109_pk_v", "p_r109_pk_w", "limit", "status"])
        w.writerows(rows)

    for r in rows:
        print(f"INT02-FLT {r[0]}: Vth={r[2]}V, Vpin={r[3]}V, Iesd={r[4]}uA, PR109={r[6]}W -> {r[8]}")
    return rows


def run() -> bool:
    cfg = yaml.safe_load((Path(__file__).parent / "config.yaml").read_text(encoding="utf-8"))
    METRICS_DIR.mkdir(parents=True, exist_ok=True)
    WORK_DIR.mkdir(parents=True, exist_ok=True)
    m_nom = run_nom(cfg)
    wcca_ok = run_wcca(cfg)
    flt_rows = run_flt()

    # Execution & Dual-Method agreement gate (<=2% gains, <=3% estop, <=5% cutoffs)
    an = cfg["analytical"]
    nom_ok = True
    for gk in ("gain_bus_v", "gain_act_i", "gain_v12_i", "gain_v19_i", "gain_v5_i", "gain_adcv19", "gain_adcv5"):
        if abs(m_nom[gk] - an[gk]) / an[gk] * 100.0 > 2.0:
            nom_ok = False
    if abs(m_nom["gain_estop_ok"] - an["gain_estop_ok"]) / an["gain_estop_ok"] * 100.0 > 3.0:
        nom_ok = False
    for fk in ("fc_bus_v", "fc_act_i", "fc_v12_i", "fc_v19_i", "fc_v5_i", "fc_adcv19", "fc_adcv5", "fc_estop_ok"):
        if abs(m_nom[fk] - an[fk]) / an[fk] * 100.0 > 5.0:
            nom_ok = False
    if float(m_nom["p_r111_54v6"]) > 0.125:
        nom_ok = False
    flt_ok = all(r[8] == "PASS" for r in flt_rows)
    return bool(nom_ok and wcca_ok and flt_ok)
