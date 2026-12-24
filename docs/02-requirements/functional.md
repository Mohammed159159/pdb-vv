# Functional Requirements (`REQ-FUNC-*`)

Nominal (`25 °C`, BOL) operating specifications and model qualification requirements for **Larry PDB (`PDB_MERGED`, Rev 2 / `v2.1.0`, 273 parts)**. Per [Standards Tailoring](../standards.md) §3.1, every `S`-verified requirement must pass the **$\le 5\%$ Dual-Method Gate** against closed-form hand equations before WCCA sweeps proceed. Note: Requirements with method **`T`** remain `SIM_PASS (HIL PENDING)` until bench testing in [Report 03](../../results/reports/03-hil-bench-bringup-protocol.md) is recorded.

---

## 1. Unit Model Qualification (`CIR-U01` – `CIR-U05`)

| Req ID | Specification & Acceptance Criterion | Circuit | Test Case | Method | Rationale |
| :--- | :--- | :---: | :--- | :---: | :--- |
| **`REQ-FUNC-UNIT-01`** | `TL431` vendor model reproduces $V_{\text{ref}} = 2.495\text{ V} \pm 1\%$ across `0–36 V` cathode sweep with regulating knee at $I_K \le 1\text{ mA}$; `Sim.Pins` matches vendor `.SUBCKT` header and TI DBZ (`1=K, 2=REF, 3=A`) is logged. | `CIR-U01` | `TC-U01-QUAL` | `S + I` | Prevents trip-point errors and pin-swap bugs in `int01_19v_ovp`. |
| **`REQ-FUNC-UNIT-02`** | `IRF4905` and local fallback `IRF9540N` vendor models match datasheet $V_{GS(\text{th})} \in [-4.0, -2.0]\text{ V}$ and $R_{DS(\text{on})}$ at $V_{GS}=-12\text{ V}$ within $\pm 15\%$ (`~20 mΩ` vs. `~117–200 mΩ`); `Sim.Pins` verified (`1=G, 2=D, 3=S` $\to$ SPICE `D G S`). | `CIR-U02` | `TC-U02-QUAL` | `S + I` | Qualifies both primary and Egypt fallback P-MOSFETs before OVP loss/SOA sims. |
| **`REQ-FUNC-UNIT-03`** | `BC557` and `PN2222A` models achieve $V_{CE(\text{sat})} \le 0.3\text{ V}$ at $I_C = 10\text{ mA}$ across `0/25/85 °C`; `2N7002` achieves $V_{GS(\text{th})} \in [1.0, 2.5]\text{ V}$; KiCad pin orders (`PN2222A` `E-B-C`, `BC557` `C-B-E`, `2N7002` `G-S-D`) mapped cleanly. | `CIR-U03` | `TC-U03-QUAL` | `S + I` | Validates switching saturation for `int01` gate pull-up and `int03` relay drivers. |
| **`REQ-FUNC-UNIT-04`** | Protection diode models match datasheet reverse breakdown/forward knees: `SMCJ58A` ($V_{BR} \approx 64.4\text{ V}$), `SMBJ20A` ($V_{BR} \approx 22.2\text{ V}$), `1.5KE15A` ($V_{BR} \approx 14.3\text{ V}$), `1N4730A` ($3.9\text{ V} \pm 5\%$), `MM1Z12` ($12\text{ V} \pm 5\%$), `BAT54S` ($V_F \le 0.4\text{ V}$ at `1 mA`). | `CIR-U04` | `TC-U04-QUAL` | `S + I` | Guarantees clamping accuracy across `int01`, `int02`, `int04`, and `int05` fault runs. |
| **`REQ-FUNC-UNIT-05`** | `AMS1117-3.3` model regulates $V_{\text{out}} = 3.30\text{ V} \pm 1.5\%$ across `4.5–5.5 V` input and `5–800 mA` load, and reproduces tantalum output-capacitor ESR phase-margin dependence across `0.05–5 Ω`. | `CIR-U05` | `TC-U05-QUAL` | `S + I` | Validates LDO regulation and ESR-zero dynamics before `int04` stability sweeps. |

---

## 2. 19 V Compute OVP & Input Filter (`CIR-INT01`, Sheet 5)

| Req ID | Specification & Acceptance Criterion | Circuit | Test Case | Method | Rationale |
| :--- | :--- | :---: | :--- | :---: | :--- |
| **`REQ-FUNC-19V-01`** | At nominal `19V_BUS = 19.0 V` (`3.0 A` Jetson / `3.4 A` ProDesk loads), `Q301` and `Q303` conduct fully ($V_{GS} \approx -12\text{ V}$ clamped by `D302`/`D303`), steady dissipation is $< 0.25\text{ W}$ per MOSFET (`IRF4905`) or within heatsink budget (`IRF9540N`), and `19V_JET` / `19V_PD` voltage drop is $\le 0.15\text{ V}$ (`IRF4905`). | `CIR-INT01` | `TC-INT01-NOM` | `S + A + T` | Confirms low-loss pass-through without requiring heatsinks for `IRF4905` (and quantifies heatsink sizing for `IRF9540N`). |
| **`REQ-FUNC-19V-02`** | Nominal `25 °C` DC OVP trip thresholds match closed-form math within $\pm 1\%$: **Jetson** (`R315=68k`, `R316=1.2k`, `R317=10k`) trips at **`19.76 V`**, and **ProDesk** (`R323=68k`, `R324=6.2k`, `R325=10k`) trips at **`21.01 V`**, with automatic recovery when bus voltage returns below threshold. | `CIR-INT01` | `TC-INT01-NOM` | `S + A + T` | Ensures Jetson (`20.0 V` max) and ProDesk (`20.5–21 V` max) disconnect cleanly above nominal `19.0 V`. |
| **`REQ-FUNC-19V-03`** | Status dividers (`R321/R322` & `R329/R330`, `100k/18k`) output **`JET_PWR_OK`** (`GPIO10`) and **`PD_PWR_OK`** (`GPIO21`) $\in [2.80, 3.10]\text{ V}$ (`2.90 V` nom at `19.0 V`, `3.05 V` at `20.0 V`) when powered and $\le 0.1\text{ V}$ (`0 V`) when cut off or fuse (`F302`/`F303`) is open. | `CIR-INT01` | `TC-INT01-NOM` | `S + A + T` | Guarantees reliable `3.3 V` ESP32-S3 logic HIGH/LOW telemetry without over-driving GPIOs. |
| **`REQ-FUNC-19V-04`** | Nominal `19V_BUS` quiescent LED/divider currents (`R301`/`R302` `10k` + `LED301`/`LED302`, `R315–R330`) match hand calculations within $\le 5\%$. | `CIR-INT01` | `TC-INT01-NOM` | `S + A` | Enforces Stage-1 Dual-Method gate on DC operating point. |

---

## 3. ADC, E-Stop & Telemetry Conditioning (`CIR-INT02`, Sheets 2–6)

| Req ID | Specification & Acceptance Criterion | Circuit | Test Case | Method | Rationale |
| :--- | :--- | :---: | :--- | :---: | :--- |
| **`REQ-FUNC-SENS-01`** | `BUS_VOLTAGE` divider (`R109=200k` / `R110=10k`, `C115=100nF`) scales `48V_ACTUATOR` by $\frac{10}{210} \pm 2\%$ (`2.60 V` at `54.6 V`), with $-3\text{ dB}$ anti-aliasing cutoff $f_c \approx 167\text{ Hz} \pm 5\%$ and negligible `D104` (`BAT54S`) leakage error at $\le 2.60\text{ V}$. | `CIR-INT02` | `TC-INT02-NOM` | `S + A + T` | Keeps `48 V` telemetry inside `ADS1115` `3.3 V` VDD range and aligned with firmware scaling. |
| **`REQ-FUNC-SENS-02`** | `ACS758-050B` dividers (`R101/R108`, `R102/R107`, `R103/R106` `10k/10k`, `C102/C108/C114 = 1 µF`) scale by $0.500 \pm 2\%$ (`1.25 V` zero, `20 mV/A`, `2.25 V` at `+50 A`) with $f_c \approx 31.8\text{ Hz} \pm 5\%$. | `CIR-INT02` | `TC-INT02-NOM` | `S + A + T` | Matches firmware `ADS1115` current scaling and filters PWM/motor switching noise. |
| **`REQ-FUNC-SENS-03`** | `12V_RAIL_CURRENT` (`ACS712-30A`: `R205=10k` / `R206=20k`, `C206=10nF`) scales by $\frac{2}{3} \pm 2\%$ (`1.667 V` zero, `44 mV/A`, `2.99 V` at `+30 A`, $f_c \approx 2.39\text{ kHz}$); `ADC_I_PD`/`ADC_I_JET` (`ACS712-05B`: `10k 1% / 20k 1%`, `100nF`) scale by $\frac{2}{3} \pm 2\%$ ($f_c \approx 239\text{ Hz}$); `5V_RAIL_CURRENT` (`10k/10k`, `1 µF`) scales by $0.500 \pm 2\%$ ($f_c \approx 31.8\text{ Hz}$). | `CIR-INT02` | `TC-INT02-NOM` | `S + A + T` | Confirms all ESP32-S3 ADC1 current channels stay within the `~3.1 V` (`11 dB` attenuation) full-scale window. |
| **`REQ-FUNC-SENS-04`** | `ADC_V19` (`R307=100k 1%` / `R308=12k 1%`, `C311=100nF` → `GPIO6`) scales by $\frac{12}{112} \pm 2\%$ (`2.036 V` at `19.0 V`, $f_c \approx 149\text{ Hz}$); `ADC_V5` (`R309/R310 = 10k 1%`, `C312=100nF` → `GPIO7`) scales by $0.500 \pm 2\%$ (`2.50 V` at `5.0 V`, $f_c \approx 318\text{ Hz}$). | `CIR-INT02` | `TC-INT02-NOM` | `S + A + T` | Provides ratiometric `5 V` reference correction for `ACS712` sensors and `19 V` bus health monitoring. |
| **`REQ-FUNC-SENS-05`** | `ESTOP_OK` divider (`R204=33k` / `R210=10k`, `C202=100nF` → `GPIO15`) outputs `2.79 V ± 3%` (`HIGH`) at nominal `12.0 V` `ESTOP_LOOP` ($f_c \approx 207\text{ Hz}$) and $\le 0.1\text{ V}$ (`LOW`) when E-stop `J206` opens. | `CIR-INT02` | `TC-INT02-NOM` | `S + A + T` | Ensures deterministic E-stop status detection by ESP32-S3 firmware. |
| **`REQ-FUNC-SENS-06`** | Board thermal sense dividers (`TH101`+`R130=10k 1%`+`C120=100nF` → `GPIO1`, `TH201`+`R237=10k 1%`+`C216=100nF` → `GPIO2`, `B3950`) output `1.65 V ± 2%` at `25 °C` and `~0.36 V` at `85 °C`; `ON_OFF_BTN` (`R215=10k`, `R214=1k`, `C214=100nF` → `GPIO16`) reads `3.3 V` released and `< 0.1 V` pressed. | `CIR-INT02` | `TC-INT02-NOM` | `S + A + T` | Validates `~70 °C` warning / `~85 °C` thermal cutoff curve and debounced button input. |

---

## 4. 12 V Servo & 5 V Switched Relay Drivers (`CIR-INT03`, Sheets 3 & 6)

| Req ID | Specification & Acceptance Criterion | Circuit | Test Case | Method | Rationale |
| :--- | :--- | :---: | :--- | :---: | :--- |
| **`REQ-FUNC-12V-01`** | 2-stage non-inverting drivers (`Q201–Q203` `PN2222A` + `Q204–Q206` `BC557`) cleanly drive `LGRIP_IN`, `RGRIP_IN`, and `HEAD_IN` (`J212.2–4`) **HIGH** ($\ge 4.2\text{ V}$, $> 50\text{ mA}$ drive capability) when `GPIO11–13 = 3.3 V` and **LOW** ($\le 0.2\text{ V}$) when `GPIO11–13 = 0 V`, across `1 kΩ–10 kΩ` `RM4V` input impedance and `0/25/85 °C`. | `CIR-INT03` | `TC-INT03-NOM` | `S + A + T` | Guarantees clean active-HIGH switching of the off-board `RM4V` relay module across BJT $\beta$ and load impedance variations. |
| **`REQ-FUNC-12V-02`** | `12V_RAIL` indicator (`R227=4.7k`, `LED201`) and quiescent driver currents match hand calculations within $\le 5\%$. | `CIR-INT03` | `TC-INT03-NOM` | `S + A` | Stage-1 Dual-Method DC baseline check. |
| **`REQ-FUNC-5V-01`** | Low-side driver `Q401` (`2N7002`, `R403=220 Ω`, `R404=10k`) pulls `RELAY_IN` (`J409.3`) to $\le 0.3\text{ V}$ (ON) when `GPIO14 = 3.3 V` and releases cleanly to OFF ($\le 10\,\mu\text{A}$ leakage) when `GPIO14 = 0 V`, across `1 kΩ–10 kΩ` relay module input loads. | `CIR-INT03` | `TC-INT03-NOM` | `S + A + T` | Proves reliable control of the off-board 5 V relay switching `5V_CONTROLLED`. |
| **`REQ-FUNC-5V-02`** | `5V` main (`LED401`/`R405=1k`) and 4× branch status LEDs (`LED402–405`/`R406–409=1k`) draw `~3 mA` nominal; total nominal switched load (`4 × 0.75 A` PTCs) coordinates below `F402` (`4 A`) and `F407` (`7.5 A`). | `CIR-INT03` | `TC-INT03-NOM` | `S + A` | Confirms tripped-PTC visual diagnostics and nominal fuse coordination. |

---

## 5. 3.3 V LDO & 48 V Power Entry (`CIR-INT04`, `CIR-INT05`, Sheets 7 & 2)

| Req ID | Specification & Acceptance Criterion | Circuit | Test Case | Method | Rationale |
| :--- | :--- | :---: | :--- | :---: | :--- |
| **`REQ-FUNC-3V3-01`** | `U501` (`AMS1117-3.3`) maintains `3.3V` rail within **$3.30\text{ V} \pm 3\%$** (`3.20–3.40 V`) across `4.75–5.25 V` input and `10 mA ↔ 500 mA` load steps with zero sustained ringing across `C501`/`C503` nominal tantalum ESR. | `CIR-INT04` | `TC-INT04-NOM` | `S + A + T` | Supplies clean reference voltage for `ADS1115` (`J104`), I2C pull-ups, and NTC/button dividers. |
| **`REQ-FUNC-3V3-02`** | Active SCR crowbar (`Q501 BT151-600R`, `U502 TL431`, `Q502 BC557` in Rev 2; replaced Rev 1 `D501` `1N4730A`) exhibits negligible quiescent leakage (`< 300 µA`, `223.3 µA` SPICE) at `3.30 V` nominal and trips cleanly at `~3.69 V`; `LED501`/`R501=1k` matches hand math within $\le 5\%$. | `CIR-INT04` | `TC-INT04-NOM` | `S + A` | Validates the Rev 2 active crowbar quiescent behavior (`ECO-05`, replacing leaky `SMAJ3.3A` and under-rated `1 W` `1N4730A`). |
| **`REQ-FUNC-48V-01`** | `48V_ACTUATOR` quiescent draw (`R109/R110` divider + Rev 2 `R111=33k`/`LED101`, `0.084 W` at `54.6 V`) and `D101–D103` (`SMCJ58A`) standoff leakage at `54.6 V` (`< 5 µA` per TVS) match analytical expectations within $\le 5\%$. | `CIR-INT05` | `TC-INT05-NOM` | `S + A` | Confirms zero nuisance TVS conduction at full 13S Li-ion charge (`54.6 V`) and `R111` power margin (`ECO-06`). |
| **`REQ-FUNC-48V-02`** | `48V_ACTUATOR` input filter (`C103`/`C109` `2×470 µF` + `4×4.7 µF` + `2×100 nF` + harness `100–500 nH`) exhibits well-damped AC impedance with damping ratio $\zeta > 0.5$ (or resonant peaking $< 3\text{ dB}$). | `CIR-INT05` | `TC-INT05-NOM` | `S + A` | Prevents LC resonant peaking from exciting `SMCJ58A` clamping or motor driver OV faults. |
