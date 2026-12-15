# 01 — Requirements Traceability & WCCA Compliance Matrix

Generated automatically by `scripts/build_reports.py` from `results/metrics/*.csv` and `models/tolerances.yaml`.

## Slice 1 (`CIR-INT01`: `int01_19v_ovp` + Unit Models `u01`–`u04`)

| Req ID | Requirement Summary | Block | Method | Analytical Nom | SPICE Nom (Δ%) | EOL EVA [Min, Max] | MC 99.73% PI | Status | Evidence |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| `REQ-FUNC-19V-01` | Nominal 19 V pass-through ($P_D < 0.25\text{ W}$ IRF4905) | `CIR-INT01` | `S+A` | `0.180 W` | `0.1372 W` (`23.78%`) | — | — | **PASS** | `results/metrics/int01_nom.csv` |
| `REQ-FUNC-19V-02` | Split-rail OVP trips (`20.00 / 21.00 V`), hysteresis (`R331–334`) & `J305/308` | `CIR-INT01` | `S+A` | `20.00 / 21.00 V`, `0.37/0.39 V` | `19.865` (`0.68%`) / `20.855 V` (`0.69%`); Hyst `0.431/0.451 V`; BYP `22.49V`, NOSH `0.001V` | — | — | **PASS** | `results/plots/int01_dc_trip.svg` |
| `REQ-FUNC-19V-03` | `PWR_OK` dividers (`2.80–3.10 V` at `19 V`) | `CIR-INT01` | `S+A` | `2.898 V` | `2.885 V` (`0.47%`) | — | — | **PASS** | `results/metrics/int01_nom.csv` |
| `REQ-SAFE-19V-01` | Jetson OVP min trip $> 19.0\text{ V}$ (no nuisance) | `CIR-INT01` | `S+A` | `> 19.0 V` | `19.865 V` | Post-cal `[19.185, 20.585] V` (uncal `[18.5250, 21.2950] V`) | `[19.679, 20.052] V` | **PASS** | `results/plots/int01_wcca_mc.svg` |
| `REQ-SAFE-19V-02` | Jetson OVP max trip $< 20.0\text{ V}$ + `RV301` trim reach | `CIR-INT01` | `S+A` | `< 20.0 V`, trim `>= 20 V` | `19.865 V` | Post-cal `[19.185, 20.585] V`; TrimMax(`9k,-2%`) `19.4150 V` | `[19.679, 20.052] V` | **FAIL (Post-Cal EVA >= 20.0 V + Trim Corner)** | `results/metrics/int01_wcca.csv` |
| `REQ-SAFE-19V-03` | `FLT-01` 54.6 V hard short: `IRF4905` vs `IRF9540N` (`D301/D308 SMBJ22A`, `C301/C308`) | `CIR-INT01` | `S+A` | `<= 44 V` / `<= 80 V` / `<= 28 V` | — | `IRF4905 Vds=49.05 V`; `IRF9540N Vds=49.23 V`; `C301/308=54.60 V` | — | **FLAG (`IRF4905` & `C301/C308` FAIL; `IRF9540N` PASS)** | `results/plots/int01_flt01_buck_short.svg` |
| `REQ-SAFE-19V-04` | `FLT-01` secondary stress (`R319/R320/R327/R328`, `BC557`, `TL431`) | `CIR-INT01` | `S+A` | `R319~0.56W, R320~0.30W` | — | `P_R319=0.573W, P_R320=0.298W` | — | **FAIL (0805 >50% rated)** | `results/metrics/int01_flt.csv` |
| `REQ-SAFE-19V-05` | `FLT-02` slow ramp SOA & zero chatter (`trap` + `tmax/10`) | `CIR-INT01` | `S+A` | `No osc.` | — | `P_pk=0.363W, Ring=NO_RINGING` | — | **PASS** | `results/plots/int01_flt02_slow_ramp.svg` |
| `REQ-SAFE-19V-06` | `FLT-07` output short $I^2t$ + LC peaking ($< 3\text{ dB}$) | `CIR-INT01` | `S+A` | `< 3 dB` | `-0.10 dB` | `I_pk=194.67A, I2t=181.6967 A2s` | — | **PASS** | `results/metrics/int01_flt.csv` |

## Slice 2 (`CIR-INT02`: `int02_adc_estop_clamps` + `BAT54S` Unit Qual)

| Req ID | Requirement Summary | Block | Method | Analytical Nom | SPICE Nom (Δ%) | EOL EVA [Min, Max] | MC 99.73% PI | Status | Evidence |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| `REQ-FUNC-SENS-01` | `BUS_VOLTAGE` (`200k/10k`, `fc ~ 167 Hz`) | `CIR-INT02` | `S+A` | `0.04762` / `167.1 Hz` | `0.047619` (`0.000%`) / `166.688 Hz` (`0.253%`) | `[2.48841, 2.71631] V` | `[2.54343, 2.65716] V` | **PASS** | `results/plots/int02_bode_filters.svg` |
| `REQ-FUNC-SENS-02..04` | `ACS758`, `ACS712`, `ADC_V19`, `ADC_V5` gains & RC filters | `CIR-INT02` | `S+A` | `0.500/0.667/0.107` | `0.107143` (`0.000%`) | `[1.95359, 2.12086] V` | `[1.99124, 2.07973] V` | **PASS** | `results/metrics/int02_nom.csv` |
| `REQ-FUNC-SENS-05` | `ESTOP_OK` (`33k/10k`, `2.791 V` @ `12 V`) | `CIR-INT02` | `S+A` | `0.2326` (`2.791 V`) | `0.232558` (`0.000%`) | `[2.48579, 3.12027] V` | `[2.59320, 2.98285] V` | **PASS** | `results/plots/int02_wcca_mc.svg` |
| `REQ-FUNC-SENS-06` | `TH101` NTC (`25/85 °C`) & `ON_OFF_BTN` (`3.3/0.3 V`) | `CIR-INT02` | `S+A` | `1.650 / 0.323 V` | `1.65 / 0.323453 V` | — | — | **PASS** | `results/metrics/int02_nom.csv` |
| `REQ-SAFE-SENS-01` | `FLT-04` `94 V` surge on `BUS_VOLTAGE` (`D104 BAT54S`) | `CIR-INT02` | `S+A` | `<= 3.60 V` | — | `Vpin=3.5004 V, Iesd=0.02 uA, P_R109=0.04177 W` | — | **PASS** | `results/plots/int02_flt_clamps.svg` |
| `REQ-SAFE-SENS-02` | `FLT-03` `12V_BUCK` OV (`21–25 V`) into `D202`-clamped `ESTOP_OK` | `CIR-INT02` | `S+A` | `<= 3.60 V` | — | `Vpin=3.5160–3.5305 V, Iesd=0.00 uA` | — | **PASS (Rev 2 `D202` closes `ECO-04`)** | `results/metrics/int02_flt.csv` |
| `REQ-SAFE-SENS-03` | `FLT-09` open ground leg (`+50 A = 4.5 V`) across `D105/D203/D305` | `CIR-INT02` | `S+A` | `<= 3.60 V, << 10 mA` | — | `ACT_I=3.4998 V, V19_I=3.4998 V, Iesd=0.00 uA` | — | **PASS (Rev 2 `D105–107/D203/D305/D307/D403`)** | `results/metrics/int02_flt.csv` |
| `REQ-SAFE-SENS-04` | `FLT-01` cross-check `ADC_V19` @ `54.6 V` (`D304`) | `CIR-INT02` | `S+A` | `<= 3.60 V` | — | `Vpin=3.5216 V, Iesd=0.00 uA` | — | **PASS (Rev 2 `D304`; Jetson bus only)** | `results/metrics/int02_flt.csv` |

## Slice 3 (`CIR-INT03`: `int03_relay_drivers` + `PN2222A`/`2N7002`/`1.5KE15A`/`SMBJ6.0A`)

| Req ID | Requirement Summary | Block | Method | Analytical Nom | SPICE Nom (Δ%) | EOL EVA [Min, Max] | MC 99.73% PI | Status | Evidence |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| `REQ-FUNC-12V-01` | 2-stage driver `LGRIP_IN` HIGH `>= 4.2 V` (`1–10 kOhm`), LOW `<= 0.2 V` | `CIR-INT03` | `S+A` | `4.460 V` | `4.5220 V` (`1.39%`) | `[4.4884, 4.5515] V` | `[4.4957, 4.5476] V` | **PASS** | `results/plots/int03_switching.svg` |
| `REQ-FUNC-12V-02` | `R227/LED201` (`21.3 mW`) & quiescent currents (`<= 5%`) | `CIR-INT03` | `S+A` | `21.28 mW` | `21.57 mW` (`1.38%`) | — | — | **PASS** | `results/metrics/int03_nom.csv` |
| `REQ-FUNC-5V-01` | Low-side `Q401` `RELAY_IN` `<= 0.3 V` ON, `<= 10 uA` OFF | `CIR-INT03` | `S+A` | `0.013 V` | `0.01276 V` (`1.81%`) | `[0.01161, 0.02689] V` | `[0.00878, 0.02698] V` | **PASS** | `results/plots/int03_wcca_mc.svg` |
| `REQ-FUNC-5V-02` | `5V` status LEDs (`3 mA`) & `F403`/`F402` coordination | `CIR-INT03` | `S+A` | `3.00 mA` | `3.05 mA` (`1.53%`) | — | — | **PASS** | `results/metrics/int03_nom.csv` |
| `REQ-SAFE-12V-01` | `FLT-06a` ISO 13849-1 OFF state (`< 0.3 V`) across High-Z/boot/0..85 C | `CIR-INT03` | `S+A` | `< 0.30 V` | — | `Boot max=0.00005 V` | — | **PASS** | `results/plots/int03_flt06a_boot.svg` |
| `REQ-SAFE-12V-02` | Cold-beta / hot-leakage BJT driver WCCA (`0/25/85 °C`) | `CIR-INT03` | `S+A` | `>= 4.20 V` | — | See `REQ-FUNC-12V-01` WCCA | — | **PASS** | `results/metrics/int03_wcca.csv` |
| `REQ-SAFE-5V-01` | `Q401` boot/High-Z OFF leakage (`< 10 uA`) | `CIR-INT03` | `S+A` | `< 10 uA` | — | `I_Q401 max=0.2046 uA` | — | **PASS** | `results/metrics/int03_flt.csv` |
| `REQ-SAFE-5V-02` | `FLT-07` `50 mOhm` `5V_ARM_L` short trips `F403` (`0.75 A` PTC) selectively | `CIR-INT03` | `S+A` | `~14.3 A` | — | `I_pk=14.29 A, I2t=0.9794 A2s` | — | **PASS** | `results/metrics/int03_flt.csv` |

## Slice 4 (`CIR-INT04`: `int04_3v3_ldo_crowbar` + `AMS1117-3.3` / `BT151-600R` SCR Crowbar)

| Req ID | Requirement Summary | Block | Method | Analytical Nom | SPICE Nom (Δ%) | Worst-Case / Corner | Derating / Limit | Status | Evidence |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| `REQ-FUNC-3V3-01` | `U501` `3.30 V ± 3%` (`10 mA <-> 500 mA` step, zero ringing) | `CIR-INT04` | `S+A+T` | `3.265 V` @100mA | `3.2635 V` (`0.05%`) | `V_LDO_OUT` step `[3.268, 3.320] V`; post-`F501` @500mA `3.1235 V` | `[3.20, 3.40] V` | **PASS (`FLAG F501 @ 500mA`)** | `results/plots/int04_ldo_load_step.svg` |
| `REQ-FUNC-3V3-02` | SCR crowbar quiescent `< 300 uA`, trip `~3.67 V`; `LED501` `<= 5%` | `CIR-INT04` | `S+A` | `222 uA`, `3.668 V`, `1.30 mA` | `223.33 uA` (`0.60%`), `3.6901 V`, `1.361 mA` | `0/25/85 °C` OFF at `3.3 V` | `< 300 uA`, `[3.55, 3.80] V` | **PASS** | `results/metrics/int04_nom.csv` |
| `REQ-SAFE-3V3-01` | Middlebrook ESR stability (`0.1–5.0 Ω`, `0/25/85 °C`, `PM >= 45 deg`) | `CIR-INT04` | `S+A` | `>= 45 deg, >= 6 dB` | `PM=68.65 deg` @0.5Ω | Band `PM=[47.3, 70.7] deg`, `GM >= 14.0 dB` | `>= 45 deg`, `>= 6 dB` | **PASS** | `results/plots/int04_esr_stability.svg` |
| `REQ-SAFE-3V3-02` | `FLT-05` 5 V crowbar (`Q501 BT151-600R`, `I2t <= 50 A2s`, `0/25/85 °C` latch) | `CIR-INT04` | `S+A` | `I2t <= 50 A2s` | — | `I2t=2.605 A2s` (`5.2V`), `85C Vlatch=0.975 V`; blind `Pq=1.965 W` | `<= 50 A2s`, blind `<= 2 W` | **PASS (`ECO-05` SCR Crowbar)** | `results/plots/int04_crowbar_fault.svg` |
| `REQ-SAFE-3V3-03` | Pull-up GPIO injection `< 5 mA` & `C501 50V X7R` / `C503 16V Al-Elec` | `CIR-INT04` | `S+A+I` | `< 5 mA`, `C501/C503` derated | — | `I_gpio=0.125 mA` (`I_agg=0.602 mA`); `C501=10.4%`, `C503=24.4%` | `< 5 mA`, `<= 70%/80% V` | **PASS (`ECO-05` Caps & Pullups)** | `results/metrics/int04_flt.csv` |

## Slice 5 (`CIR-INT05`: `int05_48v_hotplug_tvs` + `SMCJ58A` Unit Qual)

| Req ID | Requirement Summary | Block | Method | Analytical Nom | SPICE Nom (Δ%) | Worst-Case / Fault Result | Derating / Limit | Status | Evidence |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| `REQ-FUNC-48V-01` | `48V` quiescent `R111` (`33k`) power & `D101–D103` leakage at `54.6 V` | `CIR-INT05` | `S+A` | `0.0838 W` / `0.546 uA` | `0.08412 W` (`0.34%`) / `0.5464 uA` (`0.08%`) | `P_R111 = 0.08412 W` | `<= 0.125 W` (`50%` 1206), `< 5 uA` | **PASS (`ECO-06` & TVS PASS)** | `results/metrics/int05_nom.csv` |
| `REQ-FUNC-48V-02` | Input LC damping (`zeta > 0.5`, peaking `< 3 dB`) w/ `R112+C116` & `C117–C123` | `CIR-INT05` | `S+A` | `zeta=1.79` nom (`0.51` low-ESR) | `-0.0001 dB` nom | Low-ESR `1.0855 dB`; Dry-out `-0.0001 dB` | `< 3.0 dB`, `zeta > 0.5` | **PASS (`R112+C116` RC Damper)** | `results/plots/int05_ac_impedance.svg` |
| `REQ-SAFE-48V-01` | `FLT-08a` XT90-S hot-plug (`54.6 V`, `1 us`) into `~2.9 mF` bulk bank | `CIR-INT05` | `S+A` | `<= 80.0 V` | — | `Vpk = 54.732 V`, `P_R112=131.29 W` | `<= 80 V` (`100 V` cap 80%) | **PASS (use XT90-S precharge)** | `results/plots/int05_hotplug_surge.svg` |
| `REQ-SAFE-48V-02` | `FLT-08b` `60 A / 32 A` arm release across `J107–J110` (`C117–C123` + `D101–D103`) | `CIR-INT05` | `S+A` | `<= 60 V`, `<= 65% Ppp` | — | `32A 5uH`: `V_larm=55.963 V`; `60A 5uH`: `V_larm=56.188 V`, `P_D101=0.067 W` | `<= 60.0 V`, `<= 19500.0 W` | **PASS (`GAP-A-04` resolved)** | `results/metrics/int05_flt.csv` |
| `REQ-SAFE-48V-03` | `R111` derating & `C103/C109/C117–121` Al-Elec dry-out (`C*0.3`, `ESR*10`) | `CIR-INT05` | `S+A` | `0.0838 W` / `< 3 dB` | `0.08412 W` | Dry-out peak `-0.0001 dB` (`<= 0 dB` damped by `R112+C116`) | `<= 0.125 W`, `< 3 dB` | **PASS (`ECO-06` & Dry-Out Damped)** | `results/metrics/int05_nom.csv` |

## Slice 6 (`CIR-SYS01` – `CIR-SYS03`: Cross-Domain System Interactions & HIL Protocol)

| Req ID | Requirement Summary | Block | Method | Analytical / Limit | SPICE Result | Worst-Case Finding | Limit / Gate | Status | Evidence |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| `REQ-SAFE-SYS-01` | Star-ground bounce immunity (`±0.5/1.0 V`, `60 A` step across `NT101`) | `CIR-SYS01` | `S` | `V_lgrip < 0.3 V`, `V_jet > 18.5 V` | `60A nom`: `ΔV=0.3294 V`, `Q401=29.35 uA` | `-1.0 V`: `LGRIP_IN=4.5218 V` (`Q201` false ON) | `NT101 <= 5 mΩ+5 nH` | **PASS `60A` / FLAG `-1V` (`ECO-08`)** | `results/plots/sys01_gnd_bounce.svg` |
| `REQ-SAFE-SYS-02` | Multi-rail power-up, `0/25/85 °C` brownout & `5 ms` domain skew | `CIR-SYS02` | `S+T` | `LGRIP < 0.3 V`, `Q401 < 100 uA` | All 8 `trap` runs: `LGRIP <= 0.0005 V` | `SEQ5/6` pull-up agg `I_ESD=1.2900 mA` (`~0.26 mA`/pin for 5×10k) | `< 0.3 V`, `< 1 mA`/pin | **PASS Relays / FLAG Skew (`ECO-09`)** | `results/plots/sys02_brownout_seq.svg` |
| `REQ-SAFE-SYS-03` | Combined `94 V + 21 V + 54.6 V` propagation into `10/2 mA` `3.3 V` LDO | `CIR-SYS03` | `S` | `3V3 <= 3.45 V`, pins `<= 3.60 V` | `2 mA`: `3V3=3.2979 V`, `10 mA`: `3.2951 V` | Built-in `D104/D202/D304`: `ESTOP=3.5139 V`, `ADC19=3.5195 V`, `I_ESD=0.00 mA` | `<= 3.45 V` / `<= 3.60 V` | **PASS (Rev 2 closes `ECO-04`)** | `results/plots/sys03_fault_prop.svg` |
| `REQ-SAFE-DER-01..03` | Global derating audit, fuse/PTC coordination & HIL protocol | All | `S+A+I` | All findings logged | Complete (`Slices 1–6`) | Rev 2 closes `ECO-04/05/06/07/10` + `Additional INT05` in SPICE; `ECO-01/02/03/08/09` + `C301/C308` open | Actions and closure tracked in Report 04 | **COMPLETE** | `results/reports/04-recommendations.md` |
