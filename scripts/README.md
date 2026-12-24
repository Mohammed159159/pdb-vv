# Automation Scripts (`scripts/`)

CLI tools driving the reproducible **Larry PDB (`v2.1.0`)** verification pipeline (always run from repository root via `uv run python scripts/...`):

- **`export_subckts.py`** — Exports KiCad integration DUT schematics (`circuits/integration/*`) via `kicad-cli` into sanitized, passive-parameterized `.subckt` netlists in `sim/dut/`.
- **`run_all.py`** — Executes unit, integration, and system test harnesses via `ngspice` (`--scope unit|integration|system|all --target <name>`) with `cwd=REPO_ROOT` and repo-root `.spiceinit`.
- **`build_reports.py`** — Generates SVG/HTML plots and metric-backed Reports `01` & `02` from `results/metrics/*.csv` and `models/tolerances.yaml`. Reports `03` & `04` are curated separately; [Report 04](../results/reports/04-recommendations.md) is the canonical recommendations/ECO register.
- **`audit_traceability.py`** *(added in `v2.1.0`)* — Runs strict bidirectional traceability checks (`REQ-*` ↔ `tests/` ↔ `results/metrics/` ↔ Reports) via `--strict`.

See [docs/ONBOARDING.md](../docs/ONBOARDING.md) and [pipeline-overview.md](../docs/01-architecture/diagrams/pipeline-overview.md) for the full workflow.
