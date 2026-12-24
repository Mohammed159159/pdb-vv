# Roadmap

## Scope

This roadmap tracks planned improvements to the verification and validation (V&V) pipeline and reporting infrastructure. It does not track electronics design changes; those live in `results/reports/04-recommendations.md` (ECO-01..ECO-10 and additional checks).

Electronics recommendations are intentionally kept out of this document so that pipeline scope does not get confused with circuit fix scope.

## `v2.1.0` V&V Methodology & Evidence-Integrity Upgrade

**Status:** In Progress / Completed (Pipeline & Docs in `v2.1.0`; Hardware HIL & Rev 3 ECOs remain open)  
**Gate:** completed before any Rev 3 hardware baseline or "V&V complete" claim

Items from the `v1.0.1` audit — updated honestly for **`v2.1.0`**:

1. **Report pipeline integrity**
   - [x] **Done (`v2.1.0`):** Add schema validation & strict checks for `results/metrics/*.csv` so missing keys fail loudly instead of silently printing `?` or `0`.
   - [x] **Done (`v2.1.0`):** Make report composition idempotent and metrics-sourced.
   - [x] **Done (`v2.1.0`):** Wire ratings and derating limits from `models/tolerances.yaml` (incl. `thyristor_scr` for `Q501`).

2. **Traceability coverage**
   - [x] **Done (`v2.1.0`):** Add strict bidirectional audit script (`scripts/audit_traceability.py --strict`) and pipeline tests (`tests/pipeline/`).
   - [x] **Done (`v2.1.0`):** Uncollapse `Verifies:` ranges in `docs/03-tests/integration.md` so every `REQ-*` ID appears explicitly.

3. **Method consistency**
   - [x] **Done (`v2.1.0`):** Document steady-state vs. fault-duration vs. pulse derating rules and canonical status semantics (`PASS`, `SIM_PASS (HIL PENDING)`, `FLAG`, `FAIL`, `OPEN`) in [docs/standards.md](../standards.md).

4. **Documentation & repository hygiene (`v2.1.0`)**
   - [x] **Done (`v2.1.0`):** Add [ONBOARDING.md](../ONBOARDING.md), [GLOSSARY.md](../GLOSSARY.md), [resources/README.md](../resources/README.md), and Mermaid diagrams in `docs/01-architecture/diagrams/`.
   - [x] **Done (`v2.1.0`):** Strip legacy Digital Garden YAML frontmatter from all `docs/**/*.md` files (`0` remaining) and clean stale ERC/lock/backup clutter from `circuits/PDB_MERGED/`.

5. **Remaining open items (Hardware / Rev 3 ECOs — NOT closed by `v2.1.0`):**
   - [ ] **Open:** Complete physical HIL bench bring-up ([Report 03](../../results/reports/03-hil-bench-bringup-protocol.md)) to promote `SIM_PASS (HIL PENDING)` requirements to hardware-verified `PASS`.
   - [ ] **Open:** Execute remaining Rev 2 electronics ECOs tracked in [Report 04](../../results/reports/04-recommendations.md) (`ECO-01` `IRF4905`, `ECO-02` `0805` clamp R, `ECO-03` `RV301` trim/TL431B, `C301`/`C308` `>= 63 V`, `ECO-08` `NT101`, `ECO-09` `VDD_ESP` skew, `R112` surge rating, `U501` Cu thermal path).
   - [ ] **Open:** Close Priority A out-of-SPICE safety blockers (`GAP-A-01`, `GAP-A-02`, `GAP-A-03`, `GAP-A-05`, and HIL confirmation of `GAP-A-04`).

## Release policy (per `docs/implementation/README.md`)

- `v1.0.0`: initial V&V baseline, tagged.
- `v1.0.1`: documentation and reporting patch only — consolidated recommendations into Report 04; no electrical change.
- `v1.1.0`: pipeline improvements above, plus new tests or model/script refinements; regenerated reports remain measurements-sourced.

## Related

- `docs/implementation/README.md` — branching, release versioning, and ECO policy.
- `results/reports/04-recommendations.md` — canonical electronics recommendations/ECO register.
- `scripts/build_reports.py` — report generator; report-only functions regenerate Markdown without plot generation.
