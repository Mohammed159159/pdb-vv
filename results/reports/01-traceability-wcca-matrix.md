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
