# 04 — Recommendations and ECO Action Register

This is the **single source of truth** for recommendation status, priorities, proposed remediation, and closure checks for the PDB V&V findings. The traceability matrix and derating audit remain the sources for detailed results; the HIL report remains the source for bench procedures and safety restrictions. Report 03 points here instead of duplicating the ECO checklist.

`FAIL`, `FLAG`, and pass-with-flag labels reflect the verification reports. A simulated result is not hardware qualification. Recommendations remain open until the analysis and any specified qualified-board verification are complete and recorded.

**Safety hold:** Do not apply the full `54.6 V` `FLT-01` fault to the as-built `IRF4905` / `0805` clamp stage. Any such verification is limited to an engineering qualification unit, with current-limited supplies and protective shielding, and only after `ECO-01` / `ECO-02` changes are populated and reviewed. Do not connect the Jetson until the measured OVP trip is strictly below `20.00 V`. See [Report 03, §3](03-hil-bench-bringup-protocol.md).

The `HIGH`, `MED`, and `LOW` priorities for ECO-01–ECO-10 are transferred from the former Report 03 ECO checklist; they are not new risk ratings. The additional findings and verification checks have no ECO ID or priority assigned by the reports.

## Quick overview

| Action | Priority | Report status | Finding / trace | Recommended direction | Closure sign-off |
| :--- | :---: | :--- | :--- | :--- | :---: |
| [ECO-01](#eco-01) — OVP pass switches | HIGH | FLAG / FAIL (derating) | `REQ-SAFE-19V-03`, `FLT-01`; `Q301=49.20 V`, `Q303=52.19 V` vs. `44 V` derated limit | Evaluate a suitably rated switch at both positions, including SOA and thermal margin. | [ ] Verified |
| [ECO-02](#eco-02) — Clamp resistors | HIGH | FAIL | `REQ-SAFE-19V-04`, `FLT-01`; fault power exceeds the `0805` derated limit | Re-rate the resistors or redesign the clamp, then recheck sustained fault stress. | [ ] Verified |
| [ECO-03](#eco-03) — Jetson OVP threshold | HIGH | FAIL | `REQ-SAFE-19V-01/02`; EOL trip range `[18.645, 20.955] V` violates both limits | Tighten threshold tolerance / add suitable hysteresis; meet both EOL limits. | [ ] Verified |
| [ECO-04](#eco-04) — E-Stop / ADC input clamps | HIGH | FAIL / FLAG | `REQ-SAFE-SENS-02/04`; GPIO readings exceed `3.60 V` | Add and verify clamps on the named inputs; check rail interaction. | [ ] Verified |
| [ECO-05](#eco-05) — 3.3 V crowbar and capacitors | HIGH | FAIL / FLAG | `REQ-SAFE-3V3-02/03`, `FLT-05`; `D501` overload and tantalum derating flag | Rework crowbar energy handling; verify `C501/C503` voltage ratings and PTC coordination. | [ ] Verified |
| [ECO-06](#eco-06) — 48 V LED resistor | MED | FLAG / FAIL | `REQ-FUNC-48V-01`, `REQ-SAFE-48V-03`; `R111` is above derated power | Re-rate or change `R111`; verify dissipation and indicator function. | [ ] Verified |
| [ECO-07](#eco-07) — Motor-bus release transient | MED | FLAG | `REQ-SAFE-48V-02`, `GAP-A-04`, `FLT-08b`; peak reaches `107.522 V` | Resolve actual driver withstand and motor-bus limit; evaluate lower clamping / energy management. | [ ] Verified |
| [ECO-08](#eco-08) — Ground-bounce immunity | MED | PASS nominal / FLAG fault | `REQ-SAFE-SYS-01`; `-1.0 V` shift falsely activates `Q201` | Preserve `NT101` impedance target or validate a reviewed noise-immunity change. | [ ] Verified |
| [ECO-09](#eco-09) — ESP32 rail sequencing | LOW | PASS relays / FLAG skew | `REQ-SAFE-SYS-02`; injection `2.1820 mA` exceeds `2.0 mA` | Coordinate rails or reduce pull-up injection; retest skew cases. | [ ] Verified |
| [ECO-10](#eco-10) — Schematic / artifact cleanup | LOW | Not a test result | `GAP-C-04`; dangling label, library-symbol mismatches, stale release artifacts | Resolve the gap-register items and regenerate sign-off artifacts before schematic release. | [ ] Verified |
| [Additional — INT01 C301](#additional-int01-c301) | Not assigned | CHECK / unassigned | `FLT-01`; `C301` is `35 V` rated and the audit flags the `54.6 V` fault, but no terminal peak is reported | Measure the `C301` terminal voltage through `FLT-01` and disposition against the rating. | Not assigned |
| [Additional — INT02 FLT-09](#additional-int02-flt-09) | Not assigned | FLAG | `REQ-SAFE-SENS-03`, `FLT-09`; pin reaches `3.9147 V` | Investigate the open-ground / mux path and verify every affected pin. | Not assigned |
| [Additional — INT02 R109](#additional-int02-flt-04-r109) | Not assigned | CHECK (pulse evidence unavailable) | `FLT-04`; current harness does not measure R109 pulse stress | Add traceable waveform and installed-part rating evidence before disposition. | Not assigned |
| [Additional — INT04](#additional-int04) | Not assigned | PASS with FLAG / thermal prerequisite | `REQ-FUNC-3V3-01`; `F501` output is `3.1235 V` at `500 mA`; `U501` thermal path is conditional | Confirm the `500 mA` load requirement; if required, close rail-drop and thermal-path checks without bypassing protection. | Not assigned |
| [Additional — INT05](#additional-int05) | Not assigned | FLAG / FAIL | `REQ-FUNC-48V-02`, `REQ-SAFE-48V-03`; EOL peaking is `3.4678 dB` | Re-evaluate damping across the stated range and EOL corners. | Not assigned |

## Detailed recommendations

### ECO-01

**Re-rate the 19 V OVP pass switches**

**Trace:** `REQ-SAFE-19V-03`, `FLT-01` (**FLAG in the traceability matrix / FAIL in the derating audit**). The raw-backed values are `Q301 = 49.20 V` (`89.5%` of the `55 V` AMR) and `Q303 = 52.19 V` (`94.9%` of AMR), both above the `44 V` derated limit. Evaluate the report's `IRF9540N` (`-100 V`) option with a small TO-220 heatsink (`~1.05–1.4 W` dissipation at `85 °C`), or an equivalent `-100 V`, `RDS(on) <= 30 mΩ` device, at **each** position. Include dissipation, SOA, and thermal path; the alternate-device result reported for `Q301` does not qualify `Q303` by itself. Report 02 also marks `Q302/Q304` as **CHECK** at `Vce=11.88 V`; confirm the updated `FLT-01` case stays below their `36 V` derated limit. This check alone does not call for a transistor substitution.

**Close when:** fault/WCCA analysis shows both devices within derated voltage, SOA, and thermal limits, followed by controlled qualification-board verification. The Report 03 §3 restrictions in the safety hold apply.

**Sources:** [Report 01, Slice 1](01-traceability-wcca-matrix.md) · [Report 02, Slice 1](02-eee-stress-derating-audit.md) · [FLT-01 metrics](../metrics/int01_flt.csv) · [fault plot](../plots/int01_flt01_buck_short.svg).

### ECO-02

**Correct fault power stress in the clamp resistors**

**Trace:** `REQ-SAFE-19V-04`, `FLT-01` (**FAIL**). The audit reports `0.573 W` for `R319/R327` and `0.298 W` for `R320/R328`, above the `0805` derated limit. Candidate directions are at least `1 W` for `R319/R327` and `0.5 W` for `R320/R328`, suitable series pairs, or a clamp redesign. Check both continuous fault power and working voltage; do not treat a nominally higher wattage as sufficient without checking package and layout conditions.

**Close when:** the sustained-fault analysis demonstrates compliance with the chosen resistor/clamp ratings and the change is reviewed before full-voltage hardware fault injection.

**Sources:** [Report 01, Slice 1](01-traceability-wcca-matrix.md) · [Report 02, Slice 1](02-eee-stress-derating-audit.md) · [FLT-01 metrics](../metrics/int01_flt.csv) · [Report 03, §3 safety restrictions](03-hil-bench-bringup-protocol.md).

### ECO-03

**Bring the Jetson OVP threshold inside both EOL limits**

**Trace:** `REQ-SAFE-19V-01/02` (**FAIL**). The Jetson EOL EVA range is `[18.645, 20.955] V`, violating the `>19.0 V` nuisance-trip floor and the `<20.0 V` maximum. Candidate design directions are `0.1%` resistors for `R315–R317`, a `TL431A` (`±0.5%`), or positive-feedback hysteresis targeting about `19.55 V`; treat these as candidates for engineering evaluation, not automatic replacements.

**Close when:** the applicable OAT/EVA/WCCA results satisfy both bounds and a current-limited board ramp confirms a trip **strictly below `20.00 V`** before connecting the Jetson.

**Sources:** [Report 01, Slice 1](01-traceability-wcca-matrix.md) · [Report 03, §2 step 4](03-hil-bench-bringup-protocol.md) · [WCCA plot](../plots/int01_wcca_mc.svg) · [WCCA metrics](../metrics/int01_wcca.csv).

### ECO-04

**Protect the E-Stop and 19 V ADC inputs**

**Trace:** `REQ-SAFE-SENS-02/04`, `REQ-SAFE-SYS-03` (**FAIL / FLAG**). As-built simulations put `ESTOP_OK` at `3.9351 V` and `ADC_V19` at `3.9450 V`, above the `3.60 V` pin limit. Evaluate the `BAT54S` clamp proposal for these two signals, including orientation (`A=GNDA`, `K=3.3V`, `COM=signal`) and interaction with the `3.3 V` rail. The `SYS03` corrected-case pass is not evidence that the as-built board is already protected.

**Close when:** fault-corner pin voltages meet the `3.60 V` limit, the rail remains within its stated limit, and the specified bench checks pass.

**Sources:** [Report 01, Slices 2 and 6](01-traceability-wcca-matrix.md) · [Report 02, Slice 2](02-eee-stress-derating-audit.md) · [INT02 fault metrics](../metrics/int02_flt.csv) · [SYS03 fault plot](../plots/sys03_fault_prop.svg).

### ECO-05

**Make the 3.3 V crowbar and capacitors withstand the fault case**

**Trace:** `REQ-SAFE-3V3-02/03`, `FLT-05` (**FAIL / FLAG**). `D501` is reported at `10.532 W` peak and `4.974 W` in the PTC blind spot, versus its `1 W` rating. The tantalum voltage derating requires `C501/C503` to be rated at least `16 V`. Evaluate a higher-power Zener such as `1N5335B` or an active SCR crowbar, then verify the actual BOM ratings.

For PTC coordination, compare extracted fault `I(t)` / `I²t` against manufacturer time-current and clearing data; a simulated PTC trip alone is not sign-off.

**Close when:** crowbar device energy/thermal limits are satisfied, BOM capacitor ratings are verified, PTC coordination is assessed against manufacturer data, and controlled qualification-board fault testing is complete.

**Sources:** [Report 01, Slice 4](01-traceability-wcca-matrix.md) · [Report 02, Slice 4](02-eee-stress-derating-audit.md) · [INT04 fault metrics](../metrics/int04_flt.csv).

### ECO-06

**Restore `R111` power margin at full-charge voltage**

**Trace:** `REQ-FUNC-48V-01`, `REQ-SAFE-48V-03` (**FLAG / FAIL**). At `54.6 V`, the `22 kΩ` resistor dissipates `0.12606 W`, just above the `0.125 W` derated limit. Evaluate a `27 kΩ` or `33 kΩ` resistor, or a suitably rated `0.5 W` 1206 option. Confirm the selected value still meets the indicator's intended function.

**Close when:** dissipation is within the applicable derated limit at full-charge voltage and the indicator operates as required.

**Sources:** [Report 01, Slice 5](01-traceability-wcca-matrix.md) · [Report 02, Slice 5](02-eee-stress-derating-audit.md) · [nominal metrics](../metrics/int05_nom.csv).

### ECO-07

**Resolve the motor-bus overvoltage during inductive release**

**Trace:** `REQ-SAFE-48V-02`, `GAP-A-04`, `FLT-08b` (**FLAG**). The simulated clamp reaches `107.522 V`, above the stated `60 V` motor-bus limit. Do **not** close this item merely by confirming a `100 V` driver rating: the reported peak is higher than `100 V`. Confirm the actual driver transient/absolute-maximum limits and margin. If the `60 V` limit governs, evaluate lower clamping or local energy management such as a reviewed snubber approach.

**Close when:** the approved motor/driver voltage limit and margin are documented, and the resulting peak and stress meet that limit at both `32 A` and `60 A` cases.

**Sources:** [Report 01, Slice 5](01-traceability-wcca-matrix.md) · [Report 02, Slice 5](02-eee-stress-derating-audit.md) · [FLT-08b metrics](../metrics/int05_flt.csv).

### ECO-08

**Prevent false relay activation from ground bounce**

**Trace:** `REQ-SAFE-SYS-01` (**60 A nominal PASS / `-1.0 V` FLAG**). The simulated `-1.0 V` ground shift falsely turns on `Q201` (`LGRIP_IN = 4.5218 V`). Preserve the `NT101` impedance target (`<=5 mΩ + 5 nH`, corresponding to a reported `60 A` drop of `<=0.33 V`) or assess a reviewed input-noise-immunity change.

**Close when:** the full ground-shift cases show no unintended relay activation and the board measurement of `GNDA`–`GNDPWR` and outputs during the specified actuator step meets the design limit.

**Sources:** [Report 01, Slice 6](01-traceability-wcca-matrix.md) · [Report 02, Slice 6](02-eee-stress-derating-audit.md) · [ground-bounce plot](../plots/sys01_gnd_bounce.svg).

### ECO-09

**Reduce ESP32 pull-up injection during rail sequencing**

**Trace:** `REQ-SAFE-SYS-02` (**relay outputs PASS / skew FLAG**). The aggregate injection is `2.1820 mA`, above the `2.0 mA` limit (about `0.55 mA` per pin). Evaluate shared-rail or `PGOOD` sequencing options.

**Close when:** every specified skew case keeps individual and total injection within limits while retaining the relay OFF-state result.

**Sources:** [Report 01, Slice 6](01-traceability-wcca-matrix.md) · [Report 02, Slice 6](02-eee-stress-derating-audit.md) · [brownout plot](../plots/sys02_brownout_seq.svg).

### ECO-10

**Resolve `GAP-C-04` schematic and artifact cleanup**

**Trace:** `GAP-C-04` (**not a failed electrical test**). Resolve the dangling `ON_OFF_BTN` label, the six mismatched library symbols (`Q201–Q203`, `U301–U302`, `Q401`), and the stale BOM/ERC/safety artifacts identified in the gap register. Regenerate `PDB_MERGED_BOM_safety.csv`, `PDB_Final_BOM.pdf`, `PDB_MERGED-erc_safety.rpt`, and `PDB_Safety_Revision_Report.pdf` so they reflect the current schematic, including `J107–J110`.

**Close when:** the intended schematic cleanup is reviewed, ERC findings are resolved or dispositioned, and the regenerated deliverables match the released schematic.

**Sources:** [GAP-C-04 requirements gap](../../docs/02-requirements/gaps.md) · [ESTOP_ONOFF schematic](../../circuits/PDB_MERGED/ESTOP_ONOFF.kicad_sch).

## Additional findings and verification checks without a dedicated ECO ID

### Additional INT01 C301

**C301 voltage exposure during FLT-01**

**Trace:** The EEE audit lists `C301` as a `470 µF, 35 V` capacitor and notes that the `54.6 V` buck-short condition exceeds its voltage rating, but the report does not include a measured `C301` terminal peak. Treat this as an unresolved exposure check, not as a measured capacitor failure. Add/confirm a node-level `C301` voltage measurement for the applicable `FLT-01` cases. If the peak exceeds the `28 V` derated limit (or the `35 V` absolute rating), review the protection boundary or capacitor rating.

**Close when:** the `C301` peak is recorded for the relevant fault cases and meets the approved derating limit, or the exposure is resolved and documented through design review.

**Source:** [Report 02, Slice 1](02-eee-stress-derating-audit.md).

### Additional INT02 FLT-09

**Open ground and mux crosstalk**

**Trace:** `REQ-SAFE-SENS-03`, `FLT-09` (**FLAG**). With the ACS758 ground leg open, the reported pin reaches `3.9147 V`, above `3.60 V`. Investigate the mux/cross-channel path and protection behavior; do not assume ECO-04's two signal clamps close this separate case.

**Close when:** the open-ground fault is rerun across relevant mux states and all affected pins remain within their limits.

**Sources:** [Report 01, Slice 2](01-traceability-wcca-matrix.md) · [Report 02, Slice 2](02-eee-stress-derating-audit.md) · [INT02 fault metrics](../metrics/int02_flt.csv).

### Additional INT02 FLT-04 R109

**R109 pulse-stress check**

**Trace:** Report 02's generated entry previously marked `R109` **PASS (pulse) / CHECK** with a `FLT-04` pulse-power figure, but the current INT02 harness does not record R109 terminal voltage, current, or pulse duration, and no installed part MPN/pulse-rating source is linked. Treat the prior pulse value and PASS assertion as unverified; keep this item open. The existing harness only records pin voltage and ESD current for `FLT-04`.

**Close when:** the `FLT-04` waveform is matched to the specific resistor's pulse/working-voltage limits and the check is documented as pass or escalated to a design action.

**Source:** [Report 02, Slice 2](02-eee-stress-derating-audit.md).

### Additional INT04

**`F501` output drop and PTC coordination**

**Trace:** `REQ-FUNC-3V3-01` (**PASS with FLAG**). At the specified `500 mA` step, the reported post-`F501` output is `3.1235 V`, below the stated `3.20 V` lower window. The report labels this a flag, not a failed requirement. The reported PTC clearing time is `0.56–4.24 s`. Confirm whether `500 mA` is a required load or only a stress case. If required, review the protection/distribution so the rail meets its limit without bypassing protection and assess clearing with manufacturer data. If it is not required, resolve the requirement/test envelope through the normal review process. Keep the separate `REQ-SAFE-3V3-02` / `FLT-05` crowbar failure under ECO-05.

**U501 thermal path:** Report 02 estimates `0.851 W` dissipation at `5.2 V`, `500 mA`, and `85 °C` and calls for PCB tab copper with thermal resistance `<=29 °C/W`; the prior audit text cited a `~100 mA` PDB draw, but no board load budget is linked here to confirm that figure. If `500 mA` is a required operating/stress point, include that thermal path in the design review and verify it. If it is not required, document the approved load envelope rather than treating the stress case as a board operating requirement.

Report 03 §2 step 1 describes the idle bring-up check only; it does not define a `500 mA` bench procedure. If that load is required, define and approve the applicable hardware test before running it.

**Close when:** the load envelope is approved; if `500 mA` is required, the rail meets its voltage window, PTC coordination is assessed against manufacturer data, and U501 thermal limits are met; otherwise the requirement/test envelope is formally resolved. The separate crowbar fault closes under ECO-05.

**Sources:** [Report 01, Slice 4](01-traceability-wcca-matrix.md) · [Report 02, Slice 4](02-eee-stress-derating-audit.md) · [Report 03, §2 step 1 — idle check only](03-hil-bench-bringup-protocol.md) · [load-step plot](../plots/int04_ldo_load_step.svg).

### Additional INT05

**EOL input-filter peaking**

**Trace:** `REQ-FUNC-48V-02`, `REQ-SAFE-48V-03` (**FLAG / FAIL**). The EOL dry-out case peaks at `3.4678 dB` around `75 kHz`, above the `<3 dB` criterion; the low-ESR case also reports `ζ=0.44`. Review damping across the stated inductance range and EOL capacitor assumptions.

**Close when:** re-analysis meets the peaking/damping criteria across applicable corners, and DC, transient, and thermal effects of any filter change are reviewed before hardware acceptance.

**Sources:** [Report 01, Slice 5](01-traceability-wcca-matrix.md) · [Report 02, Slice 5](02-eee-stress-derating-audit.md) · [impedance plot](../plots/int05_ac_impedance.svg).

## ECO workflow

This register records actions; it does not prescribe how to implement or verify them. Use this sequence for each ECO:

1. **Branch from the tagged baseline.** Create `eco/<short-name>` (for example `eco/19v-ovp`) from `main` after the current baseline tag. Do not mix unrelated ECOs in one branch.
2. **Apply the change.** Update the circuit/model and any affected test configuration. Do not change a test's acceptance limit to make a result pass.
3. **Regenerate the evidence.** Run the affected slice tests and the report builder (report-only functions when plots are unchanged), then confirm the metrics diff is the intended one.
4. **Update this register.** Record the evidence, change the status, and complete the closure check only when the cited evidence exists. Keep unverified items as `CHECK`.
5. **Record the delta.** Add an entry to `CHANGELOG.md` naming the ECO ID, the changed files, and the before→after result.
6. **Compare against the baseline.** Use [Comparing results and reports](#comparing-results-and-reports) below; the same procedure is summarized in [Implementation README, §6](../../docs/implementation/README.md#comparing-releases-and-eco-branches).
7. **Review and merge.** Follow the branch and hold rules in the [Implementation README](../../docs/implementation/README.md). Do not merge an `eco/*` branch before the current baseline is tagged.
8. **Tag the next revision.** Tag only after the ECO's closure evidence is recorded and the release-level comparison has been reviewed.

**Evidence rule:** simulation results and datasheet analysis support a disposition but do not by themselves qualify hardware. An ECO remains open until the closure condition in its entry is satisfied and recorded, and the Report 03 safety hold remains in force until its conditions are met.

### Comparing results and reports

Use the tagged baseline as the reference for every ECO and release review. Regenerate the reports first so the diff reflects measurement changes, not stale formatting.

**Git:**

```bash
# Tags, newest first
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

`A..B` compares the two trees directly; `A...B` compares from the merge base and is the usual choice when reviewing a branch. `results/raw/` is ignored, so these diffs cover tracked metrics and reports only.

**GitHub:**

- `/tags` and `/releases` list the tagged points.
- `/compare/v1.0.0...eco/19v-ovp` opens a branch comparison; `/compare/v1.0.0...v2.0.0` compares releases.
- Browse a tagged file at `/blob/v1.0.0/results/metrics/int01_flt.csv`.
- The compare view can filter by path. For large CSVs, download both revisions and use a CSV-aware diff.

Record the comparison link in the ECO entry when closure is signed off.

**Related:** [Implementation roadmap](../../docs/implementation/roadmap.md) tracks pipeline and reporting improvements; they are not ECOs.
