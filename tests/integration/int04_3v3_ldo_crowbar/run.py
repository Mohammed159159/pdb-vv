"""Integration V&V runner for CIR-INT04 (int04_3v3_ldo_crowbar Rev 2: NOM, ESR Stability & SCR Crowbar FLT-05)."""

from __future__ import annotations

import csv
import math
from pathlib import Path
import numpy as np
import yaml

from sim.engines.faults import check_trap_ringing
from sim.engines.ngspice_runner import REPO_ROOT, parse_wrdata, run_deck_text
from sim.engines.schema import load_part_param_specs, load_tolerances

WORK_DIR = REPO_ROOT / "results" / "raw" / "integration" / "int04_3v3_ldo_crowbar"
METRICS_DIR = REPO_ROOT / "results" / "metrics"


def _common_includes() -> str:
    return """.include "models/vendor/AMS1117_3V3.lib"
.include "models/vendor/TL431.lib"
.include "models/vendor/BC557B.lib"
.include "models/vendor/BT151_600R.lib"
.include "models/vendor/LED_GREEN.lib"
.include "models/wrappers/ldo_tol.sub"
.include "models/wrappers/tl431_tol.sub"
.include "models/wrappers/bjt_pnp_tol.sub"
.include "models/wrappers/scr_tol.sub"
.include "sim/stimuli/adc_pin_esd.inc"
.include "sim/dut/int04_3v3_ldo_crowbar.sub\""""


def _extract_pm_gm(freqs: np.ndarray, db: np.ndarray, ph_deg_raw: np.ndarray) -> tuple[float, float, float]:
    ph_deg = np.rad2deg(np.unwrap(np.deg2rad(ph_deg_raw)))
    if ph_deg[0] > 90.0:
        ph_deg -= 360.0
    elif ph_deg[0] < -90.0:
        ph_deg += 360.0

    idx_c = np.where((db[:-1] >= 0.0) & (db[1:] < 0.0))[0]
    if len(idx_c) > 0:
        i = int(idx_c[0])
        frac = db[i] / (db[i] - db[i + 1])
        fc = float(freqs[i] + frac * (freqs[i + 1] - freqs[i]))
        ph_c = float(ph_deg[i] + frac * (ph_deg[i + 1] - ph_deg[i]))
        pm = 180.0 + ph_c
    else:
        fc, pm = float("nan"), float("nan")

    idx_g = np.where((ph_deg[:-1] >= -180.0) & (ph_deg[1:] < -180.0))[0]
    if len(idx_g) > 0:
        j = int(idx_g[0])
        frac = (ph_deg[j] + 180.0) / (ph_deg[j] - ph_deg[j + 1])
        gm = float(-(db[j] + frac * (db[j + 1] - db[j])))
    else:
        gm = 99.0
    return fc, pm, gm


def _f501_ptc_clear_time_s(i_fault_a: float, temp_c: float = 25.0) -> tuple[float, str]:
    """Log-log interpolate WT-1206-050 / Bourns MF-NSMF050 trip curve from models/tolerances.yaml."""
    spec = load_part_param_specs("F501_PTC_05A", tolerances=load_tolerances())
    ratings = spec["ratings"]
    i_trip_25 = float(ratings["i_trip_a"])
    derate_per_c = float(ratings["temp_derate_per_c"])
    i_curve = np.array([float(x) for x in ratings["trip_curve_i_a"]], dtype=float)
    t_curve = np.array([float(y) for y in ratings["trip_curve_t_s"]], dtype=float)

    # Scale trip current curve by ambient temperature derating relative to 25 C
    temp_factor = max(1.0 + derate_per_c * (temp_c - 25.0), 0.1)
    i_trip = i_trip_25 * temp_factor
    if i_fault_a < i_trip:
        return float("inf"), f"NEVER_TRIPS (< Itrip={i_trip:.2f} A)"

    i_eq = i_fault_a / temp_factor
    if i_eq <= i_curve[0]:
        return float(t_curve[0]), "TRIPS"
    if i_eq >= i_curve[-1]:
        # Extrapolate log-log below upper curve point (no hardcoded 0.008s clamp)
        slope = (math.log10(t_curve[-1]) - math.log10(t_curve[-2])) / (
            math.log10(i_curve[-1]) - math.log10(i_curve[-2])
        )
        t_extrap = 10.0 ** (math.log10(t_curve[-1]) + slope * (math.log10(i_eq) - math.log10(i_curve[-1])))
        return float(t_extrap), "TRIPS"

    log_t = float(np.interp(np.log10(i_eq), np.log10(i_curve), np.log10(t_curve)))
    return float(10.0 ** log_t), "TRIPS"


def run_tc_int04_nom() -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []

    def add_row(metric: str, analytical: str, spice: str, pct_diff: str, limit: str, status: str) -> None:
        rows.append(
            {
                "metric": metric,
                "analytical": analytical,
                "spice": spice,
                "pct_diff": pct_diff,
                "limit": limit,
                "status": status,
            }
        )

    # 1. .op checks across 0 / 25 / 85 C (100 mA nom + 500 mA heavy load)
    op_by_t: dict[int, dict[str, float]] = {}
    for tc in (0, 25, 85):
        deck_op = f"""* TC-INT04-NOM Operating Point @ {tc} C
.include "sim/options/default_trap.inc"
{_common_includes()}
.temp {tc}.0

V_5v_1 V5_1 0 DC 5.0
X_dut1 V5_1 V3V3_1 V_LDO_1 GPIO_PU1 0 INT04_3V3_LDO_CROWBAR f501_r=350m c503_esr=0.5
I_ld1 V3V3_1 0 DC 100m
V_esp1 VDD_ESP1 0 DC 3.3
X_esd1 GPIO_PU1 VDD_ESP1 0 ADC_PIN_ESD

V_5v_2 V5_2 0 DC 5.0
X_dut2 V5_2 V3V3_2 V_LDO_2 GPIO_PU2 0 INT04_3V3_LDO_CROWBAR f501_r=350m c503_esr=0.5
I_ld2 V3V3_2 0 DC 500m
V_esp2 VDD_ESP2 0 DC 3.3
X_esd2 GPIO_PU2 VDD_ESP2 0 ADC_PIN_ESD

V_5v_3 V5_3 0 DC 5.2
X_dut3 V5_3 V3V3_3 V_LDO_3 GPIO_PU3 0 INT04_3V3_LDO_CROWBAR f501_r=350m c503_esr=0.5
I_ld3 V3V3_3 0 DC 500m
V_esp3 VDD_ESP3 0 DC 3.3
X_esd3 GPIO_PU3 VDD_ESP3 0 ADC_PIN_ESD

.control
  unset askquit
  option numdgt=7
  op
  if $sim_status = 1
    quit 1
  end
  let v3v3_100ma = v(V3V3_1)
  let vldo_100ma = v(V_LDO_1)
  let v3v3_500ma = v(V3V3_2)
  let vldo_500ma = v(V_LDO_2)
  let p_u501_500ma = (v(V5_2) - v(V_LDO_2)) * 0.500
  let p_u501_5v2_500ma = (v(V5_3) - v(V_LDO_3)) * 0.500
  let i_led501_ma = (v(V3V3_1) - v(x_dut1.n_led501_a)) / 1000.0 * 1e3
  let i_crowbar_ua = ((v(V3V3_1) - v(x_dut1.crowbar_sense)) / 4700.0 + (v(V3V3_1) - v(x_dut1.crowbar_base)) / 10000.0 + v(V3V3_1) / 1e7) * 1e6
  print v3v3_100ma vldo_100ma v3v3_500ma vldo_500ma p_u501_500ma p_u501_5v2_500ma i_led501_ma i_crowbar_ua
  quit 0
.endc
.end
"""
        res = run_deck_text(deck_op, WORK_DIR, f"int04_op_{tc}c")
        op_by_t[tc] = res.measurements

    # Verify crowbar static trip threshold by instantiating INT04_3V3_LDO_CROWBAR DUT directly
    deck_trip = f"""* TC-INT04-NOM Crowbar Trip Threshold Ramp @ 25 C (via INT04_3V3_LDO_CROWBAR .sub)
.include "sim/options/default_trap.inc"
{_common_includes()}
.temp 25.0

V_5v_off V5_RAIL 0 DC 3.3
V_rmp V_SRC 0 PULSE(3.3 4.0 20u 100u 1u 1m 2m)
R_rmp V_SRC V3V3_OUT 1.0
X_dut V5_RAIL V3V3_OUT V_LDO_OUT GPIO_PULLUPS 0 INT04_3V3_LDO_CROWBAR f501_r=350m c503_esr=0.5
V_esp VDD_ESP 0 DC 3.3
X_esd GPIO_PULLUPS VDD_ESP 0 ADC_PIN_ESD

.control
  unset askquit
  option numdgt=7
  tran 0.2u 200u 0 0.2u
  if $sim_status = 1
    quit 1
  end
  meas tran v_cb_trip MAX v(V3V3_OUT) FROM=20u TO=180u
  meas tran v_cb_latch FIND v(V3V3_OUT) AT=180u
  print v_cb_trip v_cb_latch
  quit 0
.endc
.end
"""
    mtrip = run_deck_text(deck_trip, WORK_DIR, "int04_cb_trip").measurements

    m25 = op_by_t[25]
    v3_nom = float(m25["v3v3_100ma"])
    v3_nom_err = abs(v3_nom - 3.265) / 3.265 * 100.0
    add_row(
        "v3v3_nom_100ma_25C_V",
        "3.2650",
        f"{v3_nom:.4f}",
        f"{v3_nom_err:.2f}%",
        "[3.20, 3.40] (<=5% Gate)",
        "PASS" if (3.20 <= v3_nom <= 3.40 and v3_nom_err <= 5.0) else "FAIL",
    )

    vldo_500 = float(m25["vldo_500ma"])
    v3_500 = float(m25["v3v3_500ma"])
    v3_500_ana = 3.30 - 0.500 * 0.35
    add_row(
        "v_ldo_out_500ma_25C_V",
        "3.3000",
        f"{vldo_500:.4f}",
        f"{abs(vldo_500 - 3.30) / 3.30 * 100.0:.2f}%",
        "[3.20, 3.40]",
        "PASS" if 3.20 <= vldo_500 <= 3.40 else "FAIL",
    )
    add_row(
        "v3v3_post_ptc_500ma_V",
        f"{v3_500_ana:.4f}",
        f"{v3_500:.4f}",
        f"{abs(v3_500 - v3_500_ana) / v3_500_ana * 100.0:.2f}%",
        "[3.20, 3.40] (F501 drop flag)",
        "FLAG_PTC_DROP" if v3_500 < 3.20 else "PASS",
    )

    i_cb_ua = float(m25["i_crowbar_ua"])
    add_row(
        "i_crowbar_nom_25C_uA",
        "222.0",
        f"{i_cb_ua:.2f}",
        f"{abs(i_cb_ua - 222.0) / 222.0 * 100.0:.2f}%",
        "< 300 uA (OFF at 3.3V)",
        "PASS" if (i_cb_ua < 300.0 and float(op_by_t[85]["v3v3_100ma"]) > 3.20) else "FAIL",
    )

    v_cb_trip = float(mtrip["v_cb_trip"])
    v_cb_err = abs(v_cb_trip - 3.668) / 3.668 * 100.0
    add_row(
        "v_crowbar_trip_V",
        "3.668",
        f"{v_cb_trip:.4f}",
        f"{v_cb_err:.2f}%",
        "[3.55, 3.80] V (<=5% Gate)",
        "PASS" if (3.55 <= v_cb_trip <= 3.80 and v_cb_err <= 5.0) else "FAIL",
    )

    p_u501 = float(m25["p_u501_500ma"])
    p_u501_5v2 = float(m25["p_u501_5v2_500ma"])
    add_row(
        "p_u501_500ma_W",
        "0.8500",
        f"{p_u501:.4f}",
        f"{abs(p_u501 - 0.85) / 0.85 * 100.0:.2f}%",
        "info (needs copper tab <= 29 C/W @ 85 C)",
        "INFO",
    )
    add_row(
        "p_u501_5v2_500ma_W",
        "0.9500",
        f"{p_u501_5v2:.4f}",
        f"{abs(p_u501_5v2 - 0.95) / 0.95 * 100.0:.2f}%",
        "info (5.2V worst-case, needs copper pour)",
        "INFO",
    )

    i_led_ma = float(m25["i_led501_ma"])
    add_row(
        "i_led501_nom_mA",
        "1.300",
        f"{i_led_ma:.3f}",
        f"{abs(i_led_ma - 1.30) / 1.30 * 100.0:.2f}%",
        "<= 5% Gate",
        "PASS" if abs(i_led_ma - 1.30) / 1.30 * 100.0 <= 5.0 else "FAIL",
    )

    # 2. .tran 10 mA <-> 500 mA load step (5 us edge) under default_trap.inc + tmax/10 check
    wave_step_rel = "results/metrics/int04_load_step_wave.csv"
    wave_fine_rel = "results/raw/integration/int04_3v3_ldo_crowbar/int04_load_step_fine.csv"
    for esr_step, stem, tmax, wrel in [
        (0.5, "int04_step_nom", "200n", wave_step_rel),
        (0.5, "int04_step_fine", "20n", wave_fine_rel),
    ]:
        deck_tran = f"""* TC-INT04-NOM Load Step (10 mA <-> 500 mA, 5 us edge) ESR={esr_step} tmax={tmax}
.include "sim/options/default_trap.inc"
{_common_includes()}
.temp 25.0

V_5v V5 0 DC 5.0
X_dut V5 V3V3_OUT V_LDO_OUT GPIO_PULLUPS 0 INT04_3V3_LDO_CROWBAR f501_r=350m c503_esr={esr_step}
V_am_load V3V3_OUT N_LD DC 0
I_load N_LD 0 PULSE(10m 500m 200u 5u 5u 600u 2000u)
V_esp VDD_ESP 0 DC 3.3
X_esd GPIO_PULLUPS VDD_ESP 0 ADC_PIN_ESD

.control
  unset askquit
  set wr_singlescale
  set wr_vecnames
  option numdgt=7
  tran {tmax} 1.4m 0 {tmax}
  if $sim_status = 1
    quit 1
  end
  let i_load = i(V_am_load)
  meas tran vldo_min MIN v(V_LDO_OUT) FROM=150u TO=1.4m
  meas tran vldo_max MAX v(V_LDO_OUT) FROM=150u TO=1.4m
  meas tran v3v3_min MIN v(V3V3_OUT) FROM=150u TO=1.4m
  meas tran v3v3_max MAX v(V3V3_OUT) FROM=150u TO=1.4m
  print vldo_min vldo_max v3v3_min v3v3_max
  wrdata {wrel} v(V_LDO_OUT) v(V3V3_OUT) i_load
  quit 0
.endc
.end
"""
        run_deck_text(deck_tran, WORK_DIR, stem, timeout=120)

    d_nom = parse_wrdata(REPO_ROOT / wave_step_rel)
    d_fine = parse_wrdata(REPO_ROOT / wave_fine_rel)
    ring_post = check_trap_ringing(
        d_nom["time"], d_nom["v(v_ldo_out)"], d_fine["time"], d_fine["v(v_ldo_out)"], t_start=300e-6, t_end=700e-6
    )
    vldo_step_min = float(np.min(d_nom["v(v_ldo_out)"]))
    vldo_step_max = float(np.max(d_nom["v(v_ldo_out)"]))
    v3_step_min = float(np.min(d_nom["v(v3v3_out)"]))
    v3_step_max = float(np.max(d_nom["v(v3v3_out)"]))
    add_row(
        "step_v_ldo_out_range_V",
        "[3.20, 3.40]",
        f"[{vldo_step_min:.4f}, {vldo_step_max:.4f}]",
        f"ring={ring_post['verdict']} (pp={ring_post['pp_nom_v']*1e3:.2f}mV)",
        "[3.20, 3.40], zero sust. ring",
        "PASS" if (vldo_step_min >= 3.20 and vldo_step_max <= 3.40 and ring_post["pp_nom_v"] < 0.05) else "REVIEW",
    )
    add_row(
        "step_v3v3_post_ptc_range_V",
        "[3.12, 3.40]",
        f"[{v3_step_min:.4f}, {v3_step_max:.4f}]",
        "—",
        "3.20-3.40 (flags F501 @ 500 mA)",
        "FLAG_PTC_DROP" if v3_step_min < 3.20 else "PASS",
    )

    # 3. .ac Middlebrook loop-gain sweep across ESR at 25 C (+ 0/85 C corners)
    esrs = [0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0]
    bode_rows: list[dict[str, str | float]] = []
    esr_bode_wave_cols: dict[str, np.ndarray] = {}

    for tc in (0, 25, 85):
        tc_esrs = esrs if tc == 25 else [0.1, 0.5, 5.0]
        for esr in tc_esrs:
            tag = f"{tc}c_{str(esr).replace('.', 'p')}"
            w_rel = f"results/raw/integration/int04_3v3_ldo_crowbar/int04_bode_{tag}.csv"
            deck_ac = f"""* TC-INT04-NOM Middlebrook Loop Gain T={tc} C ESR={esr} Ohm
.include "sim/options/default_trap.inc"
{_common_includes()}
.temp {tc}.0

V_5v V5 0 DC 5.0
X_dut V5 V3V3_OUT V_LDO_OUT GPIO_PULLUPS 0 INT04_3V3_LDO_CROWBAR f501_r=350m c503_esr={esr} u501_ac_inj=1
I_ld V3V3_OUT 0 DC 100m
V_esp VDD_ESP 0 DC 3.3
X_esd GPIO_PULLUPS VDD_ESP 0 ADC_PIN_ESD

.control
  unset askquit
  set wr_singlescale
  set wr_vecnames
  option numdgt=7
  ac dec 80 10 10Meg
  if $sim_status = 1
    quit 1
  end
  let tloop = -v(x_dut.x_u501.xcore.n_fb) / v(x_dut.x_u501.xcore.n_fb_sense)
  let t_db = db(tloop)
  let t_ph = 180 / pi * cph(tloop)
  wrdata {w_rel} t_db t_ph
  quit 0
.endc
.end
"""
            run_deck_text(deck_ac, WORK_DIR, f"int04_ac_{tag}", timeout=60)
            d = parse_wrdata(REPO_ROOT / w_rel)
            fc, pm, gm = _extract_pm_gm(d["frequency"], d["t_db"], d["t_ph"])
            in_band = 0.1 <= esr <= 5.0
            ok = (pm >= 45.0 and gm >= 6.0) if in_band else (pm < 45.0)
            fz_ana = 1.0 / (2.0 * math.pi * esr * 22e-6)
            bode_rows.append(
                {
                    "temp_c": tc,
                    "esr_ohm": esr,
                    "fz_ana_hz": f"{fz_ana:.1f}",
                    "fc_hz": f"{fc:.1f}",
                    "pm_deg": f"{pm:.2f}",
                    "gm_db": f"{gm:.2f}",
                    "in_tantalum_band": "YES" if in_band else "NO",
                    "status": "PASS" if (pm >= 45.0 and gm >= 6.0) else ("FAIL_CERAMIC" if not in_band else "FAIL"),
                }
            )
            if tc == 25:
                esr_bode_wave_cols["frequency"] = d["frequency"]
                k = str(esr).replace(".", "p")
                esr_bode_wave_cols[f"db_esr_{k}"] = d["t_db"]
                esr_bode_wave_cols[f"ph_esr_{k}"] = np.rad2deg(np.unwrap(np.deg2rad(d["t_ph"])))

            if tc == 25 or esr == 0.5:
                add_row(
                    f"pm_gm_T{tc}_esr_{str(esr).replace('.','p')}",
                    f"fz={fz_ana:.0f} Hz",
                    f"PM={pm:.2f} deg, GM={gm:.2f} dB, fc={fc/1e3:.1f} kHz",
                    "—",
                    ">=45 deg / >=6 dB" if in_band else "<45 deg (ceramic instability)",
                    "PASS" if ok else "FAIL",
                )

    METRICS_DIR.mkdir(parents=True, exist_ok=True)
    with (METRICS_DIR / "int04_esr_bode.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(bode_rows[0].keys()))
        w.writeheader()
        w.writerows(bode_rows)

    keys = list(esr_bode_wave_cols.keys())
    with (METRICS_DIR / "int04_esr_bode_wave.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(keys)
        npts = len(esr_bode_wave_cols["frequency"])
        for i in range(npts):
            w.writerow([f"{float(esr_bode_wave_cols[k][i]):.6e}" for k in keys])

    with (METRICS_DIR / "int04_nom.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["metric", "analytical", "spice", "pct_diff", "limit", "status"])
        w.writeheader()
        w.writerows(rows)

    print(f"TC-INT04-NOM: {len(rows)} metrics saved to results/metrics/int04_nom.csv (V_trip={v_cb_trip:.3f}V)")
    return rows


def run_tc_int04_flt() -> list[dict[str, str]]:
    """FLT-05 5V active SCR crowbar vs F501 PTC + pull-up ESD injection + C501/C503 derating."""
    rows: list[dict[str, str]] = []

    cases = [
        ("FLT-05_5V0_F501_0P20_25C", 5.0, 0.20, 0.0, 0, 25),
        ("FLT-05_5V0_F501_0P35_25C", 5.0, 0.35, 0.0, 0, 25),
        ("FLT-05_5V2_F501_0P20_25C", 5.2, 0.20, 0.0, 0, 25),
        ("FLT-05_5V2_F501_0P35_VREF_HI_0C", 5.2, 0.35, 0.050, 0, 0),
        ("FLT-05_5V0_F501_0P50_85C", 5.0, 0.50, -0.050, 0, 85),
        ("FLT-05_BLIND_0P95_ITRIP_0C", 5.2, 0.35, 0.050, 0, 0),
        ("FLT-05_LATENT_Q501_OPEN", 5.2, 0.35, 0.0, 1, 25),
    ]

    wave_rel = "results/metrics/int04_flt_wave.csv"
    tols = load_tolerances()
    f501_r = load_part_param_specs("F501_PTC_05A", tolerances=tols)["ratings"]
    itrip_0c = float(f501_r["i_trip_a"]) * (1.0 + float(f501_r["temp_derate_per_c"]) * (0.0 - 25.0))
    for idx, (sc, v5, rf501, dvref, qopen, tc) in enumerate(cases):
        is_blind = "BLIND" in sc
        if is_blind:
            # Trigger crowbar latch briefly with low-R short (t=20u..120u), then transition to R_blind
            # sized so sustained latched current = 0.95 * I_trip(0 C) (~1.045 A @ 5.2 V, V_latch~1.05 V)
            i_target = 0.95 * itrip_0c
            r_blind = max((v5 - 1.05) / i_target - rf501, 0.5)
            src_block = f"""V_5v V5_RAIL 0 PULSE(3.3 {v5} 20u 5u 5u 1m 2m)
V_sw_ctrl N_SW_C 0 PWL(0 5 120u 5 125u 0 1m 0)
S_trig V5_RAIL V_LDO_OUT N_SW_C 0 SW_SHORT
R_blind V5_RAIL V_LDO_OUT {r_blind:.4f}
.model SW_SHORT SW(Ron=10m Roff=10Meg Vt=2.5 Vh=0.2)"""
        else:
            src_block = f"""V_5v V5_RAIL 0 PULSE(3.3 {v5} 20u 5u 5u 1m 2m)
R_short_ldo V5_RAIL V_LDO_OUT 10m"""

        wr_cmd = f"wrdata {wave_rel} v(V3V3_OUT) v(V_LDO_OUT) i_f501 p_q501" if sc == "FLT-05_5V2_F501_0P35_VREF_HI_0C" else ""
        deck = f"""* TC-INT04-FLT {sc} (via INT04_3V3_LDO_CROWBAR .sub)
.include "sim/options/default_trap.inc"
{_common_includes()}
.temp {tc}.0

{src_block}
X_dut V5_RAIL V3V3_OUT V_LDO_OUT GPIO_PULLUPS 0 INT04_3V3_LDO_CROWBAR f501_r={rf501} c503_esr=0.5 u502_vref_err={dvref} q501_open_fault={qopen}

* Aggregated Rev 2 pull-up network (GPIO_PULLUPS port inside DUT = 2.0k) + individual 10k I2C pin probe
V_am_esd_agg GPIO_PULLUPS N_PU_IN DC 0
X_esd_agg N_PU_IN VDD_ESP 0 ADC_PIN_ESD

R_I2C_1 V3V3_OUT GPIO_I2C_1 10k
V_am_esd_1 GPIO_I2C_1 N_I2C_IN DC 0
X_esd_1 N_I2C_IN VDD_ESP 0 ADC_PIN_ESD
V_esp VDD_ESP 0 DC 3.30

.control
  unset askquit
  set wr_singlescale
  set wr_vecnames
  option numdgt=7
  save all @r.x_dut.r_f501[i] @r.x_dut.x_q501.r_open[i]
  tran 0.5u 400u 0 0.5u
  if $sim_status = 1
    quit 1
  end
  let i_f501 = @r.x_dut.r_f501[i]
  let i_q501 = @r.x_dut.x_q501.r_open[i]
  let p_q501 = v(V3V3_OUT) * i_q501
  let i_pu_tot_ma = i(V_am_esd_agg) * 1e3
  let i_gpio_10k_ma = i(V_am_esd_1) * 1e3

  meas tran v3v3_pk MAX v(V3V3_OUT) FROM=15u TO=400u
  meas tran v_ldo_pk MAX v(V_LDO_OUT) FROM=15u TO=400u
  meas tran v3v3_cb FIND v(V3V3_OUT) AT=350u
  meas tran i_f501_ss FIND i_f501 AT=350u
  meas tran p_q501_ss FIND p_q501 AT=350u
  meas tran i_pu_tot_pk MAX i_pu_tot_ma FROM=15u TO=400u
  meas tran i_gpio_10k_pk MAX i_gpio_10k_ma FROM=15u TO=400u
  print v3v3_pk v_ldo_pk v3v3_cb i_f501_ss p_q501_ss i_pu_tot_pk i_gpio_10k_pk
  {wr_cmd}
  quit 0
.endc
.end
"""
        m = run_deck_text(deck, WORK_DIR, f"int04_flt_{idx}", timeout=90).measurements
        v_pk = float(m["v3v3_pk"])
        v_ldo_pk = float(m["v_ldo_pk"])
        v_cb = float(m["v3v3_cb"])
        i_f = float(m["i_f501_ss"])
        p_q = float(m["p_q501_ss"])
        i_gpio = float(m["i_gpio_10k_pk"])
        i_pu_tot = float(m["i_pu_tot_pk"])
        t_clear, _ = _f501_ptc_clear_time_s(i_f, tc)
        i2t = (i_f ** 2) * t_clear if math.isfinite(t_clear) else float("inf")
        e_j = p_q * t_clear if math.isfinite(t_clear) else float("inf")

        if qopen == 1:
            verdict = "FAIL_LATENT_OPEN (>5V)"
        elif not math.isfinite(t_clear) and p_q > 2.0:
            verdict = "FLAG_BLIND_SPOT_THERMAL"
        elif not math.isfinite(t_clear):
            verdict = "PASS_BLIND_SPOT_SAFE (<=2W)"
        elif i2t > 50.0:
            verdict = "FAIL_SCR_I2T (>50 A2s)"
        elif i2t > 32.5:
            verdict = "FLAG_SCR_I2T_DERATED (>32.5 A2s)"
        else:
            verdict = "PASS_CROWBAR_LATCH"

        rows.append(
            {
                "scenario": sc,
                "v3v3_peak_v": f"{v_pk:.3f}",
                "v_ldo_peak_v": f"{v_ldo_pk:.3f}",
                "v3v3_crowbar_v": f"{v_cb:.3f}",
                "i_f501_fault_a": f"{i_f:.3f}",
                "p_q501_fault_w": f"{p_q:.3f}",
                "f501_clear_s": f"{t_clear:.4f}" if math.isfinite(t_clear) else "INF",
                "i2t_f501_a2s": f"{i2t:.3f}" if math.isfinite(i2t) else "INF",
                "e_q501_j": f"{e_j:.3f}" if math.isfinite(e_j) else "INF",
                "i_gpio_pullup_max_ma": f"{i_gpio:.3f}",
                "i_pu_agg_ma": f"{i_pu_tot:.3f}",
                "c501_50v_pct": f"{v5/50.0*100:.1f}%",
                "c503_16v_pct": f"{v_ldo_pk/16.0*100:.1f}%",
                "status": verdict,
            }
        )

    # Also capture 5.2 V 25C nominal wave if VREF_HI didn't exist (already captured above)
    with (METRICS_DIR / "int04_flt.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    print(f"TC-INT04-FLT: {len(rows)} scenarios saved to results/metrics/int04_flt.csv")
    for r in rows:
        print(f"  {r['scenario']}: Vpk={r['v3v3_peak_v']}V, Vlatch={r['v3v3_crowbar_v']}V, If={r['i_f501_fault_a']}A, Pq={r['p_q501_fault_w']}W, I2t={r['i2t_f501_a2s']}A2s -> {r['status']}")
    return rows


def run() -> bool:
    nom_rows = run_tc_int04_nom()
    flt_rows = run_tc_int04_flt()
    bode_rows = list(csv.DictReader((METRICS_DIR / "int04_esr_bode.csv").open("r", encoding="utf-8")))
    band_ok = all(r["status"] == "PASS" for r in bode_rows if r["in_tantalum_band"] == "YES")
    nom_ok = all(r["status"] not in {"FAIL"} for r in nom_rows)
    flt_ok = all(r["status"].startswith("PASS") for r in flt_rows)
    return bool(band_ok and nom_ok and flt_ok)


if __name__ == "__main__":
    ok = run()
    print(f"CIR-INT04 overall execution gate: {'PASS' if ok else 'FAIL'}")
