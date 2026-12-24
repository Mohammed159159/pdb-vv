"""Unit qualification runner for u05_ams1117 (TC-U05-QUAL)."""

from __future__ import annotations

import csv
from pathlib import Path
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import plotly.graph_objects as go
import yaml

from sim.engines.ngspice_runner import REPO_ROOT, parse_wrdata, run_deck_text

WORK_DIR = REPO_ROOT / "results" / "raw" / "unit" / "u05_ams1117"
OUT_CSV = REPO_ROOT / "results" / "metrics" / "u05_ams1117_qual.csv"
ESR_CSV = REPO_ROOT / "results" / "metrics" / "u05_ams1117_esr_sweep.csv"
PLOTS_DIR = REPO_ROOT / "results" / "plots"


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


def run() -> bool:
    cfg = yaml.safe_load((Path(__file__).parent / "config.yaml").read_text(encoding="utf-8"))
    acc = cfg["acceptance"]

    # 1. Line/load regulation across 0/25/85 C, dropout @ 800 mA, non-sinking check, wrapper offset
    temp_metrics: dict[int, dict[str, float]] = {}
    for tc in (0, 25, 85):
        deck = f"""* TC-U05-QUAL DC/Dropout/Non-Sinking @ T={tc}C
.include "sim/options/default_trap.inc"
.include "models/vendor/AMS1117_3V3.lib"
.include "models/wrappers/ldo_tol.sub"
.temp {tc}

* Nominal 5.0 V in, 100 mA load
V_in1 IN1 0 DC 5.0
X1 0 OUT1 IN1 AMS1117_TOL vout_err=0
R_l1 OUT1 0 33

* Line reg 4.5 V / 5.5 V @ 100 mA, light 5 mA, heavy 800 mA @ 5.0 V
V_in_lo IN_LO 0 DC 4.5
X_lo 0 OUT_LO IN_LO AMS1117_TOL vout_err=0
R_l_lo OUT_LO 0 33

V_in_hi IN_HI 0 DC 5.5
X_hi 0 OUT_HI IN_HI AMS1117_TOL vout_err=0
R_l_hi OUT_HI 0 33

V_in_5m IN_5M 0 DC 5.0
X_5m 0 OUT_5M IN_5M AMS1117_TOL vout_err=0
I_l_5m OUT_5M 0 DC 5m

* Dropout @ 800 mA
V_in2 IN2 0 DC 5.0
X2 0 OUT2 IN2 AMS1117_TOL vout_err=0
I_l2 OUT2 0 DC 0.8

* Non-sinking reverse current check (Vout=3.6 V forced while Vin=5.0 V)
V_in3 IN3 0 DC 5.0
V_f3 OUT3 0 DC 3.6
X3 0 OUT3 IN3 AMS1117_TOL vout_err=0

* Wrapper tolerance verification (+33 mV)
V_in4 IN4 0 DC 5.0
X4 0 OUT4 IN4 AMS1117_TOL vout_err=0.033
R_l4 OUT4 0 33

.control
  unset askquit
  option numdgt=7

  op
  if $sim_status = 1
    quit 1
  end
  let vout_nom = v(OUT1)
  let vout_vin45 = v(OUT_LO)
  let vout_vin55 = v(OUT_HI)
  let vout_5ma = v(OUT_5M)
  let vout_800ma = v(OUT2)
  let i_reverse = -i(V_f3)
  let vout_wrap_plus33 = v(OUT4)
  print vout_nom vout_vin45 vout_vin55 vout_5ma vout_800ma i_reverse vout_wrap_plus33

  dc V_in2 3.5 5.5 0.005
  if $sim_status = 1
    quit 1
  end
  meas dc vout_800ma_ref FIND v(OUT2) AT=5.0
  let v_99 = 0.99 * vout_800ma_ref
  meas dc vin_do FIND v(IN2) WHEN v(OUT2)=v_99 RISE=1
  let v_dropout = vin_do - v_99
  print v_dropout
  quit 0
.endc
.end
"""
        res = run_deck_text(deck, WORK_DIR, f"u05_dc_{tc}c")
        temp_metrics[tc] = res.measurements

    m25 = temp_metrics[25]
    vout_nom = m25["vout_nom"]
    v_dropout = m25["v_dropout"]
    i_rev = m25["i_reverse"]
    wrap_shift = m25["vout_wrap_plus33"] - vout_nom

    # 2. Output Capacitor ESR Stability Sweep across {0.01, 0.05, 0.1, 0.5, 1.0, 2.5, 5.0, 10.0} Ohm
    esrs = [float(x) for x in acc["esr_sweep_ohms"]]
    stable_band = set(float(x) for x in acc["esr_stable_band_ohms"])
    esr_rows: list[dict[str, float | str]] = []
    bode_traces: dict[float, tuple[np.ndarray, np.ndarray, np.ndarray]] = {}

    for esr in esrs:
        tag = str(esr).replace(".", "p")
        w_rel = f"results/raw/unit/u05_ams1117/u05_ac_esr_{tag}.csv"
        deck_ac = f"""* TC-U05-QUAL AC ESR Sweep ESR={esr} Ohm @ 25 C (100 mA)
.include "sim/options/default_trap.inc"
.include "models/vendor/AMS1117_3V3.lib"
.include "models/wrappers/ldo_tol.sub"
.temp 25.0

V_in IN 0 DC 5.0
X1 0 OUT IN AMS1117_TOL vout_err=0 ac_inj=1
R_esr OUT N_C {esr}
C_out N_C 0 22u
R_load OUT 0 33

.control
  unset askquit
  set wr_singlescale
  set wr_vecnames
  option numdgt=7

  ac dec 80 10 10Meg
  if $sim_status = 1
    quit 1
  end
  let tloop = -v(x1.xcore.n_fb) / v(x1.xcore.n_fb_sense)
  let t_db = db(tloop)
  let t_ph = 180 / pi * cph(tloop)
  wrdata {w_rel} t_db t_ph
  quit 0
.endc
.end
"""
        run_deck_text(deck_ac, WORK_DIR, f"u05_ac_esr_{tag}")
        d = parse_wrdata(REPO_ROOT / w_rel)
        fc, pm, gm = _extract_pm_gm(d["frequency"], d["t_db"], d["t_ph"])
        bode_traces[esr] = (d["frequency"], d["t_db"], d["t_ph"])
        in_band = esr in stable_band
        status = "PASS" if (pm >= acc["pm_esr_band_min_deg"] if in_band else True) else "FAIL"
        esr_rows.append(
            {
                "esr_ohm": esr,
                "fc_hz": fc,
                "phase_margin_deg": pm,
                "gain_margin_db": gm,
                "in_tantalum_band": "YES" if in_band else "NO",
                "status": status,
            }
        )

    # 3. Generate u05_ams1117_esr.svg & .html
    PLOTS_DIR.mkdir(parents=True, exist_ok=True)
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.0, 4.3))
    esr_vals = [float(r["esr_ohm"]) for r in esr_rows]
    pm_vals = [float(r["phase_margin_deg"]) for r in esr_rows]
    ax1.semilogx(esr_vals, pm_vals, marker="o", linewidth=2, color="#1f77b4", label="Phase Margin (deg)")
    ax1.axvspan(0.1, 5.0, color="#2ca02c", alpha=0.14, label="Tantalum ESR Band (0.1-5.0 Ohm)")
    ax1.axhline(acc["pm_esr_band_min_deg"], color="red", linestyle="--", label="45 deg Stability Gate")
    ax1.set_xlabel("C_out (22 uF) ESR (Ohm)")
    ax1.set_ylabel("Phase Margin (deg)")
    ax1.set_title("CIR-U05 AMS1117-3.3 Phase Margin vs. Output Cap ESR")
    ax1.grid(True, which="both", alpha=0.3)
    ax1.legend(fontsize=8)

    for esr_pick, style in [(0.01, ":"), (0.1, "--"), (0.5, "-"), (5.0, "-.")]:
        freqs, db, _ = bode_traces[esr_pick]
        ax2.semilogx(freqs, db, linestyle=style, linewidth=1.8, label=f"ESR={esr_pick} Ohm")
    ax2.axhline(0.0, color="black", linestyle=":", linewidth=1.0)
    ax2.set_xlabel("Frequency (Hz)")
    ax2.set_ylabel("Open-Loop Gain |T(jf)| (dB)")
    ax2.set_title("AMS1117-3.3 Loop Gain Magnitude (22 uF, 100 mA)")
    ax2.set_ylim(-40, 80)
    ax2.grid(True, which="both", alpha=0.3)
    ax2.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(PLOTS_DIR / "u05_ams1117_esr.svg")
    plt.close(fig)

    pfig = go.Figure()
    pfig.add_trace(
        go.Scatter(
            x=esr_vals,
            y=pm_vals,
            mode="lines+markers",
            name="Phase Margin (deg)",
        )
    )
    pfig.add_hline(y=acc["pm_esr_band_min_deg"], line_dash="dash", line_color="red", annotation_text="45 deg Min")
    pfig.add_vrect(x0=0.1, x1=5.0, fillcolor="green", opacity=0.12, line_width=0, annotation_text="Tantalum Band")
    pfig.update_layout(
        title="CIR-U05 AMS1117-3.3 Phase Margin vs Output Cap ESR (22 uF, 100 mA)",
        xaxis_title="ESR (Ohm)",
        xaxis_type="log",
        yaxis_title="Phase Margin (deg)",
    )
    pfig.write_html(PLOTS_DIR / "u05_ams1117_esr.html", include_plotlyjs="cdn")

    # 4. Write CSV metrics
    OUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    pm_band_min = min(float(r["phase_margin_deg"]) for r in esr_rows if r["in_tantalum_band"] == "YES")
    pm_0p01 = next(float(r["phase_margin_deg"]) for r in esr_rows if abs(float(r["esr_ohm"]) - 0.01) < 1e-6)

    with ESR_CSV.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["esr_ohm", "fc_hz", "phase_margin_deg", "gain_margin_db", "in_tantalum_band", "status"])
        for r in esr_rows:
            w.writerow([f"{r['esr_ohm']:.2f}", f"{r['fc_hz']:.1f}", f"{r['phase_margin_deg']:.2f}", f"{r['gain_margin_db']:.2f}", r["in_tantalum_band"], r["status"]])

    with OUT_CSV.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["metric", "value", "limit", "status"])
        w.writerow(["vout_nom_25C_V", f"{vout_nom:.6f}", f"[{acc['vout_nom_min']}, {acc['vout_nom_max']}]", "PASS" if acc["vout_nom_min"] <= vout_nom <= acc["vout_nom_max"] else "FAIL"])
        w.writerow(["vout_vin45_25C_V", f"{m25['vout_vin45']:.6f}", "[3.250, 3.350]", "PASS" if 3.25 <= m25["vout_vin45"] <= 3.35 else "FAIL"])
        w.writerow(["vout_vin55_25C_V", f"{m25['vout_vin55']:.6f}", "[3.250, 3.350]", "PASS" if 3.25 <= m25["vout_vin55"] <= 3.35 else "FAIL"])
        w.writerow(["vout_5mA_25C_V", f"{m25['vout_5ma']:.6f}", "[3.250, 3.350]", "PASS" if 3.25 <= m25["vout_5ma"] <= 3.35 else "FAIL"])
        w.writerow(["vout_800mA_25C_V", f"{m25['vout_800ma']:.6f}", "[3.250, 3.350]", "PASS" if 3.25 <= m25["vout_800ma"] <= 3.35 else "FAIL"])
        w.writerow(["v_dropout_800mA_V", f"{v_dropout:.6f}", f"<= {acc['v_dropout_max']}", "PASS" if v_dropout <= acc["v_dropout_max"] else "FAIL"])
        w.writerow(["i_reverse_3V6_A", f"{i_rev:.6e}", f"<= {acc['i_reverse_max_a']}", "PASS" if i_rev <= acc["i_reverse_max_a"] else "FAIL"])
        w.writerow(["wrapper_shift_V", f"{wrap_shift:.6f}", "0.033 +/- 0.003", "PASS" if abs(wrap_shift - 0.033) < 0.003 else "FAIL"])
        w.writerow(["pm_esr_0p01_deg", f"{pm_0p01:.2f}", "< 45 (ceramic instability demo)", "PASS" if pm_0p01 < 45.0 else "FAIL"])
        w.writerow(["pm_esr_band_min_deg", f"{pm_band_min:.2f}", f">= {acc['pm_esr_band_min_deg']} (0.1-5.0 Ohm)", "PASS" if pm_band_min >= acc["pm_esr_band_min_deg"] else "FAIL"])
        w.writerow(["vout_nom_0C_V", f"{temp_metrics[0]['vout_nom']:.6f}", "[3.250, 3.350]", "PASS" if 3.25 <= temp_metrics[0]["vout_nom"] <= 3.35 else "FAIL"])
        w.writerow(["vout_nom_85C_V", f"{temp_metrics[85]['vout_nom']:.6f}", "[3.250, 3.350]", "PASS" if 3.25 <= temp_metrics[85]["vout_nom"] <= 3.35 else "FAIL"])

    ok = (
        acc["vout_nom_min"] <= vout_nom <= acc["vout_nom_max"]
        and 3.25 <= temp_metrics[0]["vout_nom"] <= 3.35
        and 3.25 <= temp_metrics[85]["vout_nom"] <= 3.35
        and v_dropout <= acc["v_dropout_max"]
        and i_rev <= acc["i_reverse_max_a"]
        and abs(wrap_shift - 0.033) < 0.003
        and pm_0p01 < 45.0
        and pm_band_min >= acc["pm_esr_band_min_deg"]
    )
    print(
        f"u05_ams1117: Vout_nom={vout_nom:.4f} V, Vdo(800mA)={v_dropout:.3f} V, "
        f"I_rev(3.6V)={i_rev*1e6:.1f} uA, PM(0.01 Ohm)={pm_0p01:.1f} deg, "
        f"PM_min(0.1-5 Ohm)={pm_band_min:.1f} deg"
    )
    return ok
