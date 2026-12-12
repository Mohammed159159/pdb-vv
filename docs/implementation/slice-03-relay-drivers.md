---
dg-publish: true
---
# Slice 3 — 12 V Servo & 5 V Switched Relay Drivers (`int03_relay_drivers`)

## 1. Objective & Exit Criteria

Verify the 2-stage active-HIGH 12 V servo relay driver (`Q201` `PN2222A` + `Q204` `BC557`), low-side 5 V switched relay driver (`Q401` `2N7002`), indicator LEDs (`LED201`, `LED401`, `LED402`), 5 V branch PTC selectivity (`F403` `0.75 A` vs `F402` `4 A`), and **ISO 13849-1 fail-safe OFF immunity** under MCU reset/High-Z/rail brownout (**`FLT-06a`**, **`FLT-07`**).

**Slice 3 is DONE only when:**
1. `PN2222A`, `2N7002`, `1.5KE15A`, and `SMBJ6.0A` SPICE models + tolerance wrappers are logged with SHA-256 hashes in [models/SOURCES.md](../../models/SOURCES.md), added to `models/tolerances.yaml`, and pass unit qualification (`TC-U03-QUAL`, `TC-U04-QUAL`).
2. `scripts/export_subckts.py` cleanly exports `circuits/integration/int03_relay_drivers/int03_relay_drivers.kicad_sch` $\to$ `sim/dut/int03_relay_drivers.sub` with zero `GND` symbols and verified `PN2222A` (`E-B-C` $\to$ `C B E`) / `2N7002` (`G-S-D` $\to$ `D G S`) pinouts.
3. `TC-INT03-NOM` passes the $\le 5\%$ Dual-Method Gate across off-board relay input loads `R_relay` $\in \{1\text{k}, 3.3\text{k}, 10\text{k}\}\,\Omega$ (`LGRIP_IN >= 4.2 V` ON, `<= 0.2 V` OFF; `RELAY_IN <= 0.3 V` ON, `<= 10 uA` OFF).
4. `TC-INT03-WCCA` completes OAT $\to$ Option 1 EVA (`0/25/85 °C`) $\to$ screened $2^k$ + 300-run Monte Carlo on `v_lgrip_hi_1k` and `v_relay_in_on_1k`.
5. `TC-INT03-FLT` verifies zero false turn-on or boot glitch (`LGRIP_IN < 0.3 V`, `I_D(Q401) < 10 uA`) across all `FLT-06a` states and selective `F403` fault clearing (`FLT-07`).
6. `scripts/build_reports.py` generates Slice 3 plots (`int03_switching.svg`, `int03_wcca_mc.svg`, `int03_flt06a_boot.svg`) and updates both compliance & derating reports.

---

## 2. Requirements & Test Cases Covered

| Category | Traceable IDs | Reference |
| :--- | :--- | :--- |
| **Functional** | `REQ-FUNC-UNIT-03`, `REQ-FUNC-UNIT-04` *(`1.5KE15A`, `SMBJ6.0A`)*; `REQ-FUNC-12V-01..02`, `REQ-FUNC-5V-01..02` | [functional.md](../02-requirements/functional.md) |
| **Performance & Safety** | `REQ-SAFE-12V-01..02`, `REQ-SAFE-5V-01..02`, `REQ-SAFE-DER-01..03` | [performance-safety.md](../02-requirements/performance-safety.md) |
| **Test Cases** | `TC-U03-QUAL`, `TC-U04-QUAL`, `TC-INT03-NOM`, `TC-INT03-WCCA`, `TC-INT03-FLT` (`FLT-06a`, `FLT-07`) | [unit.md](../03-tests/unit.md), [integration.md](../03-tests/integration.md) |
