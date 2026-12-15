# 02 — EEE Stress & Derating Audit

Tailored IPC-9592B / ECSS-Q-ST-30-11C Rev. 2 stress audit (`80% V`, `75% Vgs`, `50% P`, `80% Al-Elec V`, $T_J \le 110\,^\circ\text{C}$).
Per `ECSS 5.3.2g–h`, protection components must maintain full derating during worst-case fault activation.

## Slice 1 (`CIR-INT01`: `19V_RAIL` OVP Components)

| RefDes | Part / Value | Class / Package | Rated Max (AMR) | Derated Limit | Worst-Case Stress (SS / Fault) | Load Ratio | Status | Engineering Notes |
| :--- | :--- | :--- | :--- | :--- | :--- | :---: | :---: | :--- |
| `Q301` | `IRF4905` | P-MOSFET / TO-220 | `-55 V`, `±20 Vgs`, `74 A` | `44.0 V`, `15.0 Vgs` | SS `0.09 V` / `0.137 W`; `FLT-01` **`49.05 V`** | **`89.2%` Vds** | **FAIL (`FLT-01`)** | Exceeds 80% (`44 V`) and approaches `-55 V` AMR; see [Report 04, ECO-01](04-recommendations.md) for action and closure |
| `Q301 (alt)` | `IRF9540N` | P-MOSFET / TO-220 | `-100 V`, `±20 Vgs`, `23 A` | `80.0 V`, `15.0 Vgs` | SS `0.92 W`; `FLT-01` **`49.23 V`** | **`49.2%` Vds** | **PASS (thermal sign-off pending)** | Safe `Vds` margin under `54.6 V` short; see [Report 04, ECO-01](04-recommendations.md) for thermal implementation and closure |
| `Q303` | `IRF4905` | P-MOSFET / TO-220 | `-55 V`, `±20 Vgs`, `74 A` | `44.0 V`, `15.0 Vgs` | SS `0.378 W`; `FLT-01` **`51.93 V`** | **`94.4%` Vds** | **FAIL (`FLT-01`)** | Same `54.6 V` buck-short `Vds` breach; see [Report 04, ECO-01](04-recommendations.md) for action and closure |
| `R319`, `R327` | `4.7k` | Resistor / `0805` | `0.125 W`, `150 V` | `0.0625 W`, `120 V` | SS `0 W`; `FLT-01` **`0.573 W`** | **`458%` P** | **FAIL (`FLT-01`)** | Sustained `54.6 V` fault dissipates `~0.54–0.57 W` in `0805`; see [Report 04, ECO-02](04-recommendations.md) for action and closure |
| `R320`, `R328` | `10k` | Resistor / `0805` | `0.125 W`, `150 V` | `0.0625 W`, `120 V` | SS `0.005 W`; `FLT-01` **`0.298 W`** | **`238%` P** | **FAIL (`FLT-01`)** | Sustained `54.6 V` fault dissipates `~0.28–0.30 W` in `0805`; see [Report 04, ECO-02](04-recommendations.md) for action and closure |
| `Q302`, `Q304` | `BC557B` | PNP BJT / TO-92 | `Vceo=45 V`, `Vcbo=50 V`, `0.5 W` | `36.0 V`, `0.25 W` | `FLT-01` peak `Vce=11.92 V` | **`26.5%` Vce** | **PASS** | Peak transient `Vce` stays below `36 V` derated limit; monitor during `ECO-01` `54.6 V` bench check |
| `U301`, `U302` | `TL431` | Shunt Ref / SOT-23 | `Vka=36 V`, `Ik=100 mA` | `28.8 V`, `75 mA` | `FLT-01` peak `Vka=21.14 V` | **`58.7%` Vka** | **PASS** | Clamped below `28.8 V`; plain `TL431` `±2%` ref forces `[19.19, 20.59] V` post-cal EVA unless calibrated `<= 19.60 V` or upgraded to `TL431B` |
| `D301`, `D308` | `SMBJ22A` | TVS / SMB | `VRWM=22 V`, `600 W` (`10/1000us`) | `<= 5 uA` @ `22 V`, `65% Ppp` | SS `19.0/19.5 V`: `0.22 uA`; `FLT-01` `53.3 V` @ low-Z short | `< 5%` nom | **PASS (`19.5V` Standoff) / FLAG (`FLT-01`)** | Upgraded from `SMBJ20A` (`ECO-03`); safe standoff on `19.5 V` PD bus, but `54.6 V` hard short exceeds TVS surge limits |
| `D302`, `D303` | `MM1Z12` | Zener / SOD-123 | `12 V`, `0.5 W` | `0.25 W` | SS `~8 mW` (`0.7 mA`); `FLT-01` `0 W` (OFF) | `1.6%` P | **PASS** | Holds `Vgs ≈ -11.5..-12 V` cleanly (`< 75%` of `20 V`) |
| `RV301`, `RV302` | `10k` (`3296W`) | Trimmer Pot / TH | `0.50 W`, `±10%` | `0.25 W`, `100%` range | `< 1.0 mW`; `RV301` `-2% Vref` max reach `19.4150 V` | `< 0.5%` P | **FLAG (`RV301` Trim Ceiling)** | At `-10%` pot (`9.0 kΩ`) + `-2% Vref`, `RV301` reaches only `19.4150 V < 20.0 V`; see Additional INT01 in Report 04 |
| `R331–R334`, `C317–C318` | `2.2M / 1M / 220pF` | `0805` / C0G | `150 V` / `50 V` | `0.0625 W` / `35 V` | `< 0.4 mW`; `C317/C318` `2.5 V` | `< 7%` | **PASS** | Adds `~0.43–0.45 V` clean comparator hysteresis + reference HF noise filtering |
| `J305`, `J308` | `1x3 Header` | OVP Bypass / TH | `3 A`, `250 V` | `2.4 A` | `< 2 mA` signal; Mode 2 fail-safe `0.001 V` | `< 0.1%` | **PASS** | Open center pin pulls `REF` to `1 MΩ` fault-safe OFF; `2-3` BYP disables OVP (`22.49 V` out) |
| `C301`, `C308` | `470uF 35V` | Al-Elec / Radial | `35 V` | `28.0 V` | SS `19.0/19.5 V` (`55.7%`); `FLT-01` **`54.60 V` / `54.60 V`** | **`156%` V (`FLT-01`)** | **FAIL (`FLT-01`: `54.6 V > 35 V` AMR)** | Input terminals sit upstream of `Q301/Q303`, seeing `53.29 V` (`D301` intact) to `54.60 V` (`D301` open) during buck short; upgrade to `>= 63 V` (or `50 V` w/ clamped surge) |
| `C304`, `C306` | `100uF 35V` | Al-Elec / Radial | `35 V` | `28.0 V` | `≤ 22.0 V` protected output | `62.9%` | **PASS** | Protected downstream of `Q301/Q303` OVP switches |

## Slice 2 (`CIR-INT02`: ADC, E-Stop Clamps & Telemetry Components)

| RefDes | Part / Value | Class / Package | Rated Max (AMR) | Derated Limit | Worst-Case Stress (SS / Fault) | Load Ratio | Status | Engineering Notes |
| :--- | :--- | :--- | :--- | :--- | :--- | :---: | :---: | :--- |
| `R111` | `33k` (`48V` LED) | Resistor / `1206` | `0.250 W`, `200 V` | `0.125 W`, `160 V` | SS @ `54.6 V`: **`0.0841 W`** | **`33.6%` P** | **PASS (`ECO-06` closed)** | Upgraded `22k -> 33k` in Rev 2 (`-33.3%` power); now comfortably within `50%` `1206` derating |
| `D104–D107`, `D202–D203`, `D304–D307`, `D403` | `BAT54S` (`x11`) | Dual Schottky / `SOT-23` | `V_R=30 V`, `I_F=200 mA` | `24.0 V`, `150 mA` | `FLT-01/03/04/09`: `Vpin <= 3.530 V`, `Iesd <= 0.02 uA` | `< 1%` I_F | **PASS (`ECO-04` closed)** | All 10 new clamps plus `D104` clamp every ADC/GPIO line `<= 3.531 V` during faults |
| `R109` | `200k 1%` | Resistor / `0805` | `0.125 W`, `150 V` | `0.0625 W`, `120 V` | SS `54.6 V`: `0.0135 W`; `FLT-04` `94 V`: `Vpk=91.40 V`, `P_pk=0.04177 W` | `60.9%` V, `33.4%` P | **PASS** | Both `V_R109` (`91.4 V < 120 V` derated) and transient `P_R109` (`41.8 mW < 62.5 mW`) pass |
| `R204/R210` | `33k / 10k` | Resistor / `0805` | `0.125 W`, `150 V` | `0.0625 W`, `120 V` | `FLT-03` `25 V`: `P_R204 ~ 14.0 mW`; `ESTOP_OK` clamped `<= 3.530 V` | `22.4%` P | **PASS (`D202` clamped)** | Resistor dissipation and clamped pin voltage both pass |
| `R307/R308` | `100k / 12k 1%` | Resistor / `0805` | `0.125 W`, `150 V` | `0.0625 W`, `120 V` | `FLT-01` `54.6 V`: `0.0261 W`; `ADC_V19` clamped `3.5216 V` | `41.8%` P | **PASS (`D304` clamped)** | `ADC_V19` safely clamped on `19V_JET_BUS`; note `19V5_PD_BUS` has no ADC divider |
| `R101–R108`, `TH101` | `10k`, `NTC B3950` | `0805` / `MF52` | `0.125 W` / `0.10 W` | `0.0625 W` / `0.05 W` | `< 1.1 mW` across `0..85 °C` | `< 2.5%` P | **PASS** | Well inside all static & thermal derating bounds |

## Slice 3 (`CIR-INT03`: 12 V Servo & 5 V Relay Drivers)

| RefDes | Part / Value | Class / Package | Rated Max (AMR) | Derated Limit | Worst-Case Stress (SS / Fault) | Load Ratio | Status | Engineering Notes |
| :--- | :--- | :--- | :--- | :--- | :--- | :---: | :---: | :--- |
| `Q201` | `PN2222A` | NPN BJT / TO-92 | `Vceo=40 V`, `0.625 W` | `32.0 V`, `0.31 W` | `Vce=5.0 V`, `P < 0.1 mW` | `12.5%` V | **PASS** | Clean saturation across `0..85 °C` |
| `Q204` | `BC557B` | PNP BJT / TO-92 | `Vceo=45 V`, `0.50 W` | `36.0 V`, `0.25 W` | `1 kOhm` load: `P=0.13 mW` | `< 1%` P | **PASS** | Ample margin across `1–10 kOhm` `RM4V` loads |
| `Q401` | `2N7002` | NMOS / SOT-23 | `60 V`, `0.35 W` | `48.0 V`, `0.23 W` | `5 V` PU: `P=0.06 mW` | `< 0.1%` P | **PASS** | Pulls `RELAY_IN <= 0.02 V` ON; zero boot leakage |
| `R227`, `R405/406` | `4.7k` / `1k` | Resistor / `0805` | `0.125 W` | `0.0625 W` | `R227=21.3 mW`; `R405=9.0 mW` | `17.0%` P | **PASS** | Well inside `50%` power budget |
| `D201`, `D402` | `1.5KE15A`, `SMBJ6.0A` | TVS / DO-201, SMB | `1500 W` / `600 W` | `65% Ppp` | Standoff leakage `< 1 uA` nom | `< 1%` | **PASS** | Protect `12 V` & `5 V` rails cleanly |

## Slice 4 (`CIR-INT04`: 3.3 V LDO & Active SCR Crowbar Protection)

| RefDes | Part / Value | Class / Package | Rated Max (AMR) | Derated Limit | Worst-Case Stress (SS / Fault) | Load Ratio | Status | Engineering Notes |
| :--- | :--- | :--- | :--- | :--- | :--- | :---: | :---: | :--- |
| `U501` | `AMS1117-3.3` | LDO / SOT-223 | `Vin=15 V`, `Tj=125 C` | `12 V`, `Tj <= 110 C` | `5.2 V`, `500 mA`: `P=0.851 W` | Thermal dep. | **PASS (needs Cu pour)** | See Additional INT04 in Report 04 for the `<=29 °C/W` thermal path and load-envelope check |
| `Q501` | `BT151-600R` | SCR / TO-220 | `600 V`, `12 A RMS`, `I2t=50 A2s` | `65% I2t (32.5 A2s)`, `100 A ITSM` | SS: `0.0 mW`; `FLT-05`: `Vpk=3.899 V`, `Pq=25.45 W`, **`I2t=2.605 A2s`** | **`5.2%` I2t** | **PASS (`ECO-05` closed)** | Latches `0.98–1.41 V` across `0/25/85 °C` and clears `F501` in `8–55 ms`; blind spot `1.97 W <= 2 W` |
| `U502`, `Q502`, `R502–R507` | `TL431` TO-92, `BC557`, `4.7k/10k` | Shunt + PNP / TH+0805 | `36 V` / `45 V` / `0.125 W` | `28.8 V` / `36 V` / `0.0625 W` | SS `223 uA`; `FLT-05` `< 5.2 V`, `< 3 mW` | `< 15%` | **PASS (verify `U502` pinout)** | `R502=4.7k / R503=10k` sets `~3.67–3.69 V` trip; inspect TO-92 `1=REF, 2=A, 3=K` in bring-up |
| `F501` | `WT-1206-050` (`0.5A PTC`) | Polyfuse / `1206` | `Ihold=0.5 A`, `Itrip=1.0 A` | `75%` `Ihold` | Drops `175 mV` at `500 mA` (`V3V3=3.124 V`) | `100%` @500mA | **FLAG (Drop @ 500 mA)** | Voltage drop breaches `3.20 V` at full `500 mA` load; clears cleanly in `8–55 ms` during SCR crowbar latch |
| `C501`, `C503` | `10uF 50V X7R`, `22uF 16V Al-Elec` | MLCC `1206` / Al-Elec | `50 V` / `16 V` | `35.0 V` (`70%`) / `12.8 V` (`80%`) | `C501=5.2 V` (`10.4%`); `C503=3.899 V` (`24.4%`) | **`10.4%` / `24.4%`** | **PASS (`ECO-05` cap upgrade)** | Replaces deprecated tantalum caps; verify `C503` `22 uF` Al-Elec ESR stays in `[0.1, 5.0] Ω` across `-20..85 °C` |

## Slice 5 (`CIR-INT05`: 48 V Power Entry, RC Damper, Arm Bulk & `SMCJ58A` TVS)

| RefDes | Part / Value | Class / Package | Rated Max (AMR) | Derated Limit | Worst-Case Stress (SS / Fault) | Load Ratio | Status | Engineering Notes |
| :--- | :--- | :--- | :--- | :--- | :--- | :---: | :---: | :--- |
| `R111` | `33k` (`48V` LED) | Resistor / `1206` | `0.250 W`, `200 V` | `0.125 W`, `160 V` | SS @ `54.6 V`: **`0.08412 W`** | **`33.6%` P** | **PASS (`ECO-06` closed)** | Upgraded `22k -> 33k`; comfortably below `50%` `1206` limit at 13S full charge (`54.6 V`) |
| `D101`, `D102` | `SMCJ58A` | TVS / `DO-214AB (SMC)` | `58 V` $V_{RWM}$, `1500 W` (10/1000us) | `65% Ppp(tp)`, `< 5 uA` @ `58 V` | SS `54.6 V`: `0.55 uA`; `FLT-08b` `5uH`: `Vpk=56.19 V`, `P_D101=0.073 W` | `< 1%` Ppp | **PASS (`GAP-A-04` resolved)** | Post-fuse `C117–C123` bulk absorbs `60 A` step locally, keeping `V_larm <= 56.19 V < 60 V` (`GAP-A-04` & `ECO-07` resolved) |
| `D103` | `SMCJ58A` | TVS / `DO-214AB (SMC)` | `58 V` $V_{RWM}$, `1500 W` | `65% Ppp(tp)` | SS `54.6 V`: `0.55 uA`; `FLT-08a` `54.732 V`, `0.0039 W` | `< 1%` | **PASS** | Buffered by `C103`/`C109` + `R112`/`C116`; silent under nominal & XT90-S hot-plug |
| `R112`, `C116` | `0.22R 7W` + `47uF 100V` | Wirewound + Al-Elec | `7.0 W` / `100 V` | `3.5 W` / `80 V` | `FLT-08a` ideal step: `131.3 W` (< 50 us); `60 A` step: `0.23 W` | `< 10%` (`60 A` step) | **PASS (`Dry-Out` damped)** | Eliminates EOL dry-out peaking (`3.47 dB -> -0.00 dB`); pulse energy `< 1 mJ` (`<= 7 W` WWR) |
| `C103`, `C109`, `C117–C121` | `470uF 100V` (`x6`) | Al-Elec / Radial | `100 V` | `80.0 V` | SS `54.6 V`; `FLT-08a` `54.732 V`; `FLT-08b` `56.188 V` | `56.2%` V | **PASS** | `~2.9 mF` total bulk requires XT90-S precharge (`~1.5 kA` un-precharged model check) |
| `C104–106`, `C110–112`, `C122–123` | `4.7uF`, `100nF` `100V` | MLCC / `1210`/`0805` | `100 V` | `70.0 V` | SS `54.6 V`; `FLT-08b` `56.188 V` | `56.2%` V | **PASS** | Satisfies `70%` MLCC voltage derating (`<= 70 V`) under both SS and fault transients |

## Slice 6 (`CIR-SYS01` – `CIR-SYS03`: Cross-Domain Boundary Stress Summary)

| Boundary / Element | Condition | Worst-Case Stress | Limit | Status | ECO Reference |
| :--- | :--- | :--- | :--- | :---: | :---: |
| `NT101` Star-Ground Bridge | `60 A` (`10 us` edge) arm return (`5 mΩ + 5 nH` vs `20 mΩ + 15 nH`) | `ΔV_NT101 = 0.3294 V` nom (`1.29 V` high-Z) | `< 0.50 V` (`Q201` margin) | **PASS nom / Enforce Cu** | `ECO-08` |
| `ESP32` ESD Domain Skew | `PDB 3.3V` rises `5 ms` before `VDD_ESP` (`SEQ6`) | Aggregated pull-up `I_ESD = 1.2900 mA` (`~0.26 mA`/pin for 5×10k) | `< 1.0 mA`/pin | **FLAG (Power-Domain Sequencing)** | `ECO-09` |
| `U501` Non-Sinking `3.3V` LDO | Simultaneous `94 V + 21 V + 54.6 V` (built-in `BAT54S` + SCR) @ `2 mA` sleep | `V_3V3_peak = 3.2979 V` (`ESTOP=3.5139 V`) | `<= 3.45 V` / `<= 3.60 V` | **PASS (Rev 2 built-in)** | `ECO-04`, `ECO-05` |
