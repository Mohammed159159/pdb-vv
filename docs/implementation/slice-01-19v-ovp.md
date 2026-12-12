---
dg-publish: true
---
# Slice 1 — `19V_RAIL` OVP Cut-Offs (`int01_19v_ovp`) & Core V&V Pipeline

## 1. Objective & Exit Criteria

Build and prove the **entire automated KiCad $\to$ `ngspice` $\to$ Python WCCA $\to$ Report/Plot pipeline** end-to-end on the highest hardware-destruction risk block of Larry PDB: the discrete 19 V Over-Voltage Protection cut-offs protecting the **Jetson Orin Nano** (`20.0 V` abs. max) and **HP ProDesk** (`20.5–21 V` max).

**Slice 1 is DONE only when:**
1. All Slice-1 vendor SPICE models (`TL431`, `IRF4905`, `IRF9540N`, `BC557`, `MM1Z12`, `SMBJ20A`) are logged with SHA-256 hashes in [models/SOURCES.md](../../models/SOURCES.md), wrapped for tolerance injection in `models/wrappers/`, and pass unit qualification (`TC-U01-QUAL`, `TC-U02-QUAL`, `BC557` in `TC-U03-QUAL`, `MM1Z12`/`SMBJ20A` in `TC-U04-QUAL`).
2. `scripts/export_subckts.py` cleanly exports `circuits/integration/int01_19v_ovp/int01_19v_ovp.kicad_sch` $\to$ `sim/dut/int01_19v_ovp.sub` with deterministic ports, sanitized units, and auto-parameterized passives.
3. `TC-INT01-NOM` passes the **$\le 5\%$ Dual-Method Gate** against the analytical equations in [integration.md](../03-tests/integration.md) §1.
4. `TC-INT01-WCCA` completes all 3 WCCA steps (OAT sensitivity $\to$ Option 1 EVA at `0/25/85 °C` $\to$ screened $2^k$ + 300-run Monte Carlo with Gaussian Prediction Interval) cleanly with zero `ngspice` convergence or parse errors.
5. `TC-INT01-FLT` executes **`FLT-01`** (`IRF4905` vs. `IRF9540N`, `D301` intact & latent-open, plus `R319/R320/R327/R328`, `Q302/Q304`, `U301/U302` stress probes), **`FLT-02`** (slow-ramp SOA + `tmax/10` ringing check under `default_trap.inc`), and **`FLT-07`** (`50 mΩ` short $I^2t$ vs. `F302`/`F303` curves).
6. `scripts/build_reports.py` populates Slice-1 CSVs (`results/metrics/`), SVG & interactive Plotly HTML plots (`results/plots/`), and initial compliance/derating rows in [01-traceability-wcca-matrix.md](../../results/reports/01-traceability-wcca-matrix.md) and [02-eee-stress-derating-audit.md](../../results/reports/02-eee-stress-derating-audit.md).

```mermaid
flowchart LR
    M["Step 1: models/<br/>vendor/*.lib + wrappers/*.sub<br/>+ SOURCES.md + tolerances.yaml"] --> U["Step 2: Unit Qual<br/>u01, u02, u03(BC557), u04(19V)"]
    P["Step 3: Core Pipeline<br/>export_subckts.py + sim/engines/<br/>+ run_all.py + build_reports.py"] --> D["Step 4: int01_19v_ovp DUT<br/>KiCad DUT + Hand Math README"]
    U --> T["Step 5: int01 Harnesses<br/>TC-INT01-NOM / WCCA / FLT"]
    D --> T
    T --> R["Step 6: Results & Audit<br/>CSVs, SVG/Plotly Plots,<br/>WCM & Derating Tables"]
```

---

## 2. Requirements & Test Cases Covered

| Category | Traceable IDs | Reference |
| :--- | :--- | :--- |
| **Functional** | `REQ-FUNC-UNIT-01`, `02`, `03` *(BC557)*, `04` *(MM1Z12, SMBJ20A)*; `REQ-FUNC-19V-01..04` | [functional.md](../02-requirements/functional.md) |
| **Performance & Safety** | `REQ-SAFE-19V-01..06`, `REQ-SAFE-DER-01..03` *(Slice-1 scope)* | [performance-safety.md](../02-requirements/performance-safety.md) |
| **Test Cases** | `TC-U01-QUAL`, `TC-U02-QUAL`, `TC-U03-QUAL` *(BC557)*, `TC-U04-QUAL` *(19V)*, `TC-INT01-NOM`, `TC-INT01-WCCA`, `TC-INT01-FLT` (`FLT-01`, `FLT-02`, `FLT-07`) | [unit.md](../03-tests/unit.md), [integration.md](../03-tests/integration.md) |

---

## 3. Execution Steps & Deliverables

### Step 1 — Python Environment & Vendor SPICE Models (`pyproject.toml`, `models/`)
1. Add dependencies via `uv add pyyaml numpy scipy matplotlib plotly`.
2. Acquire unmodified vendor SPICE models into `models/vendor/`:
   - `TL431.lib` (TI / Onsemi), `IRF4905.lib` (Infineon), `IRF9540N.lib` (Infineon / Vishay), `BC557.lib` (Onsemi / Nexperia), `MM1Z12.lib` (Onsemi / 12 V 500 mW Zener), `SMBJ20A.lib` (Littelfuse), `generic_led.lib` (green 0805 LED for `LED301`/`LED302`).
3. Populate [models/SOURCES.md](../../models/SOURCES.md) with URLs, download dates, SHA-256 hashes, and verified `.SUBCKT` pin headers.
4. Populate [models/tolerances.yaml](../../models/tolerances.yaml) using the `TOR-2013-00297` constituent structure ($T_i, T_t$ [Random/Biased/Mixed], $T_a, T_o$; $T_r = 0\%$) and IPC-9592B derated limits for all Slice-1 passives (`R315–R330`, `R301–R302`, `C301–C307`, `C315–C316`) and active devices.
5. Create tolerance-injectable wrappers in `models/wrappers/`: `tl431_tol.sub` (`vref_err`), `pmos_tol.sub` (`vth_err`, `rds_add`, selectable `IRF4905` / `IRF9540N`), `bjt_pnp_tol.sub` (`vbe_err`), `zener_tol.sub` (`vz_err`).

### Step 2 — Core Simulation Infrastructure (`sim/`, `scripts/`)
1. **`sim/engines/ngspice_runner.py`:** Resolves `ngspice_con.exe`, enforces `cwd=REPO_ROOT` so [.spiceinit](../../.spiceinit) (`ngbehavior=ltpsa`, `strict_errorhandling`) loads identically every run, respects the no-`-b`-with-`.control` / no-`-b -r`-with-`.meas` rules ([standards.md](../standards.md) §6.3), parses `.meas` logs and `wrdata` CSVs, and fails loudly on non-zero exit codes or missing measurements.
2. **`sim/engines/` WCCA & Fault Engines:**
   - `sensitivity.py` (OAT $2N$ sweeps, $\partial y/\partial x_i$, sign polarity, Pareto ranking).
   - `eva.py` (Option 1 deterministic EVA high/low corners across `0/25/85 °C` with coupled global temperature).
   - `monte_carlo.py` (Screened $2^k$ Binary EVA for top $k \le 5$ parameters + 300-run Gaussian MC with Prediction Interval $u \pm SF \cdot K_p \cdot \sigma$ via `scipy.stats.t`).
   - `faults.py` (Single-fault harness execution + automated `tmax/10` trapezoidal ringing sanity check + Python $I^2t$ clearing evaluation).
3. **`scripts/export_subckts.py`:** Runs `kicad-cli sch export netlist --format spice` (resolving KiCad 10.0.7), strips `.title`/`.end`, hoists `.include`/`.model`, normalizes `/` prefixes, sanitizes units (`Ω`, `µ` $\to$ `u`, `M` $\to$ `MEG`, strips voltage/rating suffixes like `470uF 35V low-ESR` $\to$ `470u`), auto-parameterizes passives (`{68k * r315_scale}`), injects electrolytic ESR series resistors from `config.yaml`, orders `.subckt` ports deterministically, and validates required ports.
4. **`scripts/run_all.py` & `scripts/build_reports.py`:** CLI runners (`--scope unit|integration|system --target ...`) writing `results/metrics/*.csv`, `results/plots/*.svg` & `.html`, and updating `results/reports/01-traceability-wcca-matrix.md` and `02-eee-stress-derating-audit.md`.

### Step 3 — Unit Qualification (`u01`, `u02`, partial `u03`/`u04`)
1. Implement curve-tracer harnesses and `config.yaml` in `tests/unit/u01_tl431/`, `u02_irf4905_irf9540n/`, `u03_bc557_pn2222a_2n7002/` (`BC557`), and `u04_tvs_zeners/` (`MM1Z12`, `SMBJ20A`).
2. Run `uv run python scripts/run_all.py --scope unit --target u01_tl431,u02_irf4905_irf9540n,u03_bc557_pn2222a_2n7002,u04_tvs_zeners` and confirm `100%` pass against [unit.md](../03-tests/unit.md).

### Step 4 — `int01_19v_ovp` DUT Schematic & Stimuli
1. Write `circuits/integration/int01_19v_ovp/README.md` with the closed-form Stage-1 analytical equations (`19.760 V` Jetson, `21.008 V` ProDesk, `2.898 V` `PWR_OK`, `IRF4905` vs. `IRF9540N` dissipation, LC damping $\zeta$, and `FLT-01` secondary resistor stress).
2. Create DUT-only `circuits/integration/int01_19v_ovp/int01_19v_ovp.kicad_sch` extracted from [rail_19v.kicad_sch](../../circuits/PDB_MERGED/rail_19v.kicad_sch) (zero `GND` symbols; exact ports `19V_BUS 19V_JET 19V_PD JET_PWR_OK PD_PWR_OK GNDPWR GNDA`; audited `Sim.Pins`).
3. Export `sim/dut/int01_19v_ovp.sub` via `scripts/export_subckts.py` and inspect the generated `.subckt` line-by-line against `PDB_MERGED` connectivity.
4. Create reusable `sim/stimuli/` (`slow_ramp.inc`, `buck_short_step.inc`, `output_short.inc`, `adc_pin_esd.inc`) and `sim/measurements/ovp_metrics.meas`.

### Step 5 — Execute `int01_19v_ovp` Verification & Generate Reports
1. Run `TC-INT01-NOM` (`.op`, `.dc`, `.ac`) and verify **$\le 5\%$ agreement** with hand math.
2. Run `TC-INT01-WCCA` (OAT $\to$ EVA `0/25/85 °C` $\to$ screened $2^k$ + 300-run MC); quantify Jetson `20.0 V` upper-bound risk and evaluate resistor-grade (`0.1%`) / `TL431A` mitigation if Option 1 EVA exceeds `20.0 V`.
3. Run `TC-INT01-FLT`:
   - **`FLT-01`:** `19 V → 54.6 V` (`5 µs`, `200–500 nH`), `D301` intact & latent-open, comparing `IRF4905` (`-55 V`) vs. `IRF9540N` (`-100 V`) and auditing `R319/R320/R327/R328`, `Q302/Q304`, and `U301/U302` under `ECSS 5.3.2g–h`.
   - **`FLT-02`:** `19 V → 25 V` over `10 ms` under `default_trap.inc` + `tmax/10` check, plotting $P(t)$ against MOSFET single-pulse SOA.
   - **`FLT-07`:** `50 mΩ` output short on `19V_JET` & `19V_PD`, evaluating $I^2t$ against `F303` (`3 A`) / `F302` (`5 A`) curves in Python.
4. Run `uv run python scripts/build_reports.py` and visually inspect every generated plot in `results/plots/`.

---

## 4. Verification Commands

```powershell
# 1. Qualify Slice-1 unit models
uv run python scripts/run_all.py --scope unit --target u01_tl431,u02_irf4905_irf9540n,u03_bc557_pn2222a_2n7002,u04_tvs_zeners

# 2. Export int01 DUT .subckt from KiCad schematic
uv run python scripts/export_subckts.py --target int01_19v_ovp

# 3. Execute nominal, 3-step WCCA, and FMEA faults for int01_19v_ovp
uv run python scripts/run_all.py --scope integration --target int01_19v_ovp

# 4. Build traceable compliance tables, derating audit, and SVG/HTML plots
uv run python scripts/build_reports.py
```
