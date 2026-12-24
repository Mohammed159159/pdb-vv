# 04 — Recommendations, ECO Action Register & System Gaps (`PDB_MERGED` Rev 2)

This is the **single source of truth** for recommendation status, priorities, Rev 2 (`v2.1.0`, `2026-12-15`) ECO dispositions, all **16 `GAP-*` out-of-SPICE safety items**, and closure checks for the PDB V&V findings. The traceability matrix ([Report 01](01-traceability-wcca-matrix.md)) and derating audit ([Report 02](02-eee-stress-derating-audit.md)) remain the sources for detailed SPICE results; [Report 03](03-hil-bench-bringup-protocol.md) retains the staged bring-up procedures and safety holds.

`FAIL`, `FLAG`, `PASS (SPICE)`, and `CLOSED IN SPICE` labels reflect V&V simulations and schematic audits. **A simulated result is not hardware qualification.** Closure checkboxes (`[ ] Verified`) remain open until hardware bring-up / qualified-board verification is executed and recorded.

> [!CAUTION] Safety Hold (Remains in Force for Rev 2)
> Do **not** apply the full `54.6 V` `FLT-01` fault to the as-built Rev 2 `19 V` stage (`Q301`/`Q303` `IRF4905`, `R319/R320/R327/R328` `0805`, `C301`/`C308` `35 V`, or **`D301`/`D308` `SMBJ22A` sustained clamp burnout ~2.8 kW**). Rework `ECO-01`, `ECO-02`, `ECO-11`, and `ECO-12` before clearing the `54.6 V` hold. Do **not** connect the Jetson Orin Nano until `RV301` is calibrated via `TP301`/`TP303` strictly below `20.00 V` (`<= 19.60 V` recommended). See [Report 03, §3](03-hil-bench-bringup-protocol.md).

**Verified Rev 2 BOM baseline notes:** `F501` = **`WT-1206-050` (`1206`)**, `C501` = **`10 µF 50 V X7R` (`0805`)**, `C503` = **`22 µF 16 V Al-Elec`** (not tantalum), `R111` = **`33k 1206`**, `R112` = **`0.22 Ω 7 W`**, `Q501` = **`BT151-600R`**, `U502` = **`TL431` (TO-92)**, `D301`/`D308` = **`SMBJ22A`**.

---

## 1. Quick Overview — ECO Action Register (`ECO-01` – `ECO-14`)

| ECO ID | Priority | Owner | Rev 2 Status | Finding / Root Cause | Proposed Fix / Verification Gate | Sign-Off |
| :--- | :---: | :---: | :--- | :--- | :--- | :---: |
| [ECO-01](#eco-01) — OVP pass switches | **HIGH** | EE Lead | **OPEN** (`FAIL`) | `Q301`/`Q303` remain `IRF4905` (`55 V`); `FLT-01`: `49.05/51.93 V` > `44 V`. Alt `IRF9540N` (`85 °C` `RDS(on) ≈ 0.227 Ω`) dissipates `2.04 W` Jet / `2.62 W` PD (`0.77 V` drop, `RθJA <= 9.5 °C/W`) and regresses **`19V_JET = 20.175 V > 20.0 V`**. | Replace `Q301`/`Q303` with `-100 V` low-`RDS(on)` (`<= 30 mΩ`) PMOS or add active fast-clamp / heatsink; re-run `FLT-01` confirming `Vjet <= 20.0 V`. | [ ] Verified |
| [ECO-02](#eco-02) — Clamp resistors | **HIGH** | EE Lead | **OPEN** (`FAIL`) | `R319/R320/R327/R328` remain `0805`; `FLT-01`: `0.573 W / 0.298 W`. **`1 W / 0.5 W` STILL fail `50%` derating** (`57.3% / 59.6%` at `25 °C`); `85 °C` (`36.36%` factor) requires `>= 1.58 W / >= 0.82 W`. | Upgrade to **`>= 2 W` (`4.7k`) & `>= 1 W` (`10k`)** pulse-rated resistors (or redesign divider impedance / add crowbar fuse upstream). | [ ] Verified |
| [ECO-03](#eco-03) — Jetson OVP threshold | **HIGH** | EE Lead | **PARTIAL** (`FAIL` WCCA) | Split `19 V` rails + `SMBJ22A` standoff OK + `0.431/0.451 V` hyst; Post-cal EVA `[19.185, 20.585] V` (`>= 20 V`), `TrimMax(9k,-2%) = 19.415 V`. | Calibrate `RV301 <= 19.60 V` on **`TP301`/`TP303`**; next spin widen trim (`R315 -> 62k` or `RV301=20k`) and upgrade `U301` to `TL431B` (`±0.4%`). | [ ] Verified |
| [ECO-04](#eco-04) — E-Stop / ADC clamps | **HIGH** | EE Lead | **CLOSED IN SPICE** (`PASS`) | 10 new `BAT54S` clamps (`D105–D107, D202–D203, D304–D307, D403`); `ESTOP_OK <= 3.531 V`, `ADC_V19 = 3.522 V`, `SYS03 = 3.298 V`. | Confirm clamped voltages `< 3.60 V` during staged bring-up. Note `ADC_V19` monitors `19V_JET_BUS` only. | [ ] Verified |
| [ECO-05](#eco-05) — 3.3 V crowbar & caps | **HIGH** | EE Lead | **CLOSED IN SPICE** (`PASS`) | Active SCR crowbar (`Q501 BT151-600R`, `U502 TL431` TO-92, `Q502 BC557`); `C501 = 10 µF 50 V X7R` (**`0805`**), `C503 = 22 µF 16 V` **Al-Elec**. | Inspect `U502` TO-92 pinout (`1=REF, 2=A, 3=K`), verify `C503` cold-ESR `[0.1, 5.0] Ω`, and note latent `Q501` open = `5.182 V`. | [ ] Verified |
| [ECO-06](#eco-06) — 48 V LED resistor | **MED** | EE Lead | **CLOSED IN SPICE** (`PASS`) | `R111` upgraded `22k -> 33k 1206`; `P_R111 = 0.08412 W` (`33.6%` of `0.25 W`, `92.5%` of `0.0909 W` 85 °C derated limit). | Confirm LED brightness at `42–54.6 V` during Step 5 bring-up. | [ ] Verified |
| [ECO-07](#eco-07) — Motor-bus release & precharge | **MED** | EE / Mech | **CLOSED IN SPICE** (`PASS`, precharge req.) | Added `C117–C123` (`~2.9 mF` total bulk); `FLT-08b 60 A` peak dropped `107.52 V -> 56.188 V <= 60 V` (`GAP-A-04`). Un-precharged inrush = **`1617.31 A`**, `R112` pk = **`207.15 W`**. | Enforce XT90-S precharge DMM check (Report 03 §1.3) and scope `48V_LARM/RARM` under actuator release. | [ ] Verified |
| [ECO-08](#eco-08) — Ground-bounce immunity | **MED** | PCB Lead | **OPEN** (`PASS` 60 A / `FAIL` -1 V) | `60 A` across `5m+5n` `NT101` gives `ΔV = 0.3294 V`; elevated-impedance corner (`20m+15n`) hits `1.2865 V`; forced `-1.0 V` bounce turns on `Q201` (`4.5218 V`). | Enforce `NT101 <= 5 mΩ + 5 nH` PCB Cu and scope `GNDA–GNDPWR` noise `< 0.30 V` under step load. | [ ] Verified |
| [ECO-09](#eco-09) — ESP32 rail sequencing | **LOW** | FW / EE | **IMPROVED / OPEN** (`PASS` CSV) | `5×10k` I2C pull-ups (`2.0 kΩ` agg) halved `SEQ6` `I_ESD` (`2.74 -> 1.2900 mA`, `~0.26 mA/pin < 1 mA/pin`). | Verify `VDD_ESP` sequencing in bring-up or gate pull-ups from `VDD_ESP`. | [ ] Verified |
| [ECO-10](#eco-10) — Schematic/artifact cleanup | **LOW** | EE Lead | **CLOSED** (`GAP-C-04`) | `ON_OFF_BTN` & 6 symbol mismatches fixed; `0 errors, 0 warnings` in ERC; BOM (`273` parts) regenerated. | Confirm PDF/BOM release exports match tagged `v2.1.0` commit. | [ ] Verified |
| [**ECO-11**](#eco-11) — **`D301`/`D308` (`SMBJ22A`) sustained `FLT-01` burnout** | **CRITICAL** | EE Lead | **OPEN** (`FAIL` — Safety Hold) | Under sustained `54.6 V` buck short (`53.3 V` low-Z clamp), `SMBJ22A` (`600 W` 1 ms / `260 W` 10 ms) suffers **~2.8 kW sustained burnout** (was previously only tracked as a flag inside Report 02). | Add upstream fast-blow fuse / active OVP disconnect crowbar ahead of `D301/D308`, **and** verify `FLT-01` TVS dissipation (`p_d301_pk`/`p_d308_pk`) stays inside datasheet `Ppp(tp)` curve. | [ ] Verified |
| [**ECO-12**](#eco-12) — **`C301`/`C308` (`35 V`) over-voltaged in `FLT-01`** | **HIGH** | EE Lead | **OPEN** (`FAIL` — Safety Hold) | Both `470 µF 35 V` caps sit upstream of `Q301`/`Q303`, seeing **`53.285–54.600 V`** (`156%` AMR, `195%` of `28 V` derated limit). | Upgrade `C301` & `C308` to **`>= 63 V`** (`100 V` preferred for `80%` derating at `54.6 V`) before clearing `54.6 V` hold. | [ ] Verified |
| [**ECO-13**](#eco-13) — **`R112` (`0.22 Ω 7 W`) hot-plug peak `207.15 W`** | **HIGH** | EE Lead | **OPEN** (`FLAG`) | `FLT-08a` ideal step (`250 nH / 50 mΩ`) drives **`207.15 W` peak** (`131–207 W` sweep) and **`1617.31 A`** un-precharged bulk inrush into `~2.9 mF`. | Verify selected `7 W` axial wirewound MPN short-pulse energy rating (`>= 5 J`), document XT90-S precharge SOP, and measure `FLT-08a` on bench. | [ ] Verified |
| [**ECO-14**](#eco-14) — **`U501` (`0.95 W`) thermal & `F501` (`0.38 A` @ 85 °C) drop** | **HIGH** | PCB / EE | **OPEN** (`FLAG`) | At `5.2 V, 500 mA`, `U501` dissipates **`0.950 W`** (NOT `0.851 W` @ `5.0 V`) → needs **`RθJA <= 26.3 °C/W`** (`Tj_max = 110 °C`). `F501` (`WT-1206-050`, `1206`) drops `3V3` to `3.124 V` @ `500 mA` and derates **`I_hold(85 °C) ≈ 0.38 A`**. | Size `U501` copper pour heatsink (`GAP-C-01`), verify real 3.3 V load `<= 300 mA` (or upsize `F501`/switch to buck), and confirm `WT-1206-050` trip curve vs MPN datasheet. | [ ] Verified |

Additional non-ECO check:
- **`R109` (`200k 0805`) `FLT-04` pulse check:** `91.40 V` (`60.9%` of `150 V` AMR), `0.0418 W` (`33.4%` of `0.125 W`). Confirm installed MPN `10 ms` pulse rating exceeds `91.4 V`.

---

## 2. Detailed Technical Dispositions

### ECO-01
**Re-rate `Q301`, `Q303` (`IRF4905`) and fix `IRF9540N` regression — OPEN (`FAIL`)**
- **Root Cause:** Both `Q301` (`19V_JET_BUS`) and `Q303` (`19V5_PD_BUS`) remain `IRF4905` (`-55 V` AMR), peaking at **`49.05 V` (`89.2%`)** and **`51.93 V` (`94.4%`)** during `FLT-01`.
- **`IRF9540N` Fallback Assessment (from `models/tolerances.yaml` & `int01_flt.csv`):**
  - `85 °C` hot `RDS(on) = 0.117 + 0.110 ≈` **`0.227 Ω`**.
  - Jetson (`3.0 A`): $P = 3.0^2 \times 0.227 =$ **`2.04 W`** (`0.68 V` drop).
  - ProDesk (`3.4 A`): $P = 3.4^2 \times 0.227 =$ **`2.62 W`** (**`0.77 V` drop**), requiring $R_{\theta JA} \le (110 - 85) / 2.62 =$ **`9.5 °C/W`**!
  - **Overshoot Regression:** `FLT-01` SPICE (`int01_flt.csv`) measures **`19V_JET = 20.175 V > 20.0 V`** Jetson AMR on both `D301` intact and open!
- **Close when:** Select `-100 V` low-`RDS(on)` (`<= 30 mΩ`) PMOS (or heatsink + fast clamp), re-verify `Vjet_pk <= 20.0 V`, and satisfy `ECO-02`, `ECO-11`, `ECO-12`.

### ECO-02
**Upgrade `R319/R320/R327/R328` (`0805`) fault dissipation — OPEN (`FAIL`)**
- **Root Cause:** Sustained `54.6 V` `FLT-01` dissipates **`0.573 W` (`458%`)** in `R319/R327` (`4.7k`) and **`0.298 W` (`238%`)** in `R320/R328` (`10k`).
- **Accurate Derating Math (`derated_resistor_power` from `models/tolerances.yaml`):**
  - Even `1 W` / `0.5 W` resistors **STILL fail `50%` derating at `25 °C`** (`0.573 / 1.0 = 57.3%`, `0.298 / 0.5 = 59.6%`).
  - At **`85 °C`**, IPC-9592B linear derating gives `0.50 × (125 − 85) / (125 − 70) =` **`36.36%`**:
    - `R319/R327`: `0.573 / 0.3636 =` **`1.58 W`** → recommend **`>= 2 W`** (or series/higher-Z redesign).
    - `R320/R328`: `0.298 / 0.3636 =` **`0.82 W`** → recommend **`>= 1 W`** (or divider redesign).
- **Close when:** Reworked resistor ratings pass `85 °C` `36.36%` derating during continuous `54.6 V` fault.

### ECO-03
**Jetson OVP trip window & `RV301` trim corner — PARTIAL (`FAIL` post-cal WCCA)**
- Split `19V_JET_BUS` / `19V5_PD_BUS` + `SMBJ22A` standoff OK + `0.431/0.451 V` hysteresis implemented in Rev 2.
- Remaining: post-cal EVA `[19.185, 20.585] V` (`>= 20.0 V`) and `-10% RV301 / -2% Vref` trim ceiling `19.415 V`.
- **Close when:** Bench-calibrated `<= 19.60 V` on **`TP301`/`TP303`** (ProDesk `RV302` on **`TP304`/`TP302`**); next spin widens trim (`R315 -> 62k` or `RV301=20k`) and upgrades `U301` to `TL431B` (`±0.4%`).

### ECO-04
**`BAT54S` ADC & E-Stop input clamps — CLOSED IN SPICE (`PASS`)**
- All 10 new `BAT54S` clamps + `D104` clamp every audited line `<= 3.531 V` (half-up rounded) with `0.00–0.02 µA` ESD current (`SYS03` `3V3 = 3.298 V`).

### ECO-05
**Active 3.3 V SCR crowbar & cap upgrades — CLOSED IN SPICE (`PASS`)**
- `Q501` (`BT151-600R`), `U502` (`TL431` TO-92, `1=REF, 2=A, 3=K`), `Q502` (`BC557`). `C501` = **`10 µF 50 V X7R` (`0805`)**; `C503` = **`22 µF 16 V Al-Elec`** (not tantalum). Clears `F501` (`WT-1206-050`, `1206`) in `8–55 ms` (`I²t <= 2.61 A²s << 50 A²s`). Note latent `Q501` open = `5.182 V` (`FAIL_LATENT_OPEN`).

### ECO-06
**`R111` `48 V` LED resistor — CLOSED IN SPICE (`PASS`)**
- Upgraded `22k -> 33k 1206`; `0.08412 W` (`33.6%` of `0.25 W`, `92.5%` of `0.0909 W` 85 °C derated limit).

### ECO-07
**48 V motor-bus load-dump & bulk precharge — CLOSED IN SPICE (`PASS`, precharge req.)**
- Rev 2 added `C117/C118/C119/C121` (`4×470 µF 100 V`) + `C122/C123` (`4.7 µF 100 V`), bringing total `48 V` bulk capacitance to **`~2.9 mF`**.
- `FLT-08b` (`60 A`, `5 µH`) peak dropped `107.52 V -> 56.188 V <= 60.0 V` (`GAP-A-04` resolved in SPICE).
- **Precharge Requirement:** Un-precharged direct connect reaches **`1617.31 A`** inrush and **`207.15 W`** peak on `R112` (`250 nH / 50 mΩ`). Always execute the XT90-S precharge DMM check (Report 03 §1.3) before mating the 13S pack!

### ECO-08
**Star-ground bounce immunity (`NT101`) — OPEN**
- `60 A` step across nominal `NT101` (`5 mΩ + 5 nH`) = `0.3294 V` (`PASS`); elevated-impedance corner (`20 mΩ + 15 nH`) = `1.2865 V`; forced `-1.0 V` bounce turns on `Q201` (`4.5218 V`).

### ECO-09
**ESP32 pull-up domain skew — IMPROVED / OPEN**
- `5×10k` I2C pull-ups halved `SEQ6` aggregated `I_ESD` to **`1.2900 mA`** (`~0.26 mA/pin < 1 mA/pin`).

### ECO-10
**Schematic & artifact cleanup — CLOSED (`GAP-C-04`)**
- `0 errors, 0 warnings` in `PDB_MERGED-erc_safety.rpt`; `273` unique non-power RefDes in `PDB_MERGED_BOM_safety.csv`.

### ECO-11
**CRITICAL: `D301` / `D308` (`SMBJ22A`) sustained `FLT-01` burnout — OPEN (`FAIL`)**
- **Root Cause:** Under a sustained `54.6 V` buck short (`FLT-01`), `SMBJ22A` (`VRWM = 22 V`, `Vc = 35.5 V @ 16.9 A`, `Ppp = 600 W` 1 ms / `260 W` 10 ms) sits across the faulted input bus and dissipates **~2.8 kW sustained** with low-Z harness — catastrophic thermal burnout.
- **Proposed Fix:** Add upstream fast-blow fuse or active upstream disconnect/crowbar coordinating with `D301/D308`, verify `p_d301_pk` / `p_d308_pk` in `int01_flt.csv`, and clear before removing the Report 03 §3 safety hold.

### ECO-12
**`C301` / `C308` (`470 µF 35 V`) over-voltaged in `FLT-01` — OPEN (`FAIL`)**
- **Root Cause:** Input caps sit upstream of `Q301`/`Q303`, seeing **`53.285 V` (`D301` intact) to `54.600 V` (open)** = `156%` of `35 V` AMR (`195%` of `28 V` derated limit).
- **Proposed Fix:** Upgrade `C301` and `C308` to **`>= 63 V`** (`100 V` preferred for full `80%` derating at `54.6 V`).

### ECO-13
**`R112` (`0.22 Ω 7 W`) hot-plug peak `207.15 W` — OPEN (`FLAG`)**
- **Root Cause:** In `int05_flt.csv`, `FLT-08a` (`250 nH / 50 mΩ`) peaks at **`207.15 W`** (`131.29–207.15 W` across sweep) with `1617.31 A` un-precharged inrush.
- **Proposed Fix:** Confirm selected `7 W` axial wirewound MPN short-pulse overload (`>= 350 W`) and pulse-energy rating (`>= 5 J`), document XT90-S precharge SOP, and capture `FLT-08a` waveform on bench.

### ECO-14
**`U501` (`0.950 W`) thermal & `F501` (`0.38 A` @ 85 °C) drop — OPEN (`FLAG`)**
- **Root Cause (Corrected Dissipation Math):**
  - At `Vin = 5.2 V, Vout = 3.3 V, Iout = 500 mA`: $P_{U501} = (5.2 - 3.3) \times 0.500 =$ **`0.950 W`** (note: `int04_nom.csv` `0.851 W` uses `Vin = 5.0 V`).
  - With `models/tolerances.yaml` derated limit `Tj_max = 110.0 °C` at `TA = 85.0 °C` ($\Delta T = 25\,^\circ\text{C}$): $R_{\theta JA} \le 25 / 0.950 =$ **`26.3 °C/W`**!
  - **`F501` (`WT-1206-050`, `1206`):** drops `3V3` to `3.124 V` at `500 mA`, and linear temp derating (`-0.4%/°C`) reduces **`I_hold(85 °C) = 0.50 × (1 − 0.004 × 60) = 0.38 A`**.
- **Proposed Fix:** Allocate large PCB copper pour heatsink on `U501` (`GAP-C-01`), bound real `3.3 V` load `<= 300 mA` (or replace `F501` / switch to synchronous buck), and verify `WT-1206-050` clearing curves against exact vendor datasheet.

---

## 3. Out-of-SPICE System Gaps Register (All 16 / 16 `GAP-*` IDs)

Synced directly with [`docs/02-requirements/gaps.md`](../../docs/02-requirements/gaps.md).

| Gap ID | Severity | Gap / Hazard | Closure Gate | Method | Status |
| :--- | :---: | :--- | :---: | :---: | :---: |
| **`GAP-A-01`** | **Cat I** | E-stop does not cut `48 V` arm power on the PDB | Pre-Arm-Motion | `A + T` | Open |
| **`GAP-A-02`** | **Cat I** | Missing hardware E-stop signal to left/right arm boards (`J410`/`J411` 2-pin) | Pre-Fab / Pre-Arm | `I + T` | Open |
| **`GAP-A-03`** | **Cat I** | No hardware E-stop reset latch (`ISO 13849-1`) | Pre-Arm-Motion | `I + T` | Open |
| **`GAP-A-04`** | **Cat II** | `48 V` regenerative braking over-voltage (`FLT-08b = 56.19 V <= 60 V` via `ECO-07`) | Pre-Arm-Motion | `A + T` | Closed in SPICE (HIL Pending) |
| **`GAP-A-05`** | **Cat II** | `13S` full charge (`54.6 V`) vs Damiao `DM-J6216P` `54 V` rating | Pre-Power-Up | `A + I` | Open |
| **`GAP-B-01`** | **Cat II** | No hardware watchdog on servo relays (`GPIO11–13`) | Pre-Fab (Opt. Rev B) | `A + T` | Open |
| **`GAP-B-02`** | **Cat III** | Limited ESD / TVS protection on long external harness cables | Pre-Fab (Opt. Rev B) | `I + A` | Open |
| **`GAP-C-01`** | **Cat II** | PCB copper ampacity & thermal sizing (`IPC-2152`, `U501`, `63 A`/`32 A` pours) | Pre-Fab | `A + I` | Open |
| **`GAP-C-02`** | **Cat II** | `48 V` clearance & creepage verification (`IPC-2221C`) + `GNDA`/`GNDPWR` split | Pre-Fab | `A + I` | Open |
| **`GAP-C-03`** | **Cat IV** | Missing `4 × M3` mechanical mounting holes | Pre-Fab | `I` | Open |
| **`GAP-C-04`** | **Cat IV** | Schematic ERC cleanup & artifact refresh (`ECO-10`, `0` errors / `0` warnings) | Pre-Fab | `I` | Closed (`ECO-10`) |
| **`GAP-I-01`** | Proc / PCB | SOT-23 `TL431` (`U301/U302`), TO-92 `TL431` (`U502`), & BJT physical pinouts | Pre-Soldering | `I + T` | Open |
| **`GAP-I-02`** | Proc / PCB | XT60/XT90 polarity & `IRF4905` vs `IRF9540N` stock availability | Pre-Fab / Order | `I` | Open |
| **`GAP-I-03`** | Bench | `RM4V` off-board relay input polarity (confirm active-HIGH) | Pre-Power-Up | `T` | Open |
| **`GAP-I-04`** | Firmware | Mandatory firmware updates (active-HIGH relays, `44 mV/A`, `PWR_OK`, NTCs, E-stop latch) | Pre-Power-Up | `I + T` | Open |
| **`GAP-I-05`** | PCB Insp. | `C501` (`10 µF 50 V X7R 0805`) & `C503` (`22 µF 16 V Al-Elec`) upgrade & ESR check | Pre-Order / Fab | `I` | Closed in Rev 2 (Inspect BOM) |

---

## 4. Comparing Results and Reports (`v2.0.0..v2.1.0`)

Use the tagged baseline as the reference for every ECO and release review. Regenerate reports first so diffs reflect measurement changes rather than stale formatting.

```bash
# Tags, newest first
git tag --list --sort=-v:refname

# Release vs release (metrics and reports only)
git diff --stat v2.0.0..v2.1.0 -- results/metrics/ results/reports/
git diff v2.0.0..v2.1.0 -- results/metrics/ results/reports/

# ECO branch vs the v2.1.0 release
git diff --stat v2.1.0..eco/19v-ovp -- results/metrics/ results/reports/

# Single CSV word-level diff
git diff --word-diff v2.0.0..v2.1.0 -- results/metrics/int01_flt.csv
```

**GitHub compare links:**
- `/compare/v2.0.0...v2.1.0` compares the two releases.
- `/compare/v2.1.0...eco/<short-name>` compares an ECO branch against `v2.1.0`.
