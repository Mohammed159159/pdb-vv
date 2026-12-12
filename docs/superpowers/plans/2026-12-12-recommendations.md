# Recommendations Register Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a concise, evidence-linked recommendations register for actionable failed and flagged PDB V&V findings.

**Architecture:** Add one Markdown register under `results/`, linked to existing reports, requirement/fault IDs, ECO references, and evidence artifacts. Existing reports remain the source of detailed measurements; no simulation or circuit files change.

**Tech Stack:** Markdown, Git; no new dependencies.

**Spec:** `docs/superpowers/specs/2026-12-12-recommendations-design.md`

## Global Constraints

- Work on branch `docs/recommendations`, based on the committed `main` baseline.
- Preserve the pre-existing uncommitted ESR plot edits in the original `main` checkout; do not copy, edit, or overwrite them.
- Modify no circuit, BOM, test, generated report, or plot files.
- Keep recommendations bounded by existing report evidence; label simulation results as such and require appropriate rerun/bench evidence for closure.
- No new SPICE runs or dependencies.

## Review Focus

- Every recommendation links to the correct report section and existing evidence path; validate Markdown relative links.
- No passing requirement is presented as failed; retain the reports' distinction between FAIL, FLAG, and design finding.
- Keep differing reported values distinct (for example Q301 vs. Q303 stress); do not flatten them into one number.
- Treat simulated margins as analysis evidence, not proof of hardware qualification; specify bench checks only where the existing report calls for them.
- Cover the un-ECOed INT04 F501 output-drop and INT05 EOL dry-out peaking without inventing ECO IDs or unsupported component choices.

---

### Task 1: Consolidate and verify the recommendation register

**Files:**
- Move: `results/recommendations.md` → `results/reports/04-recommendations.md`
- Modify: `results/reports/03-hil-bench-bringup-protocol.md` (replace duplicate ECO checklist with canonical pointer)
- Modify: `results/reports/README.md`, `results/README.md`
- Read-only references: `results/reports/01-traceability-wcca-matrix.md`, `results/reports/02-eee-stress-derating-audit.md`, `docs/02-requirements/gaps.md`, `results/metrics/`, `results/plots/`

**Interfaces:**
- Consumes: Existing requirement/fault IDs, ECO IDs/priorities, report sections, and evidence paths.
- Produces: One canonical overview-and-detail recommendations report with linked evidence and closure checks; no duplicate ECO table remains in Report 03.

- [x] Confirm branch `docs/recommendations` and verify no unrelated working changes before editing; only this task's design/plan docs were present.
- [x] Consolidate ECO-01 through ECO-10 plus the additional INT02/INT04/INT05 flagged findings into the quick-overview table and detailed entries; retain priorities and status distinctions from source reports.
- [x] Move the canonical report to `results/reports/04-recommendations.md`, remove the old path, and replace Report 03's ECO checklist with a pointer.
- [x] Update both results indexes and ensure all relative links resolve; verify no duplicate ECO checklist remains in Report 03.
- [x] Review the final diff for accuracy, safety constraints, and no circuit/BOM/test/plot changes or new SPICE runs.
