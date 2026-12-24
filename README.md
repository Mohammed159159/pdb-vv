# Larry PDB — Verification & Validation (`pdb-vv`)

Modular Verification & Validation (V&V) workspace for **`PDB_MERGED` Rev 2 (`v2.1.0`, 273 unique non-power RefDes parts across 7 active schematic sheets + root)**, structured around partitioned KiCad–ngspice testbenches and Worst-Case Circuit Analysis (WCCA).

> **New here?** Start with **[docs/ONBOARDING.md](docs/ONBOARDING.md)** (30-minute student quickstart & status legend) and **[docs/GLOSSARY.md](docs/GLOSSARY.md)**.

## Key Documents

- [Onboarding Quickstart](docs/ONBOARDING.md) · [Glossary](docs/GLOSSARY.md) · [Reference PDF Library (16 PDFs)](docs/resources/README.md)
- [V&V Architecture & Design](docs/design.md) · [Architecture Diagrams](docs/01-architecture/diagrams/README.md)
- [Master Verification Test Plan](docs/03-tests/README.md) · [Documentation Index](docs/README.md)
- [Verification Reports](results/reports/README.md) · [04 — Recommendations and ECO Action Register](results/reports/04-recommendations.md)

## Repository Layout

| Directory | Purpose |
| :--- | :--- |
| `docs/` | Onboarding, glossary, standards tailoring, architecture/diagrams, requirements, test specs, vertical-slice plans, and 16 reference PDFs |
| `models/` | Vendor SPICE `.lib`/`.subckt` files, provenance (`SOURCES.md`), wrappers, and `tolerances.yaml` |
| `circuits/` | Reference Rev 2 `PDB_MERGED/` project (`0` ERC errors/warnings) and DUT-only KiCad schematics (`integration/`, plus `.gitkeep` placeholders in `unit/`/`system/`) |
| `sim/` | Reusable `.subckt` exports (`dut/`), solver options, stimuli, `.meas` blocks, and Python WCCA engines |
| `tests/` | Test harnesses (`run.py`, `.cir`, `config.yaml`) mirroring `circuits/`, plus `tests/pipeline/` checks (`v2.1.0`) |
| `scripts/` | Automation CLI (`export_subckts.py`, `run_all.py`, `build_reports.py`, `audit_traceability.py`) |
| `results/` | Tracked metrics, plots, and Reports `01–04`; Report 04 is the canonical recommendations/ECO register (`results/raw/` gitignored) |

## Quickstart Commands

```powershell
uv run python scripts/export_subckts.py
uv run python scripts/run_all.py --scope all
uv run python scripts/build_reports.py
uv run python scripts/audit_traceability.py --strict
uv run pytest tests/pipeline/
```

## Toolchain Prerequisites

- `kicad-cli` (`>= 9.0`; `9.0.9` generated `PDB_MERGED-erc_safety.rpt`, `10.0.7` installed locally)
- `ngspice` (`>= 42`; `ngspice-47` CLI installed locally; uses root `.spiceinit`)
- `uv` with Python `>= 3.12`
