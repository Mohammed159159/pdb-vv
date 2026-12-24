# Unit Qualification Test Specifications (`CIR-U01` – `CIR-U05`)

Normative model-qualification specifications for all active and clamping SPICE models used by **Larry PDB (`PDB_MERGED`, Rev 2 / `v2.1.0`)**. Per [Standards Tailoring](../standards.md) §3 and [Master Test Plan](README.md) Stage 2, unit tests run strictly at **nominal vendor parameters** (not EVA) to:

> [!TIP]
> **Physical Intuition — Why "curve-trace" vendor SPICE models before using them?**
> Downloaded `.lib` files are sometimes wrong, swapped in pin order, or overly idealized! If `TL431` is wired backwards in `Sim.Pins`, every single downstream `19 V` OVP test produces garbage. Testing each part in a 2-component curve tracer first takes seconds and catches model bugs early.
1. Verify each unmodified vendor `.lib`/`.subckt` in `models/vendor/` reproduces key datasheet curves within acceptance tolerance.
2. Audit KiCad `Sim.Pins` node order against the vendor `.SUBCKT` header line and log physical PCB pinouts in [models/SOURCES.md](../../models/SOURCES.md).
3. Verify external tolerance-injection wrappers in `models/wrappers/*.sub` before Integration WCCA (`CIR-INT01`–`CIR-INT05`).
4. Populate verified min/max/thermal bounds in [models/tolerances.yaml](../../models/tolerances.yaml).

**Execution rule:** Run via `uv run python scripts/run_all.py --scope unit --target <folder>` with `cwd=REPO_ROOT`, using repo-root [.spiceinit](../../.spiceinit) (`ngbehavior=ltpsa`, `strict_errorhandling`) and [default_trap.inc](../../sim/options/default_trap.inc).

---

## 1. `u01_tl431` — Shunt Voltage Reference (`CIR-U01`, Priority 1)

* **Verifies:** `REQ-FUNC-UNIT-01` · **Test Case:** `TC-U01-QUAL` · **Blocks:** `int01_19v_ovp` (`U301`, `U302`)
* **Pinout Audit:** KiCad `Reference_Voltage:TL431DBZ` (`1=K, 2=REF, 3=A`); physical TI DBZ SOT-23 (`1=K, 2=REF, 3=A`, logged for `GAP-I-01`). Vendor `.SUBCKT` header varies by manufacturer (`K A REF` vs. `REF A K`) — map explicitly in `models/wrappers/tl431_tol.sub`.
* **Curve-Tracer Harness (`tests/unit/u01_tl431/`):**
  1. **Reference & Knee Sweep (`.dc Vsrc 0 36 0.05`):** Connect `REF` directly to `K` ($V_{KA} = V_{\text{ref}}$), `A = 0`, feed `K` via `R_bias = 1 kΩ` (plus `0 V` ammeter `V_ik`) from `Vsrc`. Repeat at `TEMP = 0, 25, 85 °C`.
  2. **Open-Loop OVP Comparator Check (`.dc Vref_in 2.0 3.0 0.002`):** Hold `V_supply = 19 V` through `4.7 kΩ` to `K`; sweep `REF` across `2.495 V` to verify sharp transition and cathode saturation $V_{KA,\text{sat}} \approx 1.8\text{–}2.0\text{ V}$.
  3. **Wrapper Verification:** Sweep `vref_err` $\in \{-25\text{ mV}, 0, +25\text{ mV}\}$ in `tl431_tol.sub` (`V_vref_err` in series with `REF`) and confirm exact $1:1$ shift of $V_{\text{ref}}$.
* **Automated `.meas` & Pass/Fail Criteria:**
  * `v_ref_25c` (at $I_K = 10\text{ mA}$): **$2.495\text{ V} \pm 1\%$** (`2.470–2.520 V`).
  * `ik_knee` (cathode current when $V_{KA}$ reaches `99%` of $V_{\text{ref}}$): **$\le 1.0\text{ mA}$**.
  * `v_ka_sat` (at $V_{\text{REF}} = 2.6\text{ V}$, `4.7 kΩ` pull-up to `19 V`): **$\le 2.2\text{ V}$**.
* **Outputs:** `results/metrics/u01_tl431_qual.csv`, `results/plots/u01_tl431_vi.svg` & `.html`.

---

## 2. `u02_irf4905_irf9540n` — P-Channel OVP Pass MOSFETs (`CIR-U02`, Priority 1)

* **Verifies:** `REQ-FUNC-UNIT-02` · **Test Case:** `TC-U02-QUAL` · **Blocks:** `int01_19v_ovp` (`Q301`, `Q303`)
* **Pinout Audit:** KiCad `Transistor_FET:IRF4905` (`1=G, 2=D, 3=S`) $\to$ SPICE standard `D G S` (`2 1 3`). Compare both primary **`IRF4905`** (`-55 V`, `~20 mΩ`) and local Egypt fallback **`IRF9540N`** (`-100 V`, `~117–200 mΩ`).
* **Curve-Tracer Harness (`tests/unit/u02_irf4905_irf9540n/`):**
  1. **Transfer Sweep (`.dc Vgs 0 -12 -0.05`):** Source at `0 V`, $V_{DS} = -10\text{ V}$ (or `-0.5 V` linear check), extract $V_{GS(\text{th})}$ at $\|I_D\| = 250\,\mu\text{A}$ across `0/25/85 °C`.
  2. **On-Resistance Sweep (`.dc Vds 0 -1.0 -0.01`):** Hold $V_{GS} = -12\text{ V}$ (matching `MM1Z12` gate clamp), extract $R_{DS(\text{on})} = \|V_{DS}\| / \|I_D\|$ at $\|I_D\| = 3.0\text{ A}$ and $3.4\text{ A}$.
  3. **Body-Diode Orientation Check:** Sweep $V_{DS} = +0.1\text{ V} \to +1.5\text{ V}$ ($V_{GS} = 0\text{ V}$) confirming body diode points from Drain (`19V_JET`/`19V_PD`) back toward Source (`19V_JET_F`/`19V_PD_F`), blocking forward over-voltage when OFF.
  4. **Wrapper Verification:** Test `pmos_tol.sub` (`vth_err` gate series source + `rds_add` drain series resistor).
* **Automated `.meas` & Pass/Fail Criteria:**
  * `vgs_th` (`IRF4905` & `IRF9540N`): **$\in [-4.0, -2.0]\text{ V}$**.
  * `rds_on_irf4905` at $V_{GS}=-12\text{ V}, I_D=-3\text{ A}$: **`~20 mΩ ± 15%`** (`17–23 mΩ`, or within vendor `.subckt` datasheet spec).
  * `rds_on_irf9540n` at $V_{GS}=-12\text{ V}, I_D=-3\text{ A}$: **`~117–200 mΩ ± 15%`**.
* **Outputs:** `results/metrics/u02_pmos_qual.csv`, `results/plots/u02_pmos_curves.svg` & `.html`.

---

## 3. `u04_tvs_zeners` — TVS, Zener & Schottky Clamps (`CIR-U04`, Priority 2)

* **Verifies:** `REQ-FUNC-UNIT-04` · **Test Case:** `TC-U04-QUAL` · **Blocks:** `int01` (`SMBJ20A`, `MM1Z12`), `int02` (`BAT54S`), `int03` (`1.5KE15A`, `SMBJ6.0A`), `int04` (`1N4730A`), `int05` (`SMCJ58A`)
* **Pinout Audit:**
  * `Device:D_Zener` / `Device:D_Schottky` (`1=K, 2=A`) $\to$ SPICE diode `A K` (`2 1`).
  * `Diode:BAT54S` (`D104`): `1=A (GNDA)`, `2=K (3.3V)`, `3=COM (BUS_VOLTAGE)` (two series Schottky diodes `1→3` and `3→2`).
* **Curve-Tracer Harness (`tests/unit/u04_tvs_zeners/`):**
  1. **Reverse Breakdown & Clamp Sweep (`.dc` current-limited sweep):** Drive each device through current-limiting resistance (or current source `I_rev` from `10 µA` to datasheet $I_T$ and surge $I_{PP}$ in `.dc` / `.tran` `10/1000 µs` double-exponential pulse) to verify standoff leakage, $V_{BR}$ at $I_T$, and clamping $V_C$.
  2. **Forward Drop Sweep (`BAT54S`, `SS34`):** Sweep $I_F$ `0.1 mA → 100 mA` at `0/25/85 °C`.
  3. **Wrapper Verification:** Test `zener_tol.sub` (`vz_err` series offset for `MM1Z12` `±5%` and `1N4730A` `±5%`).
* **Automated `.meas` & Pass/Fail Criteria:**

| Part | Test Condition | Acceptance Criterion |
| :--- | :--- | :--- |
| **`SMCJ58A`** (`D101–D103`) | $V_R = 58\text{ V}$ leakage; $I_T = 1\text{ mA}$ $V_{BR}$; surge $I_{PP}$ | $I_R(58\text{ V}) \le 5\,\mu\text{A}$; $V_{BR} \approx \mathbf{64.4\text{ V}}$ (`64.4–71.2 V`); $V_C \le 93.6\text{ V}$ |
| **`SMBJ20A`** (`D301`) | $V_R = 20\text{ V}$ leakage; $I_T = 1\text{ mA}$ $V_{BR}$; surge $I_{PP}$ | $I_R(20\text{ V}) \le 5\,\mu\text{A}$; $V_{BR} \approx \mathbf{22.2\text{ V}}$ (`22.2–24.5 V`); $V_C \le 32.4\text{ V}$ |
| **`1.5KE15A`** (`D201`) | $V_R = 12.8\text{ V}$ leakage; $I_T = 1\text{ mA}$ $V_{BR}$; surge $I_{PP}$ | $V_{BR} \approx \mathbf{14.3\text{ V}}$ (`14.3–15.8 V`); $V_C \le 21.2\text{ V}$ |
| **`1N4730A`** (`D501`) | $V_R = 3.3\text{ V}$ leakage; $I_Z = 64\text{ mA}$ $V_Z$ | $I_R(3.3\text{ V}) < 100\,\mu\text{A}$; $V_Z = \mathbf{3.9\text{ V} \pm 5\%}$ (`3.705–4.095 V`) |
| **`MM1Z12`** (`D302`, `D303`) | $I_Z = 0.7\text{ mA}$ (in-circuit) & $5\text{ mA}$ (datasheet $I_{ZT}$) | $V_Z(5\text{ mA}) = \mathbf{12.0\text{ V} \pm 5\%}$ (`11.4–12.6 V`); log knee drop at `0.7 mA` |
| **`BAT54S`** (`D104`) | $I_F = 1\text{ mA}$ & $10\text{ mA}$ (`25/85 °C`) | $V_F(1\text{ mA}) \le \mathbf{0.40\text{ V}}$; verify upper (`3→2`) & lower (`1→3`) orientation |

* **Outputs:** `results/metrics/u04_tvs_zeners_qual.csv`, `results/plots/u04_clamps_vi.svg` & `.html`.

---

## 4. `u03_bc557_pn2222a_2n7002` — Switching BJTs & Small-Signal NMOS (`CIR-U03`, Priority 3)

* **Verifies:** `REQ-FUNC-UNIT-03` · **Test Case:** `TC-U03-QUAL` · **Blocks:** `int01` (`BC557`), `int03` (`PN2222A`, `BC557`, `2N7002`)
* **Pinout Audit:**
  * `PN2222A` (`Q201–Q203`): KiCad `1=E, 2=B, 3=C` $\to$ SPICE `C B E` (`3 2 1`).
  * `BC557` (`Q204–Q206`, `Q302`, `Q304`): KiCad `1=C, 2=B, 3=E` $\to$ SPICE `C B E` (`1 2 3`).
  * `2N7002` (`Q401`): KiCad `1=G, 2=S, 3=D` $\to$ SPICE `D G S` (`3 1 2`).
* **Curve-Tracer Harness (`tests/unit/u03_bc557_pn2222a_2n7002/`):**
  1. **BJT Saturation & $\beta$ Sweep (`.dc` across `0, 25, 85 °C`):** Force $I_C = 10\text{ mA}$ with $I_B = 1\text{ mA}$ ($I_C/I_B = 10$) to extract $V_{CE(\text{sat})}$; sweep $I_B$ at $V_{CE} = 5\text{ V}$ to confirm datasheet $h_{FE}$ and $I_{CBO}$ at `85 °C`.
  2. **`2N7002` Transfer & $R_{DS(\text{on})}$ Sweep (`.dc Vgs 0 5 0.05` across `0, 25, 85 °C`):** Extract $V_{GS(\text{th})}$ at $I_D = 250\,\mu\text{A}$ and $R_{DS(\text{on})}$ at $V_{GS} = 3.3\text{ V}$.
  3. **Wrapper Verification:** Test `bjt_pnp_tol.sub` / `bjt_npn_tol.sub` (`vbe_err`) and `nmos_tol.sub` (`vth_err`).
* **Automated `.meas` & Pass/Fail Criteria:**
  * `vce_sat_bc557`, `vce_sat_pn2222a` (at $I_C = 10\text{ mA}$, `0/25/85 °C`): **$\le 0.30\text{ V}$**.
  * `vgs_th_2n7002` (at `25 °C`): **$\in [1.0, 2.5]\text{ V}$**; $R_{DS(\text{on})}(V_{GS}=3.3\text{ V}) \le 7.5\,\Omega$.
* **Outputs:** `results/metrics/u03_switches_qual.csv`, `results/plots/u03_switches_curves.svg` & `.html`.

---

## 5. `u05_ams1117` — 3.3 V Linear Regulator (`CIR-U05`, Priority 4)

* **Verifies:** `REQ-FUNC-UNIT-05` · **Test Case:** `TC-U05-QUAL` · **Blocks:** `int04_3v3_ldo_crowbar`, `sys02`, `sys03`
* **Pinout Audit:** KiCad `Regulator_Linear:AMS1117-3.3` (`1=GND, 2=VO, 3=VI`) $\to$ verify exact vendor `.SUBCKT` pin order (commonly `IN GND OUT`) in `models/SOURCES.md`.
* **Curve-Tracer Harness (`tests/unit/u05_ams1117/`):**
  1. **Line & Load Regulation (`.dc`):** Sweep $V_{\text{in}} \in [4.5, 5.5]\text{ V}$ and $I_{\text{load}} \in [5\text{ mA}, 800\text{ mA}]$ across `0/25/85 °C`; extract dropout voltage $V_{\text{do}}$ where $V_{\text{out}}$ drops `1%`.
  2. **Output Capacitor ESR Stability Sweep (`.ac` + `.tran` load step):** Sweep `C_out = 22 µF` ESR across `{0.01, 0.05, 0.1, 0.5, 1.0, 2.5, 5.0, 10.0} Ω` to verify the vendor model captures low-ESR instability and high-ESR roll-off (confirming whether behavioral poles need refinement if an overly ideal model masks ceramic oscillation).
  3. **Non-Sinking Reverse-Current Check:** Force `V_out = 3.6 V` externally while `V_in = 5.0 V` to confirm the model does **not** sink reverse current (or wrap with series diode for `sys03`).
* **Automated `.meas` & Pass/Fail Criteria:**
  * `vout_nom` (`5.0 V` in, `100 mA` load, `25 °C`): **$3.30\text{ V} \pm 1.5\%$** (`3.250–3.350 V`).
  * `v_dropout` (at `800 mA`): **$\le 1.30\text{ V}$**.
  * `pm_esr_band` (inside tantalum ESR `0.1–5.0 Ω`): **$\ge 45^\circ$**.
* **Outputs:** `results/metrics/u05_ams1117_qual.csv`, `results/plots/u05_ams1117_esr.svg` & `.html`.
