# Automation Scripts (`scripts/`)

Planned CLI tools:

- `export_subckts.py` — Exports KiCad DUT schematics via `kicad-cli` into cleaned `.subckt` netlists in `sim/dut/`
- `run_all.py` — Runs unit, integration, and system test harnesses via `ngspice` (`--scope`, `--target`)
- `build_reports.py` — Aggregates `results/metrics/*.csv` and `models/tolerances.yaml` into `results/reports/` and `results/plots/`
