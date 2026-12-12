# Changelog

All notable hardware, verification, and documentation changes to the PDB V&V repository. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/); versions follow `v<HW>.<VV>.<PATCH>` as defined in [`docs/implementation/README.md`](docs/implementation/README.md).

## [Unreleased]

### Added

- `docs/implementation/roadmap.md` — planned V&V pipeline and reporting improvements.

### Removed

- `docs/superpowers/` planning artifacts.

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
