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

### Task 1: Create and verify the recommendation register

**Files:**
- Create: `results/recommendations.md`
- Read-only references: `results/reports/01-traceability-wcca-matrix.md`, `results/reports/02-eee-stress-derating-audit.md`, `results/reports/03-hil-bench-bringup-protocol.md`, `results/metrics/`, `results/plots/`

**Interfaces:**
- Consumes: Existing requirement/fault IDs, ECO IDs/priorities, report sections, and evidence paths.
- Produces: A review-ready Markdown action register with linked sources and closure checks.

- [x] Confirm branch `docs/recommendations` and verify no unrelated working changes before editing; only this task's design/plan docs were present.
- [x] Draft one row per distinct actionable issue, using existing ECO IDs where present; include the INT04 F501 drop and INT05 dry-out peaking as additional findings.
- [x] For each row, check the cited ID, number, priority, report section, and evidence path against the source reports; do not add unsupported prescriptions.
- [x] Validate that every Markdown file link resolves from `results/recommendations.md` and that no passing case is labeled as a failure.
- [x] Review the final diff and confirm only the planned recommendation artifact (plus this plan/spec process documentation) changed; leave plots and simulation outputs untouched.
