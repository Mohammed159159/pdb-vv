---
dg-publish: true
---
# Slice 2 — ADC, Logic & E-Stop Clamps (`int02_adc_estop_clamps`)

## 1. Objective & Exit Criteria

Verify all analog/digital telemetry dividers (`48 V`, `19 V`, `12 V`, `5 V`, `ACS758`, `ACS712`, `TH101/TH201` NTCs, `ESTOP_OK`, `ON_OFF_BTN`), external clamping (`D104` `BAT54S`), `R111` 1206 steady-state power derating, and MCU/ADC pin safety under single-point fault injection (**`FLT-03`**, **`FLT-04`**, **`FLT-09`**, **`ADC_V19`**) with every sense output terminated into `ADC_PIN_ESD`.

**Slice 2 is DONE only when:**
1. `BAT54S` (`D104`) and `NTC_10K_B3950` (`TH101`) are logged with SHA-256 hashes in [models/SOURCES.md](../../models/SOURCES.md), added to `models/tolerances.yaml`, wrapped for tolerance injection, and pass `BAT54S` qualification in `TC-U04-QUAL` (`u04_tvs_zeners`).
2. `scripts/export_subckts.py` cleanly exports `circuits/integration/int02_adc_estop_clamps/int02_adc_estop_clamps.kicad_sch` $\to$ `sim/dut/int02_adc_estop_clamps.sub` with zero `GND` symbols and letter-prefixed SPICE ports.
3. `TC-INT02-NOM` passes the Dual-Method Gate ($\le 2\%$ DC gain, $\le 5\%$ AC $-3\text{ dB}$ cutoffs vs. analytical equations) and flags `R111` (`22k 1206`) steady-state dissipation at `54.6 V`.
4. `TC-INT02-WCCA` completes OAT $\to$ Option 1 EVA (`0/25/85 °C`) $\to$ screened $2^k$ + 300-run Monte Carlo on `BUS_VOLTAGE`, `ESTOP_OK`, and `ADC_V19`.
5. `TC-INT02-FLT` verifies `FLT-04` (`94 V` surge into `D104`), `FLT-03` (`21 V`/`25 V` `ESTOP_OK` unclamped failure + `BAT54S` remediation proof), `FLT-09` (`ACS758` open ground leg), and `ADC_V19` (`54.6 V` buck-short cross-check).
6. `scripts/build_reports.py` generates Slice 2 metrics, plots (`int02_bode_filters.svg`, `int02_wcca_mc.svg`, `int02_flt_clamps.svg`), and updates both traceability & derating reports.

---

## 2. Requirements & Test Cases Covered

| Category | Traceable IDs | Reference |
| :--- | :--- | :--- |
| **Functional** | `REQ-FUNC-UNIT-04` *(`BAT54S`)*; `REQ-FUNC-SENS-01..06` | [functional.md](../02-requirements/functional.md) |
| **Performance & Safety** | `REQ-SAFE-SENS-01..04`, `REQ-SAFE-DER-01`, `REQ-SAFE-DER-03` | [performance-safety.md](../02-requirements/performance-safety.md) |
| **Test Cases** | `TC-U04-QUAL` *(`BAT54S`)*, `TC-INT02-NOM`, `TC-INT02-WCCA`, `TC-INT02-FLT` (`FLT-03`, `FLT-04`, `FLT-09`, `ADC_V19`) | [unit.md](../03-tests/unit.md), [integration.md](../03-tests/integration.md) |
