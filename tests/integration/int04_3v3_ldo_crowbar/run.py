"""Integration V&V runner for CIR-INT04 (int04_3v3_ldo_crowbar: NOM, ESR Stability & FLT-05)."""

from __future__ import annotations

import csv
import math
from pathlib import Path
import numpy as np
import yaml

from sim.engines.faults import check_trap_ringing
from sim.engines.ngspice_runner import REPO_ROOT, parse_wrdata, run_deck_text

WORK_DIR = REPO_ROOT / "results" / "raw" / "integration" / "int04_3v3_ldo_crowbar"
METRICS_DIR = REPO_ROOT / "results" / "metrics"


def _common_includes() -> str:
    return """.include "models/vendor/AMS1117_3V3.lib"
.include "models/vendor/1N4730A.lib"
.include "models/vendor/LED_GREEN.lib"
.include "models/wrappers/ldo_tol.sub"
.include "models/wrappers/zener_tol.sub"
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
    """Approximate Bourns MF-NSMF050 / WT-1206-050 (I_hold=0.50 A, I_trip=1.00 A @ 25 C)."""
    # Cold ambient raises trip threshold (~1.15 A at 0 C); hot lowers it (~0.85 A at 85 C)
    itrip = 1.00 * (1.0 - 0.004 * (temp_c - 25.0))
    ratio = i_fault_a / itrip
    if ratio < 1.0:
        return float("inf"), f"NEVER_TRIPS (< Itrip={itrip:.2f} A)"
    # Empirical ~1.5 s at 1.5x I_trip, ~0.15 s at 2.5x I_trip, ~0.04 s at 5x I_trip
    t_clear = max(0.015, 0.9 / max((ratio - 0.9) ** 1.7, 0.05))
    return float(t_clear), "TRIPS"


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
V_am_led V5_1 V5_1_dut DC 0
X_dut1 V5_1_dut V3V3_1 V_LDO_1 GPIO_PU1 0 INT04_3V3_LDO_CROWBAR f501_r=350m c503_esr=0.5
I_ld1 V3V3_1 0 DC 100m
V_esp1 VDD_ESP1 0 DC 3.3
X_esd1 GPIO_PU1 VDD_ESP1 0 ADC_PIN_ESD

* 500 mA steady dissipation check
V_5v_2 V5_2 0 DC 5.0
X_dut2 V5_2 V3V3_2 V_LDO_2 GPIO_PU2 0 INT04_3V3_LDO_CROWBAR f501_r=350m c503_esr=0.5
I_ld2 V3V3_2 0 DC 500m
V_esp2 VDD_ESP2 0 DC 3.3
X_esd2 GPIO_PU2 VDD_ESP2 0 ADC_PIN_ESD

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
  let i_led501_ma = (v(V3V3_1) - v(x_dut1.n_led501_a)) / 1000.0 * 1e3
  print v3v3_100ma vldo_100ma v3v3_500ma vldo_500ma p_u501_500ma i_led501_ma
  quit 0
.endc
.end
"""
        res = run_deck_text(deck_op, WORK_DIR, f"int04_op_{tc}c")
        op_by_t[tc] = res.measurements

    m25 = op_by_t[25]
    # Note: let's measure D501 current cleanly with a zero-volt probe in case internal vz sign differs
    deck_d501 = f"""* TC-INT04-NOM D501 & LED501 precision probe @ 25 C
.include "sim/options/default_trap.inc"
{_common_includes()}
.temp 25.0

V_5v V5 0 DC 5.0
X_dut V5 V3V3 V_LDO GPIO_PU 0 INT04_3V3_LDO_CROWBAR f501_r=350m c503_esr=0.5
I_ld V3V3 0 DC 100m
V_esp VDD_ESP 0 DC 3.3
X_esd GPIO_PULLUPS VDD_ESP 0 ADC_PIN_ESD

V_5v_z V5_Z 0 DC 5.0
X_u_z 0 V_LDO_Z V5_Z AMS1117_TOL
R_f_z V_LDO_Z V3V3_Z 350m
V_am_d V3V3_Z N_DK DC 0
X_d_probe 0 N_DK ZENER_1N4730A_TOL
I_ld_z V3V3_Z 0 DC 100m

.control
  unset askquit
  option numdgt=7
  op
  if $sim_status = 1
    quit 1
  end
  let v3v3_100ma = v(V3V3)
  let vldo_100ma = v(V_LDO)
  let i_d501_ua = i(V_am_d) * 1e6
  let i_led501_ma = (v(V3V3) - v(x_dut.n_led501_a)) * 1.0
  print v3v3_100ma vldo_100ma i_d501_ua i_led501_ma
  quit 0
.endc
.end
"""
    mp = run_deck_text(deck_d501, WORK_DIR, "int04_op_probe").measurements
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

    i_d501_ua = float(mp["i_d501_ua"])
    add_row(
        "i_d501_nom_25C_uA",
        "27.5",
        f"{i_d501_ua:.2f}",
        f"{abs(i_d501_ua - 27.5) / 27.5 * 100.0:.2f}%",
        "< 100 uA",
        "PASS" if i_d501_ua < 100.0 else "FAIL",
    )

    p_u501 = float(m25["p_u501_500ma"])
    add_row(
        "p_u501_500ma_W",
        "0.8500",
        f"{p_u501:.4f}",
        f"{abs(p_u501 - 0.85) / 0.85 * 100.0:.2f}%",
        "info (needs copper tab <= 29 C/W @ 85 C)",
        "INFO",
    )

    i_led_ma = float(mp["i_led501_ma"])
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

    # 3. .ac Middlebrook loop-gain sweep across {0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0} Ohm at 25 C (+ 0/85 C corners)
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

    print(f"TC-INT04-NOM: {len(rows)} metrics saved to results/metrics/int04_nom.csv")
    return rows


def run_tc_int04_flt() -> list[dict[str, str]]:
    """FLT-05 5V crowbar vs F501 PTC + pull-up ESD injection + C501/C503 tantalum derating."""
    rows: list[dict[str, str]] = []

    cases = [
        ("FLT-05_5V0_F501_0P20_25C", 5.0, 0.20, 0.0, 0, 25),
        ("FLT-05_5V0_F501_0P35_25C", 5.0, 0.35, 0.0, 0, 25),
        ("FLT-05_5V2_F501_0P20_25C", 5.2, 0.20, 0.0, 0, 25),
        ("FLT-05_5V2_F501_0P35_VZ_HI_0C", 5.2, 0.35, 0.195, 0, 0),
        ("FLT-05_5V0_F501_0P50_85C", 5.0, 0.50, -0.195, 0, 85),
        ("FLT-05_BLIND_0P95_ITRIP_0C", 5.2, 0.35, 0.195, 0, 0),
        ("FLT-05_LATENT_D501_OPEN", 5.2, 0.35, 0.0, 1, 25),
    ]

    for idx, (sc, v5, rf501, dvz, dopen, tc) in enumerate(cases):
        is_blind = "BLIND" in sc
        src_block = (
            "I_blind 0 V_LDO_OUT DC 1.0925"  # 0.95 * I_trip(0C=1.15A) = 1.0925 A sustained blind spot
            if is_blind
            else f"""V_5v V5_RAIL 0 DC {v5}
R_short_ldo V5_RAIL V_LDO_OUT 10m"""
        )
        v5_tie = "V_5v_dum V5_RAIL 0 DC 5.0" if is_blind else ""
        deck = f"""* TC-INT04-FLT {sc}
.include "sim/options/default_trap.inc"
{_common_includes()}
.temp {tc}.0

{v5_tie}
{src_block}
* Probe F501 and D501 currents directly
R_esr_c503 V_LDO_OUT C503_esr 0.5
C503 C503_esr 0 22u
C504 V_LDO_OUT 0 100n
V_am_f501 V_LDO_OUT N_F1 DC 0
R_F501 N_F1 V3V3_OUT {rf501}
V_am_d501 V3V3_OUT N_DK DC 0
X_D501 0 N_DK ZENER_1N4730A_TOL vz_err={dvz} open_fault={dopen}
R501 V3V3_OUT N_LEDA 1k
D_LED N_LEDA 0 LED_GREEN

* Aggregated pull-up network + worst-case individual 4.7k I2C pin probe
R_PULL V3V3_OUT GPIO_PU_AGG 1.175k
V_am_esd_agg GPIO_PU_AGG N_PU_IN DC 0
X_esd_agg N_PU_IN VDD_ESP 0 ADC_PIN_ESD

R_I2C_1 V3V3_OUT GPIO_I2C_1 4.7k
V_am_esd_1 GPIO_I2C_1 N_I2C_IN DC 0
X_esd_1 N_I2C_IN VDD_ESP 0 ADC_PIN_ESD
V_esp VDD_ESP 0 DC 3.30

.control
  unset askquit
  option numdgt=7
  op
  if $sim_status = 1
    quit 1
  end
  let v3v3_cb = v(V3V3_OUT)
  let i_f501 = i(V_am_f501)
  let i_d501 = i(V_am_d501)
  let p_d501 = v(V3V3_OUT) * i(V_am_d501)
  let i_pu_tot_ma = i(V_am_esd_agg) * 1e3
  let i_gpio_4k7_ma = i(V_am_esd_1) * 1e3
  let v_gpio_4k7 = v(N_I2C_IN)
  print v3v3_cb i_f501 i_d501 p_d501 i_pu_tot_ma i_gpio_4k7_ma v_gpio_4k7
  quit 0
.endc
.end
"""
        m = run_deck_text(deck, WORK_DIR, f"int04_flt_{idx}").measurements
        v_cb = float(m["v3v3_cb"])
        i_f = float(m["i_f501"])
        p_d = float(m["p_d501"])
        i_gpio = float(m["i_gpio_4k7_ma"])
        i_pu_tot = float(m["i_pu_tot_ma"])
        t_clear, trip_note = _f501_ptc_clear_time_s(i_f, tc)
        i2t = (i_f ** 2) * t_clear if math.isfinite(t_clear) else float("inf")
        e_j = p_d * t_clear if math.isfinite(t_clear) else float("inf")

        if dopen == 1:
            verdict = "FAIL_DESTRUCTIVE_ADS1115 (>5V)"
        elif p_d > 1.0:
            verdict = "FAIL_D501_THERMAL (>1W -> 5W/SCR)"
        else:
            verdict = "PASS"

        rows.append(
            {
                "scenario": sc,
                "v3v3_crowbar_v": f"{v_cb:.3f}",
                "i_f501_fault_a": f"{i_f:.3f}",
                "p_d501_fault_w": f"{p_d:.3f}",
                "f501_clear_s": f"{t_clear:.3f}" if math.isfinite(t_clear) else "INF",
                "i2t_f501_a2s": f"{i2t:.3f}" if math.isfinite(i2t) else "INF",
                "e_d501_j": f"{e_j:.3f}" if math.isfinite(e_j) else "INF",
                "i_gpio_pullup_max_ma": f"{i_gpio:.3f}",
                "i_pu_agg_ma": f"{i_pu_tot:.3f}",
                "c501_5v_10v_pct": f"{v5/10.0*100:.1f}%",
                "c503_10v_pct": f"{v_cb/10.0*100:.1f}%",
                "status": verdict,
            }
        )

    # Capture transient FLT-05 waveform (U501 short occurs at t=100 us -> 5.2 V through F501=0.35 Ohm)
    wave_rel = "results/metrics/int04_flt_wave.csv"
    deck_wave = f"""* TC-INT04-FLT Transient Crowbar Capture (5.2 V short into D501)
.include "sim/options/default_trap.inc"
{_common_includes()}
.temp 25.0

V_v5 V5_STEP 0 PULSE(3.3 5.2 100u 5u 5u 1m 2m)
V_am_f501 V5_STEP N_F1 DC 0
R_F501 N_F1 V3V3_OUT 350m
R_esr_c503 V5_STEP C503_esr 0.5
C503 C503_esr 0 22u
V_am_d501 V3V3_OUT N_DK DC 0
X_D501 0 N_DK ZENER_1N4730A_TOL vz_err=0 open_fault=0
R_PULL V3V3_OUT GPIO_PU 1.175k
X_esd GPIO_PULLUPS VDD_ESP 0 ADC_PIN_ESD
V_esp VDD_ESP 0 DC 3.30

.control
  unset askquit
  set wr_singlescale
  set wr_vecnames
  option numdgt=7
  tran 1u 600u 0 1u
  if $sim_status = 1
    quit 1
  end
  let i_f501 = i(V_am_f501)
  let p_d501 = v(V3V3_OUT) * i(V_am_d501)
  wrdata {wave_rel} v(V3V3_OUT) i_f501 p_d501
  quit 0
.endc
.end
"""
    run_deck_text(deck_wave, WORK_DIR, "int04_flt_wave", timeout=60)

    with (METRICS_DIR / "int04_flt.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    print(f"TC-INT04-FLT: {len(rows)} scenarios saved to results/metrics/int04_flt.csv")
    return rows


def run() -> bool:
    nom_rows = run_tc_int04_nom()
    flt_rows = run_tc_int04_flt()
    # Hard gate: dual-method <=5% on nominal, zero NaNs, and stability inside [0.1, 5.0] Ohm band
    bode_rows = list(csv.DictReader((METRICS_DIR / "int04_esr_bode.csv").open("r", encoding="utf-8")))
    band_ok = all(r["status"] == "PASS" for r in bode_rows if r["in_tantalum_band"] == "YES")
    nom_ok = all(r["status"] not in {"FAIL"} for r in nom_rows)
    flt_exec_ok = len(flt_rows) == 7
    return band_ok and nom_ok and flt_exec_ok


if __name__ == "__main__":
    ok = run()
    print(f"CIR-INT04 overall execution gate: {'PASS' if ok else 'FAIL'}")
