# 03 — Hardware-in-the-Loop (HIL) & Safe Bench Bring-Up Protocol (`PDB_MERGED` Rev 2)

Pre-power inspection and staged, current-limited power-up sequence for **Larry Power Distribution Board (`PDB_MERGED`, Rev 2 / `v2.1.0`, 273 BOM parts)**, synthesized directly from verified SPICE Slices 1–6 (`CIR-INT01`–`CIR-INT05`, `CIR-SYS01`–`CIR-SYS03`).

> [!TIP] Safety & Measurement Note (First-Time Bring-Up)
> Always start with a **bench power supply set to a hard current limit** — never connect a Li-ion battery pack first. Keep one hand clear when probing live `48 V` nodes, use a differential or isolated oscilloscope probe (`tip-and-barrel` ground spring for fast transients), and record every measured value before moving to the next step.

---

## 1. Pre-Power Dead-Board Checks (Mandatory Before Any Supply)

1. **Solder & Pinout / Polarity Inspection:**
   - Verify **`TL431` SOT-23** (`U301`, `U302`: `1=K, 2=REF, 3=A`) vs. **`TL431` TO-92** (`U502` on 3.3 V crowbar: **`1=REF, 2=A, 3=K`** — distinct package pinout!).
   - Verify **`Q501` (`BT151-600R` TO-220 SCR: `1=K, 2=A, 3=G`)**, `PN2222A` (`E-B-C`), `BC557` (`Q302, Q304, Q204–Q206, Q502`: `C-B-E`), `2N7002` (`G-S-D`), and the **11 `BAT54S` dual Schottky clamps** (`D104–D107, D202–D203, D304–D307, D403`: `1=GNDA, 2=3.3V, 3=signal`).
   - Verify **`F501` = `WT-1206-050` (`1206` 0.5 A PTC)**, **`C501` = `10 µF 50 V X7R` (`0805` MLCC)**, and **`C503` = `22 µF 16 V` Al-Electrolytic** polarity (`+` to `V_LDO_OUT`) — **do NOT substitute an MLCC (`< 0.1 Ω` ESR) for `C503`**, as `AMS1117-3.3` phase margin drops below `45°` (`30.6°` in SPICE) and will oscillate.
   - Verify **`C503` cold-ESR datasheet check (`int04` LDO stability):** confirm the procured `22 µF 16 V` Al-Elec datasheet ESR stays inside **`[0.1, 5.0] Ω`** across your minimum operating temperature (cold electrolytic ESR rises sharply near `0 °C` to `-20 °C`; `PM` drops to `47.3°–48.3°` at `5.0 Ω`).
   - Verify **`J305`** (Jetson) and **`J308`** (ProDesk) 3-pin OVP bypass headers have shunts fitted on **`1–2` (OVP NORMAL)** before energizing either 19 V rail (`Mode 2` open center pin fail-safes the OVP switch OFF; `2–3` BYP disables OVP protection!).
2. **Continuity & Star-Ground (`NT101`) Audit:**
   - Verify `GNDA` and `GNDPWR` have `> 1 MΩ` isolation everywhere *except* net-tie **`NT101`** (short `< 20 mΩ` near XT90/battery star point).
   - Verify rail-to-ground resistance (DMM ohms): `48V_ACTUATOR` (`> 10 kΩ` after `~2.9 mF` bulk cap charge), **`19V_JET_BUS`** (`J301`, `> 10 kΩ`), **`19V5_PD_BUS`** (`J304`, `> 10 kΩ`, isolated from `19V_JET_BUS`), `12V_BUCK` (`> 10 kΩ`), `5V` (`> 1 kΩ`), `3.3V` (`> 1 kΩ`).
3. **XT90-S Precharge DMM Check (Mandatory Before Connecting 48 V Pack):**
   - Measure the `J103` XT90-S mating female pack connector **anti-spark resistor ring** (recessed gold contact) in DMM ohms mode before mating the 13S battery: confirm precharge resistor continuity (`~5–10 Ω` typical) and zero short to `GNDPWR`.
   - Un-precharged hot-plugging of a `54.6 V` pack into the `~2.9 mF` bulk bank produces **`~1617 A`** modeled inrush and a **`207.15 W`** peak on `R112` (`0.22 Ω 7 W`, `250 nH / 50 mΩ`). Always pause `1–2 s` on the XT90-S precharge contact before seating fully!
4. **Disconnect Off-Board Loads:** Unplug **ESP32-S3** (stays **unplugged** for Steps 1–3 below!), Jetson Orin Nano, Intel/HP ProDesk, `ADS1115`, `RM4V` servo relay module (`J212`), `5V_CONTROLLED` relay (`J409`), and 48 V arm actuators (`J101`/`J102`).

> [!TIP] Safety & Measurement Note (`19 V` Test Point Reference)
> Cross-checked directly against `circuits/PDB_MERGED/rail_19v.kicad_sch`:
> - **`TP301`** = `19V_JET_BUS` (input) · **`TP303`** = `19V_JET` (protected output) — use for **`RV301`** calibration!
> - **`TP304`** = `19V5_PD_BUS` (input) · **`TP302`** = `19V_PD` (protected output) — use for **`RV302`** calibration!
> - **`TP300` / `TP305`** = `GNDPWR` reference · **`TP306`** = `PD_ID` (do **not** use for OVP calibration).

---

## 2. Staged Current-Limited Power-Up Sequence (`3.3 V -> 5 V -> 12 V -> 19 V Split -> 48 V`)

Use a bench PSU with tight current limiting on every rail *before* energizing the upstream 48 V bus. **Keep the `ESP32-S3` unplugged throughout Steps 1–3** until every rail and fail-safe driver output is confirmed clean.

| Step | Rail Applied / Enabled | Bench Limit | Probe Points & Expected Nominal Window | Pass / Abort Gate |
| :---: | :--- | :---: | :--- | :--- |
| **1** | **5 V Bench Supply → `5V` (`J405`)** *(`ESP32-S3` **unplugged**; populates `3.3V` LDO `U501` & SCR crowbar `Q501/U502`)* | `5.00 V`, **`0.15 A`** | • `V_LDO_OUT`: **`3.28–3.33 V`** (`3.30 V` nom)<br/>• `3.3V` (`TP501` / `J501`, post-`F501` `WT-1206-050`): **`3.24–3.32 V`** (`I_idle ≈ 10–30 mA`)<br/>• `Q501` (`BT151-600R`) / `U502` (`TL431`): cold, idle bias **`~223 µA`** (OFF below `3.69 V`)<br/>• `LED501` & `LED401`: cleanly ON (`~1.4–3.0 mA`)<br/>• `RELAY_IN` (`J409.3`): Open / `0 µA` pull-down (`Q401` OFF)<br/>• `NTC_48V` (`TH101`, `25 °C`): **`1.62–1.68 V`**<br/>• `ON_OFF_BTN` (`J211` open): **`3.24–3.32 V`**<br/>• `ADC_V5`: **`2.45–2.55 V`** (`2.50 V` nom) | **ABORT** if `I(5V) > 80 mA`, `3.3V > 3.40 V`, or `Q501`/`F501` trips. Note `~0.26 mA/pin` (`1.29 mA` agg across 5×10k pull-ups) bleeds into `ESP32` if `VDD_ESP` is unpowered later (`ECO-09`). |
| **2** | **12 V Bench Supply → `12V_BUCK` (`J205` / `TP201`)** *(`ESP32-S3` **unplugged**; `5V` still active; `GPIO11–14` floating / `0 V`)* | `12.00 V`, **`0.10 A`** | • `LED201`: ON (`~2.1 mA`)<br/>• **`LGRIP_IN`, `RGRIP_IN`, `HEAD_IN` (`J212.2–4`):** **`< 0.05 V`** (`< 0.30 V` ISO 13849-1 OFF limit!)<br/>• Close E-Stop `J206`: `ESTOP_OK` = **`2.71–2.87 V`** (`2.791 V` nom)<br/>• Open E-Stop `J206`: `ESTOP_OK` = **`0.00 V`** | **ABORT** if any `J212` output `> 0.30 V` while `GPIO11–13` LOW/floating (`FLT-06a` check). |
| **3** | **5 V & 12 V Driver Toggle Test** *(`ESP32-S3` **unplugged**; inject `3.30 V` via `1 kΩ` test resistor to `GPIO11–14`)* | `5V: 0.25 A`, `12V: 0.15 A` | • With `1 kΩ` load to `GNDPWR` on `LGRIP_IN`: rises **`0.00 V -> 4.40–4.60 V`** (`4.52 V` nom)<br/>• With `1 kΩ` pull-up to `5V` on `RELAY_IN` (`J409.3`): pulls **`5.00 V -> < 0.05 V`** (`0.013 V` nom)<br/>• Drop `5V` / `3.3V` to `0 V` while `12V = 12 V`: `LGRIP_IN` & `Q401` immediately snap `< 0.05 V` (`TC-SYS02-SEQ`) | Verifies fail-safe brownout & clean HIGH/LOW switching across `0.2–10 mA` relay loads before plugging in `ESP32-S3`. |
| **4** | **Split 19 V Supplies → `19V_JET_BUS` (`J301`) & `19V5_PD_BUS` (`J304`)** *(calibrate `RV301`/`RV302` unloaded, then dummy load)* | `J301: 19.00 V` / `J304: 19.50 V`, **`0.50 A`** | • Confirm `J305` & `J308` shunts on `1–2` (`OVP NORMAL`)<br/>• `19V_JET` (`TP303`: `18.80–18.95 V`), `JET_PWR_OK` (`2.85–2.95 V`), `ADC_V19` (**`2.00–2.07 V`**, monitors `19V_JET_BUS` only)<br/>• `19V_PD` (`TP302`: `19.25–19.45 V`), `PD_PWR_OK` (`2.92–3.02 V`)<br/>• **Jetson `RV301`:** ramp `J301` (`TP301` ref `TP300`) & watch **`TP303`**; tune `RV301` to trip **`19.50–19.60 V`** (release `~0.43 V` lower)<br/>• **ProDesk `RV302`:** ramp `J304` (`TP304` ref `TP305`) & watch **`TP302`**; tune `RV302` to trip **`20.85–21.00 V`** (release `~0.45 V` lower) | **WARNING (`CIR-INT01`):** Calibrate `RV301` strictly **`<= 19.60 V`** (`< 20.00 V` Jetson abs max after thermal/pot drift!). Flag board if `-10% RV301` + `-2% U301 Vref` limits peak trim below target (`19.415 V` corner). Do **NOT** connect Jetson until trip `< 20.00 V` is verified. |
| **5** | **48 V Bench Supply → XT90-S (`J103`)** *(precharge check passed in §1.3; no actuators)* | `48.0–54.6 V`, **`0.20 A`** | • Idle current: **`1.5–1.9 mA`** (`R111 = 33 kΩ 1206` draws `1.54 mA` / `0.084 W` @ `54.6 V`; `D101–103 < 2 µA`)<br/>• `BUS_VOLTAGE` (`J104` / `AIN3`): **`2.55–2.65 V`** @ `54.6 V` (`2.600 V` nom)<br/>• `ACT_I` (`U104` quiescent `2.5 V` out): **`1.23–1.27 V`** (`1.250 V` nom) | Verify `BUS_VOLTAGE <= 3.6 V` and zero TVS/damper (`R112`) heating. Do **NOT** hot-plug a `48 V` Li-ion pack into the `~2.9 mF` bulk bank without verifying the XT90-S precharge resistor first (`1617 A` / `207.15 W` un-precharged model peak). |
| **6** | **Controller Integration** *(NOW plug in `ESP32-S3`, `ADS1115`, `RM4V`, then compute loads)* | Rated fuses installed | • Confirm ADC calibration vs DMM on all 8 channels (`<= 1%` error); note `19V5_PD_BUS` has `PD_PWR_OK` digital status only (no analog ADC divider)<br/>• Exercise E-Stop loop (`HIGH/LOW`) & verify `LGRIP`/`RGRIP`/`HEAD`/`RELAY` inhibit | **Stop and inspect** if ground bounce `> 0.3 V` appears between `GNDA` and `GNDPWR` under actuator step load (`CIR-SYS01`). |

> [!TIP] Safety & Measurement Note (`U501` & `F501` Thermal Check)
> Before closing the enclosure, measure `U501` (`AMS1117-3.3`) tab temperature and `3.3 V` voltage at your **maximum real load** (`> 300 mA` drops post-`F501` below `3.20 V`, and `5.2 V / 500 mA` dissipates `0.95 W` requiring `RθJA <= 26.3 °C/W`). At `85 °C`, `F501` (`WT-1206-050`) `I_hold` derates to **`~0.38 A`**.

---

## 3. Safe Bench Fault-Injection Verification (Optional Qual Board Only)

Perform only on an engineering qualification unit with current-limited supplies and protective shielding:

1. **`FLT-01` (`19V` OVP Sweep, Current-Limited to `50 mA`):** Verify `Q301/Q303` latch OFF cleanly across `19.5 -> 25 V` with `0.43–0.45 V` hysteresis and zero chatter (`FLT-02`).
   - **CRITICAL SAFETY HOLD — DO NOT apply `54.6 V` `FLT-01` to as-built Rev 2 hardware:**
     - **`D301` / `D308` (`SMBJ22A`):** **~2.8 kW sustained burnout** under `54.6 V` hard short (`600 W` 1 ms / `260 W` 10 ms pulse-only rating!) — **`ECO-11`**.
     - **`Q301` / `Q303` (`IRF4905`):** `-55 V` AMR approached (`49.05–51.93 V` > `44 V` derated limit) — **`ECO-01`**.
     - **`R319/R320/R327/R328` (`0805`):** `0.573 W / 0.298 W` sustained dissipation (`458% / 238%` of rating) — **`ECO-02`**.
     - **`C301` / `C308` (`470 µF 35 V`):** exposed to **`53.29–54.60 V`** (`156%` of `35 V` AMR) — **`ECO-12`**.
     Hold all `54.6 V` `FLT-01` bench tests until `ECO-01`, `ECO-02`, `ECO-11`, and `ECO-12` are reworked and reviewed!
2. **`FLT-05` Active SCR Crowbar Test (Current-Limited `5 V -> 5.2 V`):** Scope `3V3_OUT` and `F501` current; confirm `U502/Q501` (`BT151-600R`) triggers near `3.69 V`, latches `3V3_OUT < 1.5 V`, and opens `F501` (`WT-1206-050`) cleanly (`<= 2.61 A²s` simulated). Also confirm `C503` Al-Elec cold-ESR stays in `[0.1, 5.0] Ω`.
3. **`FLT-06a` Brownout Oscilloscope Capture:** Scope `3.3V`, `5V`, `12V`, and `LGRIP_IN` (`J212.2`) during `3.3 V` removal under `1 kΩ` load; verify monotonic decay with zero glitch `> 0.30 V`.
4. **`FLT-08a/b` Hot-Plug & Arm Load-Dump Scope Capture:** Capture XT90-S precharge vs direct plug-in (`48V_ACTUATOR`) and `48V_LARM/RARM` arm release with an AC-coupled `> 100 MHz` probe (`tip-and-barrel` ground); confirm `R112` (`0.22 Ω 7 W`) + `C116` damps ringing, check `R112` temperature/pulse stress (`207.15 W` un-precharged model peak), and confirm `C117–C123` holds peak `< 60 V`.

---

## 4. Recommendations and ECO Tracking

The prioritized recommendations, Rev 2 ECO dispositions, all 16 `GAP-*` items, and closure checks are maintained in the single-source-of-truth [04 — Recommendations and ECO Action Register](04-recommendations.md). All bench verification gates remain `[ ] Verified` until executed on Rev 2 hardware.
