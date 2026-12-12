---
dg-publish: true
---
# Slice 4 — 3.3 V LDO Stability & 5 V Crowbar (`int04_3v3_ldo_crowbar`)

## 1. Objective & Exit Criteria

Verify `U501` (`AMS1117-3.3`) regulation, non-sinking reverse-feed immunity, and tantalum ESR stability (`0.05–5.0 Ω`) across `0/25/85 °C`, plus `FLT-05` 5 V crowbar survival of `D501` (`1N4730A`, `3.9 V 1 W`) vs `F501` (`0.5 A` hold PTC) time-to-trip, cross-domain GPIO pull-up injection (`R104/105`, `R130`, `R237`, `R215`), and `50%` tantalum capacitor voltage derating (`C501`/`C503`).

**Slice 4 is DONE only when:**
1. `AMS1117-3.3` and `1N4730A` SPICE models + tolerance wrappers (`ldo_tol.sub`, `zener_tol.sub`) are logged with SHA-256 hashes in [models/SOURCES.md](../../models/SOURCES.md), added to `models/tolerances.yaml`, and pass unit qualification (`TC-U05-QUAL`, `TC-U04-QUAL`).
2. `scripts/export_subckts.py` cleanly exports `circuits/integration/int04_3v3_ldo_crowbar/int04_3v3_ldo_crowbar.kicad_sch` $\to$ `sim/dut/int04_3v3_ldo_crowbar.sub` matching `3V3_RAIL.kicad_sch` + aggregated GPIO pull-ups (`R_PULL = 1.175 kΩ`).
3. `TC-INT04-NOM` passes the $\le 5\%$ Dual-Method Gate (`V3V3_OUT = 3.2635 V` @ `100 mA` `0.04%` diff, `I_D501 = 27.21 uA < 100 uA`, `P_U501 = 0.8505 W` @ `500 mA`, `I_LED501 = 1.361 mA`), passes `10 mA <-> 500 mA` load step with `NO_RINGING`, and proves Middlebrook loop stability ($\phi_m = 47.3^\circ\text{–}70.7^\circ \ge 45^\circ$, $\text{GM} \ge 14.0\text{ dB} \ge 6\text{ dB}$) inside the `0.1–5.0 Ω` tantalum band across `0/25/85 °C` (while confirming `0.05 Ω` ceramic corner drops to `30.54°`).
4. `TC-INT04-FLT` (`FLT-05`) quantifies `D501` `1 W` thermal overload (`6.43–10.53 W` during `0.56–4.24 s` clearing and `4.97 W` continuous at `0.95*Itrip(0°C)`), documents latent `D501`-open `ADS1115` destruction (`5.198 V`), verifies GPIO pull-up injection `< 0.27 mA` (`<< 5 mA`), and audits `C501`/`C503` tantalum `50%` voltage derating (`16 V` required).
5. `scripts/build_reports.py` generates `int04_ldo_load_step.svg`/`.html` and `int04_esr_stability.svg`/`.html` and updates both compliance & derating reports.

---

## 2. Requirements & Test Cases Covered

| Category | Traceable IDs | Reference |
| :--- | :--- | :--- |
| **Functional** | `REQ-FUNC-UNIT-04` *(`1N4730A`)*, `REQ-FUNC-UNIT-05` *(`AMS1117-3.3`)*; `REQ-FUNC-3V3-01..02` | [functional.md](../02-requirements/functional.md) |
| **Performance & Safety** | `REQ-SAFE-3V3-01..03`, `REQ-SAFE-DER-01..03` | [performance-safety.md](../02-requirements/performance-safety.md) |
| **Test Cases** | `TC-U04-QUAL`, `TC-U05-QUAL`, `TC-INT04-NOM`, `TC-INT04-FLT` (`FLT-05`) | [unit.md](../03-tests/unit.md), [integration.md](../03-tests/integration.md) |

---

## 3. Verified Metrics & Design Findings Summary

- **Nominal & Load Step (`results/metrics/int04_nom.csv`, `int04_esr_bode.csv`):**
  - `V_LDO_OUT` stays tightly regulated at `3.299 V` (`[3.268, 3.320] V` during `10 mA <-> 500 mA` `5 us` step, `NO_RINGING`), while downstream `3V3_OUT` drops to `3.124 V` at `500 mA` due to `F501 = 0.35 Ω` PTC cold resistance (**`FLAG_PTC_DROP`** — acceptable at typical `~50–150 mA` load `3.264 V`, upgrade PTC to `0.75–1.1 A` if `500 mA` sustained is required).
  - Middlebrook loop stability inside `0.1–5.0 Ω` tantalum band across `0/25/85 °C`: `PM = 47.29°–70.67° >= 45°`, `GM = 14.03–46.04 dB >= 6 dB` — **PASS** (`0.05 Ω` ceramic drops to `30.54°`).
- **5 V Crowbar & Derating (`results/metrics/int04_flt.csv`):**
  - `FLT-05` (`5.0–5.2 V` LDO short through `F501 = 0.20–0.50 Ω`): `D501` (`1N4730A`, `1 W`) dissipates **`6.43–10.53 W`** (`4.86–28.36 J` until `F501` trips) and **`4.97 W` indefinitely** at `0.95*Itrip(0°C) = 1.09 A` — **`FAIL_D501_THERMAL`**; upgrade `D501` to a `5 W` Zener (`1N5335B`) or active SCR crowbar.
  - Latent open `D501` exposes `ADS1115` to **`5.198 V > 3.6 V`** (`FAIL_DESTRUCTIVE_ADS1115`), while ESP32 pull-up injection stays `< 0.27 mA/pin` (`<< 5 mA`).
  - `C501` (`5 V` input) & `C503` (`3.3 V` output, `5.2 V` `FLT-05`) require **`>= 16 V`** rated tantalum to satisfy `<= 50%` voltage derating (`10 V` rated reaches `52.0%`).
