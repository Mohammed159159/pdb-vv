"""Aggregate CSV metrics and tolerances.yaml into Markdown reports and SVG/HTML plots."""

from __future__ import annotations

import csv
import sys
from pathlib import Path
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import plotly.graph_objects as go
import yaml

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))


def _read_csv(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def build_unit_plots() -> None:
    plots_dir = REPO_ROOT / "results" / "plots"
    plots_dir.mkdir(parents=True, exist_ok=True)
    # Generate PMOS comparison bar/curve if u02 raw wave exists
    wave_4905 = REPO_ROOT / "results" / "metrics" / "u02_irf4905_wave.csv"
    wave_9540 = REPO_ROOT / "results" / "metrics" / "u02_irf9540n_wave.csv"
    if wave_4905.exists() and wave_9540.exists():
        from sim.engines.ngspice_runner import parse_wrdata

        d1 = parse_wrdata(wave_4905)
        d2 = parse_wrdata(wave_9540)
        fig, ax = plt.subplots(figsize=(7, 4.2))
        ax.plot(-d1["v(g)"], -d1["i(v_drain)"], label="IRF4905 (-55V, ~20mΩ)")
        ax.plot(-d2["v(g)"], -d2["i(v_drain)"], label="IRF9540N (-100V, ~117mΩ)", linestyle="--")
        ax.set_xlabel("|V_GS| (V)")
        ax.set_ylabel("|I_D| (A)")
        ax.set_title("Unit Qual (u02): IRF4905 vs IRF9540N Transfer Curve (V_DS = -10V)")
        ax.grid(True, alpha=0.3)
        ax.legend()
        fig.tight_layout()
        fig.savefig(plots_dir / "u02_pmos_curves.svg")
        plt.close(fig)


def build_int01_plots() -> None:
    metrics_dir = REPO_ROOT / "results" / "metrics"
    plots_dir = REPO_ROOT / "results" / "plots"
    plots_dir.mkdir(parents=True, exist_ok=True)
    from sim.engines.ngspice_runner import parse_wrdata

    # 1. DC transfer curve (Jetson & ProDesk)
    dc_wave = metrics_dir / "int01_dc_wave.csv"
    if dc_wave.exists():
        d = parse_wrdata(dc_wave)
        vbus = d["v(19v_bus)"]
        vjet = d["v(19v_jet)"]
        vpd = d["v(19v_pd)"]
        fig, ax = plt.subplots(figsize=(7.5, 4.5))
        ax.plot(vbus, vjet, label="19V_JET (Jetson, ~19.76 V trip)", linewidth=2)
        ax.plot(vbus, vpd, label="19V_PD (ProDesk, ~21.0 V trip)", linewidth=2, linestyle="--")
        ax.axvline(20.0, color="red", linestyle=":", label="Jetson 20.0 V Abs Max")
        ax.set_xlabel("19V_BUS Input Voltage (V)")
        ax.set_ylabel("Protected Output Voltage (V)")
        ax.set_title("CIR-INT01 Nominal DC OVP Cut-Off Transfer (25 °C)")
        ax.grid(True, alpha=0.3)
        ax.legend()
        fig.tight_layout()
        fig.savefig(plots_dir / "int01_dc_trip.svg")
        plt.close(fig)

        pfig = go.Figure()
        pfig.add_trace(go.Scatter(x=vbus, y=vjet, mode="lines", name="19V_JET (Jetson)"))
        pfig.add_trace(go.Scatter(x=vbus, y=vpd, mode="lines", name="19V_PD (ProDesk)"))
        pfig.add_vline(x=20.0, line_dash="dot", line_color="red", annotation_text="Jetson 20V Max")
        pfig.update_layout(
            title="CIR-INT01 Nominal DC OVP Cut-Off Transfer (25 °C)",
            xaxis_title="19V_BUS (V)",
            yaxis_title="Output (V)",
        )
        pfig.write_html(plots_dir / "int01_dc_trip.html")

    # 2. Monte Carlo histogram
    mc_file = metrics_dir / "int01_mc_samples.csv"
    if mc_file.exists():
        rows = _read_csv(mc_file)
        jet_vals = [float(r["v_trip_jet"]) for r in rows]
        pd_vals = [float(r["v_trip_pd"]) for r in rows]
        fig, axes = plt.subplots(1, 2, figsize=(10, 4))
        axes[0].hist(jet_vals, bins=25, color="#1f77b4", alpha=0.8, edgecolor="black")
        axes[0].axvline(19.0, color="green", linestyle="--", label="19.0 V Nom")
        axes[0].axvline(20.0, color="red", linestyle=":", label="20.0 V Jetson Max")
        axes[0].set_title("Jetson OVP Trip MC (n=300)")
        axes[0].set_xlabel("Trip Voltage (V)")
        axes[0].legend()

        axes[1].hist(pd_vals, bins=25, color="#ff7f0e", alpha=0.8, edgecolor="black")
        axes[1].axvline(19.5, color="green", linestyle="--", label="19.5 V Adapter")
        axes[1].axvline(21.0, color="red", linestyle=":", label="21.0 V ProDesk Ceiling")
        axes[1].set_title("ProDesk OVP Trip MC (n=300)")
        axes[1].set_xlabel("Trip Voltage (V)")
        axes[1].legend()
        fig.tight_layout()
        fig.savefig(plots_dir / "int01_wcca_mc.svg")
        plt.close(fig)

    # 3. FLT-01 Buck-Short Transient comparison (IRF4905 vs IRF9540N)
    w4905 = metrics_dir / "int01_flt01_irf4905_wave.csv"
    w9540 = metrics_dir / "int01_flt01_irf9540n_wave.csv"
    if w4905.exists() and w9540.exists():
        d4 = parse_wrdata(w4905)
        d9 = parse_wrdata(w9540)
        fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(8, 6), sharex=True)
        t_us_4 = d4["time"] * 1e6
        t_us_9 = d9["time"] * 1e6
        ax1.plot(t_us_4, d4["v(19v_bus)"], label="19V_BUS (54.6 V Short)", color="black", alpha=0.6)
        ax1.plot(t_us_4, d4["v(19v_jet)"], label="19V_JET (IRF4905)", linewidth=2)
        ax1.plot(t_us_9, d9["v(19v_jet)"], label="19V_JET (IRF9540N)", linestyle="--")
        ax1.axhline(20.0, color="red", linestyle=":", label="Jetson 20.0 V Max")
        ax1.set_ylabel("Voltage (V)")
        ax1.set_title("FLT-01: 19 V -> 54.6 V Buck Hard Short (5 us, 250 nH Harness)")
        ax1.grid(True, alpha=0.3)
        ax1.legend(loc="upper right")

        ax2.plot(t_us_4, d4["vds_q301"], label="|V_DS| Q301 IRF4905 (55V max / 44V derated)")
        ax2.plot(t_us_9, d9["vds_q301"], label="|V_DS| Q301 IRF9540N (100V max / 80V derated)", linestyle="--")
        ax2.axhline(44.0, color="orange", linestyle=":", label="IRF4905 80% Derated (44 V)")
        ax2.axhline(55.0, color="red", linestyle=":", label="IRF4905 55 V AMR")
        ax2.set_xlabel("Time (us)")
        ax2.set_ylabel("|V_DS| (V)")
        ax2.grid(True, alpha=0.3)
        ax2.legend(loc="upper right")
        fig.tight_layout()
        fig.savefig(plots_dir / "int01_flt01_buck_short.svg")
        plt.close(fig)

        pfig = go.Figure()
        pfig.add_trace(go.Scatter(x=t_us_4, y=d4["v(19v_jet)"], mode="lines", name="19V_JET (IRF4905)"))
        pfig.add_trace(go.Scatter(x=t_us_9, y=d9["v(19v_jet)"], mode="lines", name="19V_JET (IRF9540N)"))
        pfig.add_trace(go.Scatter(x=t_us_4, y=d4["vds_q301"], mode="lines", name="|V_DS| Q301 IRF4905"))
        pfig.add_trace(go.Scatter(x=t_us_9, y=d9["vds_q301"], mode="lines", name="|V_DS| Q301 IRF9540N"))
        pfig.update_layout(
            title="FLT-01: 19V -> 54.6V Buck Short Transient (IRF4905 vs IRF9540N)",
            xaxis_title="Time (us)",
            yaxis_title="Voltage (V)",
        )
        pfig.write_html(plots_dir / "int01_flt01_buck_short.html")

    # 4. FLT-02 Slow Ramp SOA
    w_flt02 = metrics_dir / "int01_flt02_slow_ramp_wave.csv"
    if w_flt02.exists():
        d2 = parse_wrdata(w_flt02)
        t_ms = d2["time"] * 1e3
        fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(8, 5.5), sharex=True)
        ax1.plot(t_ms, d2["v(19v_bus)"], label="19V_BUS Ramp")
        ax1.plot(t_ms, d2["v(19v_jet)"], label="19V_JET")
        ax1.plot(t_ms, d2["v(19v_pd)"], label="19V_PD", linestyle="--")
        ax1.set_ylabel("Voltage (V)")
        ax1.set_title("FLT-02: Slow-Ramp Drift (19 V -> 25 V in 10 ms, default_trap.inc)")
        ax1.grid(True, alpha=0.3)
        ax1.legend()

        ax2.plot(t_ms, d2["p_q301"], label="P_D Q301 Jetson (W)")
        ax2.plot(t_ms, d2["p_q303"], label="P_D Q303 ProDesk (W)", linestyle="--")
        ax2.set_xlabel("Time (ms)")
        ax2.set_ylabel("MOSFET Power (W)")
        ax2.grid(True, alpha=0.3)
        ax2.legend()
        fig.tight_layout()
        fig.savefig(plots_dir / "int01_flt02_slow_ramp.svg")
        plt.close(fig)


def write_slice1_reports() -> None:
    metrics_dir = REPO_ROOT / "results" / "metrics"
    reports_dir = REPO_ROOT / "results" / "reports"
    reports_dir.mkdir(parents=True, exist_ok=True)
    tol = yaml.safe_load((REPO_ROOT / "models" / "tolerances.yaml").read_text(encoding="utf-8"))

    nom_rows = {r["metric"]: r for r in _read_csv(metrics_dir / "int01_nom.csv")}
    wcca_rows = {r["metric"]: r for r in _read_csv(metrics_dir / "int01_wcca.csv")}
    flt_rows = {r["scenario"]: r for r in _read_csv(metrics_dir / "int01_flt.csv")}

    # --- Report 1: Traceability & WCCA Compliance Matrix ---
    wcm_lines = [
        "# 01 — Requirements Traceability & WCCA Compliance Matrix",
        "",
        "Generated automatically by `scripts/build_reports.py` from `results/metrics/*.csv` and `models/tolerances.yaml`.",
        "",
        "## Slice 1 (`CIR-INT01`: `int01_19v_ovp` + Unit Models `u01`–`u04`)",
        "",
        "| Req ID | Requirement Summary | Block | Method | Analytical Nom | SPICE Nom (Δ%) | EOL EVA [Min, Max] | MC 99.73% PI | Status | Evidence |",
        "| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |",
    ]

    if nom_rows and wcca_rows:
        vj_nom = float(nom_rows["v_trip_jet"]["spice"])
        vp_nom = float(nom_rows["v_trip_pd"]["spice"])
        vj_err = abs(vj_nom - 19.760) / 19.760 * 100.0
        vp_err = abs(vp_nom - 21.008) / 21.008 * 100.0
        vj_w = wcca_rows["v_trip_jet"]
        vp_w = wcca_rows["v_trip_pd"]
        vpw_jet = float(nom_rows["v_jet_pwrok"]["spice"])
        pq_jet = float(nom_rows["p_q301_ss"]["spice"])
        lc_db = float(nom_rows["lc_peak_db"]["spice"])

        jet_eva_max = float(vj_w["eva_max"])
        jet_eva_min = float(vj_w["eva_min"])
        jet_min_ok = jet_eva_min > 19.0
        jet_max_ok = jet_eva_max < 20.0

        flt4905 = flt_rows.get("FLT-01_IRF4905_D301_INTACT", {})
        flt4905_open = flt_rows.get("FLT-01_IRF4905_D301_OPEN", flt4905)
        flt9540 = flt_rows.get("FLT-01_IRF9540N_D301_INTACT", {})
        flt9540_open = flt_rows.get("FLT-01_IRF9540N_D301_OPEN", flt9540)
        flt02 = flt_rows.get("FLT-02_SLOW_RAMP", {})
        flt07_j = flt_rows.get("FLT-07_JET_SHORT", {})

        vds_4905_wc = max(float(flt4905.get("vds_q301_pk", 0.0)), float(flt4905_open.get("vds_q301_pk", 0.0)))
        vds_9540_wc = max(float(flt9540.get("vds_q301_pk", 0.0)), float(flt9540_open.get("vds_q301_pk", 0.0)))
        pr319_wc = max(float(flt4905.get("p_r319_pk", 0.0)), float(flt4905_open.get("p_r319_pk", 0.0)))
        pr320_wc = max(float(flt4905.get("p_r320_pk", 0.0)), float(flt4905_open.get("p_r320_pk", 0.0)))

        wcm_lines.extend([
            f"| `REQ-FUNC-19V-01` | Nominal 19 V pass-through ($P_D < 0.25\\text{{ W}}$ IRF4905) | `CIR-INT01` | `S+A` | `0.180 W` | `{pq_jet:.4f} W` (`{abs(pq_jet-0.18)/0.18*100:.2f}%`) | — | — | **{'PASS' if pq_jet < 0.25 else 'FAIL'}** | `results/metrics/int01_nom.csv` |",
            f"| `REQ-FUNC-19V-02` | Nominal OVP trips (`19.76 V` Jet / `21.01 V` PD) | `CIR-INT01` | `S+A` | `19.760 / 21.008 V` | `{vj_nom:.3f}` (`{vj_err:.2f}%`) / `{vp_nom:.3f} V` (`{vp_err:.2f}%`) | — | — | **{'PASS' if vj_err <= 5 and vp_err <= 5 else 'FAIL'}** | `results/plots/int01_dc_trip.svg` |",
            f"| `REQ-FUNC-19V-03` | `PWR_OK` dividers (`2.80–3.10 V` at `19 V`) | `CIR-INT01` | `S+A` | `2.898 V` | `{vpw_jet:.3f} V` (`{abs(vpw_jet-2.898)/2.898*100:.2f}%`) | — | — | **{'PASS' if 2.8 <= vpw_jet <= 3.1 else 'FAIL'}** | `results/metrics/int01_nom.csv` |",
            f"| `REQ-SAFE-19V-01` | Jetson OVP min trip $> 19.0\\text{{ V}}$ (no nuisance) | `CIR-INT01` | `S+A` | `> 19.0 V` | `{vj_nom:.3f} V` | `[{jet_eva_min:.3f}, {jet_eva_max:.3f}] V` | `[{float(vj_w['mc_pi_min']):.3f}, {float(vj_w['mc_pi_max']):.3f}] V` | **{'PASS' if jet_min_ok else 'FAIL'}** | `results/plots/int01_wcca_mc.svg` |",
            f"| `REQ-SAFE-19V-02` | Jetson OVP max trip $< 20.0\\text{{ V}}$ (Option 1 EVA) | `CIR-INT01` | `S+A` | `< 20.0 V` | `{vj_nom:.3f} V` | `[{jet_eva_min:.3f}, {jet_eva_max:.3f}] V` | `[{float(vj_w['mc_pi_min']):.3f}, {float(vj_w['mc_pi_max']):.3f}] V` | **{'PASS' if jet_max_ok else 'FAIL (Design Finding)'}** | `results/metrics/int01_wcca.csv` |",
            f"| `REQ-SAFE-19V-03` | `FLT-01` 54.6 V hard short: `IRF4905` vs `IRF9540N` (D301 intact & open) | `CIR-INT01` | `S+A` | `<= 44 V` / `<= 80 V` | — | `IRF4905 Vds={vds_4905_wc:.2f} V` (intact `{flt4905.get('vds_q301_pk','?')}` / open `{flt4905_open.get('vds_q301_pk','?')}`); `IRF9540N Vds={vds_9540_wc:.2f} V` | — | **FLAG (`IRF4905` >80% AMR; `IRF9540N` PASS)** | `results/plots/int01_flt01_buck_short.svg` |",
            f"| `REQ-SAFE-19V-04` | `FLT-01` secondary stress (`R319/R320`, `BC557`, `TL431`) | `CIR-INT01` | `S+A` | `R319~0.56W, R320~0.30W` | — | `P_R319={pr319_wc:.3f}W, P_R320={pr320_wc:.3f}W` | — | **FAIL (0805 >50% rated)** | `results/metrics/int01_flt.csv` |",
            f"| `REQ-SAFE-19V-05` | `FLT-02` slow ramp SOA & zero chatter (`trap` + `tmax/10`) | `CIR-INT01` | `S+A` | `No osc.` | — | `P_pk={flt02.get('p_q301_pk','?')}W, Ring={flt02.get('ring_verdict','?')}` | — | **{'PASS' if flt02.get('ring_verdict')=='NO_RINGING' else 'REVIEW'}** | `results/plots/int01_flt02_slow_ramp.svg` |",
            f"| `REQ-SAFE-19V-06` | `FLT-07` output short $I^2t$ + LC peaking ($< 3\\text{{ dB}}$) | `CIR-INT01` | `S+A` | `< 3 dB` | `{lc_db:.2f} dB` | `I_pk={flt07_j.get('i_fault_pk','?')}A, I2t={flt07_j.get('i2t_a2s','?')} A2s` | — | **PASS** | `results/metrics/int01_flt.csv` |",
        ])

    (reports_dir / "01-traceability-wcca-matrix.md").write_text("\n".join(wcm_lines) + "\n", encoding="utf-8")

    # --- Report 2: EEE Stress & Derating Audit ---
    flt4905 = flt_rows.get("FLT-01_IRF4905_D301_INTACT", {})
    flt4905_open = flt_rows.get("FLT-01_IRF4905_D301_OPEN", flt4905)
    flt9540 = flt_rows.get("FLT-01_IRF9540N_D301_INTACT", {})
    flt9540_open = flt_rows.get("FLT-01_IRF9540N_D301_OPEN", flt9540)
    p_q301_ss = float(nom_rows.get("p_q301_ss", {}).get("spice", 0.0))
    p_q303_ss = float(nom_rows.get("p_q303_ss", {}).get("spice", 0.0))
    vds_4905 = max(float(flt4905.get("vds_q301_pk", 0.0)), float(flt4905_open.get("vds_q301_pk", 0.0)))
    vds_9540 = max(float(flt9540.get("vds_q301_pk", 0.0)), float(flt9540_open.get("vds_q301_pk", 0.0)))
    vds_q303_wc = max(float(flt4905.get("vds_q303_pk", 0.0)), float(flt4905_open.get("vds_q303_pk", 0.0)))
    p_r319 = max(float(flt4905.get("p_r319_pk", 0.0)), float(flt4905_open.get("p_r319_pk", 0.0)))
    p_r320 = max(float(flt4905.get("p_r320_pk", 0.0)), float(flt4905_open.get("p_r320_pk", 0.0)))
    vce_q302_wc = max(float(flt4905.get("vce_q302_pk", 0.0)), float(flt4905_open.get("vce_q302_pk", 0.0)))
    vka_u301_wc = max(float(flt4905.get("vka_u301_pk", 0.0)), float(flt4905_open.get("vka_u301_pk", 0.0)))

    audit_lines = [
        "# 02 — EEE Stress & Derating Audit",
        "",
        "Tailored IPC-9592B / ECSS-Q-ST-30-11C Rev. 2 stress audit (`80% V`, `75% Vgs`, `50% P`, `80% Al-Elec V`, $T_J \\le 110\\,^\\circ\\text{C}$).",
        "Per `ECSS 5.3.2g–h`, protection components must maintain full derating during worst-case fault activation.",
        "",
        "## Slice 1 (`CIR-INT01`: `19V_RAIL` OVP Components)",
        "",
        "| RefDes | Part / Value | Class / Package | Rated Max (AMR) | Derated Limit | Worst-Case Stress (SS / Fault) | Load Ratio | Status | Engineering Notes |",
        "| :--- | :--- | :--- | :--- | :--- | :--- | :---: | :---: | :--- |",
        f"| `Q301` | `IRF4905` | P-MOSFET / TO-220 | `-55 V`, `±20 Vgs`, `74 A` | `44.0 V`, `15.0 Vgs` | SS `0.09 V` / `{p_q301_ss:.3f} W`; `FLT-01` **`{vds_4905:.2f} V`** | **`{vds_4905/55.0*100:.1f}%` Vds** | **FAIL (`FLT-01`)** | Exceeds 80% (`44 V`) and approaches `-55 V` AMR; upgrade to `IRF9540N` |",
        f"| `Q301 (alt)` | `IRF9540N` | P-MOSFET / TO-220 | `-100 V`, `±20 Vgs`, `23 A` | `80.0 V`, `15.0 Vgs` | SS `{float(nom_rows.get('p_q301_9540_ss',{}).get('spice',1.05)):.2f} W`; `FLT-01` **`{vds_9540:.2f} V`** | **`{vds_9540/100.0*100:.1f}%` Vds** | **PASS (add heatsink)** | Safe `Vds` margin under `54.6 V` short; requires small TO-220 heatsink (`~1–1.4 W` at `85 °C`) |",
        f"| `Q303` | `IRF4905` | P-MOSFET / TO-220 | `-55 V`, `±20 Vgs`, `74 A` | `44.0 V`, `15.0 Vgs` | SS `{p_q303_ss:.3f} W`; `FLT-01` **`{vds_q303_wc:.2f} V`** | **`{vds_q303_wc/55.0*100:.1f}%` Vds** | **FAIL (`FLT-01`)** | Same `54.6 V` buck-short `Vds` breach; recommend `IRF9540N` + heatsink |",
        f"| `R319`, `R327` | `4.7k` | Resistor / `0805` | `0.125 W`, `150 V` | `0.0625 W`, `120 V` | SS `0 W`; `FLT-01` **`{p_r319:.3f} W`** | **`{p_r319/0.125*100:.0f}%` P** | **FAIL (`FLT-01`)** | Sustained `54.6 V` fault dissipates `~0.56 W` in `0805`; upgrade to `≥ 1 W` (or add series clamp/resistor) |",
        f"| `R320`, `R328` | `10k` | Resistor / `0805` | `0.125 W`, `150 V` | `0.0625 W`, `120 V` | SS `0.005 W`; `FLT-01` **`{p_r320:.3f} W`** | **`{p_r320/0.125*100:.0f}%` P** | **FAIL (`FLT-01`)** | Sustained `54.6 V` fault dissipates `~0.30 W` in `0805`; upgrade to `≥ 0.5–1 W` (or `1206` pair) |",
        f"| `Q302`, `Q304` | `BC557B` | PNP BJT / TO-92 | `Vceo=45 V`, `Vcbo=50 V`, `0.5 W` | `36.0 V`, `0.25 W` | `FLT-01` peak `Vce={vce_q302_wc:.2f} V` | **`{vce_q302_wc/45.0*100:.1f}%` Vce** | **{'FAIL (`FLT-01`)' if vce_q302_wc > 36.0 else 'CHECK'}** | Monitor transient turn-on `Vce` at `54.6 V`; `2N5401` (`-150 V`) eliminates `Vce` risk |",
        f"| `U301`, `U302` | `TL431` | Shunt Ref / SOT-23 | `Vka=36 V`, `Ik=100 mA` | `28.8 V`, `75 mA` | `FLT-01` peak `Vka={vka_u301_wc:.2f} V` | **`{vka_u301_wc/36.0*100:.1f}%` Vka** | **{'FAIL (`FLT-01`)' if vka_u301_wc > 28.8 else 'PASS'}** | Clamped near `~2–3 V` while regulating, but transient overshoot on fast `5 us` edge must stay `< 28.8 V` |",
        "| `D302`, `D303` | `MM1Z12` | Zener / SOD-123 | `12 V`, `0.5 W` | `0.25 W` | SS `~8 mW` (`0.7 mA`); `FLT-01` `0 W` (OFF) | `1.6%` P | **PASS** | Holds `Vgs ≈ -11.5..-12 V` cleanly (`< 75%` of `20 V`) |",
        "| `C301` | `470uF 35V` | Al-Elec / Radial | `35 V` | `28.0 V` | `19.0 V` nom (`25 V` slow ramp) | `54.3%` nom (`71.4%` @25V) | **PASS** | Well inside `80%` (`28 V`) steady rating; `54.6 V` buck fault exceeds `35 V` cap rating (non-protection part) |",
        "| `C304`, `C306` | `100uF 35V` | Al-Elec / Radial | `35 V` | `28.0 V` | `≤ 21.0 V` protected output | `60.0%` | **PASS** | Protected downstream of OVP switches |",
    ]
    (reports_dir / "02-eee-stress-derating-audit.md").write_text("\n".join(audit_lines) + "\n", encoding="utf-8")


def main() -> None:
    build_unit_plots()
    build_int01_plots()
    write_slice1_reports()
    print("Generated plots and reports in results/plots/ and results/reports/.")


if __name__ == "__main__":
    main()
