# Roadmap

## Scope

This roadmap tracks planned improvements to the verification and validation (V&V) pipeline and reporting infrastructure. It does not track electronics design changes; those live in `results/reports/04-recommendations.md` (ECO-01..ECO-10 and additional checks).

Electronics recommendations are intentionally kept out of this document so that pipeline scope does not get confused with circuit fix scope.

## Planned: V&V methodology and evidence-integrity review

**Status:** Planned  
**Gate:** before any "V&V complete" claim for Hardware Revision 1, and before Hardware Revision 2 baseline

Items identified during the `v1.0.1` documentation work:

1. **Report pipeline integrity**
   - Add schema validation for `results/metrics/*.csv` so missing keys fail loudly instead of silently printing `?` or `0`.
   - Make report composition idempotent and per-slice safe so `append_sliceN_reports()` cannot duplicate sections if re-run.
   - Wire ratings and derating limits from `models/tolerances.yaml` instead of hardcoding them in report rows.

2. **Traceability coverage**
   - Bidirectional audit: requirement ↔ test ↔ metric ↔ report row ↔ ECO.
   - Catch orphans (requirement without test, test without metric, metric without report row, report finding without action).

3. **Method consistency**
   - One documented rule set for steady-state vs fault vs pulse derating (the R109 case exposed that this rule is currently implicit).
   - Defined status semantics (`PASS` / `FAIL` / `FLAG` / `CHECK`) and evidence provenance per reported item.

4. **Simulation credibility**
   - Record model provenance, tolerance assumptions, corner coverage, timestep/convergence sensitivity, and run-to-run repeatability.
   - Keep simulation and hardware-qualification evidence classes separated; do not treat a simulation result as hardware qualification.

5. **Hardware qualification boundary**
   - Explicitly state what remains unqualified by simulation (for example: C301 terminal peak under FLT-01, R109 pulse rating, U501 thermal path with load envelope).
   - Scope what the HIL campaign must cover before the safety hold can be fully released.

## Release policy (per `docs/implementation/README.md`)

- `v1.0.0`: initial V&V baseline, tagged.
- `v1.0.1`: documentation and reporting patch only — consolidated recommendations into Report 04; no electrical change.
- `v1.1.0`: pipeline improvements above, plus new tests or model/script refinements; regenerated reports remain measurements-sourced.

## Related

- `docs/implementation/README.md` — branching, release versioning, and ECO policy.
- `results/reports/04-recommendations.md` — canonical electronics recommendations/ECO register.
- `scripts/build_reports.py` — report generator; report-only functions regenerate Markdown without plot generation.
