# Larry PDB — Verification & Validation (`pdb-vv`)

Modular Verification & Validation (V&V) workspace for `PDB_MERGED` (Larry Power Distribution Board), structured around partitioned KiCad-ngspice testbenches and Worst-Case Circuit Analysis (WCCA).

## Key Documents

- [V&V Architecture & Design](docs/design.md)
- [Master Verification Test Plan](docs/03-tests/README.md)
- [Vertical-Slice Implementation Plans](docs/implementation/README.md)
- [Documentation Index](docs/README.md)

## Repository Layout

| Directory | Purpose |
| --- | --- |
| `docs/` | Architecture, standards tailoring, requirements, test specs, and vertical-slice plans (`docs/implementation/`) |
| `models/` | Vendor SPICE `.lib`/`.subckt` files, provenance (`SOURCES.md`), wrappers, and `tolerances.yaml` |
| `circuits/` | Reference `PDB_MERGED/` project and DUT-only KiCad schematics (`unit/`, `integration/`, `system/`) |
| `sim/` | Reusable `.subckt` exports (`dut/`), solver options, stimuli, `.meas` blocks, and Python WCCA engines |
| `tests/` | Test harnesses (`.cir` + `config.yaml`) mirroring `circuits/` |
| `scripts/` | Automation (`export_subckts.py`, `run_all.py`, `build_reports.py`) |
| `results/` | Tracked CSV metrics, SVG/HTML plots, and final PDR/CDR reports (`results/raw/` gitignored) |

## Toolchain Prerequisites

- `kicad-cli` (`>= 9.0`, KiCad `10.0.7` installed locally)
- `ngspice` (`>= 42`, `ngspice-47` CLI installed locally; uses root `.spiceinit`)
- `uv` with Python `>= 3.12`
