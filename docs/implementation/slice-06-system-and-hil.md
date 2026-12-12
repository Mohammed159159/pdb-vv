---
dg-publish: true
---
# Slice 6 — Cross-Domain System Interactions & HIL Deliverables (`CIR-SYS01` – `CIR-SYS03`)

## 1. Objective & Exit Criteria

Verify the three cross-domain system interactions linking Slices 1–5 (`sys01_star_ground_coupling`, `sys02_brownout_sequencing`, `sys03_fault_propagation`), resolve any cross-sheet model pitfalls uncovered when floating subcircuit grounds, and deliver final V&V compliance, derating, recommendations/ECO tracking, and Hardware-in-the-Loop (HIL) bench bring-up documentation.

**Slice 6 is DONE only when:**
1. **`sys01_star_ground_coupling` (`TC-SYS01-GND`, `FLT-06b`):** Couples `int01_19v_ovp.sub` + `int03_relay_drivers.sub` across `NT101` (`5 mΩ + 5 nH` & `20 mΩ + 15 nH`), runs `ΔV_gndpwr ∈ {±0.5, ±1.0} V` (`50 us`, `1 ms`), `60 A` (`10 us`) step, and `GPIO14=3.3 V` ON cross-ground return. Verified zero nuisance OVP trips (`19V_JET = 18.865 V`), zero `Q401` false trigger (`<= 91.6 uA < 100 uA`), and honestly flagged `-1.0 V` bounce false turn-on of `Q201` (`LGRIP_IN = 4.522 V`).
2. **`sys02_brownout_sequencing` (`TC-SYS02-SEQ`, `FLT-06a`):** Couples `int03` + `int02` + `int04` + separate `VDD_ESP` (`ADC_PIN_ESD` + CMOS tracking GPIOs High-Z `< 2.8 V`) across all 6 startup/brownout/E-stop/skew permutations at `0/25/85 °C`. Verified `LGRIP_IN <= 0.0005 V` (`< 0.30 V`) and `I_Q401 <= 0.20 uA` (`< 100 uA`) with `solver=trap` across all 8 runs (`NO_RINGING`), and flagged `2.18 mA` aggregated unpowered-MCU pull-up current during `5 ms` domain skew (`SEQ5`/`SEQ6`).
3. **`sys03_fault_propagation` (`TC-SYS03-PROP`, `FLT-03+04+ADC_V19`):** Couples `int02` + lightly loaded (`10 mA` & `2 mA` sleep) non-sinking `int04` (`AMS1117-3.3`). Proved `D104` `94 V` surge clamps `BUS_VOLTAGE <= 3.498 V` with zero `3.3 V` pumping (`3.298 V`), reproduced unclamped `ESTOP_OK` (`3.954 V`) & `ADC_V19` (`3.945 V`) failures, and proved `BAT54S` ECO clamps hold all pins `<= 3.526 V` and `3.3V <= 3.298 V <= 3.45 V` (`NO_RINGING`).
4. **Cross-Domain Vendor Model Integrity Fixes:** Fixed `TL431.lib` floating-anode bug (`E_E27` `V(11,0)` $\to$ `V(11,6)` when Anode sits on `GNDPWR != 0`) and `BC557B.lib` `85 °C` C-B junction singularity (`VJC=0.1022` $\to$ `0.50`, `TR=1e-9`), logged new SHA-256 checksums in [models/SOURCES.md](../../models/SOURCES.md), and re-verified `u01_tl431` & `u03_bc557_pn2222a_2n7002` PASS.
5. **Final Deliverables:** Populated [03-hil-bench-bringup-protocol.md](../../results/reports/03-hil-bench-bringup-protocol.md), maintained the canonical [04-recommendations.md](../../results/reports/04-recommendations.md), generated system SVG/CDN HTML plots, and finalized [01-traceability-wcca-matrix.md](../../results/reports/01-traceability-wcca-matrix.md) & [02-eee-stress-derating-audit.md](../../results/reports/02-eee-stress-derating-audit.md).

---

## 2. Requirements & Test Cases Covered

| Category | Traceable IDs | Reference |
| :--- | :--- | :--- |
| **System Safety** | `REQ-SAFE-SYS-01`, `REQ-SAFE-SYS-02`, `REQ-SAFE-SYS-03` | [performance-safety.md](../02-requirements/performance-safety.md) |
| **Crosscutting / Faults** | `REQ-SAFE-SENS-01`, `REQ-SAFE-SENS-02`, `REQ-SAFE-SENS-04`, `REQ-SAFE-DER-01`, `REQ-SAFE-DER-03` | [performance-safety.md](../02-requirements/performance-safety.md) |
| **Test Cases** | `TC-SYS01-GND`, `TC-SYS02-SEQ`, `TC-SYS03-PROP` (`FLT-06b`, `FLT-06a`, `FLT-03+04`) | [system.md](../03-tests/system.md) |
