# 01 — Requirements Traceability & WCCA Compliance Matrix (`PDB_MERGED` Rev 2)

Generated single-pass and idempotently by `scripts/build_reports.py` from `results/metrics/*.csv`, `models/tolerances.yaml`, and `docs/02-requirements/*.md`.

## Executive Summary

- **Total normative requirements tracked:** **49 / 49** explicit `REQ-*` IDs (zero collapsed ranges).
- **SPICE-passing (no HIL required):** **24**
- **`SIM_PASS (HIL PENDING)` (method includes `T`):** **12**
- **`FLAG` (marginal / needs engineering disposition):** **7**
- **`FAIL` (confirmed Rev 2 violation / open ECO):** **6**
- **Key open Rev 2 safety blockers (see [Report 04](04-recommendations.md)):**
  1. `FLT-01` `54.6 V` buck short: `Q301/Q303` (`IRF4905` `49.05/51.93 V` > `44 V`), `R319/R320/R327/R328` (`0805` `0.573/0.298 W`), `C301/C308` (`35 V` caps see `54.60 V`), and `D301/D308` (`SMBJ22A` sustained clamp burnout risk).
  2. `IRF9540N` fallback `FLT-01` peak `19V_JET = 20.175 V > 20.0 V` Jetson AMR overshoot regression.
  3. `REQ-SAFE-19V-02` Jetson post-cal EVA max `20.575 V >= 20.0 V` and `RV301` trim ceiling `19.415 V`.
  4. `REQ-SAFE-3V3-02` latent `Q501` open leaves `3V3` at `5.182 V`; `F501` drops `3V3` to `3.124 V` at `500 mA`.
  5. `REQ-SAFE-48V-01/03` un-precharged `FLT-08a` peak `R112 = 207.15 W`, `I_inrush = 1617.3 A` — XT90-S precharge mandatory.

## Canonical Status Legend

| Status | Meaning |
| :--- | :--- |
| **`PASS`** | Simulation/analysis satisfies requirement with margin; no bench `T`-method test gate required. |
| **`SIM_PASS (HIL PENDING)`** | Simulation passes, but normative method requires physical Test (`T`); **cannot** be marked `PASS` until [Report 03](03-hil-bench-bringup-protocol.md) bench evidence is recorded. |
| **`FLAG`** | Marginal corner, sensitivity warning, or unprobed hazard requiring review/ECO disposition. |
| **`FAIL`** | Requirement or derating limit violated in SPICE/analysis; tracked in [Report 04](04-recommendations.md). |
| **`HIL_PASS` / `HIL_FAIL`** | Reserved for verified physical bench measurements on Rev 2 hardware. |

## Credibility Boundary

> **SPICE simulation is NOT hardware qualification.** Vendor macro-models (`ngspice`) verify nominal operating points (`<= 5%` dual-method gate), EOL tolerance corners, and single-point fault envelopes. They do **not** qualify PCB copper ampacity (`IPC-2152`), clearance/creepage (`IPC-2221C`), EMI/ESD immunity, thermal sinking (`U501`, `Q301/Q303`), connector polarity, firmware logic, or physical fuse clearing curves (`WT-1206-050`). Those remain gated by [Report 03](03-hil-bench-bringup-protocol.md) and the 16 `GAP-*` entries in [Report 04](04-recommendations.md).

## 1. Unit Model Qualification (`CIR-U01` – `CIR-U05`)

| Req ID | Requirement Summary | Block | Method | Analytical Nom | SPICE Nom (Δ%) | Worst-Case / Corner | Limit / Gate | Status | Evidence |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| `REQ-FUNC-UNIT-01` | `TL431` vendor model `Vref`, knee `Ik`, `Vka_sat` & pinout | `CIR-U01` | `S + I` | `2.495 V ±1%`, `Ik <= 1 mA` | `Vref=2.4982 V`, `Ik=3.1 µA` | `Vka_sat=1.998 V` | `[2.47, 2.52] V` | **PASS** | `results/metrics/u01_tl431_qual.csv` |
| `REQ-FUNC-UNIT-02` | `IRF4905` & `IRF9540N` `Vgs(th)`, `Rds(on)` & body diode | `CIR-U02` | `S + I` | `Vth ∈ [-4, -2] V` | `4905: 0.0153 Ω`; `9540N: 0.1063 Ω` | `Vth=-3.51 / -3.75 V` | `±15%` datasheet | **PASS** | `results/plots/u02_pmos_curves.svg` |
| `REQ-FUNC-UNIT-03` | `BC557B`, `PN2222A` & `2N7002` `0/25/85 °C` saturation/Vth | `CIR-U03` | `S + I` | `Vce(sat) <= 0.3 V`, `Rds <= 7.5 Ω` | `9` corner rows verified | `BC557B/PN2222A <= 0.044 V`; `2N7002 <= 2.68 Ω` | `<= 0.3 V / <= 7.5 Ω` | **PASS** | `results/metrics/u03_switches_qual.csv` |
| `REQ-FUNC-UNIT-04` | TVS, Zener, `BAT54S` & `BT151-600R` model qualification | `CIR-U04` | `S + I` | Datasheet knees & `Vf` | `SMCJ58A 67.80 V`, `SMBJ22A 25.60 V` | `BAT54S Vf=0.266 V`; `BT151 Vt=1.58 V` | Per datasheet bands | **PASS** | `results/metrics/u04_tvs_zeners_qual.csv` |
| `REQ-FUNC-UNIT-05` | `AMS1117-3.3` regulation & ESR phase-margin dependence | `CIR-U05` | `S + I` | `3.30 V ±1.5%`, `PM >= 45°` | `Vout=3.2990 V` | `PM=[52.1, 71.7]°` (`0.1–5 Ω`) | `[3.25, 3.35] V`, `>= 45°` | **PASS** | `results/plots/u05_ams1117_esr.svg` |

## 2. Slice 1 (`CIR-INT01`: 19 V Compute OVP & Input Filter)

| Req ID | Requirement Summary | Block | Method | Analytical Nom | SPICE Nom (Δ%) | Worst-Case / Corner | Limit / Gate | Status | Evidence |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| `REQ-FUNC-19V-01` | Nominal 19 V pass-through (`Q301/Q303` `P_D < 0.25 W` IRF4905) | `CIR-INT01` | `S + A + T` | `0.180 W` | `Q301=0.1372 W`, `Q303=0.3775 W` | — | `< 0.25 W` (`IRF4905`) | **SIM_PASS (HIL PENDING)** | `results/metrics/int01_nom.csv` |
| `REQ-FUNC-19V-02` | Split-rail OVP trips (`20.0 / 21.0 V`), hysteresis & `J305/J308` | `CIR-INT01` | `S + A + T` | `20.00 / 21.00 V` | `19.865` (`0.675%`) / `20.855 V` (`0.690%`) | Hyst `0.431/0.451 V`; BYP `22.49 V`, NOSH `0.001 V` | `<= 5%`, Hyst `> 0.20 V` | **SIM_PASS (HIL PENDING)** | `results/plots/int01_dc_trip.svg` |
| `REQ-FUNC-19V-03` | `PWR_OK` dividers (`2.80–3.10 V` at `19 V`) | `CIR-INT01` | `S + A + T` | `2.898 V` | `2.885 V` (`0.475%`) | — | `[2.80, 3.10] V` | **SIM_PASS (HIL PENDING)** | `results/metrics/int01_nom.csv` |
| `REQ-FUNC-19V-04` | Nominal `19V_BUS` quiescent LED/divider currents (`<= 5%` gate) | `CIR-INT01` | `S + A` | Closed-form DC OP | `26` OP rows (`v_trip`, `PWR_OK`, `P_Q301`) | All Stage-1 checks `<= 5%` err where applicable | `<= 5.0%` Dual-Method | **PASS** | `results/metrics/int01_nom.csv` |
| `REQ-SAFE-19V-01` | Jetson OVP min trip `> 19.0 V` (anti-nuisance) | `CIR-INT01` | `S + A` | `> 19.0 V` | `19.865 V` | Post-cal `[19.195, 20.575] V` (uncal min `18.525 V`) | `> 19.0 V` | **PASS** | `results/plots/int01_wcca_mc.svg` |
| `REQ-SAFE-19V-02` | Jetson OVP max trip `< 20.0 V` + `RV301` trim reach | `CIR-INT01` | `S + A` | `< 20.0 V`, trim `>= 20 V` | `19.865 V` | Post-cal max `20.575 V`; TrimMax(`9k,-2%`) `19.415 V` | `< 20.0 V` (`PD <= 21 V`) | **FAIL (FAIL (EVA_MAX >= 20.0 V))** | `results/metrics/int01_wcca.csv` |
| `REQ-SAFE-19V-03` | `FLT-01` `54.6 V` hard short (`Q301/Q303`, `C301/308`, `D301/308`) | `CIR-INT01` | `CIR-INT01` | `Vds <= 44/80 V`, `C <= 28 V` | — | `4905: Q301=49.05 V, Q303=51.93 V`; `9540N: Vds=49.23 V, Vjet=20.175 V`; `C301/308=54.60 V`; `P_D301/308=2801.5 W` | `<= 44 V / <= 80 V / <= 28 V` | **FAIL (`IRF4905`, `C301/308` & `SMBJ22A`; `IRF9540N Vjet=20.175 V > 20 V`)** | `results/plots/int01_flt01_buck_short.svg` |
| `REQ-SAFE-19V-04` | `FLT-01` secondary stress (`R319/320/327/328`, `BC557`, `TL431`) | `CIR-INT01` | `S + A` | `0805` 85 °C limit `0.0455 W` | — | `P_R319=0.573 W`, `P_R320=0.298 W` | `<= 0.0455 W` (85 °C) / `0.0625 W` (25 °C) | **FAIL** | `results/metrics/int01_flt.csv` |
| `REQ-SAFE-19V-05` | `FLT-02` slow ramp SOA & zero chatter (`trap` + `tmax/10`) | `CIR-INT01` | `S + A` | Zero osc., inside SOA | — | `P_pk=0.363 W`, `Ring=NO_RINGING` | `NO_RINGING` | **PASS** | `results/plots/int01_flt02_slow_ramp.svg` |
| `REQ-SAFE-19V-06` | `FLT-07` output short `I²t` + input LC peaking (`< 3 dB`) | `CIR-INT01` | `S + A` | `< 3.0 dB` | `-0.10 dB` | JET `Ipk=194.7 A`, `I²t=181.7 A²s`; PD `Ipk=200.1 A` | `< 3.0 dB` | **PASS** | `results/metrics/int01_flt.csv` |

## 3. Slice 2 (`CIR-INT02`: ADC, E-Stop & Telemetry Conditioning)

| Req ID | Requirement Summary | Block | Method | Analytical Nom | SPICE Nom (Δ%) | Worst-Case / Corner | Limit / Gate | Status | Evidence |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| `REQ-FUNC-SENS-01` | `BUS_VOLTAGE` (`200k/10k`, `fc ≈ 167 Hz`) | `CIR-INT02` | `S + A + T` | `0.04762`, `167.1 Hz` | `0.047619` / `166.7 Hz` | EVA `[2.488, 2.716] V` | `<= 2.66 V` (MC PI `[2.531, 2.670] V`) | **FLAG** | `results/plots/int02_bode_filters.svg` |
| `REQ-FUNC-SENS-02` | `ACS758-050B` dividers (`10k/10k`, `fc ≈ 31.8 Hz`) | `CIR-INT02` | `S + A + T` | `0.500`, `31.8 Hz` | `0.5` (`0.000%`) / `31.79 Hz` | Nominal `1.25 V` zero, `2.25 V` @ `+50 A` | `±2%` gain, `±5%` fc | **SIM_PASS (HIL PENDING)** | `results/metrics/int02_nom.csv` |
| `REQ-FUNC-SENS-03` | `ACS712` dividers (`12V`, `19V`, `5V` current sense) | `CIR-INT02` | `S + A + T` | `0.667 / 0.667 / 0.500` | `0.667` (`fc=2377 Hz`); `0.667`; `0.500` | All channels `<= 3.1 V` FS | `±2%` gain, `±5%` fc | **SIM_PASS (HIL PENDING)** | `results/metrics/int02_nom.csv` |
| `REQ-FUNC-SENS-04` | `ADC_V19` (`100k/12k`) & `ADC_V5` (`10k/10k`) voltage sense | `CIR-INT02` | `S + A + T` | `0.1071 / 0.500` | `0.1071` (`148.2 Hz`); `0.500` | `ADC_V19` EVA `[1.954, 2.121] V` | `[1.99, 2.08] V` | **FLAG** | `results/metrics/int02_wcca.csv` |
| `REQ-FUNC-SENS-05` | `ESTOP_OK` (`33k/10k`, `2.791 V` @ `12 V`) | `CIR-INT02` | `S + A + T` | `0.2326` (`2.791 V`) | `0.2326` (`206.9 Hz`) | EVA `[2.486, 3.120] V` | `[2.65, 2.95] V` | **FLAG** | `results/plots/int02_wcca_mc.svg` |
| `REQ-FUNC-SENS-06` | `TH101`/`TH201` NTC (`25/85 °C`) & `ON_OFF_BTN` | `CIR-INT02` | `S + A + T` | `1.650 / 0.323 V`, `3.3 / 0.3 V` | NTC `1.650 / 0.323 V`; BTN `3.30 / 0.30 V` | — | `±2%` @25 °C, `±5%` @85 °C | **SIM_PASS (HIL PENDING)** | `results/metrics/int02_nom.csv` |
| `REQ-SAFE-SENS-01` | `FLT-04` `94 V` surge on `BUS_VOLTAGE` (`D104 BAT54S`) | `CIR-INT02` | `S + A` | `<= 3.60 V` | — | `Vpin=3.500 V`, `Iesd=0.02 µA`, `V_R109=91.40 V`, `P_R109=0.0418 W` | `<= 3.60 V, << 10 mA` | **PASS** | `results/plots/int02_flt_clamps.svg` |
| `REQ-SAFE-SENS-02` | `FLT-03` `12V_BUCK` OV (`21–25 V`) into `D202` `ESTOP_OK` | `CIR-INT02` | `S + A` | `<= 3.60 V` | — | `Vpin=3.516–3.531 V`, `Iesd=0.00 µA` | `<= 3.60 V, << 10 mA` | **PASS** | `results/metrics/int02_flt.csv` |
| `REQ-SAFE-SENS-03` | `FLT-09` open ground leg (`+50 A = 4.5 V`) across `BAT54S` clamps | `CIR-INT02` | `S + A` | `<= 3.60 V` | — | `ACT_I=3.500 V`, `V19_I=3.500 V`, `Iesd=0.00 µA` | `<= 3.60 V, << 10 mA` | **PASS** | `results/metrics/int02_flt.csv` |
| `REQ-SAFE-SENS-04` | `FLT-01` cross-check `ADC_V19` @ `54.6 V` (`D304`, Jetson bus) | `CIR-INT02` | `S + A` | `<= 3.60 V` | — | `Vpin=3.522 V`, `Iesd=0.00 µA` | `<= 3.60 V, << 10 mA` | **PASS** | `results/metrics/int02_flt.csv` |

## 4. Slice 3 (`CIR-INT03`: 12 V Servo & 5 V Switched Relay Drivers)

| Req ID | Requirement Summary | Block | Method | Analytical Nom | SPICE Nom (Δ%) | Worst-Case / Corner | Limit / Gate | Status | Evidence |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| `REQ-FUNC-12V-01` | 2-stage driver `LGRIP_IN` HIGH `>= 4.2 V` (`1–10 kΩ`), LOW `<= 0.2 V` | `CIR-INT03` | `S + A + T` | `4.460 V` | `4.522 V` (`1.39%`) | EVA `[4.488, 4.552] V` | `>= 4.20 V` / `<= 0.20 V` | **SIM_PASS (HIL PENDING)** | `results/plots/int03_switching.svg` |
| `REQ-FUNC-12V-02` | `R227`/`LED201` & quiescent driver currents (`<= 5%`) | `CIR-INT03` | `S + A` | `21.28 mW` | `21.57 mW` (`1.38%`) | — | `<= 0.0455 W` (85 °C) | **PASS** | `results/metrics/int03_nom.csv` |
| `REQ-FUNC-5V-01` | Low-side `Q401` `RELAY_IN` `<= 0.3 V` ON, `<= 10 µA` OFF | `CIR-INT03` | `S + A + T` | `0.013 V` | `0.0128 V` (`1.81%`) | EVA `[0.0116, 0.0269] V` | `<= 0.30 V` / `<= 10 µA` | **SIM_PASS (HIL PENDING)** | `results/plots/int03_wcca_mc.svg` |
| `REQ-FUNC-5V-02` | `5V` status LEDs (`3 mA`) & `F403–F406` / `F402` coordination | `CIR-INT03` | `S + A` | `3.00 mA` | `3.05 mA` (`1.53%`) | — | `<= 5.0%` err | **PASS** | `results/metrics/int03_nom.csv` |
| `REQ-SAFE-12V-01` | `FLT-06a` ISO 13849-1 OFF state (`< 0.3 V`, `0/25/85 °C`) | `CIR-INT03` | `S + A + T` | `< 0.30 V` | — | Max `0.00005 V` (boot `0.00005 V`) | `< 0.30 V` | **SIM_PASS (HIL PENDING)** | `results/plots/int03_flt06a_boot.svg` |
| `REQ-SAFE-12V-02` | Cold-beta / hot-leakage BJT driver WCCA (`0/25/85 °C`) | `CIR-INT03` | `S + A` | `>= 4.20 V` | — | EVA min `4.488 V`, `Q204 P=0.13 mW` | `>= 4.20 V` | **PASS** | `results/metrics/int03_wcca.csv` |
| `REQ-SAFE-5V-01` | `Q401` boot/High-Z OFF leakage (`< 10 µA`) | `CIR-INT03` | `S + A + T` | `< 10 µA` | — | Max `I_Q401=0.2046 µA` | `< 10.0 µA` | **SIM_PASS (HIL PENDING)** | `results/metrics/int03_flt.csv` |
| `REQ-SAFE-5V-02` | `FLT-07` `50 mΩ` `5V_ARM_L` short trips `F403` (`0.75 A` PTC) | `CIR-INT03` | `S + A` | `>= 2.25 A` (`3×Ihold`) | — | `Ipk=14.29 A`, `I²t=0.9794 A²s` | `>= 2.25 A` selective | **PASS** | `results/metrics/int03_flt.csv` |

## 5. Slice 4 (`CIR-INT04`: 3.3 V LDO & Active SCR Crowbar Protection)

| Req ID | Requirement Summary | Block | Method | Analytical Nom | SPICE Nom (Δ%) | Worst-Case / Corner | Limit / Gate | Status | Evidence |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| `REQ-FUNC-3V3-01` | `U501` `3.30 V ±3%` (`10 mA ↔ 500 mA` step, post-`F501`) | `CIR-INT04` | `S + A + T` | `3.265 V` @100 mA | `3.2635 V` (`0.05%`) | Post-`F501` @500 mA: `3.1235 V` (LDO `[3.2680, 3.3202]`) | `[3.20, 3.40] V` | **FLAG (FLAG_PTC_DROP)** | `results/plots/int04_ldo_load_step.svg` |
| `REQ-FUNC-3V3-02` | SCR crowbar quiescent `< 300 µA`, trip `~3.67 V`; `LED501` | `CIR-INT04` | `S + A` | `222 µA`, `3.668 V`, `1.30 mA` | `223.3 µA`, `3.676 V`, `1.36 mA` | OFF across `0/25/85 °C` @ `3.3 V` | `< 300 µA`, `[3.55, 3.80] V` | **PASS** | `results/metrics/int04_nom.csv` |
| `REQ-SAFE-3V3-01` | Middlebrook ESR stability (`0.1–5.0 Ω` Al-Elec, `0/25/85 °C`) | `CIR-INT04` | `S + A + T` | `PM >= 45°`, `GM >= 6 dB` | `PM=68.65°` @0.5 Ω | Band `PM=[47.3, 70.7]°`, `GM >= 14.0 dB` | `>= 45°`, `>= 6 dB` | **SIM_PASS (HIL PENDING)** | `results/plots/int04_esr_stability.svg` |
| `REQ-SAFE-3V3-02` | `FLT-05` `5 V` crowbar (`Q501 BT151-600R`, `0/25/85 °C` + latent open) | `CIR-INT04` | `S + A` | `I²t <= 32.5 A²s` (65% of `50`) | — | `I²t=0.494 A²s`, `85 °C Vlatch=0.975 V`, blind `5.458 W`, latent `5.182 V` | `I²t <= 32.5 A²s`, blind `<= 2 W` | **PASS Latch / FAIL Latent Open (`Q501` open = `5.182 V`)** | `results/plots/int04_crowbar_fault.svg` |
| `REQ-SAFE-3V3-03` | Pull-up GPIO injection `< 5 mA` & `C501 0805` / `C503 Al-Elec` | `CIR-INT04` | `S + A + I` | `< 5 mA/pin`, `<= 70% / 80% V` | — | `I_gpio=0.125 mA` (`I_agg=0.602 mA`); `C501=10.4%`, `C503=31.8%` | `< 5 mA`, `<= 70%/80% V` | **PASS** | `results/metrics/int04_flt.csv` |

## 6. Slice 5 (`CIR-INT05`: 48 V Power Entry, RC Damper & TVS)

| Req ID | Requirement Summary | Block | Method | Analytical Nom | SPICE Nom (Δ%) | Worst-Case / Corner | Limit / Gate | Status | Evidence |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| `REQ-FUNC-48V-01` | `48V` quiescent `R111` (`33k 1206`) & `D101–D103` standoff | `CIR-INT05` | `S + A` | `0.0838 W`, `0.546 µA` | `0.08412 W` (`0.34%`) / `0.546 µA` | `P_R111=0.0841 W` @ `54.6 V` | `<= 0.0909 W` (85 °C) / `0.125 W` (25 °C) | **PASS** | `results/metrics/int05_nom.csv` |
| `REQ-FUNC-48V-02` | Input LC damping (`ζ > 0.5`, `< 3 dB`) w/ `R112+C116` | `CIR-INT05` | `S + A` | `ζ=1.79` nom (`0.51` low-ESR) | `-0.0001 dB` nom | Low-ESR `1.0855 dB`; Dry-out `-0.0001 dB` | `< 3.0 dB`, `ζ > 0.5` | **PASS** | `results/plots/int05_ac_impedance.svg` |
| `REQ-SAFE-48V-01` | `FLT-08a` XT90-S hot-plug (`54.6 V`, `1 µs`) into `~2.9 mF` bulk | `CIR-INT05` | `S + A` | `<= 80.0 V` | — | `Vpk=54.732 V`, `I_inrush_pk=1617.3 A`, `P_R112_pk=207.15 W` | `<= 80 V` (use XT90-S precharge) | **FLAG** | `results/plots/int05_hotplug_surge.svg` |
| `REQ-SAFE-48V-02` | `FLT-08b` `60/32 A` arm release (`C117–C123` + `D101–D103`) | `CIR-INT05` | `S + A` | `<= 60 V`, `<= 65% Ppp` | — | `32 A`: `55.963 V`; `60 A`: `56.188 V`, `P_D101=0.067 W` | `<= 60.0 V`, `<= N/A (no breakdown) W` | **PASS** | `results/metrics/int05_flt.csv` |
| `REQ-SAFE-48V-03` | `R111` derating & Al-Elec dry-out (`C×0.3, ESR×10`) | `CIR-INT05` | `S + A` | `<= 0.0909 W`, `< 3 dB` | `0.08412 W` | Dry-out `-0.0001 dB`; `R112` hot-plug pk `207.15 W` | `<= 0.0909 W` (85 °C), `< 3 dB` | **PASS (`R111`/damping) / FLAG (`R112` pk `207.2 W`)** | `results/metrics/int05_flt.csv` |

## 7. Slice 6 (`CIR-SYS01` – `CIR-SYS03`: Cross-Domain System & Global Derating)

| Req ID | Requirement Summary | Block | Method | Analytical Nom | SPICE Nom (Δ%) | Worst-Case / Corner | Limit / Gate | Status | Evidence |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| `REQ-SAFE-SYS-01` | Star-ground bounce immunity (`±0.5/1.0 V`, `60 A` `NT101` step) | `CIR-SYS01` | `S` | `LGRIP < 0.3 V`, `Vjet > 18.5 V` | `5m+5n`: `ΔV=0.3294 V`, `Q401=29.35 µA` | `-1.0 V`: `LGRIP=0.0001 V`; `20m+15n`: `ΔV=1.2865 V` | `NT101 <= 5 mΩ + 5 nH` | **FAIL (`-1.0 V` corner; `60 A` nom PASS)** | `results/plots/sys01_gnd_bounce.svg` |
| `REQ-SAFE-SYS-02` | Multi-rail power-up, `0/25/85 °C` brownout & `5 ms` domain skew | `CIR-SYS02` | `S + T` | `LGRIP < 0.3 V`, `I_ESD < 1 mA/pin` | `8` `trap` runs: `LGRIP <= 0.0005 V` | Peak agg `I_ESD=1.2900 mA` (`~0.26 mA/pin`, `5×10k`) | `< 0.3 V`, `< 1 mA/pin` | **SIM_PASS (HIL PENDING)** | `results/plots/sys02_brownout_seq.svg` |
| `REQ-SAFE-SYS-03` | Combined `94 V + 21 V + 54.6 V` into `10/2 mA` `3.3 V` LDO | `CIR-SYS03` | `S` | `3V3 <= 3.45 V`, pins `<= 3.60 V` | `2 mA`: `3V3=3.2979 V`; `10 mA`: `3.2951 V` | `ESTOP=3.5139 V`, `ADC19=3.5195 V`, `I_ESD=0.00 mA` | `<= 3.45 V` / `<= 3.60 V` | **PASS** | `results/plots/sys03_fault_prop.svg` |
| `REQ-SAFE-DER-01` | Global steady-state & fault EEE derating (`273` BOM parts) | `ALL` | `S + A + I` | `80% V`, `75% Vgs`, `50%/36.4% P` | See Report 02 | Open fails: `Q301/Q303`, `R319/320/327/328`, `C301/308`, `D301/308` | 100% audited parts compliant | **FAIL** | `results/reports/02-eee-stress-derating-audit.md` |
| `REQ-SAFE-DER-02` | Fuse / PTC clearing margin (`>= 3×I_rated`, `<= 75%` 85 °C) | `CIR-INT01/03/04` | `A + S` | `>= 3×I_rated` fault | `15` fuses/PTCs inventoried | `F501 I_hold(85 °C)=0.38 A`; `F403 Ipk=14.3 A` (`19×`); `F302/303` cleared in `FLT-07` | `<= 75%` derated load | **FLAG (`F501` drop @500 mA & 85 °C `0.38 A`)** | `results/reports/02-eee-stress-derating-audit.md` |
| `REQ-SAFE-DER-03` | Dual-method (`<= 5%`) & numerical integrity (`trap` + `tmax/10`) | `ALL` | `S + A` | `<= 5%` nominal err, `0` errors | `95` summary metrics | All 23 summary CSVs validated via `schema.py` | `0` ngspice / schema errors | **PASS** | `results/metrics/` |
