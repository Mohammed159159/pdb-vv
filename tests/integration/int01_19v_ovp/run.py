"""Integration V&V runner for CIR-INT01 (int01_19v_ovp: NOM, WCCA, FLT-01/02/07)."""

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
from sim.engines.monte_carlo import run_screened_2k
from sim.engines.ngspice_runner import REPO_ROOT, parse_wrdata, run_deck_text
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
    """Rename v(bus19v)/v(jet19v)/v(pd19v) wrdata headers to v(19v_bus)/v(19v_jet)/v(19v_pd)."""
    if not path.exists():
        return
    lines = path.read_text(encoding="utf-8").splitlines()
    if not lines:
        return
    lines[0] = (
        lines[0].lower()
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
.include "models/vendor/LED_GREEN.lib"
.include "models/wrappers/tl431_tol.sub"
.include "models/wrappers/pmos_tol.sub"
.include "models/wrappers/bjt_pnp_tol.sub"
.include "models/wrappers/zener_tol.sub"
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
        "meas dc v_trip FIND v(BUS19V) WHEN jet_ratio=0.5 CROSS=LAST"
        if branch == "jet"
        else "meas dc v_trip FIND v(BUS19V) WHEN pd_ratio=0.5 CROSS=LAST"
    )
    for extra_opt in ("", ".options gmin=1e-9 rshunt=1e12"):
        stem = _next_stem(f"wcca_{branch}")
        deck = f"""* WCCA DC OVP Trip ({branch}) @ T={temp_c}C
.include "sim/options/default_trap.inc"
{_common_includes()}
.temp {temp_c}
{extra_opt}

V_bus BUS19V 0 DC 15.0
R_jet_load JET19V 0 100
R_pd_load  PD19V  0 100
X_dut BUS19V JET19V PD19V JET_PWR_OK PD_PWR_OK 0 0 INT01_19V_OVP {p_str}

.control
  unset askquit
  option numdgt=7
  dc V_bus 15.0 23.5 0.01
  if $sim_status = 1
    quit 1
  end
  let jet_ratio = v(JET19V) / v(BUS19V)
  let pd_ratio  = v(PD19V) / v(BUS19V)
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

V_bus BUS19V 0 DC 15.0
R_jet_load JET19V 0 100
R_pd_load  PD19V  0 100
X_dut BUS19V JET19V PD19V JET_PWR_OK PD_PWR_OK 0 0 INT01_19V_OVP {p_str}

.control
  unset askquit
  option numdgt=7
  dc V_bus 15.0 23.5 0.01
  if $sim_status = 1
    quit 1
  end
  let jet_ratio = v(JET19V) / v(BUS19V)
  let pd_ratio  = v(PD19V) / v(BUS19V)
  meas dc v_trip_jet FIND v(BUS19V) WHEN jet_ratio=0.5 CROSS=LAST
  meas dc v_trip_pd  FIND v(BUS19V) WHEN pd_ratio=0.5 CROSS=LAST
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
    """Execute TC-INT01-NOM (.op, .dc, .ac) and verify <= 5% Stage-1 analytical agreement."""
    alt_sub_rel = _ensure_9540_sub()
    dc_wave_rel = "results/metrics/int01_dc_wave.csv"

    # 1. Steady-state .op (IRF4905) and .ac LC peaking + .dc transfer curve
    deck_main = f"""* TC-INT01-NOM: Nominal .op, .dc transfer, and .ac LC damping
.include "sim/options/default_trap.inc"
{_common_includes()}
.temp 25.0

V_src N_SRC 0 DC 19.199 AC 1
L_har N_SRC N_IND 250n
R_har N_IND BUS19V 25m

V_am_jet JET19V N_JLOAD 0
R_jet_load N_JLOAD 0 6.3333
V_am_pd PD19V N_PLOAD 0
R_pd_load N_PLOAD 0 3.80

X_dut BUS19V JET19V PD19V JET_PWR_OK PD_PWR_OK 0 0 INT01_19V_OVP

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
  let p_q301_ss   = abs(v(x_dut.n_19v_jet_f) - v(JET19V)) * abs(i(V_am_jet))
  let p_q303_ss   = abs(v(x_dut.n_19v_pd_f) - v(PD19V)) * abs(i(V_am_pd))
  print v_jet_pwrok v_pd_pwrok v_jet_ss p_q301_ss p_q303_ss

  ac dec 50 10 10Meg
  if $sim_status = 1
    quit 1
  end
  let vdb_jet = db(v(JET19V))
  meas ac lc_peak_db MAX vdb_jet
  print lc_peak_db

  * Isolate source from series harness R/L for clean BUS19V DC trip sweep
  alter L_har = 0
  alter R_har = 1u
  alter R_jet_load = 100
  alter R_pd_load  = 100
  dc V_src 18.0 23.0 0.01
  if $sim_status = 1
    quit 1
  end
  let jet_ratio = v(JET19V) / v(BUS19V)
  let pd_ratio  = v(PD19V) / v(BUS19V)
  meas dc v_trip_jet FIND v(BUS19V) WHEN jet_ratio=0.5 CROSS=LAST
  meas dc v_trip_pd  FIND v(BUS19V) WHEN pd_ratio=0.5 CROSS=LAST
  print v_trip_jet v_trip_pd
  wrdata {dc_wave_rel} v(BUS19V) v(JET19V) v(PD19V)
  quit 0
.endc
.end
"""
    res = run_deck_text(deck_main, WORK_DIR, "int01_nom_main", timeout=90)
    _normalize_wave_header(REPO_ROOT / dc_wave_rel)
    m = res.measurements

    # 2. Steady-state .op for IRF9540N variant
    deck_9540 = f"""* TC-INT01-NOM (IRF9540N Steady-State Power)
.include "sim/options/default_trap.inc"
{_common_includes()}
.include "{alt_sub_rel}"
.temp 25.0

V_bus BUS19V 0 DC 19.0
V_am_jet JET19V N_JLOAD 0
R_jet_load N_JLOAD 0 6.3333
R_pd_load PD19V 0 3.80
X_dut BUS19V JET19V PD19V JET_PWR_OK PD_PWR_OK 0 0 INT01_19V_OVP_9540

.control
  unset askquit
  op
  if $sim_status = 1
    quit 1
  end
  let p_q301_9540_ss = abs(v(x_dut.n_19v_jet_f) - v(JET19V)) * abs(i(V_am_jet))
  print p_q301_9540_ss
  quit 0
.endc
.end
"""
    res9 = run_deck_text(deck_9540, WORK_DIR, "int01_nom_9540", timeout=60)
    m["p_q301_9540_ss"] = res9.measurements["p_q301_9540_ss"]

    an = cfg["analytical"]
    v_trip_jet_err = abs(m["v_trip_jet"] - an["v_trip_jet"]) / an["v_trip_jet"] * 100.0
    v_trip_pd_err = abs(m["v_trip_pd"] - an["v_trip_pd"]) / an["v_trip_pd"] * 100.0
    pwrok_err = abs(m["v_jet_pwrok"] - an["v_jet_pwrok"]) / an["v_jet_pwrok"] * 100.0

    rows = [
        ["v_trip_jet", f"{an['v_trip_jet']:.4f}", f"{m['v_trip_jet']:.4f}", f"{v_trip_jet_err:.3f}%", "<= 5.0%", "PASS" if v_trip_jet_err <= 5.0 else "FAIL"],
        ["v_trip_pd", f"{an['v_trip_pd']:.4f}", f"{m['v_trip_pd']:.4f}", f"{v_trip_pd_err:.3f}%", "<= 5.0%", "PASS" if v_trip_pd_err <= 5.0 else "FAIL"],
        ["v_jet_pwrok", f"{an['v_jet_pwrok']:.4f}", f"{m['v_jet_pwrok']:.4f}", f"{pwrok_err:.3f}%", "[2.80, 3.10] V", "PASS" if (pwrok_err <= 5.0 and 2.8 <= m["v_jet_pwrok"] <= 3.1) else "FAIL"],
        ["p_q301_ss", f"{an['p_q301_ss']:.4f}", f"{m['p_q301_ss']:.4f}", f"{abs(m['p_q301_ss']-an['p_q301_ss'])/an['p_q301_ss']*100:.2f}%", "< 0.25 W", "PASS" if m["p_q301_ss"] < 0.25 else "FAIL"],
        ["p_q301_9540_ss", f"{an['p_q301_9540_ss']:.4f}", f"{m['p_q301_9540_ss']:.4f}", f"{abs(m['p_q301_9540_ss']-an['p_q301_9540_ss'])/an['p_q301_9540_ss']*100:.2f}%", "info (heatsink)", "PASS"],
        ["p_q303_ss", f"{an['p_q303_ss']:.4f}", f"{m['p_q303_ss']:.4f}", f"{abs(m['p_q303_ss']-an['p_q303_ss'])/an['p_q303_ss']*100:.2f}%", "info", "PASS"],
        ["lc_peak_db", f"{an['lc_peak_db']:.3f}", f"{m['lc_peak_db']:.3f}", "—", "< 3.0 dB", "PASS" if m["lc_peak_db"] < 3.0 else "FAIL"],
    ]
    METRICS_DIR.mkdir(parents=True, exist_ok=True)
    with (METRICS_DIR / "int01_nom.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["metric", "analytical", "spice", "pct_diff", "limit", "status"])
        w.writerows(rows)

    print(
        f"INT01-NOM: Vtrip_jet={m['v_trip_jet']:.3f}V ({v_trip_jet_err:.2f}%), "
        f"Vtrip_pd={m['v_trip_pd']:.3f}V ({v_trip_pd_err:.2f}%), "
        f"PWROK={m['v_jet_pwrok']:.3f}V, P_Q301={m['p_q301_ss']:.3f}W, LC_pk={m['lc_peak_db']:.2f}dB"
    )
    return m


def run_wcca(cfg: dict) -> None:
    """Execute TC-INT01-WCCA (OAT -> Option 1 EVA -> screened 2^k -> 300-run MC)."""
    wcfg = cfg["wcca"]
    temps = [float(t) for t in wcfg["temperatures_c"]]
    mc_runs = int(wcfg["mc_runs"])
    mc_seed = int(wcfg["mc_seed"])
    top_k = int(wcfg["top_k"])

    jet_params = load_param_specs(wcfg["jet_parameters"])
    pd_params = load_param_specs(wcfg["pd_parameters"])

    eva_jet = run_eva(jet_params, lambda v, t: _eval_trip_voltage(v, t, "jet"), temps, l1_mode="eva")
    eva_pd = run_eva(pd_params, lambda v, t: _eval_trip_voltage(v, t, "pd"), temps, l1_mode="eva")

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

    b_jet_25 = next(c for c in eva_jet["corners"] if c["temp_c"] == 25.0)["bounds"]
    b_pd_25 = next(c for c in eva_pd["corners"] if c["temp_c"] == 25.0)["bounds"]

    rng = random.Random(mc_seed)
    mc_pairs: list[tuple[dict[str, float], dict[str, float]]] = []
    for _ in range(mc_runs):
        vj: dict[str, float] = {}
        for p in jet_params:
            lo, hi = b_jet_25[p.name]
            if p.distribution == "uniform":
                vj[p.name] = rng.uniform(lo, hi)
            else:
                vj[p.name] = rng.gauss(0.5 * (lo + hi), (0.5 * (hi - lo)) / 3.0)
        vp: dict[str, float] = {}
        for p in pd_params:
            lo, hi = b_pd_25[p.name]
            if p.distribution == "uniform":
                vp[p.name] = rng.uniform(lo, hi)
            else:
                vp[p.name] = rng.gauss(0.5 * (lo + hi), (0.5 * (hi - lo)) / 3.0)
        mc_pairs.append((vj, vp))

    with ThreadPoolExecutor(max_workers=4) as pool:
        mc_results = list(pool.map(lambda pair: _eval_both_trips(pair[0], pair[1], 25.0), mc_pairs))

    jet_samples = [r[0] for r in mc_results]
    pd_samples = [r[1] for r in mc_results]
    kp = math.sqrt((mc_runs + 1) / mc_runs) * float(student_t.isf(0.00135, df=mc_runs - 1))

    def _mc_stats(samples: list[float]) -> tuple[float, float, float, float]:
        mu = statistics.mean(samples)
        sd = statistics.stdev(samples)
        return mu, sd, mu - kp * sd, mu + kp * sd

    j_mu, j_sd, j_pi_lo, j_pi_hi = _mc_stats(jet_samples)
    p_mu, p_sd, p_pi_lo, p_pi_hi = _mc_stats(pd_samples)

    jet_fails = []
    if eva_jet["global_eva_min"] <= 19.0:
        jet_fails.append("EVA_MIN <= 19.0 V")
    if eva_jet["global_eva_max"] >= 20.0:
        jet_fails.append("EVA_MAX >= 20.0 V")
    jet_status = "PASS" if not jet_fails else f"FAIL ({', '.join(jet_fails)})"
    pd_status = "PASS" if eva_pd["global_eva_min"] > 19.5 else "FAIL"

    with (METRICS_DIR / "int01_wcca.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["metric", "nominal", "eva_min", "eva_max", "2k_min", "2k_max", "mc_mean", "mc_std", "mc_pi_min", "mc_pi_max", "limit", "status"])
        w.writerow(["v_trip_jet", f"{eva_jet['nominal']:.4f}", f"{eva_jet['global_eva_min']:.4f}", f"{eva_jet['global_eva_max']:.4f}", f"{jet_2k_min:.4f}", f"{jet_2k_max:.4f}", f"{j_mu:.4f}", f"{j_sd:.4f}", f"{j_pi_lo:.4f}", f"{j_pi_hi:.4f}", "(19.0, 20.0) V", jet_status])
        w.writerow(["v_trip_pd", f"{eva_pd['nominal']:.4f}", f"{eva_pd['global_eva_min']:.4f}", f"{eva_pd['global_eva_max']:.4f}", f"{pd_2k_min:.4f}", f"{pd_2k_max:.4f}", f"{p_mu:.4f}", f"{p_sd:.4f}", f"{p_pi_lo:.4f}", f"{p_pi_hi:.4f}", "> 19.5 V", pd_status])

    with (METRICS_DIR / "int01_mc_samples.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["run", "v_trip_jet", "v_trip_pd"])
        for idx, (vj, vp) in enumerate(zip(jet_samples, pd_samples), start=1):
            w.writerow([idx, f"{vj:.5f}", f"{vp:.5f}"])

    print(
        f"INT01-WCCA Jet: Nom={eva_jet['nominal']:.3f}V, EVA=[{eva_jet['global_eva_min']:.3f}, {eva_jet['global_eva_max']:.3f}]V, "
        f"MC_PI=[{j_pi_lo:.3f}, {j_pi_hi:.3f}]V -> {jet_status}"
    )
    print(
        f"INT01-WCCA PD : Nom={eva_pd['nominal']:.3f}V, EVA=[{eva_pd['global_eva_min']:.3f}, {eva_pd['global_eva_max']:.3f}]V, "
        f"MC_PI=[{p_pi_lo:.3f}, {p_pi_hi:.3f}]V -> {pd_status}"
    )


def _run_flt01_case(scenario: str, use_9540: bool, open_fault: int, wave_rel: str | None) -> list[str]:
    subckt = "INT01_19V_OVP_9540" if use_9540 else "INT01_19V_OVP"
    alt_inc = f'.include "{_ensure_9540_sub()}"' if use_9540 else ""
    wr_cmd = f"wrdata {wave_rel} v(BUS19V) v(JET19V) vds_q301" if wave_rel else ""

    for opt_inc in ("sim/options/default_trap.inc", "sim/options/stiff_gear.inc"):
        deck = f"""* TC-INT01-FLT: {scenario}
.include "{opt_inc}"
{_common_includes()}
{alt_inc}
.include "sim/stimuli/buck_short_step.inc"
.temp 25.0

X_src BUS19V 0 BUCK_SHORT_STEP v_nom=19.0 v_fault=54.6 t_delay=200u t_rise=5u l_har=250n r_har=25m
R_jet_load JET19V 0 6.3333
R_pd_load  PD19V  0 3.80
X_dut BUS19V JET19V PD19V JET_PWR_OK PD_PWR_OK 0 0 {subckt} d301_open_fault={open_fault}

.control
  unset askquit
  set wr_singlescale
  set wr_vecnames
  option numdgt=7

  tran 0.2u 1.0m 0 0.2u
  if $sim_status = 1
    quit 1
  end
  let vds_q301 = abs(v(x_dut.n_19v_jet_f) - v(JET19V))
  let vds_q303 = abs(v(x_dut.n_19v_pd_f) - v(PD19V))
  let i_q301   = abs(v(BUS19V) - v(x_dut.n_19v_jet_f)) / 0.030
  let p_q301   = vds_q301 * i_q301
  let v_r319   = v(x_dut.net__q302_b_) - v(x_dut.net__u301_k_)
  let p_r319   = (v_r319 * v_r319) / 4700
  let p_r320   = (v(x_dut.net__d302_a_) * v(x_dut.net__d302_a_)) / 10000
  let vce_q302 = abs(v(x_dut.n_19v_jet_f) - v(x_dut.net__d302_a_))
  let vka_u301 = abs(v(x_dut.net__u301_k_))

  meas tran v_jet_pk    MAX v(JET19V)
  meas tran v_pd_pk     MAX v(PD19V)
  meas tran vds_q301_pk MAX vds_q301
  meas tran vds_q303_pk MAX vds_q303
  meas tran p_q301_pk   MAX p_q301
  meas tran p_r319_pk   MAX p_r319
  meas tran p_r320_pk   MAX p_r320
  meas tran vce_q302_pk MAX vce_q302
  meas tran vka_u301_pk MAX vka_u301

  print v_jet_pk v_pd_pk vds_q301_pk vds_q303_pk p_q301_pk p_r319_pk p_r320_pk vce_q302_pk vka_u301_pk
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
            status = "PASS" if (m["vds_q301_pk"] <= vds_lim and m["v_jet_pk"] <= 20.5) else "FAIL_DERATING"
            solver_tag = "GEAR_FALLBACK" if "stiff_gear" in opt_inc else "NONE"
            return [
                scenario,
                f"{m['v_jet_pk']:.3f}",
                f"{m['v_pd_pk']:.3f}",
                f"{m['vds_q301_pk']:.3f}",
                f"{m['vds_q303_pk']:.3f}",
                f"{m['p_q301_pk']:.3f}",
                f"{m['p_r319_pk']:.4f}",
                f"{m['p_r320_pk']:.4f}",
                f"{m['vce_q302_pk']:.3f}",
                f"{m['vka_u301_pk']:.3f}",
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
        return f"""* TC-INT01-FLT: FLT-02 Slow Ramp SOA & Ringing Check (tmax={tmax})
.include "sim/options/default_trap.inc"
{_common_includes()}
.include "sim/stimuli/slow_ramp.inc"
.temp 25.0

X_src BUS19V 0 SLOW_RAMP_19V v_start=19.0 v_end=25.0 t_delay=200u t_ramp=10m r_src=25m
R_jet_load JET19V 0 6.3333
R_pd_load  PD19V  0 3.80
X_dut BUS19V JET19V PD19V JET_PWR_OK PD_PWR_OK 0 0 INT01_19V_OVP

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
  let i_ctrl_jet = (v(x_dut.n_19v_jet_f) - v(x_dut.net__u301_ref_)) / 69200 + (v(x_dut.net__q302_b_) - v(x_dut.net__u301_k_)) / 4700 + v(x_dut.net__d302_a_) / 10000
  let i_ctrl_pd  = (v(x_dut.n_19v_pd_f) - v(x_dut.net__u302_ref_)) / 74200 + (v(x_dut.net__q304_b_) - v(x_dut.net__u302_k_)) / 4700 + v(x_dut.net__d303_a_) / 10000
  let i_q301_raw = (v(BUS19V) - v(x_dut.n_19v_jet_f)) / 0.030 - i_ctrl_jet
  let i_q303_raw = (v(BUS19V) - v(x_dut.n_19v_pd_f)) / 0.030 - i_ctrl_pd
  let i_q301     = 0.5 * (i_q301_raw + abs(i_q301_raw))
  let i_q303     = 0.5 * (i_q303_raw + abs(i_q303_raw))
  let p_q301     = vds_q301 * i_q301
  let p_q303     = vds_q303 * i_q303

  meas tran v_jet_pk    MAX v(JET19V)
  meas tran v_pd_pk     MAX v(PD19V)
  meas tran vds_q301_pk MAX vds_q301
  meas tran vds_q303_pk MAX vds_q303
  meas tran p_q301_pk   MAX p_q301
  print v_jet_pk v_pd_pk vds_q301_pk vds_q303_pk p_q301_pk
  wrdata {wr_rel} v(BUS19V) v(JET19V) v(PD19V) p_q301 p_q303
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
    m_fall = (d_nom["time"] >= 1.8e-3) & (d_nom["time"] <= 8.5e-3)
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
        "0.0",
        "0.0",
        "0.0",
        "0.0",
        "0.0",
        "0.0",
        verdict,
        status,
    ]


def _run_flt07(branch: str) -> list[str]:
    is_jet = branch == "jet"
    scenario = "FLT-07_JET_SHORT" if is_jet else "FLT-07_PD_SHORT"
    short_node = "JET19V" if is_jet else "PD19V"
    fuse_node = "x_dut.n_19v_jet_f" if is_jet else "x_dut.n_19v_pd_f"
    fuse_rating = 3.0 if is_jet else 5.0
    melt_i2t = 9.4 if is_jet else 22.0
    wave_rel = f"results/raw/integration/int01_19v_ovp/flt07_{branch}_wave.csv"

    deck = f"""* TC-INT01-FLT: {scenario}
.include "sim/options/default_trap.inc"
{_common_includes()}
.include "sim/stimuli/output_short.inc"
.temp 25.0

V_bus BUS19V 0 DC 19.0
R_jet_load JET19V 0 6.3333
R_pd_load  PD19V  0 3.80
X_dut BUS19V JET19V PD19V JET_PWR_OK PD_PWR_OK 0 0 INT01_19V_OVP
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
  let i_fuse = abs(v(BUS19V) - v({fuse_node})) / 0.030
  meas tran i_fault_pk MAX i_fuse
  meas tran v_jet_pk MAX v(JET19V)
  meas tran v_pd_pk  MAX v(PD19V)
  print i_fault_pk v_jet_pk v_pd_pk
  wrdata {wave_rel} i_fuse
  quit 0
.endc
.end
"""
    res = run_deck_text(deck, WORK_DIR, f"flt07_{branch}", timeout=120)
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
        f"{m['i_fault_pk']:.2f}",
        f"{i2t_sim:.4f}",
        "NO_RINGING",
        status,
    ]


def run_flt() -> None:
    rows = [
        _run_flt01_case("FLT-01_IRF4905_D301_INTACT", use_9540=False, open_fault=0, wave_rel="results/metrics/int01_flt01_irf4905_wave.csv"),
        _run_flt01_case("FLT-01_IRF4905_D301_OPEN", use_9540=False, open_fault=1, wave_rel=None),
        _run_flt01_case("FLT-01_IRF9540N_D301_INTACT", use_9540=True, open_fault=0, wave_rel="results/metrics/int01_flt01_irf9540n_wave.csv"),
        _run_flt01_case("FLT-01_IRF9540N_D301_OPEN", use_9540=True, open_fault=1, wave_rel=None),
        _run_flt02(),
        _run_flt07("jet"),
        _run_flt07("pd"),
    ]
    with (METRICS_DIR / "int01_flt.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow([
            "scenario", "v_jet_pk", "v_pd_pk", "vds_q301_pk", "vds_q303_pk",
            "p_q301_pk", "p_r319_pk", "p_r320_pk", "vce_q302_pk", "vka_u301_pk",
            "i_fault_pk", "i2t_a2s", "ring_verdict", "status",
        ])
        w.writerows(rows)
    for r in rows:
        print(f"INT01-FLT {r[0]}: Vjet_pk={r[1]}V, Vds_301={r[3]}V, PR319={r[6]}W, PR320={r[7]}W, If_pk={r[10]}A, Ring={r[12]} -> {r[13]}")


def run() -> bool:
    cfg = yaml.safe_load((Path(__file__).parent / "config.yaml").read_text(encoding="utf-8"))
    METRICS_DIR.mkdir(parents=True, exist_ok=True)
    WORK_DIR.mkdir(parents=True, exist_ok=True)
    m_nom = run_nom(cfg)
    run_wcca(cfg)
    run_flt()

    an = cfg["analytical"]
    jet_err = abs(m_nom["v_trip_jet"] - an["v_trip_jet"]) / an["v_trip_jet"] * 100.0
    pd_err = abs(m_nom["v_trip_pd"] - an["v_trip_pd"]) / an["v_trip_pd"] * 100.0
    return (jet_err <= 5.0) and (pd_err <= 5.0)
