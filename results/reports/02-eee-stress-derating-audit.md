# 02 — EEE Stress & Derating Audit

Tailored IPC-9592B / ECSS-Q-ST-30-11C Rev. 2 stress audit (`80% V`, `75% Vgs`, `50% P`, `80% Al-Elec V`, $T_J \le 110\,^\circ\text{C}$).
Per `ECSS 5.3.2g–h`, protection components must maintain full derating during worst-case fault activation.

## Slice 1 (`CIR-INT01`: `19V_RAIL` OVP Components)

| RefDes | Part / Value | Class / Package | Rated Max (AMR) | Derated Limit | Worst-Case Stress (SS / Fault) | Load Ratio | Status | Engineering Notes |
| :--- | :--- | :--- | :--- | :--- | :--- | :---: | :---: | :--- |
| `Q301` | `IRF4905` | P-MOSFET / TO-220 | `-55 V`, `±20 Vgs`, `74 A` | `44.0 V`, `15.0 Vgs` | SS `0.09 V` / `0.137 W`; `FLT-01` **`49.20 V`** | **`89.5%` Vds** | **FAIL (`FLT-01`)** | Exceeds 80% (`44 V`) and approaches `-55 V` AMR; see [Report 04, ECO-01](04-recommendations.md) for action and closure |
| `Q301 (alt)` | `IRF9540N` | P-MOSFET / TO-220 | `-100 V`, `±20 Vgs`, `23 A` | `80.0 V`, `15.0 Vgs` | SS `0.92 W`; `FLT-01` **`49.32 V`** | **`49.3%` Vds** | **PASS (thermal sign-off pending)** | Safe `Vds` margin under `54.6 V` short; see [Report 04, ECO-01](04-recommendations.md) for thermal implementation and closure |
| `Q303` | `IRF4905` | P-MOSFET / TO-220 | `-55 V`, `±20 Vgs`, `74 A` | `44.0 V`, `15.0 Vgs` | SS `0.376 W`; `FLT-01` **`52.19 V`** | **`94.9%` Vds** | **FAIL (`FLT-01`)** | Same `54.6 V` buck-short `Vds` breach; see [Report 04, ECO-01](04-recommendations.md) for action and closure |
| `R319`, `R327` | `4.7k` | Resistor / `0805` | `0.125 W`, `150 V` | `0.0625 W`, `120 V` | SS `0 W`; `FLT-01` **`0.573 W`** | **`458%` P** | **FAIL (`FLT-01`)** | Sustained `54.6 V` fault dissipates `~0.56 W` in `0805`; see [Report 04, ECO-02](04-recommendations.md) for action and closure |
| `R320`, `R328` | `10k` | Resistor / `0805` | `0.125 W`, `150 V` | `0.0625 W`, `120 V` | SS `0.005 W`; `FLT-01` **`0.298 W`** | **`238%` P** | **FAIL (`FLT-01`)** | Sustained `54.6 V` fault dissipates `~0.30 W` in `0805`; see [Report 04, ECO-02](04-recommendations.md) for action and closure |
| `Q302`, `Q304` | `BC557B` | PNP BJT / TO-92 | `Vceo=45 V`, `Vcbo=50 V`, `0.5 W` | `36.0 V`, `0.25 W` | `FLT-01` peak `Vce=11.88 V` | **`26.4%` Vce** | **CHECK** | Monitor transient turn-on `Vce` at `54.6 V`; confirm the peak stays within the `36 V` derated limit; see [Report 04, ECO-01](04-recommendations.md#eco-01) for FLT-01 closure |
| `U301`, `U302` | `TL431` | Shunt Ref / SOT-23 | `Vka=36 V`, `Ik=100 mA` | `28.8 V`, `75 mA` | `FLT-01` peak `Vka=19.60 V` | **`54.4%` Vka** | **PASS** | Clamped near `~2–3 V` while regulating, but transient overshoot on fast `5 us` edge must stay `< 28.8 V` |
| `D302`, `D303` | `MM1Z12` | Zener / SOD-123 | `12 V`, `0.5 W` | `0.25 W` | SS `~8 mW` (`0.7 mA`); `FLT-01` `0 W` (OFF) | `1.6%` P | **PASS** | Holds `Vgs ≈ -11.5..-12 V` cleanly (`< 75%` of `20 V`) |
| `C301` | `470uF 35V` | Al-Elec / Radial | `35 V` | `28.0 V` | `19.0 V` nom (`25 V` slow ramp) | `54.3%` nom (`71.4%` @25V) | **PASS** | Steady-state margin is within `80%`; the `54.6 V` FLT-01 source exceeds the `35 V` cap rating; see Additional INT01 C301 in Report 04 to verify terminal exposure |
| `C304`, `C306` | `100uF 35V` | Al-Elec / Radial | `35 V` | `28.0 V` | `≤ 21.0 V` protected output | `60.0%` | **PASS** | Protected downstream of OVP switches |

## Slice 2 (`CIR-INT02`: ADC, E-Stop Clamps & Telemetry Components)

| RefDes | Part / Value | Class / Package | Rated Max (AMR) | Derated Limit | Worst-Case Stress (SS / Fault) | Load Ratio | Status | Engineering Notes |
| :--- | :--- | :--- | :--- | :--- | :--- | :---: | :---: | :--- |
| `R111` | `22k` (`48V` LED) | Resistor / `1206` | `0.250 W`, `200 V` | `0.125 W`, `160 V` | SS @ `54.6 V`: **`0.1261 W`** | **`50.4%` P** | **FAIL (`SS > 50%`)** | Exceeds 50% `1206` power budget (`0.125 W`) at `54.6 V`; see [Report 04, ECO-06](04-recommendations.md#eco-06) for remediation |
| `D104` | `BAT54S` | Dual Schottky / `SOT-23` | `V_R=30 V`, `I_F=200 mA` | `24.0 V`, `150 mA` | `FLT-04` `94 V`: `Vpin=3.5004 V`, `~97 uA` | `0.06%` I_F | **PASS** | Clamps `BUS_VOLTAGE` safely `<= 3.6 V` during `94 V` load dump |
| `R109` | `200k 1%` | Resistor / `0805` | `0.125 W`, `150 V` | `0.0625 W`, `120 V` | SS `54.6 V`: `0.0135 W`; `FLT-04` pulse stress not measured | `21.6%` P (steady) | **CHECK (pulse evidence unavailable)** | FLT-04: R109 pulse stress not measured; the INT02 harness records only pin voltage and ESD current, so pulse duration/energy and the installed part's pulse rating remain unverified; see Additional INT02 FLT-04 R109 in Report 04 |
| `R204/R210` | `33k / 10k` | Resistor / `0805` | `0.125 W`, `150 V` | `0.0625 W`, `120 V` | `FLT-03` `25 V`: `P_R204 ~ 13.7 mW`; `ESTOP_OK` **unclamped** | `21.9%` P (`Pin FAIL`) | **FAIL (Clamp Missing)** | `R204` power safe, but missing external clamp exposes `GPIO15` to `3.9351 V > 3.6 V`; see ECO-04 in Report 04 |
| `R307/R308` | `100k / 12k 1%` | Resistor / `0805` | `0.125 W`, `150 V` | `0.0625 W`, `120 V` | `FLT-01` `54.6 V`: `0.0258 W`; `ADC_V19` **unclamped** | `41.3%` P (`Pin FLAG`) | **FLAG (Clamp Missing)** | Resistor dissipation safe, but the missing clamp pushes `GPIO6` to `3.9450 V > 3.6 V`; see ECO-04 in Report 04 |
| `R101–R108`, `TH101` | `10k`, `NTC B3950` | `0805` / `MF52` | `0.125 W` / `0.10 W` | `0.0625 W` / `0.05 W` | `< 1.1 mW` across `0..85 °C` | `< 2.5%` P | **PASS** | Well inside all static & thermal derating bounds |

## Slice 3 (`CIR-INT03`: 12 V Servo & 5 V Relay Drivers)

| RefDes | Part / Value | Class / Package | Rated Max (AMR) | Derated Limit | Worst-Case Stress (SS / Fault) | Load Ratio | Status | Engineering Notes |
| :--- | :--- | :--- | :--- | :--- | :--- | :---: | :---: | :--- |
| `Q201` | `PN2222A` | NPN BJT / TO-92 | `Vceo=40 V`, `0.625 W` | `32.0 V`, `0.31 W` | `Vce=5.0 V`, `P < 0.1 mW` | `12.5%` V | **PASS** | Clean saturation across `0..85 °C` |
| `Q204` | `BC557B` | PNP BJT / TO-92 | `Vceo=45 V`, `0.50 W` | `36.0 V`, `0.25 W` | `1 kOhm` load: `P=0.13 mW` | `< 1%` P | **PASS** | Ample margin across `1–10 kOhm` `RM4V` loads |
| `Q401` | `2N7002` | NMOS / SOT-23 | `60 V`, `0.35 W` | `48.0 V`, `0.23 W` | `5 V` PU: `P=0.06 mW` | `< 0.1%` P | **PASS** | Pulls `RELAY_IN <= 0.02 V` ON; zero boot leakage |
| `R227`, `R405/406` | `4.7k` / `1k` | Resistor / `0805` | `0.125 W` | `0.0625 W` | `R227=21.3 mW`; `R405=9.0 mW` | `17.0%` P | **PASS** | Well inside `50%` power budget |
| `D201`, `D402` | `1.5KE15A`, `SMBJ6.0A` | TVS / DO-201, SMB | `1500 W` / `600 W` | `65% Ppp` | Standoff leakage `< 1 uA` nom | `< 1%` | **PASS** | Protect `12 V` & `5 V` rails cleanly |

## Slice 4 (`CIR-INT04`: 3.3 V LDO & Crowbar Protection)

| RefDes | Part / Value | Class / Package | Rated Max (AMR) | Derated Limit | Worst-Case Stress (SS / Fault) | Load Ratio | Status | Engineering Notes |
| :--- | :--- | :--- | :--- | :--- | :--- | :---: | :---: | :--- |
| `U501` | `AMS1117-3.3` | LDO / SOT-223 | `Vin=15 V`, `Tj=125 C` | `12 V`, `Tj <= 110 C` | `5.2 V`, `500 mA`: `P=0.851 W` | Thermal dep. | **PASS (needs Cu pour)** | See Additional INT04 in Report 04 for the `<=29 °C/W` thermal path and load-envelope check |
| `D501` | `1N4730A` | Zener / DO-41 | `3.9 V`, `1.0 W` | `0.50 W` SS (`1.0 W` cont) | SS: `0.09 mW`; `FLT-05`: **`10.53 W`** (`4.97 W` blind) | **`1053%` P** | **FAIL (`FLT-05` Thermal)** | Burns open before `F501` (`0.5 A` PTC) clears or in `< 1.15 A` blind spot; see [Report 04, ECO-05](04-recommendations.md#eco-05) for reviewed options and closure |
| `F501` | `0.5A PTC` | Polyfuse / `1206` | `Ihold=0.5 A`, `Itrip=1.0 A` | `75%` `Ihold` | Drops `175 mV` at `500 mA` (`V3V3=3.124 V`) | `100%` @500mA | **FLAG (Drop & Blind Spot)** | Voltage drop exceeds `3.20 V` at `500 mA`; slow `0.56–4.24 s` trip under `FLT-05`; see Additional INT04 in Report 04 |
| `C501`, `C503` | `10uF`, `22uF` Ta | Solid Tantalum | `>= 10 V` (verify BOM) | `50%` V (`5 V` on `10 V`) | `C501=5.2 V` (`52%`); `C503=3.3 V` nom / `5.2 V` open | **`52.0%` on `10 V`** | **FLAG (Mandate `>= 16 V`)** | Both `C501` and `C503` must be rated **`>= 16 V`** to satisfy `50%` tantalum voltage rule; see ECO-05 in Report 04 |

## Slice 5 (`CIR-INT05`: 48 V Power Entry, LC Filter & `SMCJ58A` TVS)

| RefDes | Part / Value | Class / Package | Rated Max (AMR) | Derated Limit | Worst-Case Stress (SS / Fault) | Load Ratio | Status | Engineering Notes |
| :--- | :--- | :--- | :--- | :--- | :--- | :---: | :---: | :--- |
| `R111` | `22k` (`48V` LED) | Resistor / `1206` | `0.250 W`, `200 V` | `0.125 W`, `160 V` | SS @ `54.6 V`: **`0.12606 W`** | **`50.4%` P** | **FAIL (`SS > 50%`)** | Exceeds `0.125 W` `50%` 1206 limit at 13S full charge (`54.6 V`); see [Report 04, ECO-06](04-recommendations.md#eco-06) for remediation |
| `D101`, `D102` | `SMCJ58A` | TVS / `DO-214AB (SMC)` | `58 V` $V_{RWM}$, `1500 W` (10/1000us) | `65% Ppp(tp)`, `< 5 uA` @ `58 V` | SS `54.6 V`: `0.55 uA`; `FLT-08b` `5uH`: **`3393 W`**, `Vpk=107.5 V` | **`22.6%` short-Ppp** | **PASS TVS / FLAG `GAP-A-04`** | TVS pulse rating is within the short-pulse rating, but `~105–107 V` clamp exceeds the `60 V` motor bus limit (`GAP-A-04`); see ECO-07 in Report 04 |
| `D103` | `SMCJ58A` | TVS / `DO-214AB (SMC)` | `58 V` $V_{RWM}$, `1500 W` | `65% Ppp(tp)` | SS `54.6 V`: `0.55 uA`; `FLT-08a` `58.782 V`, `0.02 W` | `< 1%` | **PASS** | Buffered by `C103`/`C109` bulk bank; stays silent under nominal & XT90-S hot-plug |
| `C103`, `C109` | `470uF 100V` | Al-Elec / Radial | `100 V` | `80.0 V` | SS `54.6 V`; `FLT-08a` `58.782 V` | `58.8%` V | **PASS (Dry-Out FLAG)** | Voltage derating passes; EOL dry-out (`C*0.3`, `ESR*10`) yields `3.47 dB` peaking at `75 kHz`; see Additional INT05 in Report 04 |
| `C104–106`, `C110–112` | `4.7uF`, `100nF` `100V` | MLCC / `1210`/`0805` | `100 V` | `70.0 V` | SS `54.6 V`; `FLT-08a` `58.8 V` | `58.8%` V | **PASS** | Satisfies `70%` MLCC voltage derating (`<= 70 V`) under both SS and hot-plug |

## Slice 6 (`CIR-SYS01` – `CIR-SYS03`: Cross-Domain Boundary Stress Summary)

| Boundary / Element | Condition | Worst-Case Stress | Limit | Status | ECO Reference |
| :--- | :--- | :--- | :--- | :---: | :---: |
| `NT101` Star-Ground Bridge | `60 A` (`10 us` edge) arm return (`5 mΩ + 5 nH` vs `20 mΩ + 15 nH`) | `ΔV_NT101 = 0.3293 V` nom (`1.29 V` high-Z) | `< 0.50 V` (`Q201` margin) | **PASS nom / Enforce Cu** | `ECO-08` |
| `ESP32` ESD Domain Skew | `PDB 3.3V` rises `5 ms` before `VDD_ESP` (`SEQ6`) | Aggregated pull-up `I_ESD = 2.1820 mA` (`~0.55 mA`/pin) | `< 2.0 mA` total | **FLAG (`<= 1 mA/pin`)** | `ECO-09` |
| `U501` Non-Sinking `3.3V` LDO | Simultaneous `94 V + 21 V + 54.6 V` w/ `BAT54S` clamps @ `2 mA` sleep | `V_3V3_peak = 3.2980 V` (`+3 mV` rise) | `<= 3.45 V` | **PASS w/ `ECO-04`** | `ECO-04` |
