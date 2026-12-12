# Circuits

Reference `PDB_MERGED/` schematic and partitioned Device Under Test (DUT) KiCad schematics.

## DUT Boundary Rule

- `circuits/` holds **DUT-only** schematics (zero test voltage sources, zero `.control` blocks, and no global `GND` power symbols).
- Use plain net labels (`GNDA`, `GNDPWR`) inside `circuits/` so `scripts/export_subckts.py` can wrap each schematic into a clean `.subckt` in `sim/dut/`.

## Scopes

- [Unit DUTs](unit/README.md) (`u01`–`u05`)
- [Integration DUTs](integration/README.md) (`int01`–`int05`)
- [System DUTs](system/README.md) (`sys01`–`sys03`)
- `PDB_MERGED/` — Source 8-sheet KiCad schematic project
