# 01 — Requirements Traceability & WCCA Compliance Matrix

Generated automatically by `scripts/build_reports.py` from `results/metrics/*.csv` and `models/tolerances.yaml`.

## Slice 1 (`CIR-INT01`: `int01_19v_ovp` + Unit Models `u01`–`u04`)

| Req ID | Requirement Summary | Block | Method | Analytical Nom | SPICE Nom (Δ%) | EOL EVA [Min, Max] | MC 99.73% PI | Status | Evidence |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| `REQ-FUNC-19V-01` | Nominal 19 V pass-through ($P_D < 0.25\text{ W}$ IRF4905) | `CIR-INT01` | `S+A` | `0.180 W` | `0.1365 W` (`24.17%`) | — | — | **PASS** | `results/metrics/int01_nom.csv` |
| `REQ-FUNC-19V-02` | Nominal OVP trips (`19.76 V` Jet / `21.01 V` PD) | `CIR-INT01` | `S+A` | `19.760 / 21.008 V` | `19.765` (`0.03%`) / `21.015 V` (`0.03%`) | — | — | **PASS** | `results/plots/int01_dc_trip.svg` |
| `REQ-FUNC-19V-03` | `PWR_OK` dividers (`2.80–3.10 V` at `19 V`) | `CIR-INT01` | `S+A` | `2.898 V` | `2.878 V` (`0.70%`) | — | — | **PASS** | `results/metrics/int01_nom.csv` |
| `REQ-SAFE-19V-01` | Jetson OVP min trip $> 19.0\text{ V}$ (no nuisance) | `CIR-INT01` | `S+A` | `> 19.0 V` | `19.765 V` | `[18.645, 20.955] V` | `[19.312, 20.252] V` | **FAIL** | `results/plots/int01_wcca_mc.svg` |
| `REQ-SAFE-19V-02` | Jetson OVP max trip $< 20.0\text{ V}$ (Option 1 EVA) | `CIR-INT01` | `S+A` | `< 20.0 V` | `19.765 V` | `[18.645, 20.955] V` | `[19.312, 20.252] V` | **FAIL (Design Finding)** | `results/metrics/int01_wcca.csv` |
| `REQ-SAFE-19V-03` | `FLT-01` 54.6 V hard short: `IRF4905` vs `IRF9540N` (D301 intact & open) | `CIR-INT01` | `S+A` | `<= 44 V` / `<= 80 V` | — | `IRF4905 Vds=49.20 V` (intact `47.569` / open `49.202`); `IRF9540N Vds=49.32 V` | — | **FLAG (`IRF4905` >80% AMR; `IRF9540N` PASS)** | `results/plots/int01_flt01_buck_short.svg` |
| `REQ-SAFE-19V-04` | `FLT-01` secondary stress (`R319/R320`, `BC557`, `TL431`) | `CIR-INT01` | `S+A` | `R319~0.56W, R320~0.30W` | — | `P_R319=0.573W, P_R320=0.298W` | — | **FAIL (0805 >50% rated)** | `results/metrics/int01_flt.csv` |
| `REQ-SAFE-19V-05` | `FLT-02` slow ramp SOA & zero chatter (`trap` + `tmax/10`) | `CIR-INT01` | `S+A` | `No osc.` | — | `P_pk=0.364W, Ring=NO_RINGING` | — | **PASS** | `results/plots/int01_flt02_slow_ramp.svg` |
| `REQ-SAFE-19V-06` | `FLT-07` output short $I^2t$ + LC peaking ($< 3\text{ dB}$) | `CIR-INT01` | `S+A` | `< 3 dB` | `-0.15 dB` | `I_pk=194.67A, I2t=181.6969 A2s` | — | **PASS** | `results/metrics/int01_flt.csv` |

## Slice 2 (`CIR-INT02`: `int02_adc_estop_clamps` + `BAT54S` Unit Qual)

| Req ID | Requirement Summary | Block | Method | Analytical Nom | SPICE Nom (Δ%) | EOL EVA [Min, Max] | MC 99.73% PI | Status | Evidence |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| `REQ-FUNC-SENS-01` | `BUS_VOLTAGE` (`200k/10k`, `fc ~ 167 Hz`) | `CIR-INT02` | `S+A` | `0.04762` / `167.1 Hz` | `0.047619` (`0.000%`) / `166.688 Hz` (`0.253%`) | `[2.48841, 2.71631] V` | `[2.54343, 2.65716] V` | **PASS** | `results/plots/int02_bode_filters.svg` |
| `REQ-FUNC-SENS-02..04` | `ACS758`, `ACS712`, `ADC_V19`, `ADC_V5` gains & RC filters | `CIR-INT02` | `S+A` | `0.500/0.667/0.107` | `0.107143` (`0.000%`) | `[1.95359, 2.12086] V` | `[1.99124, 2.07973] V` | **PASS** | `results/metrics/int02_nom.csv` |
| `REQ-FUNC-SENS-05` | `ESTOP_OK` (`33k/10k`, `2.791 V` @ `12 V`) | `CIR-INT02` | `S+A` | `0.2326` (`2.791 V`) | `0.232558` (`0.000%`) | `[2.48579, 3.12073] V` | `[2.59319, 2.98285] V` | **PASS** | `results/plots/int02_wcca_mc.svg` |
| `REQ-FUNC-SENS-06` | `TH101` NTC (`25/85 °C`) & `ON_OFF_BTN` (`3.3/0.3 V`) | `CIR-INT02` | `S+A` | `1.650 / 0.323 V` | `1.65 / 0.323453 V` | — | — | **PASS** | `results/metrics/int02_nom.csv` |
| `REQ-SAFE-SENS-01` | `FLT-04` `94 V` surge on `BUS_VOLTAGE` (`D104 BAT54S`) | `CIR-INT02` | `S+A` | `<= 3.60 V` | — | `Vpin=3.5004 V, Iesd=0.02 uA` | — | **PASS** | `results/plots/int02_flt_clamps.svg` |
| `REQ-SAFE-SENS-02` | `FLT-03` `12V_BUCK` OV (`21–25 V`) into unclamped `ESTOP_OK` | `CIR-INT02` | `S+A` | `4.88 V` Th (`<= 3.6 V`) | — | `Vpin=3.9351 V, Iesd=123.61 uA` | — | **FAIL (Design Finding; see ECO-04 in Report 04)** | `results/metrics/int02_flt.csv` |
| `REQ-SAFE-SENS-03` | `FLT-09` open ground leg on `ACS758` (`+50 A = 4.5 V`) | `CIR-INT02` | `S+A` | `~85 uA << 10 mA` | — | `Vpin=3.9147 V, Iesd=58.52 uA` | — | **FLAG (MUX crosstalk `> 3.6 V`; see Additional INT02 in Report 04)** | `results/metrics/int02_flt.csv` |
| `REQ-SAFE-SENS-04` | `FLT-01` cross-check `ADC_V19` @ `54.6 V` | `CIR-INT02` | `S+A` | `5.85 V` Th (`<= 3.6 V`) | — | `Vpin=3.9450 V, Iesd=177.80 uA` | — | **FLAG (see ECO-04 in Report 04)** | `results/metrics/int02_flt.csv` |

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

## Slice 4 (`CIR-INT04`: `int04_3v3_ldo_crowbar` + `AMS1117-3.3`/`1N4730A`)

| Req ID | Requirement Summary | Block | Method | Analytical Nom | SPICE Nom (Δ%) | Worst-Case / Corner | Derating / Limit | Status | Evidence |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| `REQ-FUNC-3V3-01` | `U501` `3.30 V ± 3%` (`10 mA <-> 500 mA` step, zero ringing) | `CIR-INT04` | `S+A+T` | `3.265 V` @100mA | `3.2635 V` (`0.04%`) | `V_LDO_OUT` step `[3.268, 3.320] V`; post-`F501` @500mA `3.1235 V` | `[3.20, 3.40] V` | **PASS (`FLAG F501 @ 500mA`)** | `results/plots/int04_ldo_load_step.svg` |
| `REQ-FUNC-3V3-02` | `D501` (`1N4730A`) nom leakage `< 100 uA`; `LED501/R501` `<= 5%` | `CIR-INT04` | `S+A` | `27.5 uA` / `1.30 mA` | `27.21 uA` (`1.07%`) | — | `< 100 uA`, `<= 5%` Gate | **PASS** | `results/metrics/int04_nom.csv` |
| `REQ-SAFE-3V3-01` | Middlebrook ESR stability (`0.1–5.0 Ω`, `0/25/85 °C`, `PM >= 45 deg`) | `CIR-INT04` | `S+A` | `>= 45 deg, >= 6 dB` | `PM=68.66 deg` @0.5Ω | Band `PM=[47.3, 70.7] deg`, `GM >= 14.0 dB` | `>= 45 deg`, `>= 6 dB` | **PASS** | `results/plots/int04_esr_stability.svg` |
| `REQ-SAFE-3V3-02` | `FLT-05` 5 V crowbar (`D501` `1 W` vs `F501` PTC + `0.95*Itrip` blind spot) | `CIR-INT04` | `S+A` | `>= 3.9 W` (`1 W` rated) | — | `P_D501 = 10.532 W` peak (`4.974 W` blind); open=`5.198 V` | `<= 1.0 W` (or `5 W`/SCR) | **FAIL (Design Finding; see ECO-05 in Report 04)** | `results/metrics/int04_flt.csv` |
| `REQ-SAFE-3V3-03` | Pull-up GPIO injection `< 5 mA` & `C501/C503` `<= 50%` tantalum $V$ | `CIR-INT04` | `S+A+I` | `< 5 mA`, `>= 16 V` Ta | — | `I_gpio max = 0.264 mA`; `10 V` Ta=`52%` | `< 5 mA`, `<= 50% V` | **PASS GPIO / FLAG `16V` Ta** | `results/metrics/int04_flt.csv` |

## Slice 5 (`CIR-INT05`: `int05_48v_hotplug_tvs` + `SMCJ58A` Unit Qual)

| Req ID | Requirement Summary | Block | Method | Analytical Nom | SPICE Nom (Δ%) | Worst-Case / Fault Result | Derating / Limit | Status | Evidence |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| `REQ-FUNC-48V-01` | `48V` quiescent `R111` power & `D101–D103` standoff leakage at `54.6 V` | `CIR-INT05` | `S+A` | `0.1258 W` / `0.546 uA` | `0.12606 W` (`0.24%`) / `0.5464 uA` (`0.08%`) | `P_R111 = 0.12606 W` | `<= 0.125 W` (`50%` 1206), `< 5 uA` | **FLAG (`R111 > 50%` P, `TVS PASS`)** | `results/metrics/int05_nom.csv` |
| `REQ-FUNC-48V-02` | Input LC damping (`zeta > 0.5`, peaking `< 3 dB`) across `100–500 nH` | `CIR-INT05` | `S+A` | `zeta=1.55` nom (`0.44` low-ESR) | `-0.0000 dB` nom | Low-ESR `2.6553 dB`; Dry-out `3.4678 dB` | `< 3.0 dB`, `zeta > 0.5` | **FLAG (`Low-ESR zeta=0.44, Dry-out FAIL`)** | `results/plots/int05_ac_impedance.svg` |
| `REQ-SAFE-48V-01` | `FLT-08a` XT90-S hot-plug (`54.6 V`, `1 us`) into discharged bulk bank | `CIR-INT05` | `S+A` | `<= 80.0 V` | — | `Vpk = 58.782 V`, `I_inrush = 1143.12 A` | `<= 80 V` (`100 V` cap 80%) | **PASS (use XT90-S precharge)** | `results/plots/int05_hotplug_surge.svg` |
| `REQ-SAFE-48V-02` | `FLT-08b` `60 A / 32 A` arm release across `J107–J110` (`D101–D103` `Ppp <= 65%`) | `CIR-INT05` | `S+A` | `<= 65% Ppp` | — | `32A 5uH`: `V_larm=107.522 V`, `P_D101=3393.396 W`; `60A 5uH`: `3066.506 W` | `<= 15100.7 W` (`65% Ppp`), `GAP-A-04 60V` | **PASS TVS / FLAG `GAP-A-04` (`>60 V`)** | `results/metrics/int05_flt.csv` |
| `REQ-SAFE-48V-03` | `R111` derating & `C103/C109` Al-Elec dry-out (`C*0.3`, `ESR*10`) | `CIR-INT05` | `S+A` | `0.1258 W` / `< 3 dB` | `0.12606 W` | Dry-out peak `3.4678 dB` at `75 kHz` (`MLCC` resonance) | `<= 0.125 W`, `< 3 dB` | **FAIL (`R111` & Dry-out Peaking)** | `results/metrics/int05_nom.csv` |

## Slice 6 (`CIR-SYS01` – `CIR-SYS03`: Cross-Domain System Interactions & HIL Protocol)

| Req ID | Requirement Summary | Block | Method | Analytical / Limit | SPICE Result | Worst-Case Finding | Limit / Gate | Status | Evidence |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| `REQ-SAFE-SYS-01` | Star-ground bounce immunity (`±0.5/1.0 V`, `60 A` step across `NT101`) | `CIR-SYS01` | `S` | `V_lgrip < 0.3 V`, `V_jet > 18.5 V` | `60A nom`: `ΔV=0.3293 V`, `Q401=29.40 uA` | `-1.0 V`: `LGRIP_IN=4.5218 V` (`Q201` false ON) | `NT101 <= 5 mΩ+5 nH` | **PASS `60A` / FLAG `-1V` (`ECO-08`)** | `results/plots/sys01_gnd_bounce.svg` |
| `REQ-SAFE-SYS-02` | Multi-rail power-up, `0/25/85 °C` brownout & `5 ms` domain skew | `CIR-SYS02` | `S+T` | `LGRIP < 0.3 V`, `Q401 < 100 uA` | All 8 `trap` runs: `LGRIP <= 0.0005 V` | `SEQ5/6` pull-up agg `I_ESD=2.1820 mA` (`~0.55 mA`/pin) | `< 0.3 V`, `< 2 mA` | **PASS Relays / FLAG Skew (`ECO-09`)** | `results/plots/sys02_brownout_seq.svg` |
| `REQ-SAFE-SYS-03` | Combined `94 V + 21 V + 54.6 V` propagation into `10/2 mA` `3.3 V` LDO | `CIR-SYS03` | `S` | `3V3 <= 3.45 V`, pins `<= 3.60 V` | Fixed `2 mA`: `3V3=3.2980 V` | As-built `ESTOP=3.9351 V`, `ADC19=3.9450 V`; Fix `<= 3.52 V` | `<= 3.45 V` / `<= 3.60 V` | **PASS w/ `BAT54S` (`ECO-04`)** | `results/plots/sys03_fault_prop.svg` |
| `REQ-SAFE-DER-01..03` | Global derating audit, fuse/PTC coordination & HIL protocol | All | `S+A+I` | All findings logged | Complete (`Slices 1–6`) | 9 electrical ECOs plus one schematic/artifact cleanup item (`ECO-01..10`) | Actions and closure tracked in Report 04 | **COMPLETE** | `results/reports/04-recommendations.md` |
