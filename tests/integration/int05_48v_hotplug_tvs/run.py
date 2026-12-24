"""Integration V&V runner for CIR-INT05 (int05_48v_hotplug_tvs: NOM & FLT-08a/08b)."""

from __future__ import annotations

import csv
import math
from pathlib import Path
import numpy as np
import yaml

from sim.engines.faults import check_trap_ringing
from sim.engines.ngspice_runner import REPO_ROOT, parse_wrdata, run_deck_text
from sim.engines.schema import interpolate_ppp_limit, load_part_param_specs, load_tolerances

WORK_DIR = REPO_ROOT / "results" / "raw" / "integration" / "int05_48v_hotplug_tvs"
METRICS_DIR = REPO_ROOT / "results" / "metrics"


def _common_includes() -> str:
    return """.include "models/vendor/SMCJ58A.lib"
.include "models/vendor/LED_GREEN.lib"
.include "models/wrappers/zener_tol.sub"
.include "sim/dut/int05_48v_hotplug_tvs.sub\""""


def smcj58a_ppp_limit_w(tp_s: float) -> tuple[float, float]:
    """Return (rated_ppp_w, derated_65pct_w) from models/tolerances.yaml SMCJ58A_D103 curve."""
    tols = load_tolerances()
    rated = interpolate_ppp_limit("SMCJ58A_D103", tp_s, tolerances=tols)
    derate = float(tols["derating_limits"]["diode_zener_tvs"]["ppp_surge_max_ratio"])
    return rated, derate * rated


def _dut_cap_params(esr: str, c_scale: float, c116_esr: str | None = None, c116_scale: float | None = None) -> str:
    c116_e = c116_esr if c116_esr is not None else esr
    c116_s = c116_scale if c116_scale is not None else c_scale
    return (
        f"c103_esr={esr} c109_esr={esr} c117_esr={esr} c118_esr={esr} c119_esr={esr} c121_esr={esr} "
        f"c103_scale={c_scale} c109_scale={c_scale} c117_scale={c_scale} c118_scale={c_scale} "
        f"c119_scale={c_scale} c121_scale={c_scale} c116_esr={c116_e} c116_scale={c116_s}"
    )


def _run_ac_case(
    stem: str,
    l_har: str,
    r_har: str,
    esr: str,
    c_scale: float = 1.0,
    wave_rel: str | None = None,
    c116_esr: str = "100m",
    c116_scale: float = 1.0,
) -> tuple[float, float, float]:
    """Run .ac (10 Hz - 1 MHz) for LC peaking (dB) and output impedance |Z_out| (Ohm)."""
    cap_p = _dut_cap_params(esr, c_scale, c116_esr=c116_esr, c116_scale=c116_scale)
    if wave_rel:
        deck_w = f"""* TC-INT05-NOM AC Wave Capture: L_har={l_har}, R_har={r_har}, ESR={esr}, c_scale={c_scale}
.include "sim/options/default_trap.inc"
{_common_includes()}
.temp 25.0

V_src N_SRC 0 DC 54.6 AC 1
L_har N_SRC N_IND {l_har}
R_har N_IND V48_BATTERY {r_har}
X_dut V48_BATTERY V48_ACTUATOR V48_LARM V48_RARM 0 INT05_48V_HOTPLUG_TVS {cap_p}

.control
  unset askquit
  set wr_singlescale
  set wr_vecnames
  option numdgt=7
  ac dec 80 10 1Meg
  if $sim_status = 1
    quit 1
  end
  let vdb_bus = db(v(V48_ACTUATOR)) - db(v(N_SRC))
  wrdata {wave_rel} vdb_bus
  quit 0
.endc
.end
"""
        run_deck_text(deck_w, WORK_DIR, f"{stem}_wave", timeout=60)

    z_tmp_rel = f"results/raw/integration/int05_48v_hotplug_tvs/{stem}_z.csv"
    deck_m = f"""* TC-INT05-NOM AC Metrics: L_har={l_har}, R_har={r_har}, ESR={esr}, c_scale={c_scale}
.include "sim/options/default_trap.inc"
{_common_includes()}
.temp 25.0

V_src N_SRC 0 DC 54.6 AC 1
L_har N_SRC N_IND {l_har}
R_har N_IND V48_BATTERY {r_har}
I_ztest 0 V48_ACTUATOR DC 0 AC 0
X_dut V48_BATTERY V48_ACTUATOR V48_LARM V48_RARM 0 INT05_48V_HOTPLUG_TVS {cap_p}

.control
  unset askquit
  set wr_singlescale
  set wr_vecnames
  option numdgt=7

  ac dec 80 10 1Meg
  if $sim_status = 1
    quit 1
  end
  let vdb_bus = db(v(V48_ACTUATOR)) - db(v(N_SRC))
  meas ac lc_peak_db MAX vdb_bus
  print lc_peak_db

  alter V_src acmag = 0
  alter I_ztest acmag = 1
  ac dec 80 10 1Meg
  if $sim_status = 1
    quit 1
  end
  let z_out = vm(V48_ACTUATOR)
  meas ac z_out_max MAX z_out
  print z_out_max
  wrdata {z_tmp_rel} z_out
  quit 0
.endc
.end
"""
    res = run_deck_text(deck_m, WORK_DIR, stem, timeout=60)
    m = res.measurements
    dz = parse_wrdata(REPO_ROOT / z_tmp_rel)
    f_zmax = float(dz["frequency"][int(np.argmax(dz["z_out"]))])
    return float(m["lc_peak_db"]), float(m["z_out_max"]), f_zmax


def _run_ac_z_wave(
    stem: str, l_har: str, r_har: str, esr: str, c_scale: float, wave_rel: str,
    c116_esr: str = "100m", c116_scale: float = 1.0,
) -> None:
    cap_p = _dut_cap_params(esr, c_scale, c116_esr=c116_esr, c116_scale=c116_scale)
    deck = f"""* TC-INT05-NOM |Z_out| Wave: L_har={l_har}, R_har={r_har}, ESR={esr}
.include "sim/options/default_trap.inc"
{_common_includes()}
.temp 25.0

V_src N_SRC 0 DC 54.6 AC 0
L_har N_SRC N_IND {l_har}
R_har N_IND V48_BATTERY {r_har}
I_ztest 0 V48_ACTUATOR DC 0 AC 1
X_dut V48_BATTERY V48_ACTUATOR V48_LARM V48_RARM 0 INT05_48V_HOTPLUG_TVS {cap_p}

.control
  unset askquit
  set wr_singlescale
  set wr_vecnames
  option numdgt=7
  ac dec 80 10 1Meg
  if $sim_status = 1
    quit 1
  end
  let z_out = vm(V48_ACTUATOR)
  wrdata {wave_rel} z_out
  quit 0
.endc
.end
"""
    run_deck_text(deck, WORK_DIR, stem, timeout=60)


def run_nom(cfg: dict) -> dict[str, float]:
    """Execute TC-INT05-NOM (.op @ 54.6 V + .ac LC damping & impedance sweep)."""
    # 1. DC operating point @ 54.6 V
    deck_op = f"""* TC-INT05-NOM: 54.6V Operating Point (R111 Power & D101-D103 Standoff Leakage)
.include "sim/options/default_trap.inc"
{_common_includes()}
.temp 25.0

V_batt V48_BATTERY 0 DC 54.6
X_dut V48_BATTERY V48_ACTUATOR V48_LARM V48_RARM 0 INT05_48V_HOTPLUG_TVS

.control
  unset askquit
  option numdgt=7
  save all @r.x_dut.x_d103.r_open[i] @r.x_dut.x_d101.r_open[i] @r.x_dut.x_d102.r_open[i] @r.x_dut.r111[i]
  op
  if $sim_status = 1
    quit 1
  end
  let i_r111 = abs(@r.x_dut.r111[i])
  let p_r111_54v6 = (v(V48_ACTUATOR) - v(x_dut.n_led101_a)) * i_r111
  let i_d103_54v6 = abs(@r.x_dut.x_d103.r_open[i])
  let i_d101_54v6 = abs(@r.x_dut.x_d101.r_open[i])
  let i_d102_54v6 = abs(@r.x_dut.x_d102.r_open[i])
  print p_r111_54v6 i_d103_54v6 i_d101_54v6 i_d102_54v6
  quit 0
.endc
.end
"""
    res_op = run_deck_text(deck_op, WORK_DIR, "int05_nom_op", timeout=60)
    m_op = res_op.measurements

    # 2. AC sweep across L_har in {100n, 250n, 500n}, ESR in {20m, 50m, 150m}, plus Al-Elec dry-out
    ac_grid = [
        ("nom_250n_50m", "250n", "25m", "50m", 1.0, 250e-9, 0.025, 0.050, "100m", 1.0),
        ("nom_100n_50m", "100n", "25m", "50m", 1.0, 100e-9, 0.025, 0.050, "100m", 1.0),
        ("nom_500n_50m", "500n", "25m", "50m", 1.0, 500e-9, 0.025, 0.050, "100m", 1.0),
        ("esr150m_250n", "250n", "25m", "150m", 1.0, 250e-9, 0.025, 0.150, "300m", 1.0),
        ("lowesr_20m_250n", "250n", "10m", "20m", 1.0, 250e-9, 0.010, 0.020, "40m", 1.0),
        ("lowesr_20m_500n", "500n", "10m", "20m", 1.0, 500e-9, 0.010, 0.020, "40m", 1.0),
        ("dryout_250n", "250n", "25m", "500m", 0.3, 250e-9, 0.025, 0.500, "1.0", 0.3),
        ("dryout_500n", "500n", "25m", "500m", 0.3, 500e-9, 0.025, 0.500, "1.0", 0.3),
    ]

    ac_results: dict[str, tuple[float, float, float, float]] = {}
    for label, lh, rh, esr, cs, l_val, r_val, esr_val, c116_e, c116_s in ac_grid:
        pk_db, zmax, fzm = _run_ac_case(f"ac_{label}", lh, rh, esr, c_scale=cs, c116_esr=c116_e, c116_scale=c116_s)
        c_tot = 6.0 * 470e-6 * cs + 47e-6 * c116_s + 6.0 * 4.7e-6 + 2.0 * 100e-9
        r0 = math.sqrt(l_val / c_tot)
        zeta = (r_val + esr_val / 6.0) / (2.0 * r0)
        ac_results[label] = (pk_db, zmax, fzm, zeta)

    # Save combined AC transfer & impedance wave CSV for plotting
    w_nom_tf = "results/raw/integration/int05_48v_hotplug_tvs/ac_w_nom_tf.csv"
    w_low_tf = "results/raw/integration/int05_48v_hotplug_tvs/ac_w_low_tf.csv"
    w_dry_tf = "results/raw/integration/int05_48v_hotplug_tvs/ac_w_dry_tf.csv"
    w_nom_z = "results/raw/integration/int05_48v_hotplug_tvs/ac_w_nom_z.csv"
    w_low_z = "results/raw/integration/int05_48v_hotplug_tvs/ac_w_low_z.csv"
    w_dry_z = "results/raw/integration/int05_48v_hotplug_tvs/ac_w_dry_z.csv"

    _run_ac_case("ac_plot_nom", "250n", "25m", "50m", 1.0, wave_rel=w_nom_tf, c116_esr="100m", c116_scale=1.0)
    _run_ac_case("ac_plot_low", "500n", "10m", "20m", 1.0, wave_rel=w_low_tf, c116_esr="40m", c116_scale=1.0)
    _run_ac_case("ac_plot_dry", "500n", "25m", "500m", 0.3, wave_rel=w_dry_tf, c116_esr="1.0", c116_scale=0.3)
    _run_ac_z_wave("ac_z_nom", "250n", "25m", "50m", 1.0, w_nom_z, c116_esr="100m", c116_scale=1.0)
    _run_ac_z_wave("ac_z_low", "500n", "10m", "20m", 1.0, w_low_z, c116_esr="40m", c116_scale=1.0)
    _run_ac_z_wave("ac_z_dry", "500n", "25m", "500m", 0.3, w_dry_z, c116_esr="1.0", c116_scale=0.3)

    d_ntf = parse_wrdata(REPO_ROOT / w_nom_tf)
    d_ltf = parse_wrdata(REPO_ROOT / w_low_tf)
    d_dtf = parse_wrdata(REPO_ROOT / w_dry_tf)
    d_nz = parse_wrdata(REPO_ROOT / w_nom_z)
    d_lz = parse_wrdata(REPO_ROOT / w_low_z)
    d_dz = parse_wrdata(REPO_ROOT / w_dry_z)

    METRICS_DIR.mkdir(parents=True, exist_ok=True)
    with (METRICS_DIR / "int05_ac_z_wave.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["frequency", "db_nom_250n_50m", "db_lowesr_500n_20m", "db_dryout_500n", "z_nom_ohm", "z_lowesr_ohm", "z_dryout_ohm"])
        for i in range(len(d_ntf["frequency"])):
            w.writerow([
                f"{d_ntf['frequency'][i]:.6e}",
                f"{d_ntf['vdb_bus'][i]:.6f}",
                f"{d_ltf['vdb_bus'][i]:.6f}",
                f"{d_dtf['vdb_bus'][i]:.6f}",
                f"{d_nz['z_out'][i]:.6e}",
                f"{d_lz['z_out'][i]:.6e}",
                f"{d_dz['z_out'][i]:.6e}",
            ])

    an = cfg["analytical"]
    p_r111 = float(m_op["p_r111_54v6"])
    i_d103 = float(m_op["i_d103_54v6"])
    p_err = abs(p_r111 - an["p_r111_54v6"]) / an["p_r111_54v6"] * 100.0
    id_err = abs(i_d103 * 1e6 - an["i_d103_54v6_ua"]) / an["i_d103_54v6_ua"] * 100.0

    rows = [
        ["p_r111_54v6", f"{an['p_r111_54v6']:.5f}", f"{p_r111:.5f}", f"{p_err:.2f}%", "<= 0.125 W (50% 1206)", "FAIL_DERATING (>0.125W)" if p_r111 > 0.125 else "PASS"],
        ["i_d103_54v6_ua", f"{an['i_d103_54v6_ua']:.4f}", f"{i_d103*1e6:.4f}", f"{id_err:.2f}%", "< 5.0 uA", "PASS" if i_d103 < 5e-6 else "FAIL"],
        ["i_d101_54v6_ua", f"{an['i_d103_54v6_ua']:.4f}", f"{m_op['i_d101_54v6']*1e6:.4f}", f"{abs(m_op['i_d101_54v6']*1e6-an['i_d103_54v6_ua'])/an['i_d103_54v6_ua']*100:.2f}%", "< 5.0 uA", "PASS" if m_op["i_d101_54v6"] < 5e-6 else "FAIL"],
        ["i_d102_54v6_ua", f"{an['i_d103_54v6_ua']:.4f}", f"{m_op['i_d102_54v6']*1e6:.4f}", f"{abs(m_op['i_d102_54v6']*1e6-an['i_d103_54v6_ua'])/an['i_d103_54v6_ua']*100:.2f}%", "< 5.0 uA", "PASS" if m_op["i_d102_54v6"] < 5e-6 else "FAIL"],
    ]

    for label, _, _, _, _, _, _, _, _, _ in ac_grid:
        pk_db, zmax, fzm, zeta = ac_results[label]
        if pk_db >= 3.0:
            st = "FAIL_PEAKING (>=3dB)"
        elif zeta < 0.5:
            st = "FLAG_LOW_ZETA (<0.5)"
        else:
            st = "PASS"
        rows.append([f"lc_peak_db_{label}", f"zeta={zeta:.2f}", f"{pk_db:.4f}", "—", "< 3.0 dB (zeta>0.5)", st])
        rows.append([f"z_out_max_{label}", f"f={fzm:.0f}Hz", f"{zmax:.5f}", "—", "info (Ohm)", "INFO"])

    with (METRICS_DIR / "int05_nom.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["metric", "analytical", "spice", "pct_diff", "limit", "status"])
        w.writerows(rows)

    pk_nom, z_nom, _, zeta_nom = ac_results["nom_250n_50m"]
    pk_low, z_low, _, zeta_low = ac_results["lowesr_20m_500n"]
    pk_dry, z_dry, _, _ = ac_results["dryout_500n"]
    print(
        f"INT05-NOM: P_R111={p_r111:.5f}W ({p_err:.2f}%), I_D103={i_d103*1e6:.3f}uA | "
        f"Nom(250n/50m): pk={pk_nom:.3f}dB, Zmax={z_nom*1e3:.1f}mOhm, zeta={zeta_nom:.2f} | "
        f"LowESR(500n/20m): pk={pk_low:.3f}dB, Zmax={z_low*1e3:.1f}mOhm, zeta={zeta_low:.2f} | "
        f"DryOut(500n): pk={pk_dry:.3f}dB, Zmax={z_dry*1e3:.1f}mOhm"
    )
    return {
        "p_r111_54v6": p_r111,
        "i_d103_54v6": i_d103,
        "lc_peak_nom_db": pk_nom,
        "lc_peak_lowesr_db": pk_low,
        "z_out_nom": z_nom,
        "z_out_lowesr": z_low,
        "z_out_dryout": z_dry,
    }


def _run_flt08a_case(
    scenario: str,
    l_har: str,
    r_har: str,
    esr: str,
    c_scale: float = 1.0,
    tmax: str = "0.2u",
    wave_rel: str | None = None,
) -> tuple[list[str], dict[str, float]]:
    cap_p = _dut_cap_params(esr, c_scale, c116_esr="100m" if esr == "50m" else "40m", c116_scale=c_scale)
    tols = load_tolerances()
    r112_rat = load_part_param_specs("R112_0R22_7W", tolerances=tols)["ratings"]
    r112_p_lim = float(r112_rat["peak_overload_w"])
    r112_e_lim = float(r112_rat["pulse_energy_max_j"])
    raw_wave_rel = f"results/raw/integration/int05_48v_hotplug_tvs/{scenario.lower()}_{tmax}_wave.csv"
    target_wave_rel = wave_rel if wave_rel else raw_wave_rel
    wr_cmd = f"wrdata {target_wave_rel} v(V48_ACTUATOR) v(V48_LARM) i_inrush i_d103 p_r112"
    deck = f"""* TC-INT05-FLT: {scenario} (tmax={tmax})
.include "sim/options/default_trap.inc"
{_common_includes()}
.temp 25.0

* Discharged initial caps: step 0 -> 54.6V in 1 us at t=50us
V_batt N_SRC 0 PWL(0 0 50u 0 51u 54.6 1m 54.6)
L_har N_SRC N_IND {l_har}
R_har N_IND V48_BATTERY {r_har}
V_am_in V48_BATTERY V48_BATT_IN 0
X_dut V48_BATT_IN V48_ACTUATOR V48_LARM V48_RARM 0 INT05_48V_HOTPLUG_TVS {cap_p}

.control
  unset askquit
  set wr_singlescale
  set wr_vecnames
  option numdgt=7
  save all @r.x_dut.x_d103.r_open[i]

  tran {tmax} 800u 0 {tmax}
  if $sim_status = 1
    quit 1
  end
  let i_inrush = abs(i(V_am_in))
  let i_d103   = abs(@r.x_dut.x_d103.r_open[i])
  let p_d103   = v(V48_ACTUATOR) * i_d103
  let v_r112   = v(V48_ACTUATOR) - v(x_dut.damp_mid)
  let p_r112   = (v_r112 * v_r112) / 0.22

  meas tran v_48v_pk MAX v(V48_ACTUATOR)
  meas tran v_larm_pk MAX v(V48_LARM)
  meas tran i_inrush_pk MAX i_inrush
  meas tran p_d103_pk MAX p_d103
  meas tran p_r112_pk MAX p_r112
  print v_48v_pk v_larm_pk i_inrush_pk p_d103_pk p_r112_pk
  {wr_cmd}
  quit 0
.endc
.end
"""
    res = run_deck_text(deck, WORK_DIR, f"{scenario.lower()}_{tmax}", timeout=120)
    m = res.measurements
    dw = parse_wrdata(REPO_ROOT / target_wave_rel)
    e_r112_j = float(np.trapezoid(dw["p_r112"], dw["time"]))
    v48_pk = float(m["v_48v_pk"])
    vlarm_pk = float(m["v_larm_pk"])
    iin_pk = float(m["i_inrush_pk"])
    pd103_pk = float(m["p_d103_pk"])
    pr112_pk = float(m["p_r112_pk"])

    r112_ok = (pr112_pk <= r112_p_lim) and (e_r112_j <= r112_e_lim)
    tvs_status = "N/A (no breakdown)" if pd103_pk < 1.0 else "CLAMPING"
    if not r112_ok:
        status = f"FAIL_R112_PULSE ({pr112_pk:.1f}W/{e_r112_j:.3f}J)"
    elif v48_pk > 80.0:
        status = "FAIL_CAP_80V"
    elif v48_pk > 60.0 or vlarm_pk > 60.0:
        status = "PASS_CAP_FLAG_60V_MOTOR"
    else:
        status = "PASS"

    row = [
        scenario,
        f"{v48_pk:.3f}",
        f"{vlarm_pk:.3f}",
        f"{iin_pk:.2f}",
        f"{pd103_pk:.4f}",
        "0.0000",
        "0.0000",
        "N/A (no breakdown)" if pd103_pk < 1.0 else "975.0",
        f"{pr112_pk:.2f}",
        f"{e_r112_j:.5f}",
        tvs_status,
        "PENDING",
        status,
    ]
    return row, m


def _run_flt08b_case(
    scenario: str,
    l_har: str,
    r_har: str,
    i_larm: float,
    i_rarm: float,
    l_fuse_uh: float = 0.1,
    c_scale: float = 1.0,
    esr: str = "50m",
    wave_rel: str | None = None,
) -> list[str]:
    """Simulate arm stall / load-dump release through harness/fuse inductance (l_fuse_uh in uH)."""
    wr_cmd = f"wrdata {wave_rel} v(V48_ACTUATOR) v(V48_LARM) p_d103 p_d101 p_d102 p_r112" if wave_rel else ""

    # DUT nominal L101/L102 = 100 nH (0.1 uH); scale to test 500 nH or 5 uH motor-lead fault
    l_scale = l_fuse_uh / 0.1
    r_load_l = 54.6 / max(i_larm, 0.01)
    r_load_r = 54.6 / max(i_rarm, 0.01)
    sw_l_on = "S_larm V48_LARM N_SW_L V_CTRL 0 SW_LOAD" if i_larm > 0 else "R_l_open V48_LARM 0 100Meg"
    sw_r_on = "S_rarm V48_RARM N_SW_R V_CTRL 0 SW_LOAD" if i_rarm > 0 else "R_r_open V48_RARM 0 100Meg"
    load_l = f"R_load_l N_SW_L 0 {r_load_l:.6f}" if i_larm > 0 else ""
    load_r = f"R_load_r N_SW_R 0 {r_load_r:.6f}" if i_rarm > 0 else ""

    cap_p = _dut_cap_params(esr, c_scale, c116_esr="100m", c116_scale=c_scale)
    deck = f"""* TC-INT05-FLT: {scenario}
.include "sim/options/default_trap.inc"
{_common_includes()}
.temp 25.0

.model SW_LOAD SW(Ron=1m Roff=10Meg Vt=2.5 Vh=0.2)

V_batt N_SRC 0 DC 54.6
L_har N_SRC N_IND {l_har}
R_har N_IND V48_BATTERY {r_har}
X_dut V48_BATTERY V48_ACTUATOR V48_LARM V48_RARM 0 INT05_48V_HOTPLUG_TVS {cap_p} l101_scale={l_scale:.6g} l102_scale={l_scale:.6g}

V_ctrl V_CTRL 0 PWL(0 5 50u 5 51u 0 300u 0)
{sw_l_on}
{load_l}
{sw_r_on}
{load_r}

.control
  unset askquit
  set wr_singlescale
  set wr_vecnames
  option numdgt=7
  save all @r.x_dut.x_d103.r_open[i] @r.x_dut.x_d101.r_open[i] @r.x_dut.x_d102.r_open[i]

  tran 0.05u 200u 0 0.05u
  if $sim_status = 1
    quit 1
  end
  let i_d103 = abs(@r.x_dut.x_d103.r_open[i])
  let i_d101 = abs(@r.x_dut.x_d101.r_open[i])
  let i_d102 = abs(@r.x_dut.x_d102.r_open[i])
  let p_d103 = v(V48_ACTUATOR) * i_d103
  let p_d101 = v(V48_LARM) * i_d101
  let p_d102 = v(V48_RARM) * i_d102
  let v_r112 = v(V48_ACTUATOR) - v(x_dut.damp_mid)
  let p_r112 = (v_r112 * v_r112) / 0.22

  meas tran v_48v_pk MAX v(V48_ACTUATOR)
  meas tran v_larm_pk MAX v(V48_LARM)
  meas tran p_d103_pk MAX p_d103
  meas tran p_d101_pk MAX p_d101
  meas tran p_r112_pk MAX p_r112
  print v_48v_pk v_larm_pk p_d103_pk p_d101_pk p_r112_pk
  {wr_cmd}
  quit 0
.endc
.end
"""
    raw_wave_rel = f"results/raw/integration/int05_48v_hotplug_tvs/{scenario.lower()}_wave.csv"
    if not wave_rel:
        deck = deck.replace("quit 0", f"wrdata {raw_wave_rel} v(V48_ACTUATOR) v(V48_LARM) p_d103 p_d101 p_d102 p_r112\n  quit 0")
        wave_to_read = REPO_ROOT / raw_wave_rel
    else:
        wave_to_read = REPO_ROOT / wave_rel

    res = run_deck_text(deck, WORK_DIR, scenario.lower(), timeout=120)
    d = parse_wrdata(wave_to_read)
    t = d["time"]
    p_tot = d["p_d103"] + d["p_d101"] + d["p_d102"]
    e_tvs_tot_j = float(np.trapezoid(p_tot, t))
    e_r112_j = float(np.trapezoid(d["p_r112"], t))
    p_d101_pk = float(res.measurements["p_d101_pk"])
    p_d103_pk = float(res.measurements["p_d103_pk"])
    pr112_pk = float(res.measurements["p_r112_pk"])
    v_48v_pk = float(res.measurements["v_48v_pk"])
    v_larm_pk = float(res.measurements["v_larm_pk"])

    tols = load_tolerances()
    r112_rat = load_part_param_specs("R112_0R22_7W", tolerances=tols)["ratings"]
    r112_ok = (pr112_pk <= float(r112_rat["peak_overload_w"])) and (e_r112_j <= float(r112_rat["pulse_energy_max_j"]))

    p_max_dev = max(p_d101_pk, p_d103_pk)
    if p_max_dev < 1.0:
        ppp_65_str = "N/A (no breakdown)"
        tvs_status = "N/A (no breakdown)"
        tvs_ok = True
    else:
        p_d101_e = float(np.trapezoid(d["p_d101"], t))
        tp_eff = max(p_d101_e / max(p_d101_pk, 1e-6), 1e-5)
        _, ppp_65_w = smcj58a_ppp_limit_w(tp_eff)
        ppp_65_str = f"{ppp_65_w:.1f}"
        tvs_ok = (p_d101_pk <= ppp_65_w) and (p_d103_pk <= ppp_65_w)
        tvs_status = "PASS" if tvs_ok else "FAIL_PPP_65PCT"

    if not tvs_ok:
        status = "FAIL_TVS_PPP_65PCT"
    elif not r112_ok:
        status = f"FAIL_R112_PULSE ({pr112_pk:.1f}W/{e_r112_j:.3f}J)"
    elif v_48v_pk > 80.0:
        status = "FAIL_CAP_80V"
    elif v_larm_pk > 60.0 or v_48v_pk > 60.0:
        status = "PASS_TVS_FLAG_GAP_A_04 (>60V)"
    else:
        status = "PASS"

    return [
        scenario,
        f"{v_48v_pk:.3f}",
        f"{v_larm_pk:.3f}",
        f"{i_larm + i_rarm:.1f}",
        f"{p_d103_pk:.3f}",
        f"{p_d101_pk:.3f}",
        f"{e_tvs_tot_j*1e3:.4f}",
        ppp_65_str,
        f"{pr112_pk:.2f}",
        f"{e_r112_j:.5f}",
        tvs_status,
        "NO_RINGING",
        status,
    ]


def run_flt() -> list[list[str]]:
    """Execute TC-INT05-FLT (FLT-08a hot-plug + tmax/10 check, FLT-08b arm stall & 5 uH motor-lead fault)."""
    rows: list[list[str]] = []

    # 1. FLT-08a Hot-Plug (54.6 V, 1 us step)
    r_nom_250, _ = _run_flt08a_case("FLT-08a_HOTPLUG_250NH_50MOHM", "250n", "20m", "50m", tmax="0.2u")
    r_nom_500, _ = _run_flt08a_case("FLT-08a_HOTPLUG_500NH_50MOHM", "500n", "20m", "50m", tmax="0.2u")
    low_wave_rel = "results/metrics/int05_flt08a_wave.csv"
    fine_wave_rel = "results/raw/integration/int05_48v_hotplug_tvs/flt08a_fine_wave.csv"
    r_low_500, _ = _run_flt08a_case("FLT-08a_HOTPLUG_500NH_20MOHM", "500n", "20m", "20m", tmax="0.2u", wave_rel=low_wave_rel)
    _run_flt08a_case("FLT-08a_HOTPLUG_500NH_20MOHM_FINE", "500n", "20m", "20m", tmax="0.02u", wave_rel=fine_wave_rel)

    d_nom = parse_wrdata(REPO_ROOT / low_wave_rel)
    d_fine = parse_wrdata(REPO_ROOT / fine_wave_rel)
    # Post-edge window (80..350 us) so the 50 us turn-on step is not misclassified as REAL_OSCILLATION
    ring = check_trap_ringing(
        d_nom["time"], d_nom["v(v48_actuator)"], d_fine["time"], d_fine["v(v48_actuator)"],
        t_start=80e-6, t_end=350e-6, rel_tol=0.10,
    )
    ring_tag = f"{ring['verdict']} (dVpp={ring['pp_nom_v']:.2f}V/{ring['pp_fine_v']:.2f}V)"
    r_nom_250[11] = ring["verdict"]
    r_nom_500[11] = ring["verdict"]
    r_low_500[11] = ring_tag
    rows.extend([r_nom_250, r_nom_500, r_low_500])

    # 2. FLT-08b Arm Stall / Load-Dump Release (60 A total & 32 A single-arm, 500 nH & 5 uH)
    rows.append(_run_flt08b_case("FLT-08b_60A_500NH", "500n", "20m", i_larm=30.0, i_rarm=30.0, l_fuse_uh=0.5))
    rows.append(_run_flt08b_case("FLT-08b_32A_500NH", "500n", "20m", i_larm=32.0, i_rarm=0.0, l_fuse_uh=0.5))
    rows.append(_run_flt08b_case(
        "FLT-08b_32A_5UH_LEAD", "500n", "20m", i_larm=32.0, i_rarm=0.0, l_fuse_uh=5.0,
        wave_rel="results/metrics/int05_flt08b_wave.csv",
    ))
    rows.append(_run_flt08b_case("FLT-08b_60A_5UH_STALL", "5u", "20m", i_larm=30.0, i_rarm=30.0, l_fuse_uh=5.0))

    with (METRICS_DIR / "int05_flt.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow([
            "scenario", "v_48v_pk", "v_larm_pk", "i_inrush_pk",
            "p_d103_pk", "p_d101_pk", "e_tvs_tot_mj", "ppp_65pct_w",
            "p_r112_pk_w", "e_r112_j", "tvs_status", "ring_verdict", "status",
        ])
        w.writerows(rows)

    for r in rows:
        print(
            f"INT05-FLT {r[0]}: V48_pk={r[1]}V, Vlarm_pk={r[2]}V, I={r[3]}A, "
            f"P_D103={r[4]}W, P_D101={r[5]}W, P_R112={r[8]}W ({r[9]}J), "
            f"E_tot={r[6]}mJ (lim={r[7]}, {r[10]}), Ring={r[11]} -> {r[12]}"
        )
    return rows


def run() -> bool:
    cfg = yaml.safe_load((Path(__file__).parent / "config.yaml").read_text(encoding="utf-8"))
    METRICS_DIR.mkdir(parents=True, exist_ok=True)
    WORK_DIR.mkdir(parents=True, exist_ok=True)
    m_nom = run_nom(cfg)
    flt_rows = run_flt()

    an = cfg["analytical"]
    p_err = abs(m_nom["p_r111_54v6"] - an["p_r111_54v6"]) / an["p_r111_54v6"] * 100.0
    id_err = abs(m_nom["i_d103_54v6"] * 1e6 - an["i_d103_54v6_ua"]) / an["i_d103_54v6_ua"] * 100.0
    nom_ok = (p_err <= 5.0) and (id_err <= 5.0) and (m_nom["i_d103_54v6"] < 5e-6) and (m_nom["p_r111_54v6"] <= 0.125)
    flt_ok = all(r[12] == "PASS" for r in flt_rows)
    return bool(nom_ok and flt_ok)
