---
dg-publish: true
---
# Vertical-Slice Implementation Plans

Execution roadmap for implementing the V&V architecture in [V&V Design](../design.md), governed by [Standards Tailoring](../standards.md), [Architecture Breakdown](../01-architecture/breakdown.md), [Requirements](../02-requirements/README.md), and [Master Test Plan](../03-tests/README.md).

---

> [!NOTE]
> **Pre-Extraction Schematic Sign-Off Note (`GAP-C-04`):**
> Refresh or regenerate the stale BOM/ERC/report artifacts in `circuits/PDB_MERGED/` (`PDB_MERGED_BOM_safety.csv`, `PDB_Final_BOM.pdf`, `PDB_MERGED-erc_safety.rpt`, and `PDB_Safety_Revision_Report.pdf` — which predate the `MOTOR_RAIL.kicad_sch` `J107–J110` M5 fuse-terminal update) — and optionally remove the stray dangling `ON_OFF_BTN` global label in `ESTOP_ONOFF.kicad_sch` (flagged as `1` ERC error in KiCad 10.0.7) — if schematic sign-off is desired before extraction.

---

## Vertical-Slice Roadmap (Ordered by Hardware Destruction Risk)

| Slice | Plan File | Scope & Verification Targets | Status |
| :---: | :--- | :--- | :---: |
| **1** | [slice-01-19v-ovp.md](slice-01-19v-ovp.md) | **Core pipeline + Priority 1 (`19V_RAIL` OVP):** `models/` (`TL431`, `IRF4905`/`IRF9540N`, `BC557`, `MM1Z12`, `SMBJ20A`) $\to$ `u01`, `u02`, partial `u03`/`u04` $\to$ `int01_19v_ovp` (`FLT-01`, `FLT-02`, `FLT-07`, 3-step WCCA) $\to$ `scripts/` $\to$ `results/` | Ready |
| **2** | `slice-02-adc-estop-clamps.md` *(planned)* | **Priority 2 (`int02_adc_estop_clamps`):** `BAT54S` (`u04`) + `adc_pin_esd.inc` $\to$ `int02` (`FLT-03`, `FLT-04`, `FLT-09`, `ADC_V19` cross-check) | Planned |
| **3** | `slice-03-relay-drivers.md` *(planned)* | **Priority 3 (`int03_relay_drivers`):** `PN2222A`, `2N7002` (`u03`), `1.5KE15A`, `SMBJ6.0A` (`u04`) $\to$ `int03` (`FLT-06a`, `FLT-07` `F403`) | Planned |
| **4** | `slice-04-3v3-ldo-crowbar.md` *(planned)* | **Priority 4 (`int04_3v3_ldo_crowbar`):** `AMS1117-3.3` (`u05`), `1N4730A` (`u04`) $\to$ `int04` (ESR stability + `FLT-05` crowbar vs. `F501` PTC) | Planned |
| **5** | `slice-05-48v-hotplug-tvs.md` *(planned)* | **Priority 5 (`int05_48v_hotplug_tvs`):** `SMCJ58A` (`u04`) $\to$ `int05` (`FLT-08a/b` hot-plug & `J107–J110` arm load-dump + `R111` audit) | Planned |
| **6** | `slice-06-system-and-hil.md` *(planned)* | **Cross-Domain System & Final Deliverables:** `sys01_star_ground_coupling`, `sys02_brownout_sequencing`, `sys03_fault_propagation`, complete PDR/CDR reports & HIL bench protocol | Planned |
