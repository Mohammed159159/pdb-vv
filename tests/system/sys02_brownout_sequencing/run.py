"""System V&V runner for CIR-SYS02 (sys02_brownout_sequencing: TC-SYS02-SEQ, FLT-06a)."""

from __future__ import annotations

import csv
from pathlib import Path
import yaml

from sim.engines.faults import check_trap_ringing
from sim.engines.ngspice_runner import REPO_ROOT, parse_wrdata, run_deck_text

WORK_DIR = REPO_ROOT / "results" / "raw" / "system" / "sys02_brownout_sequencing"
METRICS_DIR = REPO_ROOT / "results" / "metrics"


def _common_includes() -> str:
    return """.include "models/vendor/PN2222A.lib"
.include "models/vendor/BC557B.lib"
.include "models/vendor/2N7002.lib"
.include "models/vendor/1_5KE15A.lib"
.include "models/vendor/SMBJ6_0A.lib"
.include "models/vendor/BAT54S.lib"
.include "models/vendor/LED_GREEN.lib"
.include "models/vendor/AMS1117_3V3.lib"
.include "models/vendor/TL431.lib"
.include "models/vendor/BT151_600R.lib"
.include "models/wrappers/bjt_npn_tol.sub"
.include "models/wrappers/bjt_pnp_tol.sub"
.include "models/wrappers/nmos_tol.sub"
.include "models/wrappers/zener_tol.sub"
.include "models/wrappers/tl431_tol.sub"
.include "models/wrappers/scr_tol.sub"
.include "models/wrappers/ntc_tol.sub"
.include "models/wrappers/ldo_tol.sub"
.include "sim/stimuli/adc_pin_esd.inc"
.include "sim/dut/int03_relay_drivers.sub"
.include "sim/dut/int02_adc_estop_clamps.sub"
.include "sim/dut/int04_3v3_ldo_crowbar.sub\""""


def _run_seq_case(
    stem: str,
    tc: float,
    v12_expr: str,
    v5_expr: str,
    v5_ldo_expr: str,
    vdd_esp_expr: str,
    estop_expr: str,
    g11_on: bool,
    g14_on: bool,
    t_end_ms: float,
    t_meas_start_ms: float,
    t_meas_end_ms: float,
    tmax: str = "2u",
    wave_rel: str | None = None,
    opt_inc: str = "sim/options/default_trap.inc",
) -> tuple[dict[str, float], str]:
    wr_line = (
        f"wrdata {wave_rel} v(V12_BUCK) v(V5_RAIL) v(V3V3_OUT) v(VDD_ESP) v(LGRIP_IN) v(ESTOP_OK) v(NTC_48V) i_q401_ua i_esd_seq_ma"
        if wave_rel
        else ""
    )
    g11_src = "B_g11_cmd N_G11_CMD 0 V = { V(VDD_ESP) }" if g11_on else "V_g11_cmd N_G11_CMD 0 DC 0"
    g14_src = "B_g14_cmd N_G14_CMD 0 V = { V(VDD_ESP) }" if g14_on else "V_g14_cmd N_G14_CMD 0 DC 0"

    def _build_deck(inc_file: str) -> str:
        return f"""* TC-SYS02-SEQ {stem} T={tc} C ({inc_file})
.include "{inc_file}"
{_common_includes()}
.temp {tc}

* Independent power rails & ESP32 VDD_ESP domain
V_12v V12_BUCK 0 {v12_expr}
V_5v V5_RAIL 0 {v5_expr}
V_5v_ldo V5_LDO_IN 0 {v5_ldo_expr}
V_vdd VDD_ESP 0 {vdd_esp_expr}
V_estop ESTOP_LOOP 0 {estop_expr}

* Coupled INT04 (3.3V LDO), INT02 (E-Stop & 3V3 pullups), and INT03 (Relays)
X_int04 V5_LDO_IN V3V3_OUT V_LDO_OUT GPIO_PU_I2C 0 INT04_3V3_LDO_CROWBAR c503_esr=0.5 f501_r=350m
R_ldo_load V3V3_OUT 0 66
V_am_i2c GPIO_PU_I2C N_I2C_ESD DC 0
X_esd_i2c N_I2C_ESD VDD_ESP 0 ADC_PIN_ESD

X_int02 N_D48 V12_BUCK ESTOP_LOOP V5_RAIL V3V3_OUT N_VS48 N_VS12 N_VS19 N_VS5 N_BTN BUS_VOLTAGE ESTOP_OK ADC_V19 ADC_V5 ACT_I V12_I V19_I V5_I NTC_48V ON_OFF_BTN 0 0 INT02_ADC_ESTOP_CLAMPS
V_d48 N_D48 0 DC 0
V_s48 N_VS48 0 DC 2.5
V_s12 N_VS12 0 DC 2.5
V_s19 N_VS19 0 DC 2.5
V_s5  N_VS5  0 DC 2.5
R_btn N_BTN 0 100Meg
X_esd_bus BUS_VOLTAGE V3V3_OUT 0 ADC_PIN_ESD
X_esd_ad19 ADC_V19 VDD_ESP 0 ADC_PIN_ESD
X_esd_ad5 ADC_V5 VDD_ESP 0 ADC_PIN_ESD
X_esd_v12i V12_I VDD_ESP 0 ADC_PIN_ESD
X_esd_v19i V19_I VDD_ESP 0 ADC_PIN_ESD
V_am_estop ESTOP_OK N_EST_IN DC 0
X_esd_est N_EST_IN VDD_ESP 0 ADC_PIN_ESD
V_am_ntc NTC_48V N_NTC_IN DC 0
X_esd_ntc N_NTC_IN VDD_ESP 0 ADC_PIN_ESD
V_am_btn ON_OFF_BTN N_BTN_IN DC 0
X_esd_btn N_BTN_IN VDD_ESP 0 ADC_PIN_ESD

X_int03 V5_RAIL V12_BUCK RLY_LGRIP LGRIP_IN RELAY_PIN RELAY_IN V5_RAIL V5_ARM_L 0 0 INT03_RELAY_DRIVERS
R_rm4v LGRIP_IN 0 1k
R_j409_pu V5_RAIL N_RELAY_PU 1k
V_am_q401 N_RELAY_PU RELAY_IN DC 0

* MCU GPIO drivers: CMOS outputs track VDD_ESP when ON (0 V when OFF) with smooth High-Z transition below 2.8 V
{g11_src}
{g14_src}
G_g11 N_G11_CMD RLY_LGRIP VALUE = {{ V(N_G11_CMD, RLY_LGRIP) * (1e-7 + 0.02 * 0.5 * (1.0 + tanh((V(VDD_ESP) - 2.8) / 0.1))) }}
G_g14 N_G14_CMD RELAY_PIN VALUE = {{ V(N_G14_CMD, RELAY_PIN) * (1e-7 + 0.02 * 0.5 * (1.0 + tanh((V(VDD_ESP) - 2.8) / 0.1))) }}
C_tr_g11 RLY_LGRIP 0 20p
C_tr_g14 RELAY_PIN 0 20p
X_esd_g11 RLY_LGRIP VDD_ESP 0 ADC_PIN_ESD
X_esd_g14 RELAY_PIN VDD_ESP 0 ADC_PIN_ESD

.control
  unset askquit
  set wr_singlescale
  set wr_vecnames
  option numdgt=7
  tran {tmax} {t_end_ms}m 0 {tmax}
  if $sim_status = 1
    quit 1
  end
  let i_q401_ua = i(V_am_q401) * 1e6
  let v_gpio_unpow_max = max(max(v(NTC_48V), v(ON_OFF_BTN)), max(v(GPIO_PU_I2C), v(ESTOP_OK)))
  let i_esd_seq_ma = max(max(abs(i(V_am_ntc)), abs(i(V_am_btn))), max(abs(i(V_am_i2c)), abs(i(V_am_estop)))) * 1e3
  meas tran v_lgrip_seq_max MAX v(LGRIP_IN) FROM={t_meas_start_ms}m TO={t_meas_end_ms}m
  meas tran i_q401_seq_max MAX i_q401_ua FROM={t_meas_start_ms}m TO={t_meas_end_ms}m
  meas tran v_gpio_unpowered_max MAX v_gpio_unpow_max FROM={t_meas_start_ms}m TO={t_meas_end_ms}m
  meas tran i_esd_seq_max MAX i_esd_seq_ma FROM={t_meas_start_ms}m TO={t_meas_end_ms}m
  print v_lgrip_seq_max i_q401_seq_max v_gpio_unpowered_max i_esd_seq_max
  {wr_line}
  quit 0
.endc
.end
"""

    try:
        return run_deck_text(_build_deck(opt_inc), WORK_DIR, stem, timeout=120).measurements, "trap"
    except RuntimeError as exc:
        if "Timestep too small" not in str(exc):
            raise
        return (
            run_deck_text(
                _build_deck("sim/options/stiff_gear.inc"), WORK_DIR, f"{stem}_gear", timeout=120
            ).measurements,
            "gear",
        )


def run() -> bool:
    cfg = yaml.safe_load((Path(__file__).parent / "config.yaml").read_text(encoding="utf-8"))
    acc = cfg["acceptance"]
    rows: list[dict[str, str]] = []

    scenarios = [
        (
            "SEQ1_12V_FIRST",
            25,
            "PULSE(0 12 0.5m 2m 2m 10m 20m)",
            "DC 0",
            "DC 0",
            "DC 0",
            "PULSE(0 12 0.5m 2m 2m 10m 20m)",
            False,
            False,
            8.0,
            0.0,
            8.0,
            None,
        ),
        (
            "SEQ2_5V_12V_LIVE_3V3_DEAD",
            25,
            "PULSE(0 12 0.5m 1.5m 1.5m 10m 20m)",
            "PULSE(0 5 0.5m 2m 2m 10m 20m)",
            "DC 0",
            "DC 0",
            "PULSE(0 12 0.5m 1.5m 1.5m 10m 20m)",
            False,
            False,
            8.0,
            0.0,
            8.0,
            None,
        ),
        (
            "SEQ3_3V3_BROWNOUT_WHILE_ON_25C",
            25,
            "DC 12",
            "DC 5",
            "PULSE(5 0 2m 1m 1m 8m 20m)",
            "PULSE(3.3 0 2m 1m 1m 8m 20m)",
            "DC 12",
            True,
            True,
            8.0,
            2.4,
            8.0,
            "results/metrics/sys02_brownout_wave.csv",
        ),
        (
            "SEQ3_3V3_BROWNOUT_WHILE_ON_85C",
            85,
            "DC 12",
            "DC 5",
            "PULSE(5 0 2m 1m 1m 8m 20m)",
            "PULSE(3.3 0 2m 1m 1m 8m 20m)",
            "DC 12",
            True,
            True,
            8.0,
            2.4,
            8.0,
            None,
        ),
        (
            "SEQ3_3V3_BROWNOUT_WHILE_ON_0C",
            0,
            "DC 12",
            "DC 5",
            "PULSE(5 0 2m 1m 1m 8m 20m)",
            "PULSE(3.3 0 2m 1m 1m 8m 20m)",
            "DC 12",
            True,
            True,
            8.0,
            2.4,
            8.0,
            None,
        ),
        (
            "SEQ4_5V_BROWNOUT_12V_LIVE",
            25,
            "DC 12",
            "PULSE(5 0 2m 2m 2m 8m 20m)",
            "PULSE(5 0 2m 2m 2m 8m 20m)",
            "PULSE(3.3 0 2.5m 1.5m 1.5m 8m 20m)",
            "DC 12",
            True,
            True,
            8.0,
            3.2,
            8.0,
            None,
        ),
        (
            "SEQ5_ESTOP_TOGGLE_DURING_RAMP",
            25,
            "PULSE(0 12 0.5m 5m 5m 10m 20m)",
            "PULSE(0 5 0.5m 5m 5m 10m 20m)",
            "PULSE(0 5 0.5m 5m 5m 10m 20m)",
            "DC 0",
            "PULSE(12 0 1.5m 0.2m 0.2m 2m 6m)",
            False,
            False,
            8.0,
            0.0,
            8.0,
            None,
        ),
        (
            "SEQ6_SEPARATE_3V3_SKEW_5MS",
            25,
            "DC 12",
            "PULSE(0 5 0.5m 1m 1m 12m 20m)",
            "PULSE(0 5 0.5m 1m 1m 12m 20m)",
            "PULSE(0 3.3 5.5m 1m 1m 10m 20m)",
            "DC 12",
            False,
            False,
            8.0,
            0.5,
            5.5,
            "results/metrics/sys02_skew_wave.csv",
        ),
    ]

    for idx, (sc, tc, v12, v5, v5l, vesp, est, g11, g14, tend, t0, t1, wrel) in enumerate(scenarios):
        m, solver_used = _run_seq_case(
            f"sys02_s{idx}",
            tc,
            v12,
            v5,
            v5l,
            vesp,
            est,
            g11,
            g14,
            tend,
            t0,
            t1,
            "2u",
            wrel,
        )
        vlg = float(m["v_lgrip_seq_max"])
        iq = float(m["i_q401_seq_max"])
        vg_unp = float(m["v_gpio_unpowered_max"])
        iesd = float(m["i_esd_seq_max"])

        ok_relay = vlg < acc["v_lgrip_seq_max_v"] and iq < acc["i_q401_seq_max_ua"]
        ok_esd = vg_unp <= acc["v_gpio_unpowered_max_v"] and iesd < acc["i_esd_seq_max_ma"]
        status = "PASS" if (ok_relay and ok_esd) else "FLAG_UNPOW_ESD_OR_RELAY"

        rows.append(
            {
                "scenario": sc,
                "temp_c": str(tc),
                "solver": solver_used,
                "v_lgrip_seq_max_v": f"{vlg:.4f}",
                "i_q401_seq_max_ua": f"{iq:.2f}",
                "v_gpio_unpowered_max_v": f"{vg_unp:.4f}",
                "i_esd_seq_max_ma": f"{iesd:.4f}",
                "status": status,
            }
        )

    # Cross-check SEQ3_25C with stiff_gear.inc vs default_trap.inc + tmax/10 check
    m_gear, _ = _run_seq_case(
        "sys02_seq3_gear_chk",
        25,
        "DC 12",
        "DC 5",
        "PULSE(5 0 2m 1m 1m 8m 20m)",
        "PULSE(3.3 0 2m 1m 1m 8m 20m)",
        "DC 12",
        True,
        True,
        8.0,
        2.4,
        8.0,
        "2u",
        "results/raw/system/sys02_brownout_sequencing/sys02_seq3_gear_chk.csv",
        opt_inc="sim/options/stiff_gear.inc",
    )
    print(f"SYS02 SEQ3 25C trap vs gear: gear v_lgrip={m_gear['v_lgrip_seq_max']:.4f} V")

    # tmax/10 check on SEQ3 brownout
    _run_seq_case(
        "sys02_seq3_fine",
        25,
        "DC 12",
        "DC 5",
        "PULSE(5 0 2m 1m 1m 8m 20m)",
        "PULSE(3.3 0 2m 1m 1m 8m 20m)",
        "DC 12",
        True,
        True,
        8.0,
        2.4,
        8.0,
        "200n",
        "results/raw/system/sys02_brownout_sequencing/sys02_seq3_fine.csv",
    )
    dn = parse_wrdata(METRICS_DIR / "sys02_brownout_wave.csv")
    df = parse_wrdata(REPO_ROOT / "results/raw/system/sys02_brownout_sequencing/sys02_seq3_fine.csv")
    ring = check_trap_ringing(dn["time"], dn["v(lgrip_in)"], df["time"], df["v(lgrip_in)"], 2.5e-3, 7.0e-3)
    print(f"SYS02 SEQ3 brownout tmax/10 check: {ring['verdict']} (pp={ring['pp_nom_v']*1e3:.3f} mV)")

    METRICS_DIR.mkdir(parents=True, exist_ok=True)
    with (METRICS_DIR / "sys02_sequencing.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    print(f"TC-SYS02-SEQ: {len(rows)} scenarios saved to results/metrics/sys02_sequencing.csv")
    return all(r["status"] == "PASS" for r in rows)


if __name__ == "__main__":
    ok = run()
    print(f"CIR-SYS02 execution gate: {'PASS' if ok else 'FAIL'}")
