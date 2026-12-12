"""System V&V runner for CIR-SYS03 (sys03_fault_propagation: TC-SYS03-PROP, FLT-03 + FLT-04 + ADC_V19)."""

from __future__ import annotations

import csv
from pathlib import Path
import yaml

from sim.engines.faults import check_trap_ringing
from sim.engines.ngspice_runner import REPO_ROOT, parse_wrdata, run_deck_text

WORK_DIR = REPO_ROOT / "results" / "raw" / "system" / "sys03_fault_propagation"
METRICS_DIR = REPO_ROOT / "results" / "metrics"


def _common_includes() -> str:
    return """.include "models/vendor/BAT54S.lib"
.include "models/vendor/LED_GREEN.lib"
.include "models/vendor/AMS1117_3V3.lib"
.include "models/vendor/1N4730A.lib"
.include "models/wrappers/zener_tol.sub"
.include "models/wrappers/ntc_tol.sub"
.include "models/wrappers/ldo_tol.sub"
.include "sim/stimuli/adc_pin_esd.inc"
.include "sim/dut/int02_adc_estop_clamps.sub"
.include "sim/dut/int04_3v3_ldo_crowbar.sub\""""


def _run_prop_case(
    stem: str,
    v48_expr: str,
    v12_estop_expr: str,
    v19_expr: str,
    i_3v3_load_a: float,
    add_clamps: bool,
    tmax: str = "500n",
    wave_rel: str | None = None,
) -> dict[str, float]:
    clamp_block = (
        """* Recommended ECO: BAT54S clamps on ESTOP_OK & ADC_V19 to V3V3_OUT and GNDA
X_d_est_fix 0 V3V3_OUT ESTOP_OK BAT54S_TOL vf_err=0
X_d_adc19_fix 0 V3V3_OUT ADC_V19 BAT54S_TOL vf_err=0"""
        if add_clamps
        else "* As-built PDB_MERGED: ESTOP_OK & ADC_V19 have no external BAT54S clamp"
    )
    wr_line = (
        f"wrdata {wave_rel} v(V3V3_OUT) v(BUS_VOLTAGE) v(ESTOP_OK) v(ADC_V19) i_esd_gpio15_ma i_esd_ads_ma"
        if wave_rel
        else ""
    )
    deck = f"""* TC-SYS03-PROP {stem} (I_3v3={i_3v3_load_a*1e3:.1f}mA, clamps={add_clamps})
.include "sim/options/default_trap.inc"
{_common_includes()}
.temp 25.0

V_5v V5_RAIL 0 DC 5.0
V_vdd VDD_ESP 0 DC 3.30
V_48 V48_ACT 0 {v48_expr}
V_est ESTOP_LOOP 0 {v12_estop_expr}
V_19 V19_BUS 0 {v19_expr}

* Lightly loaded non-sinking 3.3V LDO (U501 AMS1117-3.3 -> F501 -> D501 1N4730A)
X_int04 V5_RAIL V3V3_OUT V_LDO_OUT GPIO_PULLUPS 0 INT04_3V3_LDO_CROWBAR c503_esr=0.5 f501_r=350m
I_3v3_load V3V3_OUT 0 DC {i_3v3_load_a}
X_esd_pu GPIO_PULLUPS VDD_ESP 0 ADC_PIN_ESD

* Coupled INT02 sensing/clamp network powered from V3V3_OUT
X_int02 V48_ACT V19_BUS ESTOP_LOOP V5_RAIL V3V3_OUT N_VS48 N_VS12 N_VS19 N_VS5 N_BTN BUS_VOLTAGE ESTOP_OK ADC_V19 ADC_V5 ACT_I V12_I V19_I V5_I NTC_48V ON_OFF_BTN 0 0 INT02_ADC_ESTOP_CLAMPS
V_s48 N_VS48 0 DC 2.5
V_s12 N_VS12 0 DC 2.5
V_s19 N_VS19 0 DC 2.5
V_s5  N_VS5  0 DC 2.5
R_btn N_BTN 0 100Meg

{clamp_block}

* ADS1115 (powered by V3V3_OUT) and ESP32-S3 (powered by VDD_ESP) ESD pin models
V_am_bus BUS_VOLTAGE N_BUS_ESD DC 0
X_esd_bus N_BUS_ESD V3V3_OUT 0 ADC_PIN_ESD

V_am_est ESTOP_OK N_EST_ESD DC 0
X_esd_est N_EST_ESD VDD_ESP 0 ADC_PIN_ESD

V_am_ad19 ADC_V19 N_AD19_ESD DC 0
X_esd_ad19 N_AD19_ESD VDD_ESP 0 ADC_PIN_ESD

X_esd_ad5 ADC_V5 VDD_ESP 0 ADC_PIN_ESD
X_esd_v12 V12_I VDD_ESP 0 ADC_PIN_ESD
X_esd_v19 V19_I VDD_ESP 0 ADC_PIN_ESD
X_esd_ntc NTC_48V VDD_ESP 0 ADC_PIN_ESD
X_esd_btn ON_OFF_BTN VDD_ESP 0 ADC_PIN_ESD

.control
  unset askquit
  set wr_singlescale
  set wr_vecnames
  option numdgt=7
  tran {tmax} 10.5m 0 {tmax}
  if $sim_status = 1
    quit 1
  end
  let i_esd_ads_ma = abs(i(V_am_bus)) * 1e3
  let i_esd_gpio15_ma = abs(i(V_am_est)) * 1e3
  let i_esd_gpio6_ma = abs(i(V_am_ad19)) * 1e3
  meas tran v_3v3_peak MAX v(V3V3_OUT) FROM=0.05m TO=10.5m
  meas tran v_bus_voltage_pk MAX v(BUS_VOLTAGE) FROM=0.05m TO=10.5m
  meas tran v_estop_ok_pk MAX v(ESTOP_OK) FROM=0.05m TO=10.5m
  meas tran v_adcv19_pk MAX v(ADC_V19) FROM=0.05m TO=10.5m
  meas tran i_esd_gpio15_pk MAX i_esd_gpio15_ma FROM=0.05m TO=10.5m
  meas tran i_esd_gpio6_pk MAX i_esd_gpio6_ma FROM=0.05m TO=10.5m
  meas tran i_esd_ads1115_pk MAX i_esd_ads_ma FROM=0.05m TO=10.5m
  print v_3v3_peak v_bus_voltage_pk v_estop_ok_pk v_adcv19_pk i_esd_gpio15_pk i_esd_gpio6_pk i_esd_ads1115_pk
  {wr_line}
  quit 0
.endc
.end
"""
    return run_deck_text(deck, WORK_DIR, stem, timeout=120).measurements


def run() -> bool:
    cfg = yaml.safe_load((Path(__file__).parent / "config.yaml").read_text(encoding="utf-8"))
    acc = cfg["acceptance"]
    rows: list[dict[str, str]] = []

    cases = [
        # (name, v48, v12_estop, v19, iload, clamps, wave)
        (
            "SCEN_A_48V_SURGE_94V_10MA",
            "PULSE(54.6 94 100u 10u 10u 10m 20m)",
            "DC 12",
            "DC 19",
            0.010,
            False,
            None,
        ),
        (
            "SCEN_A_48V_SURGE_94V_2MA_SLEEP",
            "PULSE(54.6 94 100u 10u 10u 10m 20m)",
            "DC 12",
            "DC 19",
            0.002,
            False,
            None,
        ),
        (
            "SCEN_B_ESTOP_21V_AS_BUILT",
            "DC 54.6",
            "PULSE(12 21 100u 10u 10u 10m 20m)",
            "DC 19",
            0.010,
            False,
            None,
        ),
        (
            "SCEN_B_ESTOP_25V_AS_BUILT",
            "DC 54.6",
            "PULSE(12 25 100u 10u 10u 10m 20m)",
            "DC 19",
            0.010,
            False,
            None,
        ),
        (
            "SCEN_B_ESTOP_21V_BAT54S_FIX",
            "DC 54.6",
            "PULSE(12 21 100u 10u 10u 10m 20m)",
            "DC 19",
            0.010,
            True,
            None,
        ),
        (
            "SCEN_B_ESTOP_25V_BAT54S_FIX",
            "DC 54.6",
            "PULSE(12 25 100u 10u 10u 10m 20m)",
            "DC 19",
            0.010,
            True,
            None,
        ),
        (
            "SCEN_C_COMBINED_AS_BUILT_10MA",
            "PULSE(54.6 94 100u 10u 10u 10m 20m)",
            "PULSE(12 21 100u 10u 10u 10m 20m)",
            "PULSE(19 54.6 100u 10u 10u 10m 20m)",
            0.010,
            False,
            "results/metrics/sys03_asbuilt_wave.csv",
        ),
        (
            "SCEN_C_COMBINED_BAT54S_FIX_10MA",
            "PULSE(54.6 94 100u 10u 10u 10m 20m)",
            "PULSE(12 21 100u 10u 10u 10m 20m)",
            "PULSE(19 54.6 100u 10u 10u 10m 20m)",
            0.010,
            True,
            "results/metrics/sys03_fault_prop_wave.csv",
        ),
        (
            "SCEN_C_COMBINED_BAT54S_FIX_2MA",
            "PULSE(54.6 94 100u 10u 10u 10m 20m)",
            "PULSE(12 21 100u 10u 10u 10m 20m)",
            "PULSE(19 54.6 100u 10u 10u 10m 20m)",
            0.002,
            True,
            None,
        ),
    ]

    for idx, (sc, v48, v12, v19, iload, clamps, wrel) in enumerate(cases):
        m = _run_prop_case(f"sys03_c{idx}", v48, v12, v19, iload, clamps, "1u", wrel)
        v3 = float(m["v_3v3_peak"])
        vbus = float(m["v_bus_voltage_pk"])
        vest = float(m["v_estop_ok_pk"])
        v19p = float(m["v_adcv19_pk"])
        i15 = float(m["i_esd_gpio15_pk"])
        i6 = float(m["i_esd_gpio6_pk"])
        iads = float(m["i_esd_ads1115_pk"])

        pins_ok = (vbus <= acc["v_pin_max_v"]) and (vest <= acc["v_pin_max_v"]) and (v19p <= acc["v_pin_max_v"])
        rail_ok = v3 <= acc["v_3v3_peak_max_v"]
        if rail_ok and pins_ok:
            status = "PASS"
        elif not rail_ok:
            status = "FAIL_3V3_PUMP"
        else:
            status = "FAIL_UNCLAMPED_PIN (>3.6V)"

        rows.append(
            {
                "scenario": sc,
                "v_3v3_peak_v": f"{v3:.4f}",
                "v_bus_voltage_pk_v": f"{vbus:.4f}",
                "v_estop_ok_pk_v": f"{vest:.4f}",
                "v_adcv19_pk_v": f"{v19p:.4f}",
                "i_esd_gpio15_pk_ma": f"{i15:.4f}",
                "i_esd_gpio6_pk_ma": f"{i6:.4f}",
                "i_esd_ads1115_pk_ma": f"{iads:.4f}",
                "status": status,
            }
        )

    # tmax/10 check on Scenario C fixed wave
    _run_prop_case(
        "sys03_c_fine",
        "PULSE(54.6 94 100u 10u 10u 10m 20m)",
        "PULSE(12 21 100u 10u 10u 10m 20m)",
        "PULSE(19 54.6 100u 10u 10u 10m 20m)",
        0.010,
        True,
        "100n",
        "results/raw/system/sys03_fault_propagation/sys03_fine_wave.csv",
    )
    dn = parse_wrdata(METRICS_DIR / "sys03_fault_prop_wave.csv")
    df = parse_wrdata(REPO_ROOT / "results/raw/system/sys03_fault_propagation/sys03_fine_wave.csv")
    ring = check_trap_ringing(dn["time"], dn["v(v3v3_out)"], df["time"], df["v(v3v3_out)"], 120e-6, 1.0e-3)
    print(f"SYS03 Scen C tmax/10 check: {ring['verdict']} (pp={ring['pp_nom_v']*1e3:.3f} mV)")

    METRICS_DIR.mkdir(parents=True, exist_ok=True)
    with (METRICS_DIR / "sys03_fault_prop.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    print(f"TC-SYS03-PROP: {len(rows)} scenarios saved to results/metrics/sys03_fault_prop.csv")
    return True


if __name__ == "__main__":
    ok = run()
    print(f"CIR-SYS03 execution gate: {'PASS' if ok else 'FAIL'}")
