# Recommendations Register Design

## Intent
Give the PDB V&V team a concise, traceable action register for reported failed and flagged cases, without replacing the generated reports or changing circuit design.

## Scope
The canonical register is `results/reports/04-recommendations.md`. It consolidates ECO-01 through ECO-10 and additional findings/checks (including C301 FLT-01 exposure, R109 pulse-rating verification, INT02 mux crosstalk, INT04 F501/U501 checks, and INT05 EOL peaking), with a quick-overview table followed by detailed traceability, proposed actions, and closure checks. Remove the duplicate ECO table from Report 03 and replace it with a pointer; update both results indexes. Update architecture, standards, requirements, implementation, and script documentation to identify Report 04 as the action source. Update the report generator's emitted action text and Report 01 summary to link to Report 04, then regenerate Reports 01/02 using report-only functions so plots remain untouched. Do not edit schematics, BOMs, test cases, or plots, and do not run new SPICE simulations.

## Approach
Use one canonical ECO-linked action register. The overview table supports triage; detailed sections remain the source for recommendation rationale and closure evidence. Each entry identifies relevant requirement/fault IDs, report evidence, and limits. Retain the prior ECO priorities, explicitly mark additional findings that lack ECO IDs or assigned priorities, and identify ECO-10 as a non-test cleanup item.

## Alternatives Considered
- Test-by-test narrative: rejected because it repeats detailed report data and weakens alignment with ECO tracking.
- Keep an ECO table in Report 03 and a separate recommendations file: rejected because the same actions could drift between documents.
- One canonical overview plus detailed recommendation register in Report 04: selected because it provides triage and detail without maintaining duplicate action lists.

## Constraints and Open Choices
Keep priorities as previously assigned; do not infer new safety ratings. Preserve distinctions between FAIL, FLAG, and pass-with-flag. Treat simulation as analysis evidence, not hardware qualification. No new SPICE runs or circuit/BOM changes.
