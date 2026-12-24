# `CIR-INT05` — 48 V Hot-Plug, LC Filter Damping & `SMCJ58A` TVS Clamping (`int05_48v_hotplug_tvs`)

Extracted from `circuits/PDB_MERGED/MOTOR_RAIL.kicad_sch` (**Rev 2**, `59` parts on sheet) for isolated DUT `.subckt` simulation (`INT05_48V_HOTPLUG_TVS`).

## 1. Extracted Topology & Global Interface Ports

**Subcircuit Ports (5):**
1. `V48_BATTERY` — XT90-S battery input (`J103.2`) feeding primary current shunt `U104` (`0.1 mΩ` `ACS758xCB-050B`).
2. `V48_ACTUATOR` — Main 48 V actuator bus downstream of `U104`, hosting bulk electrolytics `C103`/`C109` (`2 × 470 µF 100 V`), Rev 2 RC damping leg `R112` (`0.22 Ω 7 W` axial wirewound) + `C116` (`47 µF 100 V`), MLCC bypasses `C104/C105/C110/C111` (`4 × 4.7 µF 100 V X7R`) + `C106/C112` (`2 × 100 nF 100 V X7R`), bus TVS `D103` (`SMCJ58A`), and indicator `R111` (**`33 kΩ 1206`**, upgraded from Rev 1 `22 kΩ` per `ECO-06`) + `LED101`.
3. `V48_LARM_FUSED` — Left arm output (`J101.2`) downstream of `U101` (`0.1 mΩ`), off-board `32 A` gPV fuse loop `J107–J108` (`F101 = 2 mΩ`, `L101 = 100 nH`), local TVS `D101` (`SMCJ58A`), and Rev 2 post-fuse caps `C117/C118` (`2 × 470 µF 100 V`) + `C122` (`4.7 µF 100 V X7R`).
4. `V48_RARM_FUSED` — Right arm output (`J102.2`) downstream of `U102` (`0.1 mΩ`), off-board `32 A` gPV fuse loop `J109–J110` (`F102 = 2 mΩ`, `L102 = 100 nH`), local TVS `D102` (`SMCJ58A`), and Rev 2 post-fuse caps `C119/C121` (`2 × 470 µF 100 V`) + `C123` (`4.7 µF 100 V X7R`).
5. `GNDPWR` — High-current power ground return (tied to `0` externally in test harnesses).

## 2. Stage-1 Hand-Calculation Baseline & Rev 2 Verification

### 2.1 Total Bus Capacitance & Input LC Filter Damping (With Rev 2 `R112`/`C116` + `C117–C123`)
On `V48_ACTUATOR` alone (`C103`/`C109` + MLCCs = `959 µF`), adding the Rev 2 RC damper (`R112 = 0.22 Ω 7 W`, `C116 = 47 µF`) plus post-fuse arm bulk banks (`C117–C121` `4 × 470 µF` + `C122/C123` `2 × 4.7 µF` = `1,889 µF`) brings total bus capacitance to **$\approx 2.90\text{ mF}$** (confirm XT90-S precharge during bring-up!).

- **Nominal harness (`L_har = 250 nH`, `ESR = 50 mΩ`):** SPICE reports $\zeta = \mathbf{1.79}$, resonant peaking **`-0.0001 dB < 3.0 dB`** (`PASS`).
- **Low-ESR / high-inductance corner (`L_har = 500 nH`, `ESR = 20 mΩ`):**
  - *Rev 1 baseline (no `R112`/`C116`, no `C117–C123`):* $\zeta = 0.44 < 0.5$ (underdamped).
  - *Rev 2 verified (`int05_nom.csv`):* **`zeta_lowesr_500nh = 0.51 > 0.5`**, resonant peaking **`1.0855 dB < 3.0 dB`** (`PASS`).
- **Al-Elec dry-out corner (`C_elec × 0.3`, `ESR × 10`):** Peaking dropped from `3.4678 dB` (Rev 1 `FAIL`) to **`-0.0001 dB`** (`zeta = 3.23` at `250 nH`, `2.28` at `500 nH` — `PASS`!).

### 2.2 Quiescent Power & TVS Standoff Leakage (`54.6 V` 13S Full Charge)
- **`R111` (`33 kΩ 1206`, `0.25 W` rated, `0.125 W` 50% derated limit) + `LED101` (`V_F ≈ 2.0 V`):**
  $$P_{R111} = \frac{(54.6 - 2.0)^2}{33000} = \mathbf{0.08384\text{ W}} \quad (\text{SPICE: } \mathbf{0.08412\text{ W}}, \; 0.34\% \text{ diff}, \; \mathbf{33.6\%} \text{ of } 0.25\text{ W} \text{ — PASS})$$
- **`D101–D103` (`SMCJ58A`, `V_RWM = 58.0 V`):**
  At `54.6 V`, $I_R = \mathbf{0.546\,\mu\text{A}} \ll 5\,\mu\text{A}$ (`0.08%` diff, `PASS`).

### 2.3 Hot-Plug Inrush (`FLT-08a`) & Inductive Load-Dump (`FLT-08b`)
- **Hot-plug (`FLT-08a`, `54.6 V` step, `100–500 nH`):**
  - Bus peaks cleanly at **`54.60–54.74 V <= 80 V`** (`PASS`).
  - **Open hardware check:** Peak simulated inrush current reaches **`1,436–1,617 A`** (idealized voltage step without XT90-S precharge resistor) and brief peak power on **`R112` (`0.22 Ω 7 W`)** hits **`131.3–207.2 W`** (`int05_flt.csv`) — confirm `R112` wirewound single-pulse surge rating and XT90-S precharge behavior during Step 5 bring-up!
- **Arm-stall inductive release (`FLT-08b`, `60 A` / `32 A` through `5 µH` motor lead):**
  - *Rev 1 baseline (no arm caps):* `48V_LARM_FUSED` peaked at `107.52 V` (`FLAG`).
  - *Rev 2 verified (`ECO-07`, `C117–C123` installed):* `60 A / 5 µH` peak dropped to **`56.188 V <= 60.0 V`** (`P_D101 = 0.067 W`, `PASS`), resolving `GAP-A-04` in SPICE (scope confirmation on hardware still pending).
