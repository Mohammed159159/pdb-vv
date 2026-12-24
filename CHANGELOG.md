# Changelog

All notable hardware, verification, and documentation changes to the PDB V&V repository. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/); versions follow `v<HW>.<VV>.<PATCH>` as defined in [`docs/implementation/README.md`](docs/implementation/README.md).

## [Unreleased]

_No unreleased changes._

## [2.1.0] - 2026-12-24

_V&V pipeline integrity, automated traceability, honest Rev 2 reporting, and pedagogical documentation upgrade. `circuits/PDB_MERGED/` Rev 2 remains **electrically frozen** (273 on-board components, 0 ERC errors / 0 warnings); real Rev 2 electrical findings are surfaced honestly for Rev 3 `eco/*` branches._

### Added

- **Canonical schema & validation layer (`sim/engines/schema.py`):** Shared `Status` constants (including `SIM_PASS (HIL PENDING)`), token-safe `apply_hil_gate()`, `load_tolerances()`, `load_part_param_specs()`, `derated_resistor_power()` (`70 → 125 °C` linear derating, `36.36%` at `85 °C`), log-log `interpolate_ppp_limit()`, and loud `validate_metrics_csv()`.
- **Automated traceability & schema auditor (`scripts/audit_traceability.py`):** Enforces `--strict` checks across `49/49` explicit uncollapsed `REQ-*` IDs, `16` `T`-method HIL gates, `16/16` `GAP-*` IDs, `273/273` Rev 2 BOM RefDes (with range expansion), and `23` CSV schema contracts.
- **Pipeline regression test suite (`tests/pipeline/`):** 20 `pytest` tests covering schema/engine contracts, Monte Carlo coupled-temperature clamping & determinism, traceability auditing, and byte-for-byte report idempotency (`pytest>=9.2.0` dev dependency added to `pyproject.toml`).
- **Offline shared Plotly bundle (`results/plots/plotly.min.js`):** All 13 interactive HTML plots reference relative `plotly.min.js` with zero CDN dependency.
- **Pedagogical undergraduate documentation:** `docs/ONBOARDING.md`, `docs/GLOSSARY.md`, `docs/resources/README.md` (all 16 PDFs indexed), and Mermaid architecture diagrams under `docs/01-architecture/diagrams/` (`pipeline-overview.md`, `wcca-funnel.md`, `star-ground-and-faults.md`).
- **New `ECO-11`..`ECO-14` in Report 04:** Promoted `D301`/`D308` (`SMBJ22A` sustained `FLT-01` burnout), `C301`/`C308` (`35 V` cap over-voltage), `R112` (`207.15 W` hot-plug peak), and `U501`/`F501` (`0.950 W` @ `5.2 V, 500 mA`; `F501` `I_hold(85 °C) = 0.38 A`).

### Changed

- **Models & tolerance source of truth (`models/tolerances.yaml`, `models/vendor/IRF9540N.spi`, `models/wrappers/zener_tol.sub`, `models/SOURCES.md`):**
  - Added `derating_limits.thyristor_scr` (`V_DRM <= 80%`, `I²t <= 65%`, `I_TSM <= 65%`, `T_j <= 110 °C`), Littelfuse log-log TVS pulse curves (`SMBJ22A`, `SMCJ58A`, `1.5KE15A`), `R112_0R22_7W` pulse limits (`350 W / 5.0 J`), `F501` digitized trip curve (`WT-1206-050`, `Fuse_1206_3216Metric` matching Rev 2 BOM), `BT151_600R_Q501` (`family: thyristor_scr`), reconciled `TL431_VREF`/`RV301`/`RV302`/`MM1Z12`/`NMOS_2N7002_Q401` (`rds_add_ohm = 1e-6`), and added ratings for all 62 modeled/audited parts.
  - Fixed `IRF9540N.spi` `IBV=-0.00025 → 0.00025`, fixed `BAT54S_TOL` symmetric forward-voltage injection, updated `SOURCES.md` SHA-256 checksums, and removed inaccurate "unmodified" claim.
- **Monte Carlo & Sensitivity engines (`sim/engines/monte_carlo.py`, `sim/engines/sensitivity.py`):** Added coupled global temperature sampling (`temps_c=(0.0, 85.0)`), physical truncation/clamping, normality/skew diagnostics, and distribution-free interval (DFI) quantiles.
- **Subcircuit exporter & suite runner (`scripts/export_subckts.py`, `scripts/run_all.py`):** Fixed `lstrip("XQDxqd")` normalization regex, routed fallback nets through `_clean_net()`, and separated execution validity (`EXEC_OK`/`EXEC_FAIL`) from design compliance (`--strict-compliance` exits `2` on electrical `FAIL`/`FLAG`).
- **Test harnesses (`tests/integration/int01..05/*`, `tests/unit/u05_ams1117/run.py`, `tests/system/sys01..03/run.py`):**
  - Added `id`, `test_case`, explicit uncollapsed `verifies:` lists, and `tolerances_ref:` across all 5 integration `config.yaml` files.
  - `int01_19v_ovp`: Measured true `Q301`/`Q303` drain & `D301`/`D308` currents (`2801.51 W` vs. `426 W` @ `0.8 ms` limit), `85 °C` hot `RDS(on)` steady-state losses (`IRF9540N` `1.869/4.974 W`), tightened `FLT-01` AMR gates (`IRF9540N` `V_jet_pk = 20.175 V > 20.0 V`), added `REQ-FUNC-19V-04` metrics and `FLT-07 BUCK15A` (`15 A / 100 mΩ`) corner; `v_trip_jet` `EVA_MAX = 20.575 V` (`FAIL`).
  - `int02_adc_estop_clamps`: Gated `gain_estop_ok` (`PASS`), emitted individual WCCA rows (`3 PASS`, `3 FLAG`), added `R109` `25/85 °C` derating gate (`PASS`), coupled-temp MC.
  - `int03_relay_drivers`: Fixed `q401_rds_add` nominal (`1.0e-6` → `0.01276 V` nom), physically clamped MC (`0.01161 V` min, `PASS`).
  - `int04_3v3_ldo_crowbar`: Instantiated `sim/dut/int04_3v3_ldo_crowbar.sub` directly in `deck_trip` and all 7 `FLT-05` transient runs (zero convergence errors), fixed `c503_16v_pct` to `V_LDO_OUT` (`30.2%–32.5%`), logged `p_u501_5v2_500ma_W = 0.9505 W`, replaced hardcoded `0.0080 s` clamp with digitized `F501` curve, exposed `FLT-05_LATENT_Q501_OPEN` (`5.182 V FAIL_LATENT_OPEN`).
  - `int05_48v_hotplug_tvs`: Switched `SMCJ58A` limits to `interpolate_ppp_limit()`, gated `R112` peak/energy (`207.15 W / 0.00998 J <= 350 W / 5.0 J`, `PASS`), fixed `zeta_lowesr_500nh: 0.51`, labeled no-breakdown `FLT-08b` runs `N/A (no breakdown)`.
  - `sys01_star_ground_coupling`: Fixed `_run_bounce_deck` grounding (`142.86–285.71 mV` coupled onto `GNDA`), added `-60 A` polarity step tests — **`STEP_-60A_NT101_20M_15N_OFF` (`-1.2867 V`) falsely triggers `Q201` (`LGRIP_IN = 4.5219 V`, `FAIL_CROSS_GND`)**; removed hardcoded `return True` in `sys01`–`sys03`; gated `u05` at `0/85 °C`.
- **Single-pass idempotent report generator & Reports 01–04 (`scripts/build_reports.py`, `results/reports/*`):**
  - Removed `append_slice2..6_reports()` and all hardcoded verdicts/limits; unified table schemas in Report 01 (`49/49 REQ-*`, `16` `SIM_PASS (HIL PENDING)`) and Report 02 (`273/273` BOM parts, dynamic `85 °C` derating, `C501=0805`, `F501=1206`, `C503=22 µF 16 V Al-Elec`, deduplicated `R111`).
  - Fixed critical safety/probe errors in Report 03 (`TP301`/`TP303` Jetson `RV301` vs. `TP304`/`TP302` ProDesk `RV302`, `D301`/`D308` Safety Hold, XT90-S precharge DMM check, `C503` cold-ESR check, `ESP32-S3` unplugged note).
  - Overhauled Report 04 with `ECO-11`..`ECO-14`, corrected `ECO-01`/`ECO-02`/`ECO-07` math, all `16/16 GAP-*` entries synced with `docs/02-requirements/gaps.md`, and `v2.0.0..v2.1.0` comparison commands.
  - Updated `int04_esr_stability.svg` legend (`Al-Elec Nom`) and added High-ESR sensitivity bound to `int05_ac_impedance.svg`.
- **Documentation synced to Rev 2 (`docs/`, `README.md`, `scripts/README.md`, `circuits/integration/{int04,int05}/README.md`):** Stripped all 19 `dg-publish: true` YAML frontmatters (`0` remaining), synced sheet/BOM counts (`273` parts), uncollapsed all `Verifies:` ranges, resolved `GAP-A-04`/`GAP-C-04`/`GAP-I-05`, added `> [!TIP] Physical Intuition` callouts, and expanded standards/acronyms.

### Removed

- Stale intermediate clutter inside `circuits/PDB_MERGED/` (`PDB_MERGED-erc.rpt`, 7 intermediate `erc_*.rpt`, `rail_19v.kicad_sch-bak`, `~PDB_MERGED.kicad_*.lck`, `PDB_MERGED-backups/`) and `docs/01-architecture/diagrams/.gitkeep` (active `.kicad_*`, PDF deliverables, `PDB_MERGED-erc_safety.rpt`, `PDB_MERGED_BOM_safety.csv`, `MOTOR_RAIL_notes.md`, and `clamps_pdf/` preserved).

## [2.0.0] - 2026-12-15

### Added

- **Vendor SPICE models & wrappers for `PDB_MERGED` Rev 2:**
  - `models/vendor/SMBJ22A.lib`, `models/wrappers/zener_tol.sub` (`SMBJ22A_TOL`): 22 V TVS macromodel (`D301`, `D308`; `Ir=0.220 uA @ 22 V, Vbr=25.601 V, Vc=34.668 V @ 16.9 A`).
  - `models/vendor/BT151_600R.lib`, `models/wrappers/scr_tol.sub` (`BT151_TOL`, `TRIMMER_R`, `OVP_BYP_HDR`): 12 A / 50 A²s SCR macromodel (`Q501`), `3296W` trimmer (`RV301`, `RV302`), and 3-pin OVP bypass headers (`J305`, `J308`).
  - `models/SOURCES.md` and `models/tolerances.yaml`: Rev 2 provenance/SHA-256 entries and tolerance distributions.
- **Rev 2 plots & probes:**
  - Added `results/plots/int04_crowbar_fault.svg`/`.html` capturing the `BT151-600R` + `TL431` SCR crowbar latch and `F501` fault current.
  - Added explicit `C301`/`C308` terminal voltage probes in `tests/integration/int01_19v_ovp/run.py` (`Additional INT01 C301/C308`) and `R109` pulse voltage/power probes in `tests/integration/int02_adc_estop_clamps/run.py` (`Additional INT02 FLT-04 R109`).

### Changed

- **Integration DUT subcircuits & testbenches updated to `PDB_MERGED` Rev 2 (2026-12-15):**
  - `ECO-03` (`circuits/integration/int01_19v_ovp/*`, `sim/dut/int01_19v_ovp.sub`, `tests/integration/int01_19v_ovp/*`, `tests/system/sys01_star_ground_coupling/run.py`): Split `19V_BUS` into isolated `19V_JET_BUS` and `19V5_PD_BUS`; added `SMBJ22A` (`D301`, `D308`), `RV301`/`RV302`, `R331–R334`/`C317–C318` hysteresis, and `J305`/`J308` headers. Nominal trips `19.760/21.008 V -> 19.865/20.855 V`, hysteresis `0.431/0.451 V`, uncalibrated EVA `[18.645, 20.955] V -> [18.525, 21.295] V`, post-cal EVA `[19.185, 20.585] V` (`FAIL >= 20.0 V`), `TrimMax(9k, -2% Vref) = 19.415 V`.
  - `ECO-04` (`circuits/integration/int02_adc_estop_clamps/*`, `sim/dut/int02_adc_estop_clamps.sub`, `tests/integration/int02_adc_estop_clamps/*`, `tests/system/sys03_fault_propagation/run.py`): Added all 10 `BAT54S` clamps (`D105–D107, D202–D203, D304–D307, D403`). `FLT-03 ESTOP_OK`: `3.9351 V -> 3.5160–3.5305 V` (`PASS`); `FLT-01 ADC_V19`: `3.9450 V -> 3.5216 V` (`PASS`); `FLT-09` open-ground sensors: `3.9147 V -> 3.4998 V` (`PASS`); `SYS03` simultaneous `94 V + 21 V + 54.6 V` (`2 mA` sleep): `3V3_peak = 3.2979 V` (`I_ESD = 0.00 mA`, `PASS`).
  - `ECO-05` & `ECO-09` (`circuits/integration/int04_3v3_ldo_crowbar/*`, `sim/dut/int04_3v3_ldo_crowbar.sub`, `tests/integration/int04_3v3_ldo_crowbar/*`, `tests/system/sys02_brownout_sequencing/run.py`): Replaced `1N4730A` `D501` with `BT151-600R` (`Q501`) + `TL431` (`U502`) + `BC557` (`Q502`) active SCR crowbar, `C501 -> 10uF 50V X7R`, `C503 -> 22uF 16V Al-Elec`, and `R_PULL=2.0k` (`5×10k` I2C). `FLT-05` `D501` `10.53 W` overload (`FAIL`) -> SCR latches `0.975–1.411 V` across `0/25/85 °C` (`I²t = 1.224–2.605 A²s << 50 A²s`, `PASS`); `SEQ6` aggregated `I_ESD`: `2.1820–2.74 mA -> 1.2900 mA` (`~0.26 mA/pin`).
  - `ECO-06`, `ECO-07` & `Additional INT05` (`circuits/integration/int05_48v_hotplug_tvs/*`, `sim/dut/int05_48v_hotplug_tvs.sub`, `tests/integration/int05_48v_hotplug_tvs/*`, `scripts/export_subckts.py`): `R111` `22k -> 33k` (`P_R111`: `0.12606 W -> 0.08412 W`, `PASS`); added `R112 0.22 Ω 7 W + C116 47 µF 100 V` RC damper (`Dry-Out` peaking: `3.4678 dB -> -0.0001 dB`, `PASS`; Low-ESR `zeta`: `0.44 -> 0.51`); added post-fuse arm bulk/HF caps `C117–C123` (`FLT-08b 60 A` peak: `107.522 V -> 56.188 V <= 60 V`, `GAP-A-04` resolved, `PASS`).
  - `ECO-10` & Reports (`scripts/build_reports.py`, `results/reports/01`–`04`, `results/plots/*`): Updated traceability matrix, derating audit, bring-up protocol, and ECO register for Rev 2 (`PDB_MERGED-erc_safety.rpt = 0 errors, 0 warnings`). `Additional INT01 C301/C308` escalated to confirmed `FAIL` (`53.285–54.600 V` vs `35 V` AMR during `FLT-01`); `Additional INT02 FLT-04 R109` measured `91.40 V` / `0.04177 W` (`PASS`). `ECO-01` (`Q301/Q303 IRF4905`), `ECO-02` (`0805` clamp resistors), and `ECO-08` (`NT101` bounce) remain open.

### Removed

- Stale Rev 1 `results/metrics/sys03_asbuilt_wave.csv` (superseded by Rev 2 `results/metrics/sys03_fault_prop_wave.csv` with built-in `BAT54S` clamps).

## [1.0.2] - 2026-12-12

### Added

- `CHANGELOG.md` and the changelog workflow in `docs/implementation/README.md`.
- `docs/implementation/roadmap.md` — planned V&V pipeline and reporting improvements, kept separate from the electronics ECO register.
- ECO workflow and release/ECO comparison instructions in `results/reports/04-recommendations.md`, including Git and GitHub GUI steps.

### Changed

- `docs/implementation/README.md` now documents how to compare releases and ECO branches, and links the changelog and Report 04 workflow.

### Removed

- `docs/superpowers/` planning artifacts.

_This is a documentation-only patch: no electrical, model, test, or plot changes._

## [1.0.1] - 2026-12-12

### Changed

- Consolidated the recommendations/ECO register into [`results/reports/04-recommendations.md`](results/reports/04-recommendations.md); Report 03 now points to it instead of duplicating the checklist.
- Aligned project documentation and report-generator references with Report 04.

### Fixed

- Corrected the ECO-01 transistor stress values in Report 03/04 to the raw-log-backed `Q301 = 49.20 V` and `Q303 = 52.19 V`.
- Reopened the R109 pulse check as `CHECK` because the INT02 harness records only pin voltage and ESD current.

## [1.0.0] - 2026-12-12

### Added

- Initial Rev 1 V&V baseline for `PDB_MERGED` Rev 1: Slices 1–6, Reports 01–04, and the HIL bench protocol.
