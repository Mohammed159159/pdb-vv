---
dg-publish: true
---
# Slice 5 — 48 V Hot-Plug, LC Damping & `SMCJ58A` TVS Clamping (`int05_48v_hotplug_tvs`)

## 1. Objective & Exit Criteria

Verify the 48 V actuator input power entry, XT90-S hot-plug damping (`C103`/`C109` `2×470 µF 100 V` + `4×4.7 µF` + `2×100 nF` MLCC bank), `R111` (`22 kΩ 1206`) steady power derating at full 13S Li-ion voltage (`54.6 V`), Al-Elec dry-out stability (`C×0.3`, `ESR×10`), and `D101–D103` (`SMCJ58A`) surge energy margin during battery hot-plug (**`FLT-08a`**) and arm stall inductive release (**`FLT-08b`**) across the downstream `J107–J110` 32 A fuse loops.

**Slice 5 is DONE only when:**
1. `SMCJ58A` SPICE model + tolerance wrapper is logged with SHA-256 hash in [models/SOURCES.md](../../models/SOURCES.md), added to `models/tolerances.yaml`, and passes unit qualification (`TC-U04-QUAL`: `Ir @ 58 V = 0.580 uA`, `Vbr @ 1 mA = 67.80 V`, `Vc @ 16 A = 88.08 V <= 93.6 V`).
2. `scripts/export_subckts.py` cleanly exports `circuits/integration/int05_48v_hotplug_tvs/int05_48v_hotplug_tvs.kicad_sch` $\to$ `sim/dut/int05_48v_hotplug_tvs.sub` (with `L` passive parameterization for `L101`/`L102` fuse loops).
3. `TC-INT05-NOM` passes the $\le 5\%$ Dual-Method Gate (`P_R111` `0.24%` diff, `I_D101..D103` `0.08%` diff), sweeps AC LC peaking and $|Z_{\text{out}}|$ across `L_har ∈ [100, 500] nH`, `ESR ∈ [20, 150] mΩ`, low-ESR (`20 mΩ`), and Al-Elec dry-out (`C×0.3`, `ESR×10`), honestly flagging `R111` (`0.1261 W > 0.125 W`), `zeta=0.44` low-ESR resonance, and `3.47 dB` dry-out MLCC peaking.
4. `TC-INT05-FLT` verifies `FLT-08a` (`54.6 V` XT90-S hot-plug, `v_48v_pk = 54.60–58.78 V <= 80 V` cap derating) and `FLT-08b` (`60 A` / `32 A` arm release across `500 nH` and `5 uH` lead inductance, confirming `SMCJ58A` `3.06–3.39 kW` within `65%` $P_{PP}(t_p)$ while flagging `v_larm_pk = 104.6–107.5 V > 60 V` motor limit for `GAP-A-04`).
5. `scripts/build_reports.py` generates `int05_ac_impedance.svg`/`.html` and `int05_hotplug_surge.svg`/`.html` and updates both compliance & derating reports.

---

## 2. Requirements & Test Cases Covered

| Category | Traceable IDs | Reference |
| :--- | :--- | :--- |
| **Functional** | `REQ-FUNC-UNIT-04` *(`SMCJ58A`)*; `REQ-FUNC-48V-01..02` | [functional.md](../02-requirements/functional.md) |
| **Performance & Safety** | `REQ-SAFE-48V-01..03`, `REQ-SAFE-DER-01`, `REQ-SAFE-DER-03` | [performance-safety.md](../02-requirements/performance-safety.md) |
| **Test Cases** | `TC-U04-QUAL`, `TC-INT05-NOM`, `TC-INT05-FLT` (`FLT-08a`, `FLT-08b`) | [unit.md](../03-tests/unit.md), [integration.md](../03-tests/integration.md) |

---

## 3. Verified Metrics & Design Findings Summary

- **Nominal & AC Damping (`results/metrics/int05_nom.csv`):**
  - `R111` (`22k 1206`) at `54.6 V`: `0.12606 W` SPICE vs `0.12576 W` analytical (`0.24%` diff) $\to$ **`FAIL_DERATING (> 0.125 W)`** (`50.4%` of `0.25 W`). Upgrade to `27k–33k` or `0.5 W` `1206`.
  - `D101–D103` standoff leakage at `54.6 V`: `0.5464 uA` (`< 5 uA` limit, `0.08%` diff) — **PASS**.
  - Nominal LC filter (`100–500 nH`, `50 mΩ` ESR): peaking `-0.000 dB`, `zeta = 1.09–2.45 > 0.5` — **PASS**.
  - Low-ESR corner (`500 nH`, `20 mΩ` ESR): `2.655 dB` (`< 3.0 dB`), `zeta = 0.44 < 0.5` — **`FLAG_LOW_ZETA`**.
  - Al-Elec dry-out (`C×0.3`, `ESR×10` at `250 nH`): `3.468 dB` MLCC bank peaking — **`FAIL_PEAKING (>= 3.0 dB)`**.
- **Hot-Plug & Inductive Load-Dump (`results/metrics/int05_flt.csv`):**
  - `FLT-08a` (`54.6 V` XT90-S step, `1 us` rise): `v_48v_pk = 54.60–58.78 V <= 80 V` (`100 V` cap 80% limit), `i_inrush_pk = 903.7–1143.1 A` (with `58.78 V` peak on `500 nH / 20 mΩ` low-ESR ring). Confirms zero TVS overstress when XT90-S pre-charge limits step inrush.
  - `FLT-08b` (`60 A` / `32 A` arm release across `500 nH` & `5 uH` lead): `SMCJ58A` `D101` absorbs `3.06–3.39 kW` peak (`0.62–10.75 mJ`) well inside derated `65%` $P_{PP}(t_p)$ (`14.9–19.5 kW` at short sub-10 µs edges), while `v_larm_pk` clamps at **`104.6–107.5 V > 60 V`** motor limit (**`PASS_TVS_FLAG_GAP_A_04`**).
