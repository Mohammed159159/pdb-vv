# Larry PDB — Master KiCad-ngspice Verification Test Plan

This document is the single source of truth for SPICE-based safety verification of `PDB_MERGED` (**Rev 2 / `v2.1.0`, `KiCad >= 9.0` [`9.0.9` ERC], 7 active sheets + root, 273 parts**). Methodology follows the **NASA/Aerospace WCCA structure (`TOR-2013-00297`)** for partitioning, dual-method verification, sensitivity, and Extreme Value Analysis (EVA), paired with **tailored industrial/IPC-9592B derating limits** (in place of spaceflight ECSS-Q-ST-30-11C tables) so locally sourced COTS parts are evaluated against realistic robotics margins.

> [!TIP]
> **Physical Intuition — What does a "good" test plan buy you?**
> Without explicit pass/fail limits and fault scenarios written *before* running SPICE, it's dangerously easy to stare at a pretty plot and convince yourself "looks fine." Writing every fault (`FLT-01`–`FLT-09`) and acceptance number up front keeps us honest — even when the simulator flags a `FAIL` like `IRF4905` or `C301/C308`!

> **Detailed Test Specifications & Traceability:** [Onboarding](../ONBOARDING.md) · [Unit Tests](unit.md) · [Integration Tests](integration.md) · [System Tests](system.md) · [Standards Tailoring](../standards.md) · [Architecture Breakdown](../01-architecture/breakdown.md) · [Requirements](../02-requirements/README.md)

## Verification Method & Derating Baseline

| **Component Class**       | **Steady-State / Peak Derating Limit**                                                                                                        | **Primary Verification Method** |
| ------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------- |
| **MOSFETs / BJTs**        | $V_{DS}, V_{CE} \le 80\%$ abs. max; $V_{GS} \le 75\%$ max; $T_J \le 110^\circ\text{C}$; transient within datasheet SOA                        | **S + A + T**                   |
| **Resistors**             | Steady-state $P_D \le 50\%$ package rating; transient pulse within manufacturer pulse curve                                                   | **S + A**                       |
| **Capacitors**            | Electrolytic $V \le 80\%$; **Tantalum $V \le 50\%$** (Rev 1 `C501`/`C503`; upgraded in Rev 2 to `50 V X7R` / `16 V Al-Elec`) | **S + A + I**                   |
| **SCRs / Thyristors**     | $V_{\text{DRM}}, V_{\text{RRM}} \le 80\%$; $I^2t \le 65\%$; $I_{\text{TSM}} \le 65\%$; $T_J \le 110^\circ\text{C}$ | **S + A + T**                   |
| **Diodes / Zeners / TVS** | Reverse voltage $\le 80\%$; steady $P_D \le 50\%$; surge within datasheet $P_{PP}$ vs. $t_p$ curve                                            | **S + A**                       |
| **Fuses / PTCs**          | Extract fault $I(t)$ in SPICE; verify $I^2t$ and trip time against datasheet curves in Python (do not rely on synthetic thermal SPICE models) | **A + S**                       |

_Method key: **S** = ngspice Simulation · **A** = Analytical Hand Calculation / Datasheet Curve Check · **I** = Schematic/Layout/BOM Inspection · **T** = Physical Bench Test (`SIM_PASS (HIL PENDING)` until measured on hardware!)._

### Priority Execution Order Within Each Scope

All testbenches are ordered by **risk of irreversible hardware destruction first**, followed by functional safety and system robustness:

|**Scope**|**Order**|**Target Folder**|**Primary Risk Being Retired**|
|---|---|---|---|
|**Unit**|1|`u01_tl431`, `u02_irf4905_irf9540n`|Blocks Priority 1 integration test; compares 55 V `IRF4905` vs. 100 V `IRF9540N` fallback|
||2|`u04_tvs_zeners`|Validates clamping curves for `SMBJ20A`, `BAT54S`, `1N4730A`, `1.5KE15A`, `SMCJ58A`, `MM1Z12`|
||3|`u03_bc557_pn2222a_2n7002`|Validates switching thresholds and $V_{CE(\text{sat})}$/$V_{GS(\text{th})}$ for OVP + relay drivers|
||4|`u05_ams1117`|Validates dropout voltage and output capacitor ESR stability window|
|**Integration**|1|`int01_19v_ovp`|Destroying Jetson/ProDesk; linear-region SOA runaway, oscillation, 55 V $V_{DS}$ ceiling|
||2|`int02_adc_estop_clamps`|Blowing ESP32 `GPIO15` (`ESTOP_OK`) on 12 V buck fault; `D104` back-feeding `3.3V`|
||3|`int03_relay_drivers`|Unintended servo activation on MCU reset/brownout; `Q401` across `GNDA`/`GNDPWR`|
||4|`int04_3v3_ldo_crowbar`|`D501` (1 W Zener) burning open before `F501` (0.5 A PTC) trips; LDO instability|
||5|`int05_48v_hotplug_tvs`|XT90 hot-plug overshoot, `C103`/`C109` LC ringing, `SMCJ58A` surge energy|
|**System**|1|`sys01_star_ground_coupling`|`NT101` ground bounce causing false trips or noise coupling between power and logic grounds|
||2|`sys02_brownout_sequencing`|Multi-rail power-up/down asymmetry violating fail-safe OFF state|
||3|`sys03_fault_propagation`|High-voltage rail faults cascading into 3.3 V logic and MCU/ADS1115 pins|

## Stage 1: Functional Partitioning, Scope Hierarchy & Dual-Method Baseline

Every critical circuit must be verified by **two independent methods**—closed-form analytical equations first, then ngspice simulation—with a **$\le 5\%$ nominal agreement gate** before any worst-case sweep is trusted. Never simulate `PDB_MERGED.kicad_sch` as a monolith. Model each Device Under Test (DUT) once in `circuits/` (no test voltage sources or `.control` blocks), export it as a `.subckt` via `kicad-cli`, and instantiate it from `tests/` using reusable stimuli in `sim/`.

### Integration Testbenches (Ordered by Hardware Destruction Risk)

1. **`int01_19v_ovp` — 19 V Discrete Over-Voltage Cut-Off (Sheet 5, Priority 1):**
    
    - `U301`/`U302` (`TL431`), `Q302`/`Q304` (`BC557`), `Q301`/`Q303` (`IRF4905` **plus local fallback `IRF9540N`**), `D302`/`D303` (`MM1Z12`), `D301` (`SMBJ20A`), dividers (`R315–R317`, `R323–R325`), `PWR_OK` dividers (`R321/R322`, `R329/R330`), and output caps (`C304/C306` 100 µF) for Jetson (19.76 V nominal trip, 3 A load) and ProDesk (21.0 V nominal trip, 3.4 A load).
        
2. **`int02_adc_estop_clamps` — ADC, Logic & E-Stop Over-Voltage Clamping (Sheets 2, 4, 5, 8, Priority 2):**
    
    - `BUS_VOLTAGE` divider (`R109` 200k / `R110` 10k, `C115` 100 nF) + `D104` (`BAT54S`) feeding `ADS1115` (3.6 V abs. max).
        
    - `ESTOP_LOOP` divider (`R204` 33k / `R210` 10k, `C202` 100 nF) feeding `GPIO15` (`ESTOP_OK`) under 12 V rail faults.
        
    - Current-sensor and rail-voltage dividers (`ACS758` ×1/2, `ACS712-30A`/`05B` ×2/3, 5 V `ACS712` ×1/2, `ADC_V19`, `ADC_V5`, `TH101`/`TH201`) feeding ESP32-S3 ADC1 and `ADS1115`.
        
3. **`int03_relay_drivers` — Active-High 2-Stage & Low-Side Relay Logic Drivers (Sheets 3 & 6, Priority 3):**
    
    - 12 V servo drivers: `Q201–Q203` (`PN2222A`) + `Q204–Q206` (`BC557`) + pull-downs (`R201–R203`, `R234–R236`) + 100 Ω series resistors (`R224–R226`) driving the **logic control inputs** of the off-board `RM4V` relay module (`J212`) on `GNDPWR`.
        
    - 5 V switched driver: `Q401` (`2N7002`, source on `GNDA`) + `R403` (220 Ω) + `R404` (10k pull-down) driving the off-board 5 V relay module input (`J409` `RELAY_IN`, module ground `J409.2` on `GNDPWR`), plus `F402` (4 A) and one switched `0.75 A` PTC output branch (`F403` → `J410`).
        
4. **`int04_3v3_ldo_crowbar` — 3.3 V LDO ESR Stability & 5 V Crowbar Protection (Sheet 7, Priority 4):**
    
    - `U501` (`AMS1117-3.3`) with tantalum input/output capacitors (`C501` 10 µF, `C503` 22 µF), `F501` (0.5 A PTC), and `D501` (`1N4730A`, 3.9 V 1 W Zener) crowbarring faults into `F501`, plus downstream 3.3 V pull-up loads (`R104/R105`, `R130`, `R237`, `R215`).
        
5. **`int05_48v_hotplug_tvs` — 48 V Hot-Plug Inrush, LC Damping & TVS Clamping (Sheet 2, Priority 5):**
    
    - `J103` (XT90-S) battery connection from 13S Li-ion pack (54.6 V max) through wiring inductance into `C103`/`C109` (470 µF 100 V + `2×4.7 µF` + `100 nF` per arm) and `D103` (`SMCJ58A` on `48V_ACTUATOR`), plus `U101`/`U102` and external arm fuse loops (`J107–J110`) feeding `D101`/`D102` (`SMCJ58A`, 64–94 V clamp) at `J101`/`J102`.

### System Testbenches (Tightly Scoped to 2–3 Interacting Blocks)

1. **`sys01_star_ground_coupling`:** 48 V / 12 V transient current step across `NT101` parasitic impedance (`5 mΩ + 5 nH`) coupled with `int01` (`19V_RAIL`) and `int03` (`Q401` on `GNDA` vs. `J409.2` on `GNDPWR`) to verify immunity to ground-bounce false triggering.
    
2. **`sys02_brownout_sequencing`:** Simultaneous asymmetric power-up/down of `12V_RAIL`, `ESTOP_ONOFF`, `5V_RAIL`, and `3V3_RAIL` to prove fail-safe relay OFF state and safe MCU pin levels during brownout or MCU reset.
    
3. **`sys03_fault_propagation`:** High-voltage rail fault injection (48 V regen surge into `D104` and 12 V buck over-voltage into `ESTOP_OK`) coupled with lightly loaded `3V3_RAIL` (`U501`) to test back-feeding and cascading pin over-stress.

## Stage 2: Unit Model Qualification, Tolerance Wrappers & Parasitics

### Unit Tests = Nominal Model Qualification (Not EVA)

Vendor `.subckt` files are nominal models and do not expose internal tolerance parameters. Run unit tests (`circuits/unit/`) strictly to qualify each model and populate `models/tolerances.yaml`:

- **Target models:** `u01_tl431` (TI/Onsemi), `u02_irf4905_irf9540n` (Infineon/Vishay), `u03_bc557_pn2222a_2n7002`, `u04_tvs_zeners` (`SMCJ58A`, `SMBJ20A`, `1.5KE15A`, `1N4730A`, `MM1Z12`, `BAT54S`), and `u05_ams1117`.
    
- **Qualification checks:** Drop each part into a 2-component curve tracer to verify datasheet $V_{\text{ref}}$, $V_{GS(\text{th})}$, $R_{DS(\text{on})}$, $V_{CE(\text{sat})}$, $V_Z$, and TVS breakdown/clamping points, and audit KiCad `Sim.Pins` node mapping against the `.SUBCKT` header line.
    
- **Tolerance injection for Integration/System EVA:** Store datasheet min/max bounds and temperature coefficients in `models/tolerances.yaml`. Apply passive tolerances via `.param` expressions and active tolerances via external wrapper subcircuits in `models/wrappers/` (e.g., a series voltage source `V_vref_err` on the `TL431` REF pin for $\pm 1\%/\pm 2\%$ tolerance, or a series drain resistance offset for $R_{DS(\text{on})}$ spread).

### Real-World Parasitics, Grounding & Solver Settings

- **Harness & bulk cap parasitics:** Add realistic cable inductance (`100 nH – 500 nH`) and series resistance (`10 mΩ – 50 mΩ`) in series with `J103` (48 V), `J205` (12 V), and `J301` (19 V); include realistic ESR (`20 mΩ – 150 mΩ`) on aluminum electrolytic caps (`C103`, `C109`, `C208/210/212`, `C301`, `C304`, `C306`) and sweep tantalum ESR (`0.1 Ω – 5 Ω`) on `C501`/`C503` (since `AMS1117` requires ESR for loop stability).
    
- **Star-ground (`NT101`) modeling:** Tie `GNDA` to SPICE node `0` (`GND`). Connect `GNDPWR` to `GNDA` via a `0 V` DC source (to measure cross-ground leakage current) for nominal tests, and switch to a parasitic `5 mΩ + 5 nH` branch for ground-bounce tests (`sys01`).
    
- **Realistic stimulus edges & solver accuracy:** Never use zero-rise-time steps or `0 Ω` fault shorts—use `PWL`/`PULSE` edges of `1 µs – 10 µs` and realistic fault resistance (`10 mΩ – 100 mΩ`). Tighten ngspice options (`reltol=1e-4`, `vntol=1u`, `abstol=1n`) and verify `.op` convergence before running `.tran`.

## Stage 3: Multi-Domain SPICE Verification Matrix

All metrics are extracted automatically via `.meas` statements inside ngspice `.control` blocks and exported to `results/metrics/*.csv` for Python verification against `models/tolerances.yaml`.

|**Analysis Mode**|**Command**|**Larry PDB Target**|**Pass / Fail Verification Criterion**|
|---|---|---|---|
|**DC Operating Point**|`.op`|All steady-state rails, LEDs (`R111`, `R227`, `R405–R409`, `R501`), pull-downs, dividers|Quiescent currents match hand math within $\le 5\%$; every resistor obeys $P_D \le 50\%$ package rating (e.g., `R111` 22k on 54.6 V dissipates ~0.135 W → requires $\ge 0.25\text{ W}$ / 1206+ package); `Q301`/`Q303` steady dissipation $< 0.25\text{ W}$ (`IRF4905`) or within heatsink budget (`IRF9540N`)|
|**DC Transfer Sweep**|`.dc`|`int01` (19 V OVP), `int02` (`D104` clamp, `ESTOP_OK`, `PWR_OK` dividers), `int03` (relay input thresholds)|Exact Jetson (~19.76 V) & ProDesk (~21.0 V) trip points; check absence of hysteresis width; verify `BUS_VOLTAGE` $\le 3.6\text{ V}$ up to 94 V input; **flag `GPIO15` (`ESTOP_OK`) voltage when `12V_BUCK` is swept to 21–25 V** (expected failure $> 3.6\text{ V}$ without clamp); confirm `Q201–Q206`/`Q401` cross off-board relay logic thresholds across $\beta$ and input load (`1 kΩ – 10 kΩ`)|
|**Transient Domain**|`.tran`|`int01` (hard buck-short + slow ramp), `int03` (boot/brownout + ground bounce), `int04` (LDO load step + crowbar short), `int05` (48 V XT90 hot-plug)|Peak $V_{DS}$ on `Q301`/`Q303` vs. `-55 V` (`IRF4905`) and `-100 V` (`IRF9540N`); instantaneous power $P(t)=V_{DS}(t)\cdot I_D(t)$ stays inside MOSFET SOA curve; zero OVP oscillation during slow ramp; zero relay chatter at MCU reset/brownout; `D501` (`1N4730A`) peak/sustained power during `F501` trip window; `SMCJ58A` pulse energy within datasheet $P_{PP}(t_p)$ curve|
|**AC Small-Signal**|`.ac`|Sensor RC anti-aliasing filters (`C102`, `C108`, `C114`, `C115`, `C206`, `C311–C314`, `C401`), 48 V & 19 V LC input networks, `U501` LDO output impedance|Confirm designed $-3\text{ dB}$ filter cutoffs; verify input LC damping factor ($\zeta > 0.5$) prevents resonant over-voltage peaking; verify `AMS1117-3.3` phase margin remains stable across `C501`/`C503` tantalum ESR bounds|

## Stage 4: WCCA (Sensitivity, EVA & Monte Carlo) + Larry-Specific FMEA Fault Injection

### Part A — Scalable 3-Step WCCA Workflow

Do not run naive full-factorial ($2^N$) sweeps across all circuit parameters in transient mode. Execute WCCA in three bounded steps via `sim/engines/`:

1. **One-at-a-Time (OAT) Sensitivity Sweep ($2N$ runs):** Perturb each parameter individually to its min/max bound (resistor tolerance + TCR, `TL431` $V_{\text{ref}}$, Zener $V_Z$, BJT $\beta/V_{BE}$, cap ESR) to compute $\frac{\partial y}{\partial x_i}$ and record the sensitivity sign.
    
2. **Deterministic Extreme Value Analysis (EVA, 2–6 runs):** Lock every parameter simultaneously to its worst-case high direction, then worst-case low direction, across temperature corners (**0 °C, 25 °C, 85 °C**).
    
    - _Critical Jetson OVP Gate:_ At the **Minimum Trip Corner**, verify `Q301` does not nuisance-trip at 19.0 V + buck ripple; at the **Maximum Trip Corner**, verify it cuts off strictly below the Jetson Orin Nano 20.0 V absolute maximum (or document exact risk/resistor-grade change needed, since nominal tolerance spread is already ~19.3–20.2 V).
        
3. **Screened Full-Factorial ($2^k$) + Monte Carlo:** Run all combinations only on the top $k \le 5$ dominant parameters ($2^5 = 32$ runs) to catch nonlinear interactions, followed by **200–500 Monte Carlo runs** to quantify statistical distribution.

### Part B — FMEA Single-Point Fault Injection Matrix

Every fault below maps directly to a real failure mode on the Larry PDB schematic (the generic "missing flyback diode on an inductive relay coil" test is removed because `Q204–Q206` and `Q401` drive off-board relay module **logic inputs** via `J212`/`J409`, not raw coils):

| **Fault ID** | **Target**                   | **Injected Failure Scenario**                                                                                                                                                                                                                                                                                                                                                                          | **What Must Be Proven / Evaluated**                                                                                                                                                                                                                                                                                                                          |
| ------------ | ---------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| **FLT-01**   | `int01`                      | **19 V Buck Hard-Short Step:** Ramp `19V_BUS` from 19.0 V → 54.6 V in `5 µs` through `200–500 nH` harness inductance under 3 A / 3.4 A load (with `D301` intact and `D301` failed-open)                                                                                                                                                                                                                | Check whether inductive turn-off spike breaches `IRF4905` `-55 V` $V_{DS,\max}$ (and `44 V` 80% derating); compare directly against `IRF9540N` (`-100 V`); confirm `19V_JET` / `19V_PD` never exceed computer abs. max                                                                                                                                       |
| **FLT-02**   | `int01`                      | **19 V Buck Slow-Ramp Drift (No-Hysteresis Stress):** Ramp `19V_BUS` slowly from 19.0 V → 25.0 V over `10 ms` into `C306`/`C304` + 3 A / 3.4 A load                                                                                                                                                                                                                                                    | Detect linear-region operation or limit-cycle oscillation around 19.76 V / 21.0 V; integrate $P(t)=V_{DS}(t)\cdot I_D(t)$ against the MOSFET SOA curve to verify `Q301`/`Q303` cannot fail short-circuit (and quantify if positive-feedback hysteresis must be added)                                                                                        |
| **FLT-03**   | `int02` / `sys03`            | **12 V Buck Over-Voltage into `ESTOP_OK`:** Sweep/step `12V_BUCK` to 21 V (`D201` `1.5KE15A` clamp) and 25 V into `R204` (33k) / `R210` (10k) → `GPIO15`                                                                                                                                                                                                                                               | Quantify `GPIO15` over-voltage ($21 \times \frac{10}{43} \approx 4.88\text{ V} > 3.6\text{ V}$) and clamp current into ESP32 ESD diode; determine if a `BAT54S` / 3.3 V Zener clamp is required on `ESTOP_OK`                                                                                                                                                |
| **FLT-04**   | `int02` / `sys03`            | **48 V Regen / Load-Dump Surge into `BUS_VOLTAGE`:** Inject a 94 V pulse (`SMCJ58A` upper clamping limit) through `R109` (200k) into `D104` (`BAT54S`) with `U501` (`3.3V` LDO) lightly loaded                                                                                                                                                                                                         | Verify `BUS_VOLTAGE` stays strictly $< 3.6\text{ V}$ (`ADS1115` limit) AND verify clamp current through `D104` cannot pull up the `3.3V` rail (since `AMS1117` cannot sink current)                                                                                                                                                                          |
| **FLT-05**   | `int04`                      | **`AMS1117-3.3` Internal Short (Crowbar Survival):** Short `U501` IN-to-OUT (`5V` source) through `F501` cold resistance (`0.2–0.5 Ω`) into `D501` (`1N4730A`, 3.9 V 1 W Zener)                                                                                                                                                                                                                        | Measure peak/sustained power in `D501` ($\ge 3.9\text{ W}$ at 1 A trip current on a 1 W package) and compare against `F501` datasheet time-to-trip curve to check whether `D501` burns open before `F501` trips; check resulting current through 3.3 V pull-ups (`R104/105`, `R130`, `R237`, `R215`) into ESP32 GPIOs                                        |
| **FLT-06**   | `int03` / `sys01` / `sys02`  | **Power-Sequencing Asymmetry & `GNDPWR` Bounce:** (a) Ramp 12 V and 5 V up while 3.3 V = 0 V or MCU pins are High-Z; (b) Inject `±0.5 V – 1.0 V` bounce pulse on `GNDPWR` across `NT101` (`5 mΩ + 5 nH`) while `GPIO14` is LOW                                                                                                                                                                         | Prove `Q201–Q206` hold `LGRIP_IN`/`RGRIP_IN`/`HEAD_IN` strictly OFF across all boot/brownout states; prove `Q401` (source on `GNDA`) cannot false-trigger `J409` (`GNDPWR`) or inject fault current across `NT101`; sweep off-board relay input impedance (`1 kΩ – 10 kΩ`)                                                                                   |
| **FLT-07**   | `int01` & `int03`/ `5V_RAIL` | **Pre-Fuse / Pre-PTC Short-Circuit Let-Through:** Apply a `50 mΩ` output short on `19V_JET` (`F303` 3 A), `19V_PD` (`F302` 5 A), and `5V_ARM_L` (`F403` 0.75 A PTC)                                                                                                                                                                                                                                    | Extract peak fault $I(t)$ and $I^2t$ in SPICE, then cross-plot in Python against fuse/PTC clearing curves to verify `Q301`/`Q303` and copper traces survive before the fuse/PTC opens                                                                                                                                                                        |
| **FLT-08**   | `int05`                      | **48 V XT90-S Hot-Plug & Load-Dump Surge:** Connect `54.6 V` battery step (`1 µs` rise) through `100–500 nH` harness inductance into discharged `C103`/`C109` (`470 µF × 2`), followed by a `60 A → 0 A` arm-stall release transient                                                                                                                                                                   | Verify peak bus overshoot stays within `SMCJ58A` (`D101–D103`) clamping window (`64–94 V`), peak surge power stays inside `SMCJ58A` $P_{PP}(t_p)$ derating curve, and `C103`/`C109` (`100 V` rated) stay $\le 80\text{ V}$                                                                                                                                   |
| **FLT-09**   | `int02`/`sys03`              | **Open Ground Leg on `ACS758` Current Dividers (`R106`, `R107`, or `R108`):** Open-circuit the bottom `10 kΩ` resistor (`R106–R108` → `100 MΩ`) while `U101`/`U102`/`U104` (`ACS758xCB-050B`, `5V` supply) output quiescent (`2.5 V`) and full-scale (`+50 A` → `4.5 V`) signals into `J104` (`ADS1115`, `3.3V` VDD) via the top `10 kΩ` series resistor (`R101–R103`), modeled with `adc_pin_esd.inc` | Quantify pin voltage $(V_{\text{pin}} \le 3.6\text{ V}$ `ADS1115` abs. max) and ESD diode injection current $(I_{\text{ESD}} = \frac{4.5\text{ V} - (3.3\text{ V} + V_F)}{10\text{ k}\Omega} \approx 80\text{–}90\text{ }\mu\text{A} \ll 10\text{ mA}$ max); verify whether external Schottky clamping is needed to prevent MUX crosstalk across `AIN0–AIN3` |

## Explicit Out-of-SPICE Boundaries (Tracked in `docs/02-requirements/gaps.md`)

To keep verification claims audit-ready, the following safety items are **explicitly excluded from ngspice** and assigned to Analysis (**A**), Inspection (**I**), or Physical Bench Testing (**T**):

- **PCB copper thermal sizing & spacing:** High-current pours (63 A battery, 32 A/arm, 25 A 12 V, ~10 A 19 V) and 48 V clearance/creepage verified via **IPC-2152 / IPC-2221C** during layout (**A + I**).
    
- **Procurement & footprint pinouts:** Physical verification of SOT-23 `TL431` (TI DBZ `1=K, 2=REF, 3=A`), `PN2222A` (`E-B-C`), `BC557` (`C-B-E`), active-HIGH `RM4V` inputs, and XT60 pad 1 = `(-)` before fab/assembly (**I + T**).
    
- **Section 8 Priority A system-level gaps:** E-stop not cutting 48 V arm power, missing 3rd pin (`ESTOP_LOOP`) optocoupler feed to arm boards, missing hardware E-stop reset latch, 48 V regen over-voltage (64–94 V TVS clamp vs. 60 V motor limit), and 13S full charge (54.6 V) vs. Damiao `DM-J6216P` 54 V rating (**A + T**, tracked as open pre-power-up blockers).

## Stage 5: Traceable Test Case IDs & Pass/Fail Acceptance Matrix

#### Unit Qualification Test Cases (`CIR-U01` – `CIR-U05`)

| **Test ID**     | **Target**                 | **Analysis & Stimulus**                                                                                                                                             | **Pass / Fail Acceptance Criterion**                                                                                                                                                                                                                          |
| --------------- | -------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **TC-U01-QUAL** | `u01_tl431`                | `.dc` cathode sweep (`0–36 V`), audit `Sim.Pins` against the vendor `.SUBCKT` header line for SPICE, and log physical TI DBZ (`1=K, 2=REF, 3=A`) for PCB inspection | $V_{\text{ref}} = 2.495\text{ V} \pm 1\%$; regulating knee occurs at $I_K \le 1\text{ mA}$                                                                                                                                                                    |
| **TC-U02-QUAL** | `u02_irf4905_irf9540n`     | `.dc` $I_D(V_{GS})$ & $I_D(V_{DS})$ curve tracer (`IRF4905` vs. `IRF9540N`)                                                                                         | $V_{GS(\text{th})} \in [-4.0, -2.0]\text{ V}$; $R_{DS(\text{on})}$ at $V_{GS}=-12\text{ V}$ within $\pm 15\%$ of datasheet (`~20 mΩ` vs. `~117–200 mΩ`)                                                                                                       |
| **TC-U03-QUAL** | `u03_bc557_pn2222a_2n7002` | `.dc` collector/drain saturation curves across `0°C, 25°C, 85°C`                                                                                                    | $V_{CE(\text{sat})} \le 0.3\text{ V}$ at $I_C = 10\text{ mA}$; `2N7002` $V_{GS(\text{th})} \in [1.0, 2.5]\text{ V}$                                                                                                                                           |
| **TC-U04-QUAL** | `u04_tvs_zeners`           | `.dc` / `.tran` reverse breakdown & forward conduction sweeps                                                                                                       | `SMCJ58A` ($V_{BR} \approx 64.4\text{ V}$), `SMBJ20A` ($V_{BR} \approx 22.2\text{ V}$), `1.5KE15A` ($V_{BR} \approx 14.3\text{ V}$), `1N4730A` ($3.9\text{ V} \pm 5\%$), `MM1Z12` ($12\text{ V} \pm 5\%$), `BAT54S` ($V_F \le 0.4\text{ V}$ at $1\text{ mA}$) |
| **TC-U05-QUAL** | `u05_ams1117`              | `.dc` line/load regulation (`4.5–5.5 V`, `5–800 mA`) + `.ac` ESR sweep (`0.05–5 Ω`)                                                                                 | $V_{\text{out}} = 3.30\text{ V} \pm 1.5\%$; phase margin $\ge 45^\circ$ inside tantalum ESR band (`0.1–5 Ω`)                                                                                                                                                  |

#### Integration Test Cases (`CIR-INT01` – `CIR-INT05`)

| **Test ID**       | **Target**               | **Scenarios Covered**                                                                                                                                            | **Pass / Fail Acceptance Criterion**                                                                                                                                                                                                                                                                |
| ----------------- | ------------------------ | ---------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **TC-INT01-NOM**  | `int01_19v_ovp`          | `.op`, `.dc` (`18–25 V`), `.ac` input LC damping                                                                                                                 | Nominal trip at `19.76 V` (Jetson) & `21.0 V` (ProDesk) within $\pm 1\%$; $P_D < 0.25\text{ W}$ at $19.0\text{ V}$; `PWR_OK` $\in [2.8, 3.1]\text{ V}$                                                                                                                                              |
| **TC-INT01-WCCA** | `int01_19v_ovp`          | OAT sensitivity, EVA (`0/25/85°C`), screened $2^k$, 300-run MC                                                                                                   | EVA-min trip $> 19.0\text{ V} + V_{\text{ripple}}$ (zero nuisance trips); EVA-max trip $< 20.0\text{ V}$ (Jetson) & $< 21.0\text{ V}$ (ProDesk) (or log required resistor grade fix)                                                                                                                |
| **TC-INT01-FLT**  | `int01_19v_ovp`          | `FLT-01` (54.6 V hard step), `FLT-02` (slow ramp), `FLT-07` (output short)                                                                                       | Peak $V_{DS} \le 80\%$ rating (`44 V` for `IRF4905`, `80 V` for `IRF9540N`); $P(t)$ inside datasheet SOA; zero limit-cycle chatter; output never exceeds computer abs. max                                                                                                                          |
| **TC-INT02-NOM**  | `int02_adc_estop_clamps` | `.op`, `.dc`, `.ac` on all ADC1 & `ADS1115` dividers/filters                                                                                                     | Scaling matches firmware constants within $\le 2\%$; $-3\text{ dB}$ anti-aliasing cutoffs verified; `R111` $P_D \le 50\%$ package rating                                                                                                                                                            |
| **TC-INT02-FLT**  | `int02_adc_estop_clamps` | `FLT-03` (`12V_BUCK` at `21–25 V`), `FLT-04` (`94 V` surge on `BUS_VOLTAGE`), `FLT-09` (open ground leg `R106–R108` on `ACS758` dividers with `adc_pin_esd.inc`) | `BUS_VOLTAGE` ≤ 3.6 V (`ADS1115` limit); `ACS758` divider output stays ≤ 3.6 V with ESD injection current $I_{\text{ESD}} \ll 10\text{ mA}$ (or flag external clamp need if MUX crosstalk risk exists); flag `ESTOP_OK` (`GPIO15`) if > 3.6 V (`~4.88 V` at `21 V`) to mandate clamp diode addition |
| **TC-INT03-NOM**  | `int03_relay_drivers`    | `.dc` & `.tran` switching (`GPIO11–14` HIGH/LOW), `1–10 kΩ` relay load sweep                                                                                     | Off-board `RM4V` & `J409` inputs cleanly exceed logic HIGH/LOW thresholds across $\beta$ and temp corners                                                                                                                                                                                           |
| **TC-INT03-FLT**  | `int03_relay_drivers`    | `FLT-06a` (MCU reset/High-Z/0 V 3.3 V rail), `FLT-07` (`5V_ARM_L` PTC short)                                                                                     | Relay control outputs stay strictly $< 0.3\text{ V}$ (OFF) during all boot/brownout states; `F403` let-through $I^2t$ within trace/relay rating                                                                                                                                                     |
| **TC-INT04-NOM**  | `int04_3v3_ldo_crowbar`  | `.op`, `.tran` load step (`10 mA ↔ 500 mA`), `.ac` ESR bounds                                                                                                    | Output stays within $3.3\text{ V} \pm 3\%$; zero ringing across `C501`/`C503` ESR tolerance                                                                                                                                                                                                         |
| **TC-INT04-FLT**  | `int04_3v3_ldo_crowbar`  | `FLT-05` (`U501` IN-to-OUT `5 V` internal short into `D501` + `F501`)                                                                                            | `D501` (`1N4730A`) thermal energy stays below burnout before `F501` trips (or flag need for higher-wattage Zener/SCR crowbar); GPIO pull-up injection $< 5\text{ mA}$                                                                                                                               |
| **TC-INT05-NOM**  | `int05_48v_hotplug_tvs`  | `.op`, `.ac` LC input filter (`C103`/`C109` + harness inductance)                                                                                                | LC damping $\zeta > 0.5$ (or peak resonant gain $< 3\text{ dB}$); quiescent LED/divider power $\le 50\%$ resistor rating                                                                                                                                                                            |
| **TC-INT05-FLT**  | `int05_48v_hotplug_tvs`  | `FLT-08` (`54.6 V` XT90 hot-plug step + `60 A` load-dump release)                                                                                                | `C103`/`C109` peak voltage $\le 80\text{ V}$ (`80%` of `100 V`); `SMCJ58A` pulse power within datasheet $P_{PP}(t_p)$ curve                                                                                                                                                                         |

#### System Interaction Test Cases (`CIR-SYS01` – `CIR-SYS03`)

|**Test ID**|**Target**|**Coupled Blocks & Stimulus**|**Pass / Fail Acceptance Criterion**|
|---|---|---|---|
|**TC-SYS01-GND**|`sys01_star_ground_coupling`|`int01` + `int03` + `NT101` (`5 mΩ + 5 nH`) with `±0.5–1.0 V` `GNDPWR` bounce (`FLT-06b`)|Zero false triggering of `Q401` (`5V_CONTROLLED`) or `Q301`/`Q303` (`19V` OVP); peak `GNDA` shift $< 50\text{ mV}$|
|**TC-SYS02-SEQ**|`sys02_brownout_sequencing`|`12V_RAIL` + `ESTOP_ONOFF` + `5V_RAIL` + `3V3_RAIL` asymmetric ramp/brownout (`FLT-06a`)|All servo relays (`J212`) and `5V_CONTROLLED` (`J409`) remain strictly de-energized whenever `3.3V` is below brownout threshold or `ESTOP_OK` is LOW|
|**TC-SYS03-PROP**|`sys03_fault_propagation`|`48V` surge (`D104`) + `12V` OVP (`ESTOP_OK`) + lightly loaded `3V3_RAIL` (`U501`, `10 mA`) (`FLT-03`, `FLT-04`)|`3.3V` rail rises $\le 3.45\text{ V}$ (no LDO reverse back-feed); all ESP32-S3 and `ADS1115` pins remain $\le 3.6\text{ V}$|