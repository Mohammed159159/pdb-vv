# Vertical-Slice Implementation Plans

Execution roadmap for implementing the V&V architecture in [V&V Design](../design.md), governed by [Standards Tailoring](../standards.md), [Architecture Breakdown](../01-architecture/breakdown.md), [Requirements](../02-requirements/README.md), and [Master Test Plan](../03-tests/README.md).

---

> [!NOTE]
> **Schematic Sign-Off Status (`GAP-C-04` / `ECO-10` — CLOSED in Rev 2):**
> `ESTOP_ONOFF.kicad_sch` dangling `ON_OFF_BTN` label and all 6 symbol mismatches were fixed in Rev 2 (`2026-12-15`). `PDB_MERGED-erc_safety.rpt` reports **`0 errors, 0 warnings`** (`kicad-cli 9.0.9`), and `PDB_MERGED_BOM_safety.csv` (`273` parts) matches all 7 active schematic sheets 1:1. Stale pre-Rev-2 backup/report clutter in `circuits/PDB_MERGED/` was removed in `v2.1.0`.

---

## Vertical-Slice Roadmap (Ordered by Hardware Destruction Risk)

| Slice | Plan File | Scope & Verification Targets | Status |
| :---: | :--- | :--- | :---: |
| **1** | [slice-01-19v-ovp.md](slice-01-19v-ovp.md) | **Core pipeline + Priority 1 (`19V_RAIL` OVP):** `models/` (`TL431`, `IRF4905`/`IRF9540N`, `BC557`, `MM1Z12`, `SMBJ20A`) $\to$ `u01`, `u02`, partial `u03`/`u04` $\to$ `int01_19v_ovp` (`FLT-01`, `FLT-02`, `FLT-07`, 3-step WCCA) $\to$ `scripts/` $\to$ `results/` | Done |
| **2** | [slice-02-adc-estop-clamps.md](slice-02-adc-estop-clamps.md) | **Priority 2 (`int02_adc_estop_clamps`):** `BAT54S` (`u04`) + `adc_pin_esd.inc` $\to$ `int02` (`FLT-03`, `FLT-04`, `FLT-09`, `ADC_V19` cross-check) | Done |
| **3** | [slice-03-relay-drivers.md](slice-03-relay-drivers.md) | **Priority 3 (`int03_relay_drivers`):** `PN2222A`, `2N7002` (`u03`), `1.5KE15A`, `SMBJ6.0A` (`u04`) $\to$ `int03` (`FLT-06a`, `FLT-07` `F403`) | Done |
| **4** | [slice-04-3v3-ldo-crowbar.md](slice-04-3v3-ldo-crowbar.md) | **Priority 4 (`int04_3v3_ldo_crowbar`):** `AMS1117-3.3` (`u05`), `1N4730A` (`u04`) $\to$ `int04` (ESR stability + `FLT-05` crowbar vs. `F501` PTC) | Done |
| **5** | [slice-05-48v-hotplug-tvs.md](slice-05-48v-hotplug-tvs.md) | **Priority 5 (`int05_48v_hotplug_tvs`):** `SMCJ58A` (`u04`) $\to$ `int05` (`FLT-08a/b` hot-plug & `J107–J110` arm load-dump + `R111` audit) | Done |
| **6** | [slice-06-system-and-hil.md](slice-06-system-and-hil.md) | **Cross-Domain System & Final Deliverables:** `sys01_star_ground_coupling`, `sys02_brownout_sequencing`, `sys03_fault_propagation`, Reports 01–04 (including the [canonical recommendations/ECO register](../../results/reports/04-recommendations.md)) & HIL bench protocol | Done |

**Pipeline & methodology roadmap:** [roadmap.md](roadmap.md) — planned V&V pipeline and reporting improvements (report integrity, traceability, status semantics, simulation credibility, hardware-qualification boundary). These are process items, separate from the electronics ECO register.

---

## Branching, Releases & Hardware Revisions

1. **Slice Branches → `main`:**
   - Implement each vertical slice on a short-lived branch off `main` (e.g., `feat/slice-01-19v-ovp`, `feat/slice-02-adc-estop-clamps`) and merge back into `main` once its unit, integration, and report checks pass.
2. **Release Versioning (`v<HW>.<VV>.<PATCH>`):**
   - After all slices for a hardware revision are merged into `main`, tag the sign-off commit with an annotated SemVer tag:
     - **`v1.0.0`** — Initial full V&V baseline for Hardware Revision 1 (`PDB_MERGED` Rev 1).
     - **`v1.1.0`** — V&V-only update (new test, model fix, or script refinement) on Hardware Revision 1.
     - **`v1.0.1`** — Documentation, report formatting, or minor fix with no electrical/model change.
     - **`v2.0.0`** — Hardware Revision 2 (`273` parts, `ECO-04/05/06/07/10` applied + full V&V re-run).
     - **`v2.1.0`** — V&V audit, status honesty (`SIM_PASS (HIL PENDING)`), pipeline hardening, docs overhaul, and clutter cleanup on Rev 2.
   - Publish a GitHub/Git Release on each tag with exported deliverables (schematic PDF, BOM, Gerbers, WCCA/derating reports, HIL protocol, and Report 04 recommendations/ECO register) attached as release assets.
   - Only create a maintenance branch (`git checkout -b release/v1 v1.0.0`) if an older deployed board requires patches after `main` has moved on to Rev 2.
3. **Parallel Hardware ECOs (`eco/*` Branches):**
   - Hardware engineers can fix and re-test any completed slice immediately on an `eco/*` branch (e.g., `eco/19v-ovp`) by running only that slice's export, simulation, and report scripts.
   - Hold `eco/*` merges until the current revision's baseline (`v1.0.0`) is tagged on `main`, then merge verified `eco/*` branches into `main` for the next hardware release (`v2.0.0`)—avoiding pre-releases.
4. **ECO & Before/After Verification:**
   - Do not duplicate `circuits/PDB_MERGED/` into `_backup` folders for new revisions; edit `circuits/PDB_MERGED/` on `eco/*` → `main` after tagging the prior revision.
   - Apply one ECO per `eco/<short-name>` branch, regenerate the affected reports, and record the ECO ID plus the before→after values in `CHANGELOG.md`. The per-ECO procedure is in [Report 04](../../results/reports/04-recommendations.md#eco-workflow).
   - Hold `eco/*` merges until the current revision baseline is tagged, then merge verified branches for the next hardware release (see §3).
5. **Changelog (`CHANGELOG.md`):**
   - Keep a Keep-a-Changelog-style file at the repository root. Add work under `## [Unreleased]` while a branch is open; at tag time, rename that block to `## [<version>] - YYYY-MM-DD` and start a new `[Unreleased]`.
   - Each entry names the ECO ID (or `Additional …` check), the affected files, and the before→after result. Link the corresponding entry in [Report 04](../../results/reports/04-recommendations.md) instead of duplicating its analysis.
   - Keep entries factual: a simulation delta is not a hardware qualification, and an unverified check stays `CHECK`.
   - Do not rewrite sections for already-published tags; correct them with a new patch entry.
6. <a id="comparing-releases-and-eco-branches"></a>**Comparing Releases and ECO Branches:**
   - Regenerate the reports first so the diff reflects measurement changes, not stale formatting.
   - Using Git:
     ```bash
     # All tags, newest first
     git tag --list --sort=-v:refname

     # Release vs release (metrics and reports only)
     git diff --stat v1.0.0..v2.0.0 -- results/metrics/ results/reports/
     git diff v1.0.0..v2.0.0 -- results/metrics/ results/reports/

     # ECO branch vs the last release
     git diff --stat v1.0.0..eco/19v-ovp -- results/metrics/ results/reports/

     # One file, or word-level for CSV readability
     git diff v1.0.0..eco/19v-ovp -- results/metrics/int01_flt.csv
     git diff --word-diff v1.0.0..eco/19v-ovp -- results/metrics/int01_flt.csv

     # Inspect a file at a tag without checking it out
     git show v1.0.0:results/metrics/int01_flt.csv
     ```
   - `A..B` compares the two trees directly. `A...B` compares from the merge base and is the usual choice when reviewing a branch.
   - `results/raw/` is ignored, so Git diffs cover tracked metrics and reports only; archive raw waveforms with the release assets.
   - Using the GitHub GUI:
     - `/tags` and `/releases` list the tagged points.
     - `/compare/v1.0.0...eco/19v-ovp` opens a branch comparison; `/compare/v1.0.0...v2.0.0` compares releases.
     - Browse a tagged file at `/blob/v1.0.0/results/metrics/int01_flt.csv`.
     - The compare view can filter by path. For large CSVs, download both revisions and use a CSV-aware diff.
   - Link the comparison that closed an ECO from that ECO's entry in Report 04.
7. **Repository Size Hygiene:**
   - Keep `results/raw/` ignored (`.gitignore`). For plots, prefer `.svg` + `.csv` in Git (or `include_plotlyjs="cdn"` for `.html`) and bundle full standalone `.html` / PDF packages as Release assets.
