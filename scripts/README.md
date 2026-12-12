# Automation Scripts (`scripts/`)

Planned CLI tools:

- `export_subckts.py` — Exports KiCad DUT schematics via `kicad-cli` into cleaned `.subckt` netlists in `sim/dut/`
- `run_all.py` — Runs unit, integration, and system test harnesses via `ngspice` (`--scope`, `--target`)
- `build_reports.py` — Generates plots and metric-backed Reports 01/02 from `results/metrics/*.csv` and `models/tolerances.yaml`. It does not generate Reports 03/04; [Report 04](../results/reports/04-recommendations.md) is the curated, canonical recommendations/ECO register.
