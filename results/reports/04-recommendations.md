# 04 — Recommendations and ECO Action Register (`PDB_MERGED` Rev 2)

This is the **single source of truth** for recommendation status, priorities, Rev 2 (`2026-12-15`) ECO dispositions, and closure checks for the PDB V&V findings. The traceability matrix ([Report 01](01-traceability-wcca-matrix.md)) and derating audit ([Report 02](02-eee-stress-derating-audit.md)) remain the sources for detailed SPICE results; [Report 03](03-hil-bench-bringup-protocol.md) retains the staged bring-up procedures and safety holds.

`FAIL`, `FLAG`, `PASS (SPICE)`, and `CLOSED IN SPICE` labels reflect the V&V simulations and schematic audit. **A simulated result is not hardware qualification.** Closure checkboxes (`[ ] Verified`) remain open until hardware bring-up / qualified-board verification is executed and recorded.

**Safety hold (Remains in Force for Rev 2):** Do **not** apply the full `54.6 V` `FLT-01` fault to the Rev 2 `IRF4905` (`Q301`, `Q303`) / `0805` (`R319/R320/R327/R328`) / `35 V` capacitor (`C301/C308`) stage. Any `54.6 V` fault test is restricted to an engineering qualification unit with current-limited supplies and protective shielding, and only after `ECO-01`, `ECO-02`, and `C301/C308` (`>= 63 V`) changes are populated and reviewed. Do **not** connect the Jetson Orin Nano until `RV301` is calibrated and measured strictly below `20.00 V` (`<= 19.60 V` recommended). See [Report 03, §3](03-hil-bench-bringup-protocol.md).

The `HIGH`, `MED`, and `LOW` priorities for `ECO-01`–`ECO-10` follow the Rev 1 ECO checklist. The additional findings have no formal ECO ID assigned.

## Quick overview

| Action | Priority | Rev 2 Disposition & Report Status | Rev 1 -> Rev 2 Finding / Trace | Remaining Direction / Gate | Hardware Sign-Off |
| :--- | :---: | :--- | :--- | :--- | :---: |
| [ECO-01](#eco-01) — OVP pass switches | HIGH | **OPEN** (FLAG / FAIL derating) | `Q301`/`Q303` remain `IRF4905` (`55 V`); `FLT-01`: `Q301=49.05 V`, `Q303=51.93 V` vs `44 V` limit (`IRF9540N`: `49.23 V` PASS) | Replace `Q301` & `Q303` with `-100 V` PMOS (`IRF9540N` + heatsink or `RDS(on) <= 30 mΩ`) and qualify thermally. | [ ] Verified |
| [ECO-02](#eco-02) — Clamp resistors | HIGH | **OPEN** (FAIL derating) | `R319/R320/R327/R328` remain `0805`; `FLT-01`: `R319/327 = 0.573 W` (`458%`), `R320/328 = 0.298 W` (`238%`) | Upgrade to pulse/power-rated `>= 1 W` (`4.7k`) and `>= 0.5 W` (`10k`) or series pairs and verify continuous `54.6 V` fault power. | [ ] Verified |
| [ECO-03](#eco-03) — Jetson OVP threshold | HIGH | **PARTIAL** (Improved in Rev 2; Post-Cal WCCA & Trim Corner FAIL) | Split `19V_JET_BUS`/`19V5_PD_BUS`; `D301/308 SMBJ22A` (`19.5 V` PD standoff OK); `0.431/0.451 V` hyst; Post-Cal EVA `[19.185, 20.585] V` (`>= 20 V`), `TrimMax(9k,-2%)=19.415 V` | Tune `RV301 <= 19.60 V` on bench; next spin widen trim (`R315 -> 62k` or `RV301=20k`) and upgrade `U301` to `TL431B` (`±0.4%`). | [ ] Verified |
| [ECO-04](#eco-04) — E-Stop / ADC input clamps | HIGH | **CLOSED IN SPICE** (`PASS`) | Schematic added all 10 `BAT54S` clamps (`D105–D107, D202–D203, D304–D307, D403`); `ESTOP_OK <= 3.531 V`, `ADC_V19 = 3.522 V`, `SYS03 3V3_pk = 3.298 V` (`0 uA` ESD) | Verify `BAT54S` clamp thresholds and pin voltages during staged bring-up. Note `ADC_V19` only monitors `19V_JET_BUS`. | [ ] Verified |
| [ECO-05](#eco-05) — 3.3 V crowbar & capacitors | HIGH | **CLOSED IN SPICE** (`PASS`) | Replaced `D501` w/ active SCR crowbar (`Q501 BT151-600R`, `U502 TL431`, `Q502 BC557`); `C501 -> 50V X7R`, `C503 -> 16V Al-Elec`; `I2t <= 2.61 A2s << 50 A2s`, `0/25/85 °C` latch | Verify `U502` TO-92 pinout (`1=REF, 2=A, 3=K`), `C503` ESR `[0.1, 5.0] Ω`, and `WT-1206-050` clearing datasheet vs `I(t)`. | [ ] Verified |
| [ECO-06](#eco-06) — 48 V LED resistor | MED | **CLOSED IN SPICE** (`PASS`) | `R111` upgraded `22k -> 33k` `1206`; `P_R111` dropped `0.1261 W -> 0.08412 W` (`33.6%` of `0.25 W`, `<= 0.125 W` limit) | Confirm indicator visibility at `42–54.6 V` during bring-up. | [ ] Verified |
| [ECO-07](#eco-07) — Motor-bus release transient | MED | **CLOSED IN SPICE** (`PASS`, `GAP-A-04` resolved) | Added `C117/C118 470uF + C122 4.7uF` (`LARM`) & `C119/C121 + C123` (`RARM`); `FLT-08b 60 A` peak dropped `107.52 V -> 56.188 V <= 60 V` | Confirm XT90-S precharge (`~2.9 mF` total bulk) and scope `48V_LARM/RARM` under actuator release. | [ ] Verified |
| [ECO-08](#eco-08) — Ground-bounce immunity | MED | **OPEN** (PASS `60 A` / FLAG `-1 V`) | Unchanged: `60 A` across `5m+5n` `NT101` (`ΔV=0.3294 V`) passes (`Q401=29.4 uA`); forced `-1.0 V` bounce turns on `Q201` (`4.5218 V`) | Enforce `NT101 <= 5 mΩ + 5 nH` PCB Cu and verify `GNDA–GNDPWR` noise `< 0.30 V` under step load. | [ ] Verified |
| [ECO-09](#eco-09) — ESP32 rail sequencing | LOW | **IMPROVED / OPEN** (PASS Relays / FLAG Skew) | `R_PULL=2.0 kΩ` (`5×10k` I2C) halved `SEQ6` aggregated `I_ESD` (`2.74/2.18 mA -> 1.2900 mA`, `~0.26 mA`/pin `< 1 mA`/pin) | Keep `VDD_ESP` domain sequencing under bring-up review or gate pull-ups from `VDD_ESP`. | [ ] Verified |
| [ECO-10](#eco-10) — Schematic / artifact cleanup | LOW | **CLOSED** (Schematic / BOM / ERC) | `ON_OFF_BTN` dangling label & 6 symbol mismatches fixed; `PDB_MERGED-erc_safety.rpt = 0 errors, 0 warnings`; BOM & Safety Report regenerated | Verify `PDB_MERGED` PDF/CSV exports match released manufacturing pack prior to tagging. | [ ] Verified |
| [Additional — INT01 C301/C308](#additional-int01-c301c308) | Not assigned | **ESCALATED: CONFIRMED FAIL** (`FLT-01`) | Added `V_c301_pk` / `V_c308_pk` probes: input caps sit upstream of `Q301/Q303` and see **`53.285 V` (`D301` intact) to `54.600 V` (open)** vs `35 V` AMR (`156%`) | Upgrade `C301` & `C308` (`470 µF`) to **`>= 63 V`** (`100 V` preferred) before clearing `54.6 V` `FLT-01` safety hold. | Not assigned |
| [Additional — INT02 FLT-09](#additional-int02-flt-09) | Not assigned | **CLOSED IN SPICE** (`PASS`) | New `D105–D107, D203, D305, D307, D403` `BAT54S` clamps clamp all open-ground sensors: `3.9147 V -> 3.4998 V <= 3.60 V` | Covered under `ECO-04` bring-up verification. | Not assigned |
| [Additional — INT02 R109](#additional-int02-flt-04-r109) | Not assigned | **SPICE MEASURED** (`PASS`; check MPN) | Added `V_R109` & `P_R109` probes in `int02`: `FLT-04 94 V` peak = **`91.40 V` (`60.9%` V) & `0.04177 W` (`33.4%` P)** | Confirm installed `R109` `0805` MPN working/pulse voltage rating exceeds `91.4 V` `10 ms` surge. | Not assigned |
| [Additional — INT04](#additional-int04) | Not assigned | **OPEN** (`FLAG F501` / Thermal) | Unchanged: `F501` drops output to `3.1235 V` at `500 mA`; `U501` (`0.851 W`) requires `<= 29 °C/W` Cu pour | Confirm actual 3.3 V load envelope (`<= 300 mA` passes `>= 3.20 V`) and verify `U501` Cu thermal resistance. | Not assigned |
| [Additional — INT05](#additional-int05) | Not assigned | **CLOSED IN SPICE** (`PASS`) | Added `R112 0.22 Ω 7 W + C116 47 µF 100 V` + `C117–C123`; EOL dry-out peaking dropped `3.4678 dB -> -0.0001 dB`; `zeta=0.51` low-ESR (`1.09 dB`) | Confirm `R112` 7 W wirewound surge/mounting and XT90-S precharge behavior in `FLT-08a` bench test. | Not assigned |

---

## Detailed recommendations

### ECO-01

**Re-rate the 19 V OVP pass switches (`Q301`, `Q303`) — STILL OPEN**

**Trace:** `REQ-SAFE-19V-03`, `FLT-01` (**FLAG in Report 01 / FAIL in Report 02**). In Rev 2 (`PDB_MERGED`), both `Q301` (`19V_JET_BUS`) and `Q303` (`19V5_PD_BUS`) remain **`IRF4905`** (`-55 V` AMR). Updated SPICE results measure **`Q301 = 47.74–49.05 V`** (`89.2%` AMR) and **`Q303 = 50.62–51.93 V`** (`94.4%` AMR) during a `54.6 V` buck short, both exceeding the `44.0 V` (`80%`) derated limit and approaching breakdown. The `IRF9540N` (`-100 V`) evaluation variant reaches `47.91–49.23 V` (`49.2%` of `-100 V`, `PASS` on `Vds`, with `0.92 W` steady-state Jetson loss requiring a small TO-220 heatsink at `85 °C` ambient). `Q302/Q304` (`BC557B`) stay safely at `11.92 V` (`26.5%` Vce).

**Close when:** Both `Q301` and `Q303` are upgraded to `-100 V` (`RDS(on) <= 30 mΩ` preferred) devices with verified thermal and SOA margins, `C301/C308` are re-rated (`>= 63 V`), and controlled qualification-board testing clears the Report 03 §3 safety hold.

**Sources:** [Report 01, Slice 1](01-traceability-wcca-matrix.md) · [Report 02, Slice 1](02-eee-stress-derating-audit.md) · [FLT-01 metrics](../metrics/int01_flt.csv) · [fault plot](../plots/int01_flt01_buck_short.svg).

### ECO-02

**Correct fault power stress in the OVP clamp resistors (`R319/R320`, `R327/R328`) — STILL OPEN**

**Trace:** `REQ-SAFE-19V-04`, `FLT-01` (**FAIL**). All four resistors remain `0805` (`0.125 W` rated, `0.0625 W` derated) in Rev 2. Sustained `54.6 V` fault SPICE dissipation measures **`0.544–0.573 W` (`458%`)** on `R319/R327` (`4.7 kΩ`) and **`0.284–0.298 W` (`238%`)** on `R320/R328` (`10 kΩ`).

**Close when:** `R319/R327` (`>= 1 W` pulse/continuous rated) and `R320/R328` (`>= 0.5 W` or series-parallel pairs) are upgraded with verified working-voltage and layout thermal derating before removing the `54.6 V` safety hold.

**Sources:** [Report 01, Slice 1](01-traceability-wcca-matrix.md) · [Report 02, Slice 1](02-eee-stress-derating-audit.md) · [FLT-01 metrics](../metrics/int01_flt.csv).

### ECO-03

**Bring the Jetson OVP threshold inside both EOL limits & cover trim corner — PARTIALLY ADDRESSED**

**Trace:** `REQ-SAFE-19V-01/02`, `REQ-FUNC-19V-02` (**PASS Nominal/Hysteresis / FAIL Post-Cal Max & Trim Corner**). Rev 2 implemented four major improvements:
1. Split `19V_BUS` into isolated `19V_JET_BUS` (`J301`) and `19V5_PD_BUS` (`J304`) inputs; upgraded `D301` and added `D308` as **`SMBJ22A`** (`VRWM = 22 V`), resolving the `19.5 V` PD standoff exposure cleanly (`0.22 µA` leakage). Note: `ADC_V19` (`R307/R308`, `D304`) monitors **`19V_JET_BUS` only**; `19V5_PD_BUS` has digital `PD_PWR_OK` / `LED301` status only.
2. Added `R331/R333` (`2.2 MΩ`) + `R332/R334` (`1 MΩ`) positive feedback hysteresis (`0.431 V` Jet / `0.451 V` PD measured in SPICE) and `C317/C318` (`220 pF` C0G) ref filtering.
3. Added `RV301`/`RV302` (`10 kΩ 3296W`) calibration trimmers and `J305`/`J308` OVP headers (`Mode 1 BYP = 22.49 V` out; `Mode 2 NO_SHUNT = 0.001 V` fail-safe OFF).

**Remaining gaps in Rev 2:**
- Uncalibrated EOL EVA spans `[18.525, 21.295] V` (calibration mandatory before power-on).
- Even *after* trimmer calibration at `19.865 V` (`±0.5%` calibration accuracy + plain `TL431 ±2%` drift + tempco), Jetson post-cal EVA is **`[19.185, 20.585] V` (`FAIL >= 20.0 V`)** (`99.73% MC PI = [19.679, 20.052] V`).
- At `-10%` trimmer tolerance (`9.0 kΩ`) paired with `-2% TL431 Vref`, maximum `RV301` trim reach is only **`19.415 V < 20.0 V`**.

**Close when:** Production/bring-up calibration adjusts `RV301 <= 19.60 V` (eliminating `>= 20.0 V` drift exposure), and the next PCB spin widens `RV301` reach (`R315 -> 62 kΩ` or `RV301 -> 20 kΩ`) and upgrades `U301` to `TL431B` (`±0.4%`).

**Sources:** [Report 01, Slice 1](01-traceability-wcca-matrix.md) · [Report 03, §2 step 4](03-hil-bench-bringup-protocol.md) · [WCCA plot](../plots/int01_wcca_mc.svg) · [WCCA metrics](../metrics/int01_wcca.csv).

### ECO-04

**Protect E-Stop and all external/internal ADC inputs (`BAT54S` clamps) — CLOSED IN SPICE**

**Trace:** `REQ-SAFE-SENS-02/03/04`, `REQ-SAFE-SYS-03` (**PASS**). Rev 2 added all **10 `BAT54S` dual Schottky clamps** (`D105`, `D106`, `D107`, `D202`, `D203`, `D304`, `D305`, `D306`, `D307`, `D403`, wired `1=GNDA, 2=3.3V, 3=signal`) alongside `D104`. Rev 2 SPICE results:
- `FLT-03` (`12V_BUCK` `21–25 V` OV): `ESTOP_OK` dropped from `3.9351 V` (Rev 1 FAIL) to **`3.5160–3.5305 V`** (`0.00 µA` ESD).
- `FLT-01` (`ADC_V19` @ `54.6 V`): dropped from `3.9450 V` (Rev 1 FLAG) to **`3.5216 V`** (`0.00 µA` ESD).
- `FLT-09` (open sensor ground @ `4.5 V` on `ACT_I`, `V19_I`, `V12_I`): dropped from `3.9147 V` to **`3.4998 V`** (`0.00 µA` ESD).
- `CIR-SYS03` combined simultaneous fault (`94 V + 21 V + 54.6 V`) at `2 mA` sleep: `3V3_OUT` peaks at **`3.2979 V` (`<= 3.45 V`)**, all ADC/GPIO pins `<= 3.5195 V`, `I_ESD = 0.0000 mA`.

**Close when:** Staged bring-up confirms clamped pin levels `< 3.60 V` on hardware.

**Sources:** [Report 01, Slices 2 & 6](01-traceability-wcca-matrix.md) · [Report 02, Slice 2](02-eee-stress-derating-audit.md) · [INT02 fault metrics](../metrics/int02_flt.csv) · [SYS03 fault plot](../plots/sys03_fault_prop.svg).

### ECO-05

**Active 3.3 V SCR crowbar and capacitor upgrades — CLOSED IN SPICE**

**Trace:** `REQ-SAFE-3V3-02/03`, `FLT-05` (**PASS**). Rev 2 replaced the `1 W` `1N4730A` Zener (`D501`, `10.53 W` FAIL) with an active SCR crowbar (`Q501 BT151-600R` TO-220, `U502 TL431` TO-92, `Q502 BC557`, `R502 4.7k / R503 10k / R504 470 / R505 10k / R506 100 / R507 1k`) and replaced tantalum capacitors with **`C501 = 10 µF 50 V X7R`** (`10.4%` V) and **`C503 = 22 µF 16 V Al-Elec`** (`24.4%` fault / `32.5%` open). Rev 2 SPICE results:
- Quiescent leakage at `3.3 V`: **`223.3 µA`** (`< 300 µA`); trip threshold: **`3.690 V`**.
- `FLT-05` across `0/25/85 °C` and `F501 = 0.20–0.50 Ω`: `Q501` latches cleanly to **`0.975–1.411 V`**, clearing `F501` (`WT-1206-050`) in `8.0–55.0 ms` with **`I²t = 1.224–2.605 A²s`** (`<= 5.2%` of `50 A²s` BT151 rating).
- Sustained `0.95 × I_trip` blind spot (`0 °C`): dissipates **`1.965 W <= 2 W`** (`TO-220`).

**Close when:** Bring-up inspects `U502` TO-92 pinout (`1=REF, 2=A, 3=K`), confirms `C503` ESR `[0.1, 5.0] Ω`, and hardware checks PTC clearing time vs `WT-1206-050` curves.

**Sources:** [Report 01, Slice 4](01-traceability-wcca-matrix.md) · [Report 02, Slice 4](02-eee-stress-derating-audit.md) · [crowbar plot](../plots/int04_crowbar_fault.svg) · [INT04 fault metrics](../metrics/int04_flt.csv).

### ECO-06

**Restore `R111` 48 V LED power margin — CLOSED IN SPICE**

**Trace:** `REQ-FUNC-48V-01`, `REQ-SAFE-48V-03` (**PASS**). `R111` upgraded `22 kΩ -> 33 kΩ` (`1206`, `0.25 W`). SPICE power at `54.6 V` dropped from `0.12606 W` (FAIL) to **`0.08412 W`** (`33.6%` of `0.25 W`, well below the `0.125 W` 50% derated limit).

**Close when:** Indicator LED brightness verified during Step 5 bring-up (`42–54.6 V`).

### ECO-07

**Resolve 48 V motor-bus inductive release overvoltage (`GAP-A-04`) — CLOSED IN SPICE**

**Trace:** `REQ-SAFE-48V-02`, `GAP-A-04`, `FLT-08b` (**PASS**). Rev 2 added local bulk/HF capacitance downstream of `F101`/`F102` (`C117/C118 470 µF 100 V + C122 4.7 µF 100 V` on `48V_LARM_FUSED`, and `C119/C121 + C123` on `48V_RARM_FUSED`). In Rev 2 SPICE `FLT-08b` (`60 A` arm step across `5 µH` harness), `48V_LARM_FUSED` peak dropped from **`107.522 V` (Rev 1 FLAG) to `56.188 V` (`<= 60.0 V` motor-bus limit)**, with `P_D101 = 0.067–0.073 W`.

**Close when:** XT90-S precharge (`~2.9 mF` total bank) and `FLT-08b` scope capture confirm peak `< 60 V` on hardware.

### ECO-08

**Preserve star-ground bounce immunity (`NT101`) — STILL OPEN**

**Trace:** `REQ-SAFE-SYS-01` (**PASS `60 A` / FLAG `-1.0 V`**). Unchanged in Rev 2: `60 A` arm step across nominal `NT101` (`5 mΩ + 5 nH`) gives `ΔV = 0.3294 V`, `I_Q401 = 29.35 µA` (`PASS`), while forced `-1.0 V` bounce turns `Q201` ON (`LGRIP_IN = 4.5218 V`). Verify `NT101` Cu impedance `<= 5 mΩ + 5 nH` and scope ground noise during actuator integration.

### ECO-09

**Reduce ESP32 pull-up injection during 3.3 V / `VDD_ESP` skew — IMPROVED / STILL OPEN**

**Trace:** `REQ-SAFE-SYS-02` (**PASS Relays / FLAG Skew**). Rev 2 changed the external I2C pull-ups to `5 × 10 kΩ` (`R_PULL = 2.0 kΩ` aggregate vs `1 kΩ`), cutting `SEQ6` aggregated `VDD_ESP` ESD current from `2.1820–2.74 mA` to **`1.2900 mA`** (`~0.26 mA/pin`, satisfying `< 1 mA/pin`). Because `PDB 3.3 V` and `VDD_ESP` still rise independently, keep `GPIO` clamping/sequencing verified in bring-up.

### ECO-10

**Schematic & release artifact cleanup (`GAP-C-04`) — CLOSED IN SCHEMATIC / ARTIFACTS**

**Trace:** `GAP-C-04`. Rev 2 fixed `ON_OFF_BTN` and all 6 symbol mismatches (`PDB_MERGED-erc_safety.rpt`: **`0 errors, 0 warnings`**), and regenerated `PDB_MERGED_BOM_safety.csv`, `PDB_Final_BOM.pdf`, `PDB_Safety_Revision_Report.pdf`. Confirm final match at release tagging.

---

## Additional findings and verification checks without a dedicated ECO ID

### Additional INT01 C301/C308

**CONFIRMED FAIL: `C301` & `C308` (`35 V`) exposed to `53.3–54.6 V` during `FLT-01`**

**Trace:** Added explicit node-level terminal probes (`v_c301_pk`, `v_c308_pk`) in `int01_19v_ovp` per the Rev 1 action. Both `470 µF 35 V` capacitors sit *upstream* of `Q301` and `Q303`, so when the OVP FETs turn OFF during a `54.6 V` buck short, `C301` and `C308` experience **`53.285 V` (`D301/D308 SMBJ22A` intact) to `54.600 V` (`D301/D308` open) — `156%` of `35 V` AMR (`195%` of `28 V` derated limit)**.

**Close when:** `C301` and `C308` are upgraded to `>= 63 V` (`100 V` preferred for `80%` derating at `54.6 V`) or an upstream hard-short clamping/disconnect topology keeps terminal voltage `<= 28 V`.

### Additional INT02 FLT-09

**Open ground and MUX crosstalk — CLOSED IN SPICE**

Closed by the Rev 2 addition of `BAT54S` clamps `D105–D107`, `D203`, `D305`, `D307`, `D403`. SPICE open-ground `4.5 V` sensor faults now clamp cleanly at **`3.4998 V <= 3.60 V`** across all tested channels (`ACT_I`, `V19_I`, `V12_I`, down from `3.9147 V`).

### Additional INT02 FLT-04 R109

**`R109` pulse-stress check — SPICE MEASURED & PASS (Verify Installed MPN)**

Added `v_r109_pk_v` and `p_r109_pk_w` extraction to `int02_adc_estop_clamps`. Under `FLT-04` (`54.6 -> 94 V`, `10 ms` surge), `R109` (`200 kΩ 0805`) sees **`91.40 V` (`60.9%` of `150 V` AMR)** and **`0.04177 W` (`33.4%` of `0.125 W` rated)**. Confirm the installed BOM `0805` MPN working/single-pulse rating meets `>= 91.4 V` for `10 ms` before final sign-off.

### Additional INT04

**`F501` output drop at `500 mA` & `U501` thermal path — STILL OPEN**

Unchanged in Rev 2 (`F501 = WT-1206-050`): `500 mA` step drops `3V3_OUT` to **`3.1235 V < 3.20 V`**; `U501` (`0.851 W` at `5.2 V / 500 mA`) requires `<= 29 °C/W` copper tab thermal path at `85 °C`. Confirm board 3.3 V operating load budget (`<= 300 mA` meets `>= 3.20 V`) and verify PCB copper pour on `U501`.

### Additional INT05

**EOL input-filter peaking — CLOSED IN SPICE**

Rev 2 added RC damper `R112` (`0.22 Ω 7 W` WWR) + `C116` (`47 µF 100 V`) and arm capacitors `C117–C123`. In Rev 2 SPICE (`int05_ac_impedance.svg`), EOL dry-out peaking dropped from **`3.4678 dB` (Rev 1 FAIL) to `-0.0001 dB` (PASS)**, and low-ESR damping ratio improved from `ζ = 0.44` to **`ζ = 0.51` (`1.086 dB < 3 dB`)**.

---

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
git diff --stat v1.0.2..v2.0.0 -- results/metrics/ results/reports/
git diff v1.0.2..v2.0.0 -- results/metrics/ results/reports/

# ECO branch vs the last release
git diff --stat v1.0.2..eco/19v-ovp -- results/metrics/ results/reports/

# One file, or word-level for CSV readability
git diff v1.0.2..eco/19v-ovp -- results/metrics/int01_flt.csv
git diff --word-diff v1.0.2..eco/19v-ovp -- results/metrics/int01_flt.csv

# Inspect a file at a tag without checking it out
git show v1.0.2:results/metrics/int01_flt.csv
```

`A..B` compares the two trees directly; `A...B` compares from the merge base and is the usual choice when reviewing a branch. `results/raw/` is ignored, so these diffs cover tracked metrics and reports only.

**GitHub:**

- `/tags` and `/releases` list the tagged points.
- `/compare/v1.0.2...eco/19v-ovp` opens a branch comparison; `/compare/v1.0.2...v2.0.0` compares releases.
- Browse a tagged file at `/blob/v1.0.2/results/metrics/int01_flt.csv`.
- The compare view can filter by path. For large CSVs, download both revisions and use a CSV-aware diff.

Record the comparison link in the ECO entry when closure is signed off.

**Related:** [Implementation roadmap](../../docs/implementation/roadmap.md) tracks pipeline and reporting improvements; they are not ECOs.
