# Changelog

All notable hardware, verification, and documentation changes to the PDB V&V repository. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/); versions follow `v<HW>.<VV>.<PATCH>` as defined in [`docs/implementation/README.md`](docs/implementation/README.md).

## [Unreleased]

_No unreleased changes._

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
