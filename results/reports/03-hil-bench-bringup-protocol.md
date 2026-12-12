# 03 — Hardware-in-the-Loop (HIL) & Safe Bench Bring-Up Protocol (`PDB_MERGED`)

Pre-power inspection and staged, current-limited power-up sequence for **Larry Power Distribution Board (`PDB_MERGED`)**, synthesized directly from verified SPICE Slices 1–6 (`CIR-INT01`–`CIR-INT05`, `CIR-SYS01`–`CIR-SYS03`).

---

## 1. Pre-Power Dead-Board Checks (Mandatory Before Any Supply)

1. **Solder & Polarity Inspection:**
   - Verify `TL431` SOT-23 pinout (`1=K, 2=REF, 3=A`), `PN2222A` (`E-B-C`), `BC557` (`C-B-E`), `2N7002` (`G-S-D`), and `C501`/`C503` tantalum polarity bars (`+` to `5V` / `V_LDO_OUT`, voltage rating verified **`>= 16 V`** on BOM per `CIR-INT04`).
   - Confirm **`C503` (`22 µF`) is solid tantalum** (ESR `0.1–5.0 Ω`) — **do NOT substitute MLCC ceramic** (`< 0.1 Ω` drops `AMS1117-3.3` phase margin below `45°`, causing oscillation).
2. **Continuity & Star-Ground (`NT101`) Audit:**
   - Verify `GNDA` and `GNDPWR` have `> 1 MΩ` isolation everywhere *except* net-tie **`NT101`** (short `< 20 mΩ` near XT90/battery star point).
   - Verify rail-to-ground resistance (DMM ohms): `48V_ACTUATOR` (`> 10 kΩ` after cap charge), `19V_BUS` (`> 10 kΩ`), `12V_BUCK` (`> 10 kΩ`), `5V` (`> 1 kΩ`), `3.3V` (`> 1 kΩ`).
3. **Disconnect Off-Board Loads:** Unplug Jetson Orin Nano, Intel/HP ProDesk, ESP32-S3, `ADS1115`, `RM4V` servo relay module (`J212`), `5V_CONTROLLED` relay (`J409`), and 48 V arm actuators (`J101`/`J102`).

---

## 2. Staged Current-Limited Power-Up Sequence (`3.3 V -> 5 V -> 12 V -> 19 V -> 48 V`)

Use a bench PSU with tight current limiting on every rail *before* energizing the upstream 48 V bus.

| Step | Rail Applied / Enabled | Bench Limit | Probe Points & Expected Nominal Window | Pass / Abort Gate |
| :---: | :--- | :---: | :--- | :--- |
| **1** | **5 V Bench Supply $\to$ `5V` (`J405`)** *(populates `3.3V` LDO `U501`)* | `5.00 V`, **`0.15 A`** | • `V_LDO_OUT`: **`3.28–3.33 V`** (`3.30 V` nom)<br/>• `3.3V` (`TP501` / `J501`, post-`F501`): **`3.24–3.32 V`** (`I_idle ≈ 10–30 mA`)<br/>• `LED501` & `LED401`: dimly/cleanly ON (`~1.4–3.0 mA`)<br/>• `RELAY_IN` (`J409.3`): Open / `0 uA` pull-down (`Q401` OFF)<br/>• `NTC_48V` (`TH101`, `25 °C`): **`1.62–1.68 V`**<br/>• `ON_OFF_BTN` (`J211` open): **`3.24–3.32 V`**<br/>• `ADC_V5`: **`2.45–2.55 V`** (`2.50 V` nom) | **ABORT** if `I(5V) > 80 mA`, `3.3V > 3.40 V`, or `D501` (`3.9 V`) warms up. Note `~0.55 mA/pin` pull-up bleed into `ESP32` if unpowered. |
| **2** | **12 V Bench Supply $\to$ `12V_BUCK` (`J202`)** *(`5V` still active; `GPIO11–14` floating / `0 V`)* | `12.00 V`, **`0.10 A`** | • `LED201`: ON (`~2.1 mA`)<br/>• **`LGRIP_IN`, `RGRIP_IN`, `HEAD_IN` (`J212.2–4`):** **`< 0.05 V`** (`< 0.30 V` ISO 13849-1 OFF limit!)<br/>• Close E-Stop `J206`: `ESTOP_OK` = **`2.71–2.87 V`** (`2.791 V` nom)<br/>• Open E-Stop `J206`: `ESTOP_OK` = **`0.00 V`** | **ABORT** if any `J212` output `> 0.30 V` while `GPIO11–13` LOW/floating (`FLT-06a` check). |
| **3** | **5 V & 12 V Driver Toggle Test** *(inject `3.30 V` via `1 kΩ` test resistor to `GPIO11–14`)* | `5V: 0.25 A`, `12V: 0.15 A` | • With `1 kΩ` load to `GNDPWR` on `LGRIP_IN`: rises **`0.00 V -> 4.40–4.60 V`** (`4.52 V` nom)<br/>• With `1 kΩ` pull-up to `5V` on `RELAY_IN` (`J409.3`): pulls **`5.00 V -> < 0.05 V`** (`0.013 V` nom)<br/>• Drop `5V` / `3.3V` to `0 V` while `12V = 12 V`: `LGRIP_IN` & `Q401` immediately snap `< 0.05 V` (`TC-SYS02-SEQ`) | Verifies fail-safe brownout & clean HIGH/LOW switching across `0.2–10 mA` relay loads before connecting hardware. |
| **4** | **19 V Bench Supply $\to$ `19V_BUS` (`J302`)** *(unloaded, then `5–10 Ω` dummy load)* | `19.00 V`, **`0.50 A`** (unloaded) | • `19V_JET` & `19V_PD`: **`18.80–18.95 V`** (`IRF4905` drop `< 0.15 V`)<br/>• `JET_PWR_OK` / `PD_PWR_OK`: **`2.85–2.95 V`** (`2.898 V` nom)<br/>• `ADC_V19`: **`2.00–2.07 V`** (`2.036 V` nom)<br/>• Slowly ramp `19V_BUS` `19.0 -> 21.5 V`: `19V_JET` trips OFF at **`19.5–20.0 V`** (`19.76 V` nom); `19V_PD` trips OFF at **`20.8–21.2 V`** (`21.01 V` nom) | **WARNING (`CIR-INT01`):** Log measured Jetson trip point! As-built EOL WCCA spans up to `20.95 V` — verify sample board trips **strictly `< 20.00 V`** before plugging Jetson Orin Nano. |
| **5** | **48 V Bench Supply $\to$ XT90-S (`J103`)** *(with series precharge or `0.5 A` current limit)* | `48.0–54.6 V`, **`0.20 A`** (no actuators) | • Idle current: **`2.2–2.6 mA`** (`R111` `2.4 mA` + `D101–103` `< 2 uA`)<br/>• `BUS_VOLTAGE` (`J104` / `AIN3`): **`2.55–2.65 V`** @ `54.6 V` (`2.600 V` nom)<br/>• Monitor `R111` (`22k 1206`) temperature @ `54.6 V` (`0.126 W`, slightly above `50%` derating)<br/>• `ACT_I` (`U104` quiescent `2.5 V` out): **`1.23–1.27 V`** (`1.250 V` nom) | Verify `BUS_VOLTAGE <= 3.6 V` and zero TVS warming. Do **NOT** hot-plug full 48 V Li-ion pack without XT90-S precharge. |
| **6** | **Controller Integration** *(connect `ESP32-S3`, `ADS1115`, `RM4V`, then compute loads)* | Rated fuses installed | • Confirm ADC calibration vs DMM on all 8 channels (`<= 1%` error)<br/>• Exercise E-Stop loop (`HIGH/LOW`) & verify `LGRIP`/`RGRIP`/`HEAD`/`RELAY` inhibit | **Stop and inspect** if any ground noise > `0.3 V` appears between `GNDA` and `GNDPWR` under actuator step load (`CIR-SYS01`). |

---

## 3. Safe Bench Fault-Injection Verification (Optional Qual Board Only)

Perform only on an engineering qualification unit with current-limited supplies and protective shielding:
1. **`FLT-01` (`19V_BUS` OVP Sweep, Current-Limited to `50 mA`):** Verify `Q301` (`IRF4905`) clamps `19V_JET` OFF up to `24–30 V`; **DO NOT apply `54.6 V` to as-built `IRF4905` (`55 V` AMR breached at `49.2 V`!) or stock `R319/R320` `0805` resistors (`0.56 W / 0.30 W`)** — only execute full `54.6 V` `FLT-01` after `ECO-01`/`ECO-02` (`IRF9540N` + heatsink + `1 W` resistors) are populated.
2. **`FLT-06a` Brownout Oscilloscope Capture:** Scope `3.3V`, `5V`, `12V`, and `LGRIP_IN` (`J212.2`) during `3.3 V` removal under `1 kΩ` load; verify monotonic decay with zero glitch `> 0.30 V`.
3. **`FLT-08a` Hot-Plug Oscilloscope Capture:** Capture XT90-S pre-charge vs direct plug-in (`48V_ACTUATOR`) with AC-coupled `> 100 MHz` probe (`tip-and-barrel` ground); confirm peak `< 80 V` (`< 60 V` nominal).

---

## 4. Mandatory & Recommended Hardware ECO Checklist (From Slices 1–6)

| ECO ID | Severity | Slice | Finding & Quantitative Evidence | Recommended Hardware / BOM Remediation | Bench Sign-Off |
| :--- | :---: | :---: | :--- | :--- | :---: |
| **`ECO-01`** | **HIGH** | 1 | `Q301`/`Q303` (`IRF4905`, `-55 V`): `Q301 = 49.20 V` (`89.5%` AMR); `Q303 = 52.19 V` (`94.9%` AMR) under `54.6 V` buck short (`FLT-01`) | Swap `Q301`, `Q303` to **`IRF9540N` (`-100 V`)** + small TO-220 heatsink (`~1.05–1.4 W` @ `85 °C`) or `-100 V` `Q <= 30 mΩ` MOSFET | `[ ]` Verified |
| **`ECO-02`** | **HIGH** | 1 | `R319/R327` (`0.56 W`) and `R320/R328` (`0.30 W`) exceed `0805` `0.125 W` rating by **`240–448%`** under sustained `54.6 V` `FLT-01` | Upgrade `R319/R327` to `>= 1 W` (`2512` / series pair) and `R320/R328` to `>= 0.5 W`, OR replace clamp stage with zener-limited gate drive | `[ ]` Verified |
| **`ECO-03`** | **HIGH** | 1 | Jetson OVP Option 1 EOL WCCA spans **`[18.65, 20.96] V`** (breaches `20.0 V` Jetson AMR & `< 19.0 V` nuisance gate) | Change `R315–R317` to **`0.1%` resistors**, `TL431A` (`±0.5%`), or add positive-feedback hysteresis + target `Vtrip ≈ 19.55 V` | `[ ]` Verified |
| **`ECO-04`** | **HIGH** | 2, 6 | Missing external clamp on `ESTOP_OK` (`GPIO15`: **`3.95 V`** @ `25 V` `FLT-03`) & `ADC_V19` (`GPIO6`: **`3.95 V`** @ `54.6 V`) | Add **`BAT54S`** dual Schottky clamps (`A=GNDA`, `K=3.3V`, `COM=signal`) on `ESTOP_OK` & `ADC_V19`; verified zero `3.3V` pump (`<= 3.30 V`) in `CIR-SYS03` | `[ ]` Verified |
| **`ECO-05`** | **HIGH** | 4 | `D501` (`1N4730A`, `1.0 W`) dissipates **`6.4–10.5 W`** (`4.97 W` blind spot at `0.95*Itrip`) vs `F501` (`0.5 A` PTC) under `FLT-05` | Upgrade `D501` to **`5 W` Zener (`1N5335B`)** or active **SCR crowbar**, AND verify **`>= 16 V`** rating on `C501`/`C503` tantalum (`50%` V rule) | `[ ]` Verified |
| **`ECO-06`** | **MED** | 2, 5 | `R111` (`22k 1206`) dissipates **`0.1261 W`** (`50.4%` > `50%` derating limit) at `54.6 V` | Change `R111` to **`27 kΩ` or `33 kΩ` `1206`** (drops power to `<= 0.102 W` `<= 41%`) or `0.5 W`-rated `1206` | `[ ]` Verified |
| **`ECO-07`** | **MED** | 5 | `FLT-08b` inductive arm release (`32–60 A`) drives `48V_LARM_FUSED` to **`104.6–107.5 V`** (`SMCJ58A` clamp) exceeding `60 V` motor spec (`GAP-A-04`) | Confirm motor drivers are `>= 100 V` rated OR lower TVS clamping / add local `48V_LARM`/`48V_RARM` snubber capacitance downstream of `J107–J110` | `[ ]` Verified |
| **`ECO-08`** | **MED** | 6 | Negative `GNDPWR` bounce of **`-1.0 V`** vs `GNDA` falsely turns ON `Q201` (`LGRIP_IN = 4.52 V`, `CIR-SYS01`) | Keep `NT101` wide/short (`<= 5 mΩ + 5 nH`, keeping `60 A` drop `<= 0.33 V`) on PCB layout, or add series/shunt noise immunity on `GPIO11–13` | `[ ]` Verified |
| **`ECO-09`** | **LOW** | 6 | Separate `3.3 V` domain skew (`SEQ5`/`SEQ6`) injects **`2.18 mA` total** (`~0.55 mA`/pin) through pull-ups into unpowered ESP32 | Tie `ESP32` `3.3 V` enable to PDB `3.3V` `PGOOD` or power `ESP32` from the same `3.3V` domain if simultaneous sequencing is required | `[ ]` Verified |
| **`ECO-10`** | **LOW** | 1 | Schematic cleanliness (`GAP-C-04`): `ON_OFF_BTN` stray label in `ESTOP_ONOFF.kicad_sch` + stale BOM/ERC PDF | Delete stray dangling `ON_OFF_BTN` global label and regenerate KiCad BOM/ERC/Safety report upon next hardware release | `[ ]` Verified |
