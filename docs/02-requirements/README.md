# 02 — Requirements

Traceable functional, performance/safety, and out-of-SPICE gap requirements for **Larry PDB (`PDB_MERGED`, Rev 2 / `v2.1.0`, 7 active sheets + root, 273 parts)**. Every requirement links directly to a partitioned circuit (`CIR-*`), verification test case (`TC-*`) or inspection gate, and normative standard in [Standards Tailoring](../standards.md). Total tracked IDs: **`49` `REQ-*`** (`23` functional + `26` safety) and **`16` `GAP-*`**.

---

## Documents in This Folder

| Document | Scope | ID Prefix |
| :--- | :--- | :--- |
| [Functional Requirements](functional.md) | Nominal `25 °C` operating specs, scaling ratios, anti-aliasing cutoffs, model qualification gates, and dual-method baselines | `REQ-FUNC-*` |
| [Performance & Safety Requirements](performance-safety.md) | WCCA/EVA/MC envelopes (`0/25/85 °C`), FMEA fault survival (`FLT-01`–`FLT-09`), EEE derating, loop/LC stability, and cross-domain safety | `REQ-SAFE-*` |
| [Out-of-SPICE Safety Gaps](gaps.md) | Section 8 Priority A/B/C open hardware blockers, IPC-2152/2221C layout boundaries, and Section 7 pre-fab/firmware sign-off gates | `GAP-A-*`, `GAP-B-*`, `GAP-C-*`, `GAP-I-*` |

---

## Traceability Convention & Verification Method Key

Consistent IDs allow `scripts/build_reports.py` and `scripts/audit_traceability.py --strict` to audit `100%` bidirectional requirement coverage across every `tests/**/config.yaml`:

- **Requirement IDs:** `REQ-FUNC-<DOMAIN>-<NN>` and `REQ-SAFE-<DOMAIN>-<NN>` where `<DOMAIN>` $\in \{\texttt{UNIT}, \texttt{19V}, \texttt{SENS}, \texttt{12V}, \texttt{5V}, \texttt{3V3}, \texttt{48V}, \texttt{SYS}, \texttt{DER}\}$.
- **Verification Methods:**
  - **`S`** — Automated `ngspice` CLI simulation (`.op`, `.dc`, `.ac`, `.tran`, WCCA, fault injection)
  - **`A`** — Closed-form analytical hand equations, datasheet SOA / $P_{PP}(t_p)$ / $I^2t$ curve checks, IPC-2152/2221C math
  - **`I`** — Schematic, ERC, BOM, netlist, footprint pinout (`Sim.Pins` and physical), and PCB layout inspection
  - **`T`** — Physical Hardware-in-the-Loop (HIL) bench testing ([03-hil-bench-bringup-protocol.md](../../results/reports/03-hil-bench-bringup-protocol.md))
  - **Corrective actions / closure:** Track recommended mitigations and ECO closeout evidence in the canonical [04-recommendations.md](../../results/reports/04-recommendations.md).

---

## Domain Coverage Summary

| Domain | Functional Reqs | Performance & Safety Reqs | Primary Circuit(s) |
| :--- | :---: | :---: | :--- |
| **Unit Model Qualification** | `REQ-FUNC-UNIT-01..05` | — *(nominal qualification only)* | `CIR-U01` – `CIR-U05` |
| **19 V Compute OVP & Input Filter** | `REQ-FUNC-19V-01..04` | `REQ-SAFE-19V-01..06` | `CIR-INT01` |
| **ADC, E-Stop & Telemetry Conditioning** | `REQ-FUNC-SENS-01..06` | `REQ-SAFE-SENS-01..04` | `CIR-INT02` |
| **12 V Servo & 5 V Relay Drivers** | `REQ-FUNC-12V-01..02`, `REQ-FUNC-5V-01..02` | `REQ-SAFE-12V-01..02`, `REQ-SAFE-5V-01..02` | `CIR-INT03` |
| **3.3 V LDO & Crowbar Protection** | `REQ-FUNC-3V3-01..02` | `REQ-SAFE-3V3-01..03` | `CIR-INT04` |
| **48 V Hot-Plug, LC Filter & TVS** | `REQ-FUNC-48V-01..02` | `REQ-SAFE-48V-01..03` | `CIR-INT05` |
| **Cross-Domain System & Global Derating** | — | `REQ-SAFE-SYS-01..03`, `REQ-SAFE-DER-01..03` | `CIR-SYS01`–`CIR-SYS03`, All |

Related documents: [Standards Tailoring](../standards.md) · [Functional Breakdown](../01-architecture/breakdown.md) · [Master Test Plan](../03-tests/README.md).
