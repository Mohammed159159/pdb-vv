# Larry PDB — Standards Tailoring & Verification Governance

This document defines the exact engineering standards **adopted**, **modified**, and **waived** for the Verification & Validation (V&V) of **Larry PDB (`PDB_MERGED`, Rev 2 / `v2.1.0`, 7 active sheets + root, 273 unique non-power RefDes parts)**. It serves as the single normative baseline governing [architecture breakdown](./01-architecture/breakdown.md), [requirements](./02-requirements/README.md), [test plans](./03-tests/README.md), [component tolerances & derating limits](../models/tolerances.yaml), and final PDR/CDR compliance reports in [results/reports/](../results/reports/README.md).

> [!TIP]
> **Why Borrow Aerospace/Space Standards (ECSS / NASA) for a Student Robotics PDB?**
> A lab robot obviously doesn't launch on a rocket or face cosmic rays. So why cite `ECSS-Q-ST-30-11C` and `TOR-2013-00297`? Because aerospace standards solved the *exact same engineering discipline problem* we face: **how do you systematically prove a high-energy power board won't destroy expensive hardware or injure someone *before* powering it up?** We adopt their **process** (partitioning, dual-method hand-math gates, worst-case tolerances, derating tables, and fault injection), tailor their **limits** to terrestrial industrial parts (`IPC-9592B`), and explicitly **waive** irrelevant space mandates (radiation, vacuum, 100% flight screening). See [GLOSSARY.md](./GLOSSARY.md) for any unfamiliar acronym.

---

## 1. Scope, Tailoring Tier & Operating Envelope

### 1.1 Hardware Scope
Covers all five power distribution rails, protection stages, E-stop/relay logic, current/voltage/temperature telemetry, and star-ground isolation (`NT101`) of `PDB_MERGED`:
- **48 V Actuator Bus** (`MOTOR_RAIL_48V`, 13S Li-ion `54.6 V` max, `63 A` off-board breaker, `2 × 32 A` gPV arm fuses via `J107–J110`)
- **19 V Compute Bus** (`19V_RAIL`, discrete Jetson `19.76 V` & ProDesk `21.0 V` OVP cut-offs, `3 A` / `5 A` branches)
- **12 V Servo & E-Stop Domain** (`12V_RAIL` + `ESTOP_ONOFF`, `25 A` input, `3 × 7.5 A` branches, 2-stage fail-safe `PN2222A`+`BC557` relay drivers, E-stop loop)
- **5 V Logic & Switched Domain** (`5V_RAIL`, `7.5 A` input, `Q401` relay driver, `4 A` main + `4 × 0.75 A` PTC branches)
- **3.3 V Analog/Pull-Up Rail & MCU Interface** (`3V3_RAIL` + `MCU`, `AMS1117-3.3`, `C501 10 µF 50 V X7R`, `C503 22 µF 16 V Al-Elec`, `F501 WT-1206-050` PTC + Rev 2 active SCR crowbar `Q501 BT151-600R`/`U502 TL431`/`Q502 BC557`, `ESP32-S3-DevKitC-1` + `ADS1115`)

### 1.2 Program Tailoring Tier (`TOR-2013-00297` Class C Elevated)
Larry PDB is a **terrestrial semi-humanoid robotics** platform built with locally sourced COTS parts, not a zero-access spaceflight vehicle. Applying raw spaceflight rules blindly wastes effort on irrelevant radiation/vacuum mandates while still risking real hardware destruction on high-energy power stages. Therefore, this project adopts:
- **Baseline Tier:** **TOR-2013-00297 Class C (Medium-Risk Robotics)** with **IPC-9592B industrial/robotics component derating** (tailored from `ECSS-Q-ST-30-11C Rev. 2`).
- **Elevated Class B/A Rigor on Critical Paths:** Full quantitative 3-step WCCA (OAT → EVA → screened $2^k$ + Monte Carlo), formal steady-state + transient stress/SOA audits, and single-point FMECA fault injection are **mandatory** on all irreversible hardware-destruction and human-safety blocks:
  - `int01_19v_ovp` (computer over-voltage cut-off), `int02_adc_estop_clamps` (MCU/ADC over-voltage protection), `int03_relay_drivers` & `ESTOP_ONOFF` (fail-safe actuation), `int04_3v3_ldo_crowbar` (LDO stability & 5 V fault crowbar), `int05_48v_hotplug_tvs` (48 V inrush/surge clamping), and `sys01`–`sys03` cross-domain interactions.

### 1.3 Environmental & Lifecycle Regimes
| Parameter / Regime | Project Standard Value | Engineering Rationale |
| :--- | :--- | :--- |
| **Ambient Board Temperature Corners ($T_A$)** | **$0\,^\circ\text{C},\; 25\,^\circ\text{C},\; 85\,^\circ\text{C}$** | Spans cold lab/indoor startup (`0 °C`), nominal bench (`25 °C`), and hot enclosed chassis (`85 °C`, matching `TH101`/`TH201` firmware thermal shutdown at `~85 °C` after `~70 °C` warning). |
| **Beginning-of-Life (BOL)** | $25\,^\circ\text{C}$ + Initial Tolerance ($T_i$) | Establishes nominal dual-method validation and physical Hardware-in-the-Loop (HIL) bench acceptance limits. |
| **End-of-Life (EOL)** | $T_i + T_t + T_a + T_o$ across $0\text{–}85\,^\circ\text{C}$ ($T_r = 0\%$) | Proves compliance across temperature drift, commercial part aging, solder shift, and MLCC DC-bias loss. |
| **Max Hot Acceptance Case/Ambient** | $T_A = 85\,^\circ\text{C}$ | All thermal junction calculations ($T_J$) and hot derating checks are evaluated at $T_A = 85\,^\circ\text{C}$. |

---

## 2. Standards Governance Matrix (Adopted / Modified / Waived)

| Standard / Reference | Local Copy | Status | Adopted Provisions | Larry PDB Modifications / Waivers |
| :--- | :--- | :---: | :--- | :--- |
| **Aerospace / NASA `TOR-2013-00297 Rev A`** (*WCCA Guidelines*) & **NASA WCCA Quick Reference** | [WCCA Guidelines](./resources/Electrical%20Design%20Worst-Case%20Circuit%20Analysis%20-%20Guidelines.pdf), [WCCA Quick Ref](./resources/Worst%20Case%20Circuit%20Analysis%20%28WCCA%29.pdf), [AEi WCCA](./resources/The%20Who%2C%20What%2C%20When%2C%20and%20Why%20of%20WCCA.pdf) | **Modified** | Functional partitioning; dual-method verification ($\le 5\%$ nominal gate); structured PDD (`models/tolerances.yaml`); Level 1/2/3 hierarchy; Option 1 (EVA) first pass, Option 5 (RSS/MC) statistical fallback; local derived requirements checklist (`A.12`); heritage re-validation triggers. | **Modified:** Applied at Class C elevated to Class B/A on power/safety/sensing blocks rather than 100% of non-critical indicator LEDs; terrestrial $0\text{–}85\,^\circ\text{C}$ corners; 3-step scalable WCCA (OAT → EVA → screened $2^k$ + 200–500 MC) instead of intractable $2^N$ transient sweeps. **Waived:** Radiation drift ($T_r = 0\%$), Radiation Design Margin (RDM $\ge 2\times$), and Radiation Lot Acceptance Testing / Enhanced Low Dose Rate Sensitivity (RLAT/ELDRS). |
| **ECSS `ECSS-Q-ST-30-11C Rev. 2`** (*Derating - EEE components*) | [ECSS Derating](./resources/Derating%20-%20EEE%20components.pdf) | **Modified** | Load-ratio equation; thermal $T_J$ methodology (`3.2.5`); **Protection / Fail-Safe Mode full-derating rule (`5.3.2g–h`)**; transient/surge derating rules (`5.4.2a–e`); solid tantalum `50%` voltage rule; resistor `50%` power / `80%` element voltage; fuse $I_{\text{source}} \ge 3\times I_{\text{rated}}$ (`6.17.3c`); $T_J \le 110\,^\circ\text{C}$ baseline cap. | **Modified:** Replaced spaceflight MLCC `60%` / rectifier `75%` limits with **IPC-9592B** industrial/robotics tiers (Section 4). **Waived:** Clause `5.3.2d` ban on aluminum electrolytic capacitors (allowed under IPC-9592B `80% V` / `80% I_rms` / Arrhenius life check); vacuum bundle derating (kept as advisory only for sealed enclosures); 100% spaceflight lot surge screening. |
| **IPC-9592B** (*Requirements for Power Conversion Devices*) | *(Industrial benchmark aligned via [ECSS Derating](./resources/Derating%20-%20EEE%20components.pdf))* | **Adopted** | Commercial/industrial COTS derating limits for MOSFETs, BJTs, diodes, aluminum electrolytics, MLCCs, solid tantalums (`50%` max), resistors (`50% P`), and fuses/PTCs (`70–75%`). | Tightened semiconductor $T_J$ cap from $125\,^\circ\text{C}$ to **$110\,^\circ\text{C}$** and MOSFET $V_{GS}$ from `80%` to **`75%`** to retain margin across local Egypt COTS part sourcing. |
| **MIL-STD-1629A**, **ECSS-Q-ST-30-02C**, **`TOR-2009(8591)-13`**, **SAE ARP5580**, **RAC FMD-91**, *Effective FMEAs* | [ECSS FMECA](./resources/Failure%20Mode%2C%20Effects%2C%20and%20Criticality%20Analysis%20%28FMECA%29.pdf), [MIL-STD-1629A](./resources/Procedures%20for%20performing%20a%20Failure%20Mode%2C%20Effects%2C%20and%20Criticality%20Analysis.pdf), [TOR-2009 FMECA](./resources/Space%20Vehicle%20Failure%20Modes%2C%20Effects%2C%20and%20Criticality%20Analysis%20%28FMECA%29%20Guide.pdf), [ARP5580](./resources/Recommended%20Failure%20Modes%20and%20Effects%20Analysis%20%28FMEA%29%20Practices%20for%20Non-Automobile%20Applications.pdf), [Effective FMEAs](./resources/Effective%20FMEAs%20-%20Achieving%20Safe%2C%20Reliable%2C%20and%20Economical%20Products%20and%20Processes%20Using%20Failure%20Mode%20and%20Effects%20Analysis.pdf) | **Modified** | Functional + 5-domain Interface + selective Piece-Part ("To Level Necessary") FMECA; strict Function / Mode / 3-tier Effect / Cause / Controls separation; Severity-first + SPF + latent-fault prioritization (**ban on raw RPN gating**); two-fault checks on latent protection failures; empirical $\alpha$ failure-mode ratios; single-fault SPICE injection primitives. | **Modified:** Selective piece-part FMECA targets Cat I/II, SPFs, protection circuits, and irreversible damage paths (**FLT-01** through **FLT-09**); qualitative probability tiers (`A–E`) or relative $\alpha$-weighted criticality permitted where MIL-HDBK-217 $\lambda_p$ datasets are unavailable for COTS modules. **Waived:** Full bottom-up piece-part FMECA on passive status LEDs/test points. |
| **ISO 13849-1** (*Safety of Machinery — Control Systems*) | *(External functional safety reference)* | **Modified** | Fail-safe de-energized default state (`ESTOP_ONOFF` NC loop, `Q201–Q206` active-HIGH non-inverting relay drivers, `Q401` boot pull-down) under MCU reset, High-Z GPIO, or 3.3 V / 5 V loss. | **Modified:** Applied as an architectural fail-safe design principle rather than formal SIL/PLd certification. Known gaps (48 V arms not cut by E-stop, missing hardware reset latch) are explicitly tracked as Priority A blockers in [gaps.md](./02-requirements/gaps.md). |
| **IPC-2152 & IPC-2221C** (*PCB Thermal Sizing & Spacing*) | *(External layout standards)* | **Adopted (Out-of-SPICE)** | Trace/pour copper sizing using SPICE RMS currents (`63 A` battery, `32 A`/arm, `25 A` 12 V, `~10 A` 19 V); `48 V` (`54.6 V` peak / `94 V` TVS clamp) clearance & creepage verification. | Verified via Analysis (`A`) and Layout Inspection (`I`) during PCB routing — explicitly excluded from `ngspice`. |
| **NASA `LLIS 782` & `LLIS 786`** (*Stress Analysis & Independent Review*) | [Links.md](./resources/Links.md) | **Adopted** | Worst-case (not nominal) part stress audit prerequisite; self-contained zero-tribal-knowledge artifacts; closed-loop discrepancy tracking to verified mitigation. | Peer review executed via automated traceability/margin checks (`scripts/build_reports.py`) + independent engineering sign-off checklist prior to PCB fabrication. |
| **Power Electronics Analytics & SPICE Solver Rigor** (*Erickson & Maksimović*, *Kundert*, *Ngspice Manual*, *ADI Binary EVA*) | [Fundamentals of Power Electronics](./resources/Fundamentals%20of%20Power%20Electronics.pdf), [Ngspice Manual](./resources/ngspice-manual.pdf), [Worst-Case Analysis](./resources/Worst-Case%20Analysis.pdf), [Reliability Methods](./resources/Reliability%20Analysis%20Methods.pdf) | **Adopted** | Middlebrook input filter damping & impedance separation; LDO ESR stability bounds; `method=trap` default with `tmax/10` ringing verification; `.spiceinit` parity (`ltpsa` + `strict_errorhandling`); external tolerance wrappers; non-sinking LDO + ESD diode stubs. | Applied uniformly across all unit, integration, and system testbenches. |

### 2.1 Explicit Waivers Summary
The following spaceflight/aerospace provisions are **formally waived** for Larry PDB:
1. **Radiation Environment — Total Ionizing Dose (`TID`), Single-Event Effects (`SEE`/`SEU`), Enhanced Low Dose Rate Sensitivity (`ELDRS`), Radiation Design Margin (`RDM ≥ 2×`), and Radiation Lot Acceptance Testing (`RLAT`):** Terrestrial indoor/lab robot — $T_r = 0\%$.
2. **Prohibition of Aluminum Electrolytic Capacitors (`ECSS 5.3.2d`):** Allowed (`C103/C109`, `C208/210/212`, `C301/304/306`, `C403`) subject to IPC-9592B `80%` voltage/ripple derating and `C × 0.3 / ESR × 10` dry-out sensitivity checks.
3. **Vacuum Harness Bundle Derating (`ECSS Table 6-41`) & Outgassing Screening:** Ambient air convection applies (sealed-chassis hot spots are bounded via $T_A = 85\,^\circ\text{C}$ and `TH101`/`TH201` telemetry).
4. **Full 100% Piece-Part FMECA & Formal ISO 13849-1 / PL Certification:** Scoped selectively to Cat I/II, SPFs, interfaces, and hardwired protection/clamping paths; non-critical status LEDs and test points require only DC stress/derating checks.

---

## 3. Worst-Case Circuit Analysis (WCCA) Policy (`TOR-2013-00297` Tailored)

### 3.1 Stage-1 Dual-Method Gate ($\le 5\%$ Nominal Agreement)
No WCCA sweep or fault result may be cited until the circuit passes the **Dual-Method Baseline**:
1. Document closed-form analytical equations (trip thresholds, divider scaling, steady-state currents/dissipation, LC damping $\zeta$, and ESR zero frequency) in the circuit's `README.md` **before** running `ngspice`.
2. Run nominal `25 °C` `.op` / `.dc` / `.ac` / `.tran` simulation.
3. Require **$\le 5\%$ agreement** between analytical math and nominal `ngspice` outputs. Any deviation $> 5\%$ halts WCCA until resolved (exposing `Sim.Pins` mismatches, missing parasitics, unit errors, or model flaws).

### 3.2 Part Parameter Variation Database (PDD — `models/tolerances.yaml`)
Every component parameter in `models/tolerances.yaml` decomposes EOL variation into constituent tolerances (`TOR-2013-00297 §3.F.3`):
- **$T_i$ (Initial Tolerance):** Purchased % or datasheet min/max at $25\,^\circ\text{C}$ (e.g., `±1%` / `±5%` resistors, `TL431` $V_{\text{ref}}$ grade).
- **$T_t$ (Temperature Drift):** $P(T) = P_0[1 + \text{TCR}\times 10^{-6}(T - 25\,^\circ\text{C})]$ across $0\text{–}85\,^\circ\text{C}$. Classify explicitly as **Random** ($\pm$ TCR), **Biased** (predictable sign, e.g., BJT $V_{BE} \approx -2\text{ mV}/^\circ\text{C}$, MOSFET $R_{DS(\text{on})}(T)$), or **Mixed**.
- **$T_a$ (Aging / Life Drift):** Commercial thick-film R $\pm 1\text{–}2\%$ life shift; aluminum electrolytic aging ($C \times 0.8$, $\text{ESR} \times 2$ EOL; $C \times 0.3$, $\text{ESR} \times 10$ dry-out fault). Never treat BOL datasheet specs as EOL.
- **$T_o$ (Other Shifts):** Solder-heat shift ($\pm 0.2\%$ SMD chip R) and Class II X7R/X5R MLCC DC-bias capacitance reduction.
- **$T_r$ (Radiation):** `0%` (waived).

**Level-1 Constituent Combination Rules** (fractional tolerances positive):
- **Level-1 EVA (Default First Pass — Algebraic Sum):**
  $$P_{\min} = P_0 \left[1 - (T_{i,n} + T_{t,n} + T_{a,n} + T_{o,n})\right], \qquad P_{\max} = P_0 \left[1 + (T_{i,p} + T_{t,p} + T_{a,p} + T_{o,p})\right]$$
- **Level-1 RSS (Biases Summed + Random RSS'ed):**
  $$P_{\text{WCmin}} = P_0 \left[1 - \sum T_k(\text{NB}) - \sqrt{\sum T_k(\text{RT})^2}\right], \qquad P_{\text{WCmax}} = P_0 \left[1 + \sum T_k(\text{PB}) + \sqrt{\sum T_k(\text{RT})^2}\right]$$

### 3.3 Scalable 3-Step WCCA Workflow & Option 1 / Option 5 Escalation
Naive $2^N$ full-factorial transient sweeps are prohibited ($N \approx 14$ on `int01` alone gives $16{,}384$ runs). Execute WCCA via `sim/engines/` in three bounded stages:

1. **Step 1 — One-at-a-Time (OAT) Sensitivity Sweep ($2N$ runs):** Perturb each parameter individually to EOL $[P_{\min}, P_{\max}]$ to compute $\partial y/\partial x_i$, sign polarity, and Pareto ranking. For parameters that can exhibit **non-monotonic interior extrema** (LC filter $L/C/\text{ESR}$, `AMS1117` tantalum ESR stability window), sweep 5–10 interior points instead of endpoints only.
2. **Step 2 — Deterministic EVA (`Option 1: EVA/EVA/EVA` — Mandatory First Pass, 2–6 runs):** Lock every monotonic parameter simultaneously to its worst-case high direction, then worst-case low direction, across $T_A \in \{0, 25, 85\}\,^\circ\text{C}$. **Couple shared global variables** (never set board temperature or `19V_BUS` to `min` in one part and `max` in an adjacent part). **If Option 1 passes all limits, compliance is proven — stop.**
3. **Step 3 — Screened Binary EVA ($2^k$) + Monte Carlo (`Option 5: EVA/RSS/RSS` Statistical Fallback):**
   - Run all $2^k$ combinations (`ADI` Binary EVA) on the top $k \le 5$ dominant parameters ($2^5 = 32$ runs) to expose nonlinear/threshold interactions.
   - Run $n = 200\text{–}500$ Gaussian Monte Carlo iterations (sampling on **instance** parameters, never shared `.model` cards).
   - **Statistical Bound Rule (`TOR-2013-00297 §3.F.5.c`):** **Never** report raw sample `min`/`max` of $n$ MC runs as $3\sigma$ compliance.
     - For normal outputs: compute the **Gaussian Prediction Interval (PI)** $u \pm SF \cdot K_p \cdot \sigma$ where $K_p = \sqrt{\frac{n+1}{n}}\,t_{\text{inv}}(0.0027,\; n-1)$ and Sigma Factor $SF \in [1.0, 1.2]$ (require $\ge 3$ independent variables for RSS per `A.5.E.1`).
     - For skewed, bimodal, or clipped outputs (e.g., clamped ADC nodes): compute a **Distribution-Free Interval (DFI)** at the $0.00135$ / $0.99865$ empirical quantiles requiring **$n \ge 2223$ runs**.
   - Whenever **Option 1 (EVA)** fails (e.g., Jetson OVP tolerance spread `~19.3–20.2 V` vs. `20.0 V` abs max) and **Option 5** is invoked, explicitly log the exceedance probability and record proposed hardware mitigation (e.g., `0.1%` resistors, precision `TL431A`/`B` grade, or buck trim) in `results/reports/04-recommendations.md`, and retain the exceedance probability and measured values in `01-traceability-wcca-matrix.md`.

### 3.4 Mandatory Re-Validation Triggers
Re-run affected testbenches whenever: (1) requirements tighten, (2) schematic edits alter topology/loading/grounding (e.g., `MOTOR_RAIL` `J107–J110` fuse terminals), (3) a component is substituted (e.g., `IRF4905` → `IRF9540N` fallback), or (4) a new vendor/grade changes tolerance bounds or pinouts.

---

## 4. Tailored EEE Component Stress & Derating Standard

### 4.1 Core Stress & Thermal Equations
$$\text{Load Ratio (\%)} = \frac{\text{Worst-Case Applied Stress}}{\text{Manufacturer Rating}} \times 100\% \le \text{Derating Limit (\%)}$$
$$T_J = T_A + R_{\theta JA} \cdot P_D \quad \text{(board screening at } T_A = 85\,^\circ\text{C)} \qquad \text{or} \qquad T_J = T_{\text{case}} + R_{\theta JC} \cdot P_D$$
Semiconductors are derated against **Absolute Maximum Ratings (AMR)** while respecting **Recommended Operating Ratings (ROR)** for nominal IC/MCU operation.

### 4.2 Protection / Fail-Safe Mode Exception (`ECSS 5.3.2g–h`)
- **Non-protection components** during an upstream single fault need only remain strictly below `100%` AMR (no secondary cascading failure).
- **Protection & fail-safe components** (`Q301`/`Q303` OVP switches, `D101–D103`/`D201`/`D301`/`D402` TVS diodes, `D104` ADC clamp, `D501` 3.3 V crowbar, `Q201–Q206` relay drivers, `D601` anti-backfeed) **must satisfy full derating even during worst-case fault activation** (or be explicitly flagged as `FAIL` / design change required).

### 4.3 Larry PDB Quantitative Derating Table (`IPC-9592B` + `ECSS-Q-ST-30-11C Rev. 2`)

| Component Class | Steady-State & Peak Derating Limit | Thermal / SOA / Special Mandatory Rules | Primary Method |
| :--- | :--- | :--- | :---: |
| **Power & Small-Signal MOSFETs** (`Q301`, `Q303`, `Q401`, fallback `IRF9540N`) | $V_{DS} \le \mathbf{80\%}$ AMR<br>$V_{GS} \le \mathbf{75\%}$ AMR<br>$I_D \le \mathbf{75\%}$, $P_D \le \mathbf{50\text{–}65\%}$ | $T_J \le \mathbf{110\,^\circ\text{C}}$; transient $P(t) = V_{DS}(t) I_D(t)$ strictly inside datasheet single-pulse **SOA**; evaluate $R_{DS(\text{on})}$ at $T_{J,\max}$ ($\sim 1.5\text{–}2\times$ hot rise). | **S + A + T** |
| **Bipolar Transistors (BJTs)** (`Q201–Q206`, `Q302`, `Q304`) | $V_{CE0}, V_{CB0}, V_{EB0} \le \mathbf{80\%}$ (`75%` target)<br>$I_C, I_B \le \mathbf{75\%}$, $P_D \le \mathbf{50\text{–}65\%}$ | $T_J \le \mathbf{110\,^\circ\text{C}}$; stay inside secondary-breakdown SOA; verify saturation at cold min $h_{FE}$ (`0 °C`) and hot leakage $I_{CBO}$ (`85 °C`). | **S + A + T** |
| **Resistors & Thermistors** (`R101–R507`, `TH101`, `TH201`) | Steady $P_D \le \mathbf{50\%}$ package rating ($\le 70\,^\circ\text{C}$, linear derating `t1=70 °C → t2=125 °C` → **`36.36%`** at `85 °C`)<br>Working $V \le \mathbf{80\%}$ element rating | Check 0805/1206 steady & fault power on `48 V` / `54.6 V` paths (e.g., `R111` `33k`, `R319/R327` `4.7k`, `R320/R328` `10k`); transient pulse within vendor pulse curve. | **S + A** |
| **Capacitors — Aluminum Electrolytic** (`C103/109`, `C208/210/212`, `C301/304/306`, `C403`) | $V_{\text{DC}+\text{AC,pk}} \le \mathbf{80\%}$<br>$I_{\text{rms}} \le \mathbf{80\%}$ rated ripple | $T_{\text{core}} \le T_{\max} - 15\,^\circ\text{C}$; verify Arrhenius life $L_{\text{op}} = L_{\text{rated}}\cdot 2^{(T_{\max}-T_{\text{core}})/10}\cdot K_{\text{ripple}}$. | **S + A + I** |
| **Capacitors — Solid Tantalum** *(Rev 1 baseline; Rev 2 replaced `C501`/`C503` with `50 V X7R` MLCC / `16 V Al-Elec`)* | **$V \le \mathbf{50\%}$ MAX *(non-negotiable!)***<br>$I_{\text{surge}} \le 75\%$, $P_{\text{ripple}} \le 50\%$ | **Never relax 50% voltage derating** (inrush ignition risk); verify ESR remains inside `AMS1117` stability window (`0.1–5 Ω`). | **S + A + I** |
| **SCRs / Thyristors (`thyristor_scr`)** (`Q501` `BT151-600R`) | $V_{\text{DRM}}, V_{\text{RRM}} \le \mathbf{80\%}$<br>$I^2t \le \mathbf{65\%}$ (`50 A²s` max → `≤ 32.5 A²s`)<br>$I_{\text{TSM}} \le \mathbf{65\%}$ | $T_J \le \mathbf{110\,^\circ\text{C}}$; verify gate trigger current across `0–85 °C`, latch holding current, and PTC clearing energy $I^2t$ well below derated rating (`≤ 2.61 A²s` in Rev 2 `FLT-05`). | **S + A + T** |
| **Capacitors — Ceramic MLCC** (`X7R` / `C0G`) | $V_{\text{DC}+\text{AC,pk}} \le \mathbf{80\%}$ ($\le \mathbf{70\%}$ on `48 V` / `19 V` main buses) | Model Class II X7R DC-bias capacitance derating (`30–70%` loss near rated $V$) in WCCA; clamp hot-plug spikes with TVS. | **S + A + I** |
| **Diodes — Signal / Schottky / LEDs** (`D104`, `D601`, `LED101–LED501`) | $V_R \le \mathbf{80\%}$ (`75%` target)<br>$I_F \le \mathbf{75\text{–}80\%}$ (LEDs $\le 50\%$ or mfr rec.), $P_D \le \mathbf{50\%}$ | $T_J \le \mathbf{110\,^\circ\text{C}}$; maintain $\ge 25\text{–}40\,^\circ\text{C}$ margin on Schottkys (`D601`, `D104`) against hot reverse-leakage thermal runaway. | **S + A** |
| **Zeners, References & TVS** (`U301–U302`, `D101–D103`, `D201`, `D301–D303`, `D402`, `D501`) | Steady $P_D \le \mathbf{50\%}$<br>Surge $P_{PP}(t_p), I_{PP} \le \mathbf{65\%}$ datasheet pulse curve (`ECSS 5.4.2a`) | $T_J \le \mathbf{110\,^\circ\text{C}}$; for sustained crowbars (`D501` `1N4730A` + `F501`), check blind-spot power at $0.95\,I_{\text{trip}}(T_{\min})$ and transient thermal energy vs. PTC trip window. | **S + A** |
| **Linear ICs, Sensors & MCU Pins** (`U501`, `U101/102/104`, `ADS1115`, `ESP32-S3`) | $V_{CC} \le 100\%$ ROR (transients $\le 90\%$ AMR)<br>$I_{\text{out}} \le \mathbf{80\%}$; pin $V_{\text{in}} \le \min(V_{CC}+0.3\text{ V},\; \mathbf{3.6\text{ V}}\text{ AMR})$ | $T_J \le \mathbf{110\,^\circ\text{C}}$; verify $I_{\text{ESD}} \ll I_{\text{inj,max}}$ (`10 mA` `ADS1115`, check MUX crosstalk) and zero back-feed across `U501` during power sequencing/faults. | **S + A + T** |
| **Fuses & PTCs** (`F202–F206`, `F302–F303`, `F402–F407`, `F501`, `F601`, off-board `F101–F103`) | Steady $I \le \mathbf{70\text{–}75\%}$ at $25\,^\circ\text{C}$ (apply vendor hot temp derating at $85\,^\circ\text{C}$) | Fault source **must deliver $\ge 3\times I_{\text{rated}}$** (`ECSS 6.17.3c`); extract $I(t)$ and $I^2t$ in SPICE and evaluate clearing time against vendor time-current curves in Python. | **A + S** |
| **Connectors & Off-Board Relays** (`J101–J103`, `J205`, `J301`, `J405`, `RM4V`) | Connector $I \le \mathbf{70\%}$, $T \le T_{\max}-25\,^\circ\text{C}$<br>Relay contacts: `75%` resistive, **`50%` inductive/motor** | Verify keyed XT60/XT90 polarity (`Pin 1 = GNDPWR`, `Pin 2 = +`) and active-HIGH `RM4V` logic thresholds (`1 kΩ–10 kΩ` input sweep). | **I + T + S** |

*Note on steady-state vs. fault-duration vs. pulse derating (`ECSS 5.3.2g–h`, `5.4.2a–e`):*
- **Steady-state** stresses (normal continuous operation, plus sustained fault-mode currents on **protection parts** like `R319/R320/R327/R328` under continuous `54.6 V` OVP cut-off) obey the full **steady-state table limits** (`50% P`, `80% V`, `T_J <= 110 °C`).
- **Single-event fault-duration / surge pulses** (e.g., `FLT-08` TVS clamp, `FLT-05` SCR crowbar pulse while `F501` clears in `8–55 ms`, `FLT-04` `10 ms` surge across `R109`) are evaluated against the component's **pulse-duration curve** ($P_{PP}(t_p)$, $I^2t$, $I_{\text{TSM}}$, or single-pulse SOA) at **`≤ 65%`** derating — *never* silently comparing a millisecond pulse against a continuous DC wattage rating or vice versa.
- **Incessant/repetitive transients** obey steady-state limits (except controlled relaxation up to $\min(\text{SS limit}+10\%, 80\%)$ for ceramic cap $V$, resistor $I$, diode $I$, and BJT/MOSFET $I$).

---

## 5. FMECA & SPICE Fault-Injection Standard

### 5.1 Scoping & Strict Row Hygiene (`MIL-STD-1629A` / `TOR-2009` / *Effective FMEAs*)
- **Three-Level Architecture:**
  1. **Functional FMEA:** Block-level loss/degradation across the 5 power rails and E-stop loop.
  2. **Interface FMEA (All 5 Domains):** Power (OV/UV, shorts, sequencing), Thermal (hot parts cooking neighbors), Signal (GPIO overdrive, High-Z lockout), Test/EGSE (USB back-feed, bench probes), and HW/SW interaction (`PWR_OK`, NTC shutdown, E-stop reset).
  3. **Selective Piece-Part FMECA ("To Level Necessary"):** Mandatory on all Cat I/II functions, SPFs, hardwired protection/clamps, and irreversible damage paths (**FLT-01** through **FLT-09** in [docs/03-tests/README.md](./03-tests/README.md)).
- **Mandatory Separation:** Every FMECA entry cleanly separates **Function** (*Verb + Noun + Quantified Spec*), **Failure Mode** (*observable anti-function*), **3-Tier Effect** (*Local → Next-Higher → End Effect*), **Cause & Mechanism**, and **Controls** (*Prevention* vs. *Detection*).

### 5.2 Severity Classification & 3-Step Prioritization (**No Raw RPN Gating**)
Raw Risk Priority Number ($S \times O \times D$) is **prohibited** as an action threshold (`SAE ARP5580 §3.3`) because it masks Catastrophic ($S=10$) low-occurrence SPFs behind minor nuisances.

| Severity Class | Definition for Larry PDB | Examples |
| :---: | :--- | :--- |
| **Cat I (Catastrophic)** | Human injury hazard or uncontained fire/battery thermal runaway | Unintended arm/servo motion under E-stop; 48 V short with failed fuse; tantalum ignition |
| **Cat II (Critical)** | Permanent destruction of computers, MCU, motors, or primary power bus | `54.6 V` buck short into Jetson/ProDesk (`FLT-01`); `12 V` fault destroying ESP32 `GPIO15` (`FLT-03`); `D501` open before `F501` trips (`FLT-05`) |
| **Cat III (Marginal)** | Loss of protection redundancy (now zero-fault-tolerant) or branch shutdown | Latent open `D301`/`D101–D103` TVS; single `5V_CONTROLLED` PTC trip |
| **Cat IV (Minor)** | Cosmetic or diagnostic inconvenience only | Status LED open; minor telemetry offset within alarm margin |

**Mandatory 3-Step Prioritization:**
1. **Unconditional Action:** Address **all Cat I/II** ($S \ge 8$), **all Single-Point Failures (SPFs)**, and **all undetected/latent failures** regardless of probability.
2. **Two-Fault Rule for Latent Protection Faults:** Any undetectable/latent protection failure (e.g., failed-open `D301` TVS, `45%` Zener/TVS open mode per `RAC FMD-91`) **must** be simulated in combination with the primary surge/over-voltage event it protects against (`FLT-01`).
3. **Criticality Ranking Within Tier:** Rank remaining modes by $C_m = \beta\,\alpha\,\lambda_p\,t$ (using empirical failure-mode ratios $\alpha$ from `RAC FMD-91` / `MIL-HDBK-338B`: film R `59%` open, MLCC `49%` short, solid tantalum `57%` short, Al-Elec `53%` short, BJT `73%` short, MOSFET `51%` short, Zener/TVS `45%` open, fuse `92%` fail-to-open/slow-to-open). Mitigate in strict order: **Design Fail-Safe (reduce $S$) → Derating/WCCA (reduce $O$) → Fault Sim/BIT (improve $D$)**.

### 5.3 SPICE Fault-Injection Primitives & Non-Ideal Boundary Rules
- **Golden Rule:** Inject **one fault at a time** (unless testing a latent first fault) via harness parameters/switches — never edit golden DUT schematics/subcircuits in place.
- **Standard Primitives:**
  - *Short:* Parallel `1 mΩ–100 mΩ` resistor (sweep `1 mΩ`, `50 mΩ`, `0.5 Ω` for fuse/PTC clearing). Never use `0 Ω`.
  - *Open:* Series `1G` resistor (with `1G` convergence shunt on floating MOSFET gates/IC inputs; always test **bottom** divider legs like `R106–R108` in `FLT-09`).
  - *Dry-Out / Drift:* Simultaneous `C * 0.3` + `ESR * 10` on aluminum electrolytics.
  - *Intermittent / Sequencing:* `VSWITCH` (`Ron=5m`, `Roff=10Meg`) with finite `1–10 µs` edges.
- **Mandatory Non-Ideal Boundaries:**
  1. **ADC/GPIO ESD Clamp Stub (`sim/stimuli/adc_pin_esd.inc`):** Required on every analog/digital sense node (`BUS_VOLTAGE`, `ESTOP_OK`, `ACS758`/`ACS712` dividers, `ADC_V19`, `PWR_OK`) to quantify both pin voltage and ESD injection current $I_{\text{ESD}}$.
  2. **Non-Sinking `3.3 V` LDO Model:** Model `U501` (`AMS1117-3.3`) with unidirectional output sourcing (series diode + decoupling + minimum light load `~10 mA`) so clamp current back-feeding `3.3V` (`FLT-04`, `sys03`) cannot be artificially absorbed by an ideal voltage source.

---

## 6. Analytical Stability, Simulation Integrity & Out-of-SPICE Boundaries

### 6.1 Verification Method Codes & Canonical Status Semantics
Every requirement in [docs/02-requirements/](./02-requirements/README.md) is assigned one or more verification codes:
- **`S` — Simulation:** Automated `ngspice` CLI verification (`.op`, `.dc`, `.ac`, `.tran`, WCCA, fault injection).
- **`A` — Analysis:** Closed-form analytical hand equations, datasheet curve checks (MOSFET SOA, TVS $P_{PP}(t_p)$, fuse/PTC $I^2t$ clearing), and IPC-2152/2221C calculations.
- **`I` — Inspection:** Schematic, ERC, BOM, netlist, footprint pinout (`Sim.Pins` and physical SOT-23/TO-92/XT60), and PCB layout audit.
- **`T` — Test:** Physical Hardware-in-the-Loop (HIL) bench verification per [03-hil-bench-bringup-protocol.md](../results/reports/03-hil-bench-bringup-protocol.md).

**Canonical Report Status Semantics (`v2.1.0`):**
- **`PASS`** — Satisfies all acceptance limits with required evidence present (for requirements without an open `T` bench gate).
- **`SIM_PASS (HIL PENDING)`** — Passes `ngspice` simulation / analysis, **but** carries method **`T`** with **no physical HIL bench measurement recorded yet**. Never treat `SIM_PASS (HIL PENDING)` as hardware-qualified!
- **`FLAG`** — Borderline, conditional, or design-review finding (e.g., `F501` `3.124 V` drop at `500 mA`, `RV301` trim reach).
- **`FAIL`** — Exceeds acceptance or derating limit (e.g., `Q301`/`Q303` `IRF4905` `V_DS`, `R319/R320/R327/R328` `0805` power, `C301/C308` `35 V` under `FLT-01`).
- **`OPEN`** — Unresolved gap, out-of-SPICE blocker, or action awaiting hardware/firmware closure.

### 6.2 Stability & Damping Acceptance Criteria
- **Feedback / LDO Stability (`int04` `AMS1117-3.3`):** Phase margin **$\phi_m \ge 45^\circ$** (target $60^\circ$) and Gain Margin **$\ge 6\text{ dB}$** across the full tantalum ESR sweep (`0.05 Ω–5 Ω`) and load range (`10 mA–500 mA`).
- **Input LC Filter Damping (`int01` 19 V, `int05` 48 V):** Damping ratio **$\zeta > 0.5$** (or resonant gain peaking **$< 3\text{ dB}$**) and Middlebrook output-to-input impedance separation $\|Z_o(j\omega)\| \ll \|Z_N(j\omega)\|$ ($\ge 6\text{ dB}$ margin) across harness inductance (`100–500 nH`) and cap ESR (`20–150 mΩ`).

### 6.3 Mandatory KiCad & `ngspice` Execution Standards
1. **`.spiceinit` Parity & Strict Error Handling:** Keep repo-root [.spiceinit](../.spiceinit) with `set ngbehavior=ltpsa` (matching KiCad Eeschema vendor dialect translation) and `set strict_errorhandling` (preventing silent `exit 0` on netlist/model parse errors). Enforce `cwd=REPO_ROOT` in `scripts/run_all.py`.
2. **CLI Invocation Traps (`Ngspice Manual §11.4.2, §12.4.3`):**
   - **Never** pass `-b` on a netlist containing `.control ... .endc` (run `ngspice_con -o run.log circuit.cir` with `unset askquit` and explicit `quit 0` / `quit 1` checking `$sim_status`).
   - **Never** combine `-b -r rawfile.raw` with `.meas` (streaming disables in-memory vectors for `.meas`).
3. **Solver Presets & `tmax/10` Ringing Gate:**
   - Default to [sim/options/default_trap.inc](../sim/options/default_trap.inc) (`method=trap reltol=1e-4 vntol=1u abstol=1n`) so zero artificial damping hides real LC ringing or OVP oscillation (`int01` `FLT-02`, `int04`, `int05`).
   - If oscillation occurs under `trap`, cut `tmax` by **$10\times$**: invariant frequency/amplitude = **real circuit instability** (must fix hardware); $10\times$ frequency shift or $2\Delta t$ sawtooth collapse = **numerical ringing**, permitting opt-in to [sim/options/stiff_gear.inc](../sim/options/stiff_gear.inc) (`method=gear maxord=2`) for that stiff test only.
4. **DUT `.subckt` Isolation & Netlist Hygiene:**
   - **Zero `GND` power symbols** inside `circuits/` DUT schematics (prevents global node `0` shorting `GNDA` and `GNDPWR`). Tie `GNDA` to `0` and bridge `GNDPWR` via a `0 V` DC ammeter (`Vmeas`) or `5 mΩ + 5 nH` (`NT101`, `sys01`) exclusively in `tests/**/*.cir`.
   - Use `0 V` sources (`Vmeas`) instead of `0 Ω` resistors; use `1–10 µs` rise/fall edges; rewrite Megaohms strictly as `MEG` (`10M` parses as $10\text{ m}\Omega$); audit `Sim.Pins` against every vendor `.SUBCKT` header; verify `.op` convergence before `.tran` (avoid blind `uic`).

### 6.4 Explicit Out-of-SPICE Boundaries
The following safety items are **never** signed off by `ngspice` alone and are tracked in [docs/02-requirements/gaps.md](./02-requirements/gaps.md):
- **PCB copper ampacity, thermal rise & 48 V spacing:** Verified via `IPC-2152` & `IPC-2221C` (`A + I`).
- **Physical package & connector pinouts:** SOT-23 `TL431` (TI DBZ `1=K, 2=REF, 3=A`), `PN2222A` (`E-B-C`), `BC557` (`C-B-E`), active-HIGH `RM4V` inputs, XT60/XT90 pad 1 = `(-)` (`I + T`).
- **Fuse / PTC thermal clearing behavior:** SPICE extracts $I(t)$ and $I^2t$; Python evaluates clearing against vendor time-current curves (`A + S`).
- **System-level Section 8 Priority A gaps:** 48 V arms not cut by E-stop, missing arm-board E-stop pin (`J410`/`J411`), missing hardware reset latch, 48 V regen over-voltage (`64–94 V` clamp vs. `60 V` motor limit), and `54.6 V` 13S full charge vs. `54 V` Damiao rating (`A + T`).

---

## 7. Traceability, Provenance & Independent Review Closure (`NASA LLIS 782 & 786`)

### 7.1 Traceability ID Convention
All Markdown documents, YAML configs, and report generators enforce consistent IDs so `scripts/build_reports.py` verifies `100%` coverage automatically:
- **Requirements:** `REQ-FUNC-<DOMAIN>-<NN>`, `REQ-SAFE-<DOMAIN>-<NN>`
- **Circuits (DUTs):** `CIR-U01..U05`, `CIR-INT01..INT05`, `CIR-SYS01..SYS03`
- **Test Cases:** `TC-<TARGET>-QUAL`, `TC-<TARGET>-NOM`, `TC-<TARGET>-WCCA`, `TC-<TARGET>-FLT`
- **FMEA Faults:** `FLT-01` through `FLT-09`

### 7.2 Model Provenance & Reproducibility
- Every vendor SPICE library in `models/vendor/` remains unmodified and is logged in [models/SOURCES.md](../models/SOURCES.md) with manufacturer, source URL, download date, SHA-256 hash, and `.SUBCKT` pin order.
- Every simulation result in `results/metrics/*.csv` and `results/plots/` must be 100% reproducible from a clean CLI run (`scripts/run_all.py` + `scripts/build_reports.py`).

### 7.3 Closed-Loop Independent Review Gate
Per [NASA LLIS 786](./resources/Links.md) (~40% of initial reliability analyses contain significant calculation omissions or design flaws), no rail or testbench is marked **Closed / Compliant** until:
1. All equations, tolerances, `.cir` harnesses, and plots are self-contained (zero tribal knowledge).
2. Every derating violation, negative WCCA margin, or Cat I/II fault finding is logged with a concrete engineering disposition (**Design Fix**, **Component Upgrade**, or **Formal Risk Waiver / Operating Limit**), re-simulated after change, and verified to closure.
3. Critical transient/trip predictions are mapped to oscilloscope probe points (`TP101–TP502`) in [03-hil-bench-bringup-protocol.md](../results/reports/03-hil-bench-bringup-protocol.md) for physical hardware correlation.
