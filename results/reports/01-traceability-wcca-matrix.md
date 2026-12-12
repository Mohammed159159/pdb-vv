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
| `REQ-SAFE-SENS-02` | `FLT-03` `12V_BUCK` OV (`21–25 V`) into unclamped `ESTOP_OK` | `CIR-INT02` | `S+A` | `4.88 V` Th (`<= 3.6 V`) | — | `Vpin=3.9351 V, Iesd=123.61 uA` | — | **FAIL (Design Finding — add `BAT54S`)** | `results/metrics/int02_flt.csv` |
| `REQ-SAFE-SENS-03` | `FLT-09` open ground leg on `ACS758` (`+50 A = 4.5 V`) | `CIR-INT02` | `S+A` | `~85 uA << 10 mA` | — | `Vpin=3.9147 V, Iesd=58.52 uA` | — | **FLAG (MUX crosstalk `> 3.6 V`)** | `results/metrics/int02_flt.csv` |
| `REQ-SAFE-SENS-04` | `FLT-01` cross-check `ADC_V19` @ `54.6 V` | `CIR-INT02` | `S+A` | `5.85 V` Th (`<= 3.6 V`) | — | `Vpin=3.9450 V, Iesd=177.80 uA` | — | **FLAG (Recommend `BAT54S`)** | `results/metrics/int02_flt.csv` |
