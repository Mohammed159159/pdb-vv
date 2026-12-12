---
dg-publish: true
---
# PDB — V&V Architecture & Design

## Overall Philosophy
Structuring safety and verification around a **modular Verification & Validation (V&V) workflow governed by Aerospace/NASA Worst-Case Circuit Analysis (WCCA) and ECSS Component Derating standards**, modified to suit the level of the project and avoid unnecessary rigor, backed by analytical hand-calculations to cross-verify every ngspice model. Relying on a single monolithic simulation of all 8 sheets of the Larry PDB causes numerical convergence failures and hides localized over-stress hazards. Partitioning the board into isolated subcircuit testbenches and validating each against formal aerospace and robotics safety standards gives the report true industry and academic rigor. \[[1](https://ecss.nl/standard/ecss-q-st-30-11c-rev-2-derating-eee-components-23-june-2021/), [2](https://s3vi.ndc.nasa.gov/ssri-kb/static/resources/TOR-2013-00297.pdf), [3](https://s3vi.ndc.nasa.gov/ssri-kb/static/resources/wcca.pdf), [4](https://ace.ucv.ro/sintes12/SINTES12_2005/ELECTRONICS/E18.PDF)]
## Resources and References

1. Authoritative Standards & Academic References

To make the engineering methodology citeable and audit-ready, anchor the procedures in these foundational standards, reports, and textbooks:

Worst-Case Analysis & Reliability Standards

- **Aerospace / NASA WCCA Standard (`TOR-2013-00297`):** [The Aerospace Corporation / NASA WCCA Guidelines (REV A)](https://s3vi.ndc.nasa.gov/ssri-kb/static/resources/TOR-2013-00297.pdf) is the gold-standard reference for structuring a formal circuit safety verification. Pair it with the [NASA WCCA Quick Reference](https://s3vi.ndc.nasa.gov/ssri-kb/static/resources/wcca.pdf) to define the parts tolerance database, Extreme Value Analysis (EVA), Root-Sum-Square (RSS), and Monte Carlo methods.
- **EEE Component Stress Derating (`ECSS-Q-ST-30-11C Rev. 2`):** Published by the European Cooperation for Space Standardization, [ECSS-Q-ST-30-11C Rev. 2 PDF](https://ecss.nl/wp-content/uploads/2022/07/ECSS-Q-ST-30-11C-Rev.2(23June2021).pdf) specifies exact maximum load ratios (voltage, current, power, and junction temperature) for MOSFETs, BJTs, Zeners, TVS diodes, and passive components.
- **Failure Modes & Criticality (`FMECA`):** Use the guides listed in the [NASA SSRI Circuit Analysis Knowledge Base](https://s3vi.ndc.nasa.gov/ssri-kb/topics/20/) and **ECSS-Q-ST-30-02C** to systematically inject open/short component faults into SPICE.
- **Robotics Functional Safety & PCB Layout:** Reference **ISO 13849-1** (safety-related parts of control systems—ensuring the E-Stop on Page 4 and relay drivers on Page 3 default to a safe de-energized state), **IPC-2152** (trace current/thermal sizing using the SPICE RMS current outputs), and **IPC-2221C** (clearance/creepage verification for the 48V motor bus). \[[1](https://ecss.nl/wp-content/uploads/2022/07/ECSS-Q-ST-30-11C-Rev.2(23June2021).pdf), [2](https://s3vi.ndc.nasa.gov/ssri-kb/topics/20/), [3](https://ecss.nl/standard/ecss-q-st-30-11c-rev-2-derating-eee-components-23-june-2021/), [4](https://s3vi.ndc.nasa.gov/ssri-kb/static/resources/TOR-2013-00297.pdf), [5](https://s3vi.ndc.nasa.gov/ssri-kb/static/resources/wcca.pdf)]

Textbooks & Technical Guides for Power & SPICE Verification

**[Fundamentals of Power Electronics](https://www.google.com/search?kgmid=%2Fg%2F11g_xzm0jj&q=Fundamentals+of+Power+Electronics)**

2013·Dragan Maksimović, D. J. Erickson

Essential for analytically modeling input filter damping (critical for the 48V `470 µF` bulk caps `C103`/`C109` and 19V input filter) so LC resonances don't trigger over-voltage oscillations.

---


**[The Designer's Guide to SPICE and Spectre](https://www.google.com/search?kgmid=%2Fm%2F0c4m1xh&q=The+Designer%27s+Guide+to+SPICE+and+Spectre)**

1995·Ken Kundert

The definitive academic reference on how SPICE Newton-Raphson solvers handle nonlinear power transients, charge conservation, `reltol`/`abstol` accuracy limits, and convergence traps—preventing "false safe" simulation artifacts.

---

**Binary EVA Optimization in SPICE**

Read the [Analog Devices Minimal-Run WCCA Technical Article](https://www.analog.com/en/resources/technical-articles/ltspice-worst-case-circuit-analysis-with-minimal-simulations-runs.html) by Gabino Alonso and Joseph Spencer, which demonstrates how to step $2^{N}$ component tolerance corners deterministically rather than guessing with blind random runs. \[[1](https://www.mikrocontroller.net/attachment/442376/Worst-Case_Analysis.pdf)]

KiCad 9 & ngspice Official Documentation & Tutorials

- **Core Reference Manual:** Keep the [Official ngspice User's Manual (PDF)](https://ngspice.sourceforge.io/docs/ngspice-manual.pdf) open for writing `.control` scripts, `.meas` automated stress extraction statements, KLU matrix solver options, and Monte Carlo loops.
- **KiCad Integration Guides:** Start with the [ngspice + KiCad Eeschema Official Tutorial](https://ngspice.sourceforge.io/ngspice-eeschema.html) by ngspice maintainer Holger Vogt, alongside the [KiCad Official SPICE Overview](https://www.kicad.org/discover/spice/).
- **Maintainer Walkthrough & Forum Examples:** Watch Holger Vogt's [KiCon Presentation on Simulating Circuits in KiCad using ngspice](https://www.youtube.com/watch?v=HaYVDTT7Aoo) and browse downloadable `.kicad_sch` testbench templates on the [KiCad Forum KiCad 8/9 ngspice Simulation Examples Thread](https://forum.kicad.info/t/simulation-examples-for-kicad8-kicad9-eeschema-ngspice/45546). \[[1](https://www.kicad.org/discover/spice/), [2](https://ngspice.sourceforge.io/docs/ngspice-manual.pdf), [3](https://www.youtube.com/watch?v=HaYVDTT7Aoo&t=438)]

## Version Control
I will first set up a git repo and prepare some design documents for the project.

## Design

### PDB Breakdown
I am planning to have a circuits docs folder that details the breakdown of the PDB into testable circuits/test benches and why that breakdown was chosen. Moreover, the modeling should inject real-world parasitics and non-linearities to increase the reliability of the results.

### Requirements
Thereafter, I will have a requirements docs folder with documents that determines the requirements that each circuit should achieve. Those requirements should be divided into different categories:

- Functional requirements (basic operation and nominal conditions)
- Performance and safety requirements (extreme conditions handling in terms of performance and safety)

### Tests
Next, I will prepare tests in a tests folder to make sure that the circuits satisfy the requirements. The tests will be divided into:

- Unit tests to explore nominal operation, define parts tolerance database, verify datasheet values (threshold voltages, breakdown voltages, maximum current, etc.)–which should verify that each component can satisfy its own functional and performance requirements. Here, we do **Model Qualification:** verify that each nominal vendor `.subckt` reproduces key datasheet curves ($V_{\text{ref}}$, $V_{th}$, $R_{DS(\text{on})}$, clamping $V_C$), confirm KiCad `Sim.Pins` node order, and record datasheet min/max + thermal drift into a **machine-readable tolerance database** (`models/tolerances.yaml`).
- Integration tests for each circuit/testbench for both nominal and extreme conditions–which should verify that each circuit/testbench can satisfy its own functional and performance requirements. Apply the defined tolerances at the circuit level using `.param` expressions for passives and **external tolerance wrappers** for active models (e.g., a series voltage source `V_vref_err` on the `TL431` REF pin to inject $\pm 1\%$ or $\pm 2\%$ tolerance, or a series resistor for $R_{DS(\text{on})}$ spread).
- System tests combining multiple circuits/test benches together for both nominal and extreme conditions–which should verify that each circuit/testbench and the sub-system/system as a whole can satisfy its own functional and performance requirements. Keep `system/` Tests Tightly Scoped (2–3 Interacting Blocks Max) Do not let `circuits/system/` turn back into the 8-sheet monolith. System tests should only combine **2 to 3 blocks where cross-domain interactions actually matter**:
	- **`sys01_star_ground_coupling`:** 48 V step/surge + `NT101` parasitic impedance + 19 V OVP + `5V_RAIL` `Q401` (`GNDA` source vs. `GNDPWR` relay ground) to check ground-bounce false triggering.
	- **`sys02_brownout_sequencing`:** `12V_RAIL` + `ESTOP_ONOFF` + `5V_RAIL` + `3V3_RAIL` ramping asymmetrically (e.g., 12 V/5 V live while 3.3 V drops out) to prove fail-safe relay OFF state and safe MCU pin levels.
	- **`sys03_fault_propagation`:** `48V` regen surge or `12V` buck-overvoltage propagating into `BUS_VOLTAGE` (`D104`) and `ESTOP_OK` (`GPIO15`) to check whether clamp current back-feeds `3.3V` or over-stresses the ESP32/ADS1115.

Tests should systematically and comprehensively cover both nominal and extreme worst-case circuit analysis (Sensitivity, EVA & Monte Carlo) + fault injection. The tests are systematic and comprehensive so we perturb one component at a time and we use sensitivity-directed EVA.

Suggested tests are detailed in [tests/](./03-tests/README.md) README file.

**Sensitivity-Directed EVA**

Testing every parameter combination ($2^N$) does not scale in transient SPICE simulations. On the Jetson OVP branch alone (`R315–R322`, `TL431` $V_{\text{ref}}$, `MM1Z12` $V_Z$, `BC557` $V_{BE}/\beta$, `IRF4905` $V_{th}/R_{DS(\text{on})}$, `C306` capacitance/ESR, and temperature), $N \approx 14$, which means $2^{14} = 16,384$ transient runs—hours or days of CPU time per test.

Use the standard three-step WCCA workflow instead:

1. **One-at-a-Time (OAT) Sensitivity Sweep ($2N$ runs):** Perturb each parameter individually to its min and max bounds to measure $\frac{\partial y}{\partial x_i}$ and record the **sign** (whether increasing $x_i$ pushes the metric higher or lower).
    
2. **Deterministic EVA Corners (2–6 runs):** Simultaneously lock every parameter to its worst-case high direction, then worst-case low direction, across temperature corners (e.g., 0 °C, 25 °C, 85 °C).
    
3. **Screened Full-Factorial ($2^k$) + Monte Carlo:** Only run all combinations ($2^k$) on the top $k \le 5$ dominant parameters ($2^5 = 32$ runs) to catch nonlinear interactions, then run 200–500 Monte Carlo iterations to characterize realistic statistical spread.

### Results
Finally, I should have a results folder with documents for industry/research deliverables and bench correlation, packaging the findings into four traceable artifacts (mirroring formal PDR/CDR hardware verification reports): \[[1](https://s3vi.ndc.nasa.gov/ssri-kb/static/resources/TOR-2013-00297.pdf), [2](https://arxiv.org/html/2610.38201v1)]

1. **Requirements Traceability & WCCA Compliance Matrix:** Maps each safety requirement ID to analytical equations, ngspice `.kicad_sch` testbench files, nominal/EVA-min/EVA-max values, and Pass/Fail margins. \[[1](https://aerospace.org/sites/default/files/maiw/TOR-2012(8960)-4_RevA.pdf), [2](https://ace.ucv.ro/sintes12/SINTES12_2005/ELECTRONICS/E18.PDF)]
2. **EEE Stress & Derating Audit Table:** Lists every active/passive part, datasheet absolute maximum, tailored industrial/IPC-9592B derated limit (`80% V`, `50% P`, `50% tantalum V`, replacing spaceflight ECSS-Q-ST-30-11C), simulated peak/steady-state stress, and compliance status. \[[1](https://ecss.nl/standard/ecss-q-st-30-11c-rev-2-derating-eee-components-23-june-2021/), [2](https://arxiv.org/html/2610.38201v1)]
3. **Reproducible Simulation Repository:** Store the standalone KiCad testbenches, vendor `.lib` files (with SHA/source URLs documented), and ngspice/Python post-processing scripts under Git version control so any reviewer can re-run every waveform from CLI. \[[1](https://arxiv.org/html/2610.38201v1)]
4. **Hardware-in-the-Loop (HIL) Bench Bring-Up Protocol:** Specify current-limited PSU steps and oscilloscope probe points (`TP101/102`, `TP201/202`, `TP204`, `TP401/402`, `TP501/502`) to overlay measured physical transient waveforms directly onto the simulated ngspice plots once the board arrives. \[[1](https://ace.ucv.ro/sintes12/SINTES12_2005/ELECTRONICS/E18.PDF), [2](https://s3vi.ndc.nasa.gov/ssri-kb/static/resources/TOR-2013-00297.pdf)]

### Project Structure
The project structure should allow for testing flexibility: each circuit (either for unit tests, integration tests, or system tests) is modeled once, tests to be conducted are documented: detailing which requirements the test verifies and how does it do so and the expected results. If the tests or components of the tests happened to be reusable (e.g. inputs), they might be implemented (and parameterized) in some place once and reused to test multiple circuits.

**Important:** Define the `.subckt` Boundary Between `circuits/`, `tests/`, and `sim/`

Separating `circuits/`, `tests/`, and `sim/` is great conceptually, but KiCad-ngspice creates a trap if you aren't careful: a normal KiCad schematic exports a complete top-level netlist _including_ ground and power sources, making it impossible to "plug in" different test scripts cleanly.

Make the reuse architecture actually work with this rule:

- **`circuits/`** holds KiCad schematics of the **Device Under Test (DUT) only** (no test voltage sources, no `.control` blocks), with explicit hierarchical/global port labels (`VIN`, `VOUT`, `GNDPWR`, `GNDA`, `PWR_OK`). A small script in `scripts/` exports each `.kicad_sch` via `kicad-cli sch export netlist --format spice` and wraps it into a clean `.subckt` file.
- **`sim/`** holds **reusable SPICE testbench templates and stimulus libraries** (e.g., `stimuli/buck_short_step.inc`, `stimuli/hotplug_harness.inc`,`engines/sensitivity.py`, `eva.py`, `monte_carlo.py`, `faults.py`).
- **`tests/`** is the **orchestrator** mirroring `circuits/`. Each folder here contains only a tiny top-level harness `.cir` (instantiating the DUT `.subckt` + including stimuli from `sim/`) and a `config.yaml` specifying which requirements, tolerance parameters, and fault modes to execute.

Project is planned to be broken down as follows:

```text
pdb-vv/
├── README.md                              # Project overview, quickstart CLI commands, dashboard links
├── .spiceinit                             # Spice config
├── pyproject.toml                         # uv config  
├── .gitignore                             # Ignore results/raw/*.raw, KiCad backups (*-backups/, *.lck)
│
├── docs/
│   ├── design.md         # This document (overall project design and philosophy)
│   ├── standards.md      # Adopted vs. waived standards (NASA WCCA, IPC-9592B, ISO 13849-1)
│   ├── reources/         # Includes 
│   ├── 01-architecture/
│   │   ├── breakdown.md            # Functional breakdown, why each testbench exists, parasitic assumptions
│   │   └── diagrams/                      # Mermaid / SVG / interactive HTML visuals
│   │   └── README.md                  # architecture overview   
│   ├── 02-requirements/
│   │   ├── functional.md              # Nominal operating specs + Verification Method (S/A/I/T) + Rationale
│   │   ├── performance-safety.md      # Extreme/fault/derating specs + Verification Method + Rationale
│   │   ├── gaps.md             # Section 8 Priority A/B/C gaps explicitly tracked outside SPICE scope
│   │   └── README.md                  # requirements overview 
│   └── 03-tests/
│       ├── unit.md                     # Model qualification criteria & datasheet targets
│       ├── integration.md              # Per-testbench nominal, EVA, MC, and fault-injection specs
│       ├── system.md                   # Cross-rail & ground-domain interaction test specs
│       └── README.md                  # All testbenches priority-listed in a categorized table, multi-domain spice verification, Scalable 3-Step WCCA Workflow, FMEA Single-Point Fault Injection Matrix, Traceable Test Case IDs & Pass/Fail Acceptance Matrix
│
├── models/
│   ├── SOURCES.md                         # Vendor URLs, download dates, SHA-256 hashes, pinout notes
│   ├── tolerances.yaml                    # Single source of truth for component tolerances & derating limits
│   ├── vendor/                            # Unmodified downloaded .lib / .subckt files
│   └── wrappers/                          # Tolerance-injectable .subckt wrappers (e.g., tl431_tol.sub)
│
├── circuits/                              # KiCad 9 DUT schematics ONLY (modeled once, zero test stimuli)
│   ├── unit/
│   │   ├── u01_tl431/
│   │   ├── u02_irf4905_irf9540n/
│   │   ├── u03_bc557_pn2222a_2n7002/
│   │   ├── u04_tvs_zeners/                # SMCJ58A, SMBJ20A, 1.5KE15A, 1N4730A, BAT54S
│   │   └── u05_ams1117/
│   ├── integration/
│   │   ├── int01_19v_ovp/                 # Priority 1: Jetson & ProDesk OVP cut-offs
│   │   ├── int02_adc_estop_clamps/        # Priority 2: BUS_VOLTAGE (D104), ESTOP_OK (GPIO15), dividers
│   │   ├── int03_relay_drivers/           # Priority 3: 12V PN2222A+BC557 & 5V Q401 drivers
│   │   ├── int04_3v3_ldo_crowbar/         # Priority 4: AMS1117 ESR stability + D501/F501 crowbar
│   │   └── int05_48v_hotplug_tvs/         # Priority 5: XT90 inrush, C103/C109 LC damping, SMCJ58A
│   └── system/
│       ├── sys01_star_ground_coupling/
│       ├── sys02_brownout_sequencing/
│       └── sys03_fault_propagation/
│
├── sim/                                 # Reusable, parameterized SPICE stimuli & analysis engines
│   ├──options/                          # Two version-controlled solver presets (`default_trap.inc`, `stiff_gear.inc`)
│   ├── dut/                             # Auto-generated .subckt files from circuits/ (export_subckts.py)
│   ├── stimuli/                           # .inc files: buck_short.inc, slow_ramp.inc, hotplug.inc, gnd_bounce.inc
│   ├── measurements/                      # Reusable .meas blocks (trip_point.meas, soa_power.meas, overshoot.meas)
│   └── engines/                           # Reusable Python runners: sensitivity.py, eva.py, monte_carlo.py, faults.py
│
├── tests/                                   # Orchestrator mirroring circuits/ (harness .cir + config.yaml)
│   ├── unit/
│   ├── integration/
│   └── system/
│
├── scripts/                               # Automation & report generation
│   ├── export_subckts.py                  # kicad-cli -> cleaned .subckt netlists
│   ├── run_all.py                         # CLI runner (--scope unit|integration|system --target int01)
│   └── build_reports.py                   # Parses CSV metrics + tolerances.yaml -> Markdown tables & plots
│
└── results/
    ├── raw/                               # .gitignored ngspice .raw files (regenerated locally on demand)
    ├── metrics/                           # Git-tracked CSV summaries from .meas outputs
    ├── plots/                             # Git-tracked SVG/PNG & interactive HTML (Plotly) waveforms
    └── reports/                           # Final PDR/CDR deliverables (auto-populated + engineered commentary)
        ├── 01-traceability-wcca-matrix.md
        ├── 02-eee-stress-derating-audit.md
        └── 03-hil-bench-bringup-protocol.md
```

**Note:** Each folder should include a README.md that acts as an overview and index for the contents of the folder

**Traceability ID Convention (Enables Automated Reports)**

Use consistent IDs across Markdown and YAML so `scripts/build_reports.py` can verify 100% requirement coverage automatically:

- **Requirements:** `REQ-FUNC-19V-01`, `REQ-SAFE-19V-02`
- **Circuits:** `CIR-U01`, `CIR-INT01`, `CIR-SYS01`
- **Test Cases:** `TC-INT01-NOM`, `TC-INT01-WCCA`, `TC-INT01-FLT`
- **Deliverable Mapping:** Every `tests/**/config.yaml` lists `verifies: [REQ-SAFE-19V-01, REQ-SAFE-19V-02]` and pass/fail limits, letting Python flag any requirement with no linked test case or a failing margin.

## Execution
**Rule of thumb**: Build One Vertical Slice Before Writing All Docs

Writing every design doc, requirement doc, test plan, and interactive visual before running a single KiCad-ngspice simulation is a high-risk waterfall trap—you will inevitably revise the folder conventions and netlist scripts once you hit the first real KiCad 9 export quirk or vendor model convergence issue.

**Execution rule:** Create the repo skeleton and the Standards Tailoring doc first, then run **one complete vertical slice** end-to-end: `models/TL431 + IRF4905` → `unit/` qualification → `int01_19v_ovp` (hand math + `.tran`/EVA/SOA) → `results/` automated table & plots. Once that pipeline runs cleanly from a single command, replicate it across the remaining testbenches.

### Two Quick Hygiene Notes Before You Commit
- **Keep `results/raw/` out of Git:** Commit only `results/metrics/*.csv`, `results/plots/*.svg|html`, and `results/reports/*.md`. Raw SPICE waveforms bloat repos fast and are 100% reproducible via `scripts/run_all.py`.
- **Pick Obsidian-native diagrams:** Use **Mermaid** for block diagrams/flowcharts and **Plotly HTML** (or clean SVG) for interactive waveform plots—both integrate cleanly with Git and Obsidian/Quartz without heavy web frameworks.
- Use standard **relative Markdown links**—they work identically in GitHub, Obsidian, and Quartz

## Tips & Tricks

### Methodology & Environment Guardrails
- **Tailor standards explicitly:** Never follow aerospace standards blindly. Document which rules are adopted, modified, or waived in `docs/standards.md` to maintain engineering integrity without wasted effort. Pair docs with citations and references, Mermaid diagrams/SVGs/images, and interactive Plotly waveforms for clarity.
- **Execute by hardware risk (plus dependency closure):** Order every testbench (within `unit/`, `integration/`, and `system/`) from highest risk of irreversible hardware destruction downward—while qualifying all active/clamp submodels required by a slice upfront (e.g., Vertical Slice #1 qualifies `TL431`, `IRF4905`/`IRF9540N`, `BC557`, `MM1Z12`, and `SMBJ20A` before running `int01_19v_ovp`).
- **Write the closed-form hand math before touching SPICE:** Enforce the Stage 1 Dual-Method rule ($\le 5\%$ nominal agreement gate) by documenting the analytical trip/stress equation in each testbench README before running `ngspice`.
- **Do not fake thermal fuse/PTC SPICE models:** Extract fault current $I(t)$ and let-through $I^2t$ in `ngspice`, then evaluate clearing times against manufacturer time-current curves in Python.
- **Lock toolchain versions & execution root:** Verify `kicad-cli >= 9.0` and `ngspice >= 42` before starting. Keep `.spiceinit` and `pyproject.toml` (`uv.lock`) at the repository root, and enforce `cwd=REPO_ROOT` inside `scripts/run_all.py` so relative `.include "sim/..."` paths and `.spiceinit` always resolve identically.

### KiCad 9 & `ngspice` Engineering Rules
1. **Audit `Sim.Pins` mapping:** KiCad schematic pin numbers rarely match SPICE `.subckt` node order (standard MOSFET = `D G S`, BJT = `C B E`). Always read the `.SUBCKT` header line inside each vendor `.lib` file and verify pin assignments via `Properties → Simulation Model → Pin Assignments`.
2. **Pin PSpice/LTspice compatibility for CLI runs (`.spiceinit`):** KiCad's GUI enables vendor compatibility automatically, but CLI `ngspice` does not. Keep `set ngbehavior=ltpsa` in the repo-root `.spiceinit` so TI, Infineon, and Littelfuse `.lib` models parse identically in GUI and Python CLI runs.
3. **Never place a `GND` power symbol inside `circuits/` DUT schematics:** KiCad maps `GND` to SPICE global node `0`, which breaks `.subckt` isolation and shorts `GNDA` to `GNDPWR`. Use plain net labels (`GNDA`, `GNDPWR`) inside `circuits/` and tie `GNDA` to node `0` only inside `tests/**/*.cir`.
4. **Model star-ground (`NT101`) cleanly:** Inside `tests/**/*.cir`, tie `GNDA` to node `0`, and connect `GNDPWR` to `GNDA` through either a `0 V` DC voltage source (acting as an ammeter for cross-ground current) or a `5 mΩ + 5 nH` branch when testing ground bounce (`sys01`).
5. **Avoid zero-rise-time steps and `0 Ω` shorts:** Use `PULSE`/`PWL` edges of `1 µs–10 µs` and realistic series/fault impedances (`10 mΩ–100 mΩ`) on sources, bulk caps, and shorts. Verify `.op` convergence before `.tran`; if `.tran` stalls, ramp supplies over `100 µs` rather than relying blindly on `uic`.
6. **Harden `scripts/export_subckts.py` against `kicad-cli` quirks & auto-parameterize passives:**
   - Keep clean, human-readable nominal values (`68k`, `100u`) on KiCad schematics; have `export_subckts.py` automatically rewrite passive values into sweepable `.param` expressions (`{68k * r315_scale}` with default `r315_scale=1.0` in the `.subckt` header) so EVA/Monte Carlo scripts can perturb passives without cluttering schematics.
   - Strip `.title` and `.end`, and hoist `.include`/`.model` lines outside `.subckt ... .ends` (or centralize vendor `.include` paths inside `tests/**/*.cir`).
   - Normalize leading slashes (`/19V_BUS`), order `.subckt` ports deterministically, and fail the build if any port required by `config.yaml` is missing.
   - Sanitize KiCad values: strip Unicode `Ω`, convert `µ` → `u`, and guard against `M` vs. `meg` (SPICE parses `M` as `1e-3`).
7. **Always model ADC/MCU ESD clamp stubs:** Never leave analog sense nodes floating during fault sweeps—terminate them with `sim/stimuli/adc_pin_esd.inc` (clamp diodes to `3.3V`/`GNDA` + pin capacitance) so `FLT-03`, `FLT-04`, and `FLT-09` quantify both pin voltage and actual ESD injection current (catching mux crosstalk as well as silicon over-stress).
8. **Debug in KiCad GUI/MCP, verify via CLI `ngspice` + Python:** Visually debug testbenches in KiCad 9 (`Inspect → Simulator`) until waveforms match hand calculations within $\le 5\%$, then run all WCCA/EVA/Monte Carlo sweeps and `.meas` exports reproducibly from CLI `ngspice` + Python.
9. **Use two version-controlled solver presets (do not force `method=gear` globally):** Per Kundert, Gear integration adds artificial numerical damping that can hide real oscillations in `int01` (`FLT-02`), `int04` (`AMS1117`), and `int05` (48 V LC ringing).
   - `sim/options/default_trap.inc` *(default for all stability, LC damping, and oscillation checks)*:
```spice
.options reltol=1e-4 vntol=1u abstol=1n method=trap
```
   - `sim/options/stiff_gear.inc` *(opt-in for stiff switching edges like `FLT-01` or convergence fallback)*:
```spice
.options reltol=1e-4 vntol=1u abstol=1n method=gear maxord=2
```
   - *Ringing sanity test:* Cut transient `tmax` by 10× under `trap`. If amplitude and frequency stay unchanged, it is real instability; if it disappears or alternates every timestep (`2·dt` sawtooth), it is numerical ringing and switching that test to `stiff_gear.inc` is valid.


