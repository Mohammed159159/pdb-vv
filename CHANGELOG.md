# Changelog

All notable hardware, verification, and documentation changes to the PDB V&V repository. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/); versions follow `v<HW>.<VV>.<PATCH>` as defined in [`docs/implementation/README.md`](docs/implementation/README.md).

## [Unreleased]

_No unreleased changes._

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
