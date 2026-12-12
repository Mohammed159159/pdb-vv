# Simulation Library (`sim/`)

Reusable, parameterized SPICE options, exported DUT `.subckt`s, stimuli, measurements, and Python analysis engines.

- `options/` — Solver presets (`default_trap.inc`, `stiff_gear.inc`)
- `dut/` — Auto-generated `.subckt` netlists from `circuits/` (`export_subckts.py`)
- `stimuli/` — Reusable `.inc` stimulus libraries
- `measurements/` — Reusable `.meas` blocks
- `engines/` — Reusable Python WCCA/fault runners (`sensitivity.py`, `eva.py`, `monte_carlo.py`, `faults.py`)
