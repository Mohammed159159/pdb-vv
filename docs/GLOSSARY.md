# Glossary — Acronyms & Concepts for Larry PDB V&V

Alphabetical reference for undergraduate mechatronics students reading the PDB V&V documentation, SPICE decks, and PDR/CDR reports. Each entry gives a plain-English definition plus a concrete example from **Larry PDB (`PDB_MERGED`, Rev 2)**.

---

### A
- **AMR (Absolute Maximum Rating):** The hard voltage, current, power, or temperature limit beyond which permanent physical damage can occur — *never* a normal operating target. *Example:* Jetson Orin Nano `20.0 V` input AMR; `IRF4905` `V_DS = -55 V` AMR; `ADS1115` pin `3.6 V` AMR.
- **Al-Elec (Aluminum Electrolytic Capacitor):** High-capacitance bulk capacitor using liquid/gel electrolyte; suffers aging/dry-out (capacitance drops, ESR rises). *Example:* `C103`/`C109` (`470 µF 100 V`) and Rev 2 `C503` (`22 µF 16 V Al-Elec`).

### B
- **BOL (Beginning of Life):** Brand-new component at `25 °C` with only initial manufacturing tolerance ($T_i$). Compare with **EOL**.
- **BOM (Bill of Materials):** Exact table of every physical component (`RefDes`, value, footprint, quantity) on the board. *Example:* [PDB_MERGED_BOM_safety.csv](../circuits/PDB_MERGED/PDB_MERGED_BOM_safety.csv) (`140` grouped rows, **`273`** unique RefDes parts).

### C
- **CDR / PDR (Critical / Preliminary Design Review):** Formal engineering review gates used in aerospace and robotics; our Reports `01–04` mirror PDR/CDR deliverables.
- **COTS (Commercial Off-The-Shelf):** Standard commercially purchased parts (not custom silicon or radiation-hardened space parts). *Example:* `TL431`, `IRF4905`, `AMS1117-3.3`, `BT151-600R`.

### D
- **DFI (Distribution-Free Interval):** Non-parametric statistical bound (order statistics) used when Monte Carlo outputs are skewed, bimodal, or clipped by a clamp diode. Needs **$n \ge 2223$ runs** for a 99.73% interval (unlike Gaussian PI).
- **DFM (Design for Manufacturability):** Designing schematics/PCBs so parts can be reliably sourced, soldered, inspected, and tested without yield problems.
- **DRC (Design Rule Check):** Automated PCB layout check enforcing copper trace widths, clearances, creepage, and drill rules (complement to **ERC**).
- **DUT (Device Under Test):** The isolated subcircuit being tested, stripped of test power sources and scripts. *Example:* `sim/dut/int01_19v_ovp.sub`.

### E
- **ECAD (Electronic Computer-Aided Design):** Software used to draw schematics and lay out PCBs (here, **KiCad**).
- **ECO (Engineering Change Order):** Formal, tracked hardware design modification with ID, rationale, and before/after verification evidence. *Example:* `ECO-01` through `ECO-10` in [Report 04](../results/reports/04-recommendations.md).
- **ECSS (European Cooperation for Space Standardization):** Space engineering standards body. We adapt `ECSS-Q-ST-30-11C Rev. 2` (EEE derating) and `ECSS-Q-ST-30-02C` (FMECA) with documented waivers for terrestrial robotics.
- **ELDRS (Enhanced Low Dose Rate Sensitivity):** A space-radiation degradation effect in bipolar ICs under slow ionizing dose — **waived** for our indoor/lab robot ($T_r = 0\%$).
- **EMC (Electromagnetic Compatibility):** Ensuring electrical noise/transients don't disrupt neighboring circuits or violate emissions/immunity expectations.
- **EOL (End of Life):** Worst-case aged component across full temperature (`0–85 °C`), combining initial tolerance, temp drift, aging, and solder/DC-bias shifts ($T_i + T_t + T_a + T_o$).
- **ERC (Electrical Rules Check):** Automated KiCad schematic check for unconnected pins, dangling labels, symbol mismatches, or shorted power nets. *Example:* `PDB_MERGED-erc_safety.rpt` = `0 errors, 0 warnings`.
- **ESR (Equivalent Series Resistance):** Parasitic internal series resistance inside a real capacitor. Governs LC damping on `48 V` (`C103`/`C109`) and loop stability on `AMS1117-3.3` (`C503`).
- **EVA (Extreme Value Analysis):** Deterministic worst-case corner test where every monotonic parameter is pushed simultaneously to its EOL min or max bound (`Option 1`).

### F
- **FLAG / FAIL / PASS:** Canonical verification verdicts — see [ONBOARDING.md §4](ONBOARDING.md#4-reading-the-status-column-honestly) and [standards.md](standards.md).
- **FLT (`FLT-01`..`FLT-09`):** Numbered SPICE fault-injection scenarios derived from FMECA (e.g., `FLT-01`: `19 V → 54.6 V` buck short; `FLT-05`: `U501` IN-OUT short into crowbar; `FLT-08`: `48 V` hot-plug & arm load dump).
- **FMEA / FMECA (Failure Mode, Effects, and Criticality Analysis):** Structured method listing how each part/interface can fail, what happens locally and to the whole robot, and how we prevent/detect it.
- **FoS (Factor of Safety):** Ratio of a part's rating to its worst-case applied stress (inverse of load ratio; e.g., `50%` derating = `FoS` of `2.0`).

### G
- **GFET / MOSFET (Metal-Oxide-Semiconductor Field-Effect Transistor):** Voltage-controlled transistor used as a power switch. In this repo, **P-MOSFETs** (`Q301`/`Q303` `IRF4905`, fallback `IRF9540N`) cut off `19 V` during over-voltage, and an **N-MOSFET** (`Q401` `2N7002`) switches the `5 V` relay module.
- **`GNDA` / `GNDPWR`:** Split **Analog/Logic Ground** (`GNDA`) vs. high-current **Power Ground** (`GNDPWR`), joined at **only one physical point** (`NT101` star tie) to prevent motor currents from bouncing MCU/ADC references.

### H
- **HIL (Hardware-in-the-Loop):** Physical bench verification on the actual assembled PCB using current-limited supplies, loads, and oscilloscope probes (`TP101–TP502`) — required to close method **`T`** requirements.

### I
- **$I^2t$ (Let-Through Energy / Melting Integral):** Integral $\int i(t)^2\,dt$ measuring total thermal energy delivered during a fault pulse. Used to check whether a fuse/PTC clears before a MOSFET, SCR (`BT151-600R`: `50 A²s`), or copper trace is damaged.
- **IPC-2152 / IPC-2221C / IPC-9592B:** Industry PCB/power standards covering trace current heating (`2152`), conductor spacing/creepage (`2221C`), and power-conversion component derating (`9592B`).

### L
- **LDO (Low-Dropout Linear Regulator):** Linear voltage regulator that burns excess voltage as heat: $P_D = (V_{\text{in}} - V_{\text{out}}) I_{\text{load}}$. *Example:* `U501` (`AMS1117-3.3`) drops `5 V → 3.3 V`, dissipating `0.85–0.95 W` at `500 mA`.

### M
- **MC (Monte Carlo):** Statistical simulation running `n` random samples (`200–500` runs for Gaussian PI) across component tolerance distributions to estimate realistic spread and exceedance probability.
- **MLCC (Multi-Layer Ceramic Capacitor):** Compact ceramic capacitor with very low ESR. Class II (`X7R`/`X5R`) MLCCs lose `30–70%` capacitance under DC bias! *Example:* Rev 2 `C501` (`10 µF 50 V X7R` `0805`).

### N
- **NASA (`TOR-2013-00297`, `LLIS 782/786`):** Aerospace WCCA guidelines and Lessons Learned Information System entries that anchor our dual-method gate, tolerance database, and independent review process.
- **NTC (Negative Temperature Coefficient Thermistor):** Resistor whose resistance drops smoothly as temperature rises. *Example:* `TH101` (`48 V` board temp → `GPIO1`) and `TH201` (`12 V` board temp → `GPIO2`).

### O
- **OAT (One-at-a-Time Sensitivity):** Perturbing one parameter at a time to its min/max EOL bounds ($2N$ runs) to rank which parts dominate a metric before running EVA or Monte Carlo.
- **OVP (Over-Voltage Protection):** Circuit that disconnects a load when input voltage climbs too high. *Example:* `int01_19v_ovp` protects Jetson (`20.0 V` max) and ProDesk (`~21 V`).

### P
- **PCB (Printed Circuit Board):** The physical fabricated circuit board implementing `PDB_MERGED`.
- **PDB (Power Distribution Board):** Larry's central board routing `48 V`, `19 V`, `12 V`, `5 V`, and `3.3 V` rails, E-stop logic, protection, and telemetry.
- **PDD (Part Parameter Variation Database):** Structured record of each parameter's nominal value and EOL tolerances (`T_i, T_t, T_a, T_o, T_r`), stored in [models/tolerances.yaml](../models/tolerances.yaml).
- **PI (Prediction Interval):** Statistical bound $u \pm SF \cdot K_p \cdot \sigma$ predicting where a future board's measurement will fall with `99.73%` (`3σ`) confidence for normal outputs.
- **PTC (Positive Temperature Coefficient Resettable Fuse):** Self-resetting polymer fuse whose resistance jumps sharply when overheated by fault current (unlike one-shot blade fuses). *Example:* `F501` (`WT-1206-050`, `0.5 A` hold) and `F403–F406` (`0.75 A`).

### R
- **RDM (Radiation Design Margin):** Extra safety factor against radiation shifts in space hardware — **waived** ($T_r = 0\%$).
- **$R_{DS(\text{on})}$:** Drain-to-source ON-resistance of a MOSFET when fully turned on. Causes conduction heat loss $P = I^2 R_{DS(\text{on})}$ and increases `1.5–2×` when hot!
- **RefDes (Reference Designator):** Unique schematic label identifying each component (`R104`, `Q301`, `C501`, `U501`). Rev 2 has **273 unique non-power RefDes parts**.
- **RLAT (Radiation Lot Acceptance Testing):** Spaceflight lot-level radiation testing — **waived** for this robot.
- **RMS (Root Mean Square):** Effective AC/pulsed current or voltage that produces equivalent heating in a resistor or PCB trace ($P = I_{\text{rms}}^2 R$).
- **ROR (Recommended Operating Rating):** Safe normal operating range specified by the datasheet (tighter than **AMR**).
- **RPN (Risk Priority Number):** Product $S \times O \times D$ in legacy FMEAs — **banned as an action gate here** (`SAE ARP5580`) because it hides catastrophic low-probability single-point failures!
- **RSS (Root-Sum-Square):** Statistical tolerance combination $\sqrt{\sum T_k^2}$ for independent random tolerances (used with biased terms summed linearly).

### S
- **SCR (Silicon-Controlled Rectifier / Thyristor):** Latching semiconductor switch that, once triggered on the gate, stays shorted until current drops below its holding current. *Example:* Rev 2 `Q501` (`BT151-600R`) active `3.3 V` crowbar.
- **SEE / SEU (Single-Event Effect / Single-Event Upset):** Transient glitch or latch-up caused by a high-energy cosmic particle hitting silicon in space — **waived** for terrestrial robotics.
- **SF (Sigma Factor):** Multiplier (`1.0–1.2`) applied in `TOR-2013-00297` Prediction Interval calculations.
- **SIL (Safety Integrity Level):** Quantitative functional safety tier (`IEC 61508` / `ISO 13849-1` analog `PL`). We use fail-safe principles, not formal SIL/PL certification.
- **SMA / SMB / SMC:** Standard surface-mount diode package sizes (small → medium → large), determining surge power handling. *Example:* `SMBJ22A` (`SMB`), `SMCJ58A` (`SMC`).
- **SOA (Safe Operating Area):** Datasheet boundary plotting allowable $V_{DS}$ vs. $I_D$ for steady-state and pulsed events without thermal runaway or secondary breakdown.
- **SPF (Single-Point Failure):** A single component failure that directly causes a Cat I/II hazard with no backup layer.
- **SPICE (Simulation Program with Integrated Circuit Emphasis):** Circuit simulator solving KCL/KVL nonlinear differential equations (here, **ngspice**).

### T
- **TC (`TC-*`):** Traceable Test Case ID (e.g., `TC-INT01-FLT`, `TC-SYS03-PROP`).
- **TCR (Temperature Coefficient of Resistance):** Fractional resistance change per °C, usually in `ppm/°C`.
- **TID (Total Ionizing Dose):** Cumulative space radiation absorbed over a mission — **waived** for terrestrial robotics.
- **`T_i` / `T_t` / `T_a` / `T_o` / `T_r`:** Constituent tolerances in `TOR-2013-00297`: **Initial** ($T_i$), **Temperature** ($T_t$), **Aging** ($T_a$), **Other** such as solder heat & MLCC DC-bias ($T_o$), and **Radiation** ($T_r = 0\%$ waived).
- **TVS (Transient Voltage Suppressor):** Fast avalanche clamp diode designed to absorb brief high-voltage surges. *Example:* `SMCJ58A` (`48 V`), `SMBJ22A` (`19 V`), `1.5KE15A` (`12 V`), `SMBJ6.0A` (`5 V`).

### U
- **UVLO (Under-Voltage Lockout):** Protection threshold preventing a circuit or controller from operating erratically when supply voltage is too low (e.g., ESP32 brownout reset).

### V
- **V&V (Verification & Validation):** *Verification* = "Did we build the PDB right against its specs?" (math, SPICE, ERC, derating). *Validation* = "Did we build the right PDB for the real robot?" (HIL bench & robot tests).

### W
- **WCCA (Worst-Case Circuit Analysis):** Systematic proof that a circuit still meets its specs across EOL tolerances, temperatures, and faults — not just at nominal `25 °C`.

---

Related: [ONBOARDING.md](ONBOARDING.md) · [Standards Tailoring](standards.md) · [Resources Library](resources/README.md).
