# Out-of-SPICE Safety Gaps & Pre-Power-Up Blockers

Items explicitly **excluded from `ngspice` verification** per [Standards Tailoring](../standards.md) §6.4, sourced from Sections 7 and 8 of [PDB_Safety_Revision_Report.pdf](../../circuits/PDB_MERGED/PDB_Safety_Revision_Report.pdf) and our live schematic/netlist audit. Every gap carries an explicit severity, closure gate, and verification method (`A`, `I`, or `T`) so no out-of-SPICE risk goes untracked.

---

## 1. Priority A — System Safety Blockers (Mandatory Before Arms Move Under Power)

| Gap ID | Severity | Gap / Hazard | Root Cause & Risk | Closure Gate | Method | Required Mitigation / Verification Action | Status |
| :--- | :---: | :--- | :--- | :---: | :---: | :--- | :---: |
| **`GAP-A-01`** | **Cat I** | **E-stop does not cut `48 V` arm power on the PDB** | No `48 V` contactor on the PDB; pressing E-stop removes `ESTOP_LOOP` (dropping `12 V` servos) but arms only stop if arm ESPs issue CAN disable. | Pre-Arm-Motion | `A + T` | Configure `≈ 100 ms` CAN timeout on every motor (Damiao `TIMEOUT = 2000 × 50 µs`; RobStride equivalent) and deliver hardware E-stop signal to arm boards (`GAP-A-02`). Verify bench drop-out latency `< 150 ms`. | Open |
| **`GAP-A-02`** | **Cat I** | **Missing hardware E-stop signal to left/right arm boards** | `J410` and `J411` (`5V_ARM_L` / `5V_ARM_R`) are 2-pin connectors (`GND`, `5V`) with no E-stop sense line to arm controllers. | Pre-Fab / Pre-Arm | `I + T` | Add a 3rd pin (`ESTOP_LOOP` via `2.2k` series R) to `J410`/`J411`; arm boards read it through an optocoupler and immediately disable motor drivers on E-stop open. | Open |
| **`GAP-A-03`** | **Cat I** | **No hardware E-stop reset latch** | Releasing the mushroom E-stop (`J206`) immediately restores `ESTOP_LOOP` to `RM4V` (`J212.1`), risking unexpected restart if firmware lags (`ISO 13849-1`). | Pre-Arm-Motion | `I + T` | Add a `12 V` 2-pole self-holding relay + physical RESET button, **or** enforce mandatory firmware latch (`ESTOP_OK` LOW → drive `GPIO11–13` LOW immediately and require `ON_OFF_BTN` press to re-enable, tested on bench). | Open |
| **`GAP-A-04`** | **Cat II** | **48 V regenerative braking over-voltage** | Rev 2 added `C117–C123` local arm bulk/HF caps (`ECO-07`). In `FLT-08b` (`60 A` release, `5 µH`), peak dropped `107.52 V → 56.19 V ≤ 60.0 V`. Confirm BMS regen acceptance, Damiao `OV_Value ≈ 58 V`, and scope `TP101` / arm rails on hardware. | Pre-Arm-Motion | `A + T` | Verify `56.19 V` SPICE result on bench oscilloscope (`TP101`), confirm BMS accepts regen current, and set Damiao `OV_Value ≈ 58 V`. | Closed in SPICE (HIL Pending) |
| **`GAP-A-05`** | **Cat II** | **13S full charge (`54.6 V`) vs. Damiao `DM-J6216P` `54 V` rating** | Full `4.2 V/cell × 13 = 54.6 V` exceeds nominal `54 V` motor rating by `0.6 V` before any regen transient. | Pre-Power-Up | `A + I` | Confirm absolute maximum input voltage of `DM-J6216P` with Damiao, **or** cap charger at `4.1 V/cell` (`53.3 V`), **or** transition to a 12S pack (`50.4 V` max). | Open |

---

## 2. Priority B — Recommended Hardware Hardening

| Gap ID | Severity | Gap / Hazard | Closure Gate | Method | Required Mitigation / Verification Action | Status |
| :--- | :---: | :--- | :---: | :---: | :--- | :---: |
| **`GAP-B-01`** | **Cat II** | **No hardware watchdog on servo relays (`GPIO11–13`)** | Pre-Fab (Optional Rev B) | `A + T` | A frozen ESP32-S3 with `GPIO11–13` stuck HIGH keeps `12 V` servos powered until E-stop is pressed. Add charge-pump watchdog per relay channel or enable ESP32 hardware task watchdog (`TWDT`). | Open |
| **`GAP-B-02`** | **Cat III** | **Limited ESD / TVS protection on long external harness cables** | Pre-Fab (Optional Rev B) | `I + A` | E-stop (`J206`), ON/OFF button (`J211`), `RM4V` signals (`J212`), and external sensor cables (`J216`, `J306`, `J307`, `J407`) currently have only resistors/RC filters. Add TVS/ESD arrays near connectors if long chassis runs see EMI/ESD trips. | Open |

---

## 3. Priority C — Layout, Copper Sizing & Schematic Finishing

| Gap ID | Severity | Item | Closure Gate | Method | Required Verification Action | Status |
| :--- | :---: | :--- | :---: | :---: | :--- | :---: |
| **`GAP-C-01`** | **Cat II** | **PCB copper ampacity & thermal sizing (`IPC-2152`)** | Pre-Fab | `A + I` | PCB layout not yet started. Size high-current copper pours/busbars using SPICE RMS currents (`63 A` battery `J103`, `32 A`/arm `J101/J102/J107–J110`, `25 A` `12V`, `~10 A` `19V`, copper pour heatsink on `U501` tab); place `TH101` near `U104` and `TH201` near `F206` against hot copper. | Open |
| **`GAP-C-02`** | **Cat II** | **48 V clearance & creepage verification (`IPC-2221C`)** | Pre-Fab | `A + I` | Enforce `IPC-2221C` conductor spacing on `48V_BATTERY` / `48V_ACTUATOR` / `48V_LARM*` / `48V_RARM*` (`54.6 V` DC, `94 V` TVS clamp peak) and preserve strict `GNDA`–`GNDPWR` copper split joined **only** at `NT101`. | Open |
| **`GAP-C-03`** | **Cat IV** | **Missing mechanical mounting holes** | Pre-Fab | `I` | Add `4 × M3` `MountingHole` symbols to schematic and PCB (tie one to `GNDPWR` / chassis per grounding plan). | Open |
| **`GAP-C-04`** | **Cat IV** | **Schematic ERC cleanup & stale `PDB_MERGED` artifact refresh (`ECO-10`)** | Pre-Extraction / Pre-Fab | `I` | **Completed in Rev 2 (`2026-12-15`):** Deleted stray `ON_OFF_BTN` label in `ESTOP_ONOFF.kicad_sch`, updated all 6 mismatched symbols, achieved **`0 errors, 0 warnings`** in `PDB_MERGED-erc_safety.rpt`, and regenerated `PDB_MERGED_BOM_safety.csv` (`273` parts). Confirm final PDF/release match at tagging. | Closed (`ECO-10`) |

---

## 4. Mandatory Pre-Fab Pinout Inspection & Firmware Alignment Gates (`Section 7`)

| Gap ID | Category | Item | Closure Gate | Method | Verification Action | Status |
| :--- | :---: | :--- | :---: | :---: | :--- | :---: |
| **`GAP-I-01`** | **Procurement / PCB** | **SOT-23 `TL431` & TO-92 BJT physical pinouts** | Pre-Soldering | `I + T` | Verify purchased `TL431` SOT-23 matches TI DBZ (`1=K, 2=REF, 3=A`); verify `PN2222A` (`E-B-C`) and `BC557` (`C-B-E`) against physical package datasheets (metal-can `2N2222` / substitutes differ). | Open |
| **`GAP-I-02`** | **Procurement / PCB** | **XT60/XT90 polarity & `IRF4905` stock availability** | Pre-Fab / Order | `I` | Confirm XT60/XT90 footprint pad `1 = (-)` (`GNDPWR`), pad `2 = (+)` on `J101–J103`, `J205`, `J301`, `J405`; verify local stock of `IRF4905` vs. `IRF9540N` (+ small TO-220 heatsink if substituted). | Open |
| **`GAP-I-03`** | **Bench Check** | **`RM4V` off-board relay input polarity** | Pre-Power-Up | `T` | Bench-verify off-board `RM4V` relay trigger inputs (`J212.2–4`) are **active-HIGH** (matching `Q201–Q206` non-inverting driver design). | Open |
| **`GAP-I-04`** | **Firmware** | **Mandatory firmware updates for safety revision** | Pre-Power-Up | `I + T` | Update ESP32-S3 firmware: (1) `GPIO11–13` **HIGH = relay ON** (inverted from original); (2) `12 V` current = `44 mV/A`, zero at `1.667 V`; (3) `GPIO10` (`JET_PWR_OK`) & `GPIO21` (`PD_PWR_OK`) alarm on LOW; (4) `GPIO1/GPIO2` NTCs (`B=3950`, `R25=10k`) warn `~70 °C`, cut servos + `5V_CONTROLLED` at `~85 °C`; (5) `ESTOP_OK` LOW latches `GPIO11–13` LOW until `ON_OFF_BTN` reset. | Open |
| **`GAP-I-05`** | **PCB Inspection** | **`C501`/`C503` capacitor upgrade & `0805` DC-bias note (`ECO-05`)** | Pre-Order / Fab | `I` | **Upgraded in Rev 2 (no longer tantalum!):** `C501` is now **`10 µF 50 V X7R` (`0805`)** (`10.4%` V at `5.2 V`) and `C503` is now **`22 µF 16 V Al-Elec`** (`CP_Radial_D5.0mm_P2.00mm`, `24.4%` V fault / `32.5%` open). Confirm procured `C503` ESR lies inside `[0.1, 5.0] Ω` for `AMS1117` stability and note Class II `X7R` DC-bias/0805 packaging on `C501`. | Closed in Rev 2 (Inspect BOM) |
