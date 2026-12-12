# Recommendations Register Design

## Intent
Give the PDB V&V team a concise, traceable action register for reported failed and flagged cases, without replacing the generated reports or changing circuit design.

## Scope
Create only `results/recommendations.md` in this phase. Cover actionable findings from INT01–INT05 and SYS01–SYS02, including the INT04 F501 output-drop and INT05 EOL dry-out peaking findings. Exclude passing checks and the schematic-cleanup-only ECO-10. Do not edit schematics, BOMs, tests, generated reports, or plots, and do not run new SPICE simulations.

## Approach
Use an ECO-linked action register, not test-by-test narrative. Each entry will identify the reported requirement/fault IDs and measured finding, give a bounded recommendation (not a claim that the design has already been corrected), specify a closure check, and link to report sections and evidence files. Use the existing reports as the source of results; distinguish simulation/design findings from hardware qualification that remains to be done. Where a finding has no dedicated ECO ID, label it as an additional finding rather than inventing an ECO.

## Alternatives Considered
- Test-by-test narrative: rejected because it repeats the detailed report tables and can drift from them.
- Reproduce all report data in a new matrix: rejected because it creates another source of truth.
- ECO-linked action register: selected because it is compact and maps recommendations to existing ownership/priority conventions.

## Constraints and Open Choices
Keep priorities as stated in the reports; do not infer new safety ratings. Preserve uncertainty where reports conflict or evidence is simulation-only. Recommendations should require relevant reruns and/or bench confirmation before closure, without asserting a specific implementation beyond what the evidence supports.
