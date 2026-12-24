# `CIR-INT04` — 3.3 V LDO Stability & Active SCR Crowbar (`int04_3v3_ldo_crowbar`)

Extracted from `circuits/PDB_MERGED/3V3_Rail.kicad_sch` (**Rev 2**, `2026-12-15`, `20` parts: `U501 AMS1117-3.3`, `C501 = 10 µF 50 V X7R 0805`, `C502 = 100 nF`, `C503 = 22 µF 16 V Al-Elec`, `C504 = 100 nF`, `F501 = WT-1206-050 0.5 A` PTC [`Fuse_1206_3216Metric`], `R501`, `LED501`, and active SCR crowbar `Q501 BT151-600R` [TO-220], `U502 TL431` [TO-92], `Q502 BC557`, `R502–R507`) plus the cross-sheet `3.3 V` pull-up network (`R104`/`R105` I2C **`10 kΩ`** on `MOTOR_RAIL`, `R130` NTC `10 kΩ` on `MOTOR_RAIL`, `R237` NTC `10 kΩ` on `THE_12V`, `R215` `ON_OFF_BTN` `10 kΩ` on `ESTOP_ONOFF` $\to R_{\text{pull}} = 2.0\text{ k}\Omega$ aggregate) into isolated DUT `.subckt INT04_3V3_LDO_CROWBAR`.

## 1. Stage-1 Closed-Form Analytical Baseline (`25 °C` Nominal)

### 1.1 `AMS1117-3.3` Output Capacitor ESR Zero & Stability Band
For `C503 = 22 µF 16 V Al-Elec` with series ESR $R_{\text{ESR}}$:
$$f_{z,\text{ESR}} = \frac{1}{2\pi R_{\text{ESR}} C_{503}}$$
- Ceramic substitution (`R_ESR = 0.05 Ω`): $f_{z,\text{ESR}} = \mathbf{144.7\text{ kHz}}$ — zero sits above loop crossover $f_c$, yielding insufficient phase margin (`PM = 30.55° < 45°`, oscillatory).
- Nominal electrolytic (`R_ESR = 0.50 Ω`): $f_{z,\text{ESR}} = \mathbf{14.47\text{ kHz}}$ — inside the `[0.1, 5.0] Ω` stability window (`PM = 68.65°`, `GM = 26.44 dB`).
- High-ESR boundary (`R_ESR = 5.0 Ω`): $f_{z,\text{ESR}} = \mathbf{1.45\text{ kHz}}$ (`PM = 47.96° >= 45°`).

### 1.2 Steady-State Regulation, `U501` Power & Crowbar Quiescent Leakage
- Nominal regulation (`V5_RAIL = 5.0 V`, `F501 = 0.35 Ω` cold): $V_{\text{3V3\_OUT}} = 3.30\text{ V} - I_{\text{load}} R_{F501,\text{cold}}$:
  - At `100 mA`: $3.30 - 0.035 = \mathbf{3.265\text{ V}}$ (`3.2635 V` SPICE, `0.05%` diff — `PASS`).
  - At `500 mA`: $3.30 - 0.175 = \mathbf{3.125\text{ V}}$ (`3.1235 V` SPICE — `FLAG_PTC_DROP` below `3.20 V`; `<= 300 mA` stays `>= 3.20 V`).
- **`U501` steady dissipation at `500 mA`:**
  - At `5.0 V` input: $P_{U501} = (5.0 - 3.30)\times 0.500 = \mathbf{0.850\text{ W}}$ (`0.8505 W` SPICE; requires $R_{\theta JA} \le 29.4\,^\circ\text{C/W}$ at $T_A = 85\,^\circ\text{C}$, $T_J \le 110\,^\circ\text{C}$).
  - At `5.2 V` input (upper `5 V` corner): $P_{U501} = (5.2 - 3.30)\times 0.500 = \mathbf{0.950\text{ W}}$ (requires $R_{\theta JA} \le 26.3\,^\circ\text{C/W}$ at $T_A = 85\,^\circ\text{C}$).
- **Rev 2 SCR crowbar quiescent leakage at `3.30 V`:** `222.0 µA` hand / `223.33 µA` SPICE (`< 300 µA`, `PASS`); trip threshold `3.668 V` hand / `3.6901 V` SPICE (`0.60%` diff, `PASS`).
- **`LED501` / `R501` (`1 kΩ`):** $I_{LED501} = \frac{3.30 - 2.00}{1000} = \mathbf{1.30\text{ mA}}$ (`1.361 mA` SPICE, `4.72%` diff, `PASS`).

### 1.3 `FLT-05` 5 V Active SCR Crowbar Fault & Capacitor Derating
In Rev 2 (`ECO-05`), the under-rated Rev 1 `1N4730A` `1 W` Zener (`D501`) was replaced by an active SCR crowbar (`Q501 BT151-600R`, `U502 TL431`, `Q502 BC557`). Under an `U501` `VI`-to-`VO` short (`10 mΩ`) across `5.0–5.2 V`, `F501 = 0.20–0.50 Ω`, and `0/25/85 °C`:
- **Active latch & PTC clearing:** `3V3_OUT` peaks at **`3.726–3.899 V`** then latches down to **`0.975–1.411 V`**, driving `7.89–18.04 A` to clear `F501` (`WT-1206-050`) in **`8.0–20.7 ms`** with **`I²t = 1.224–2.605 A²s`** (`<= 5.2%` of `50 A²s` `BT151-600R` rating / `<= 8.0%` of `32.5 A²s` `65%` derated limit — `PASS_CROWBAR_LATCH`).
- **PTC `0.95 × I_trip` Blind Spot (`0 °C`):** Sustained dissipation is **`1.965 W <= 2.0 W`** (`TO-220`, `PASS_BLIND_SPOT_SAFE`).
- **Latent Open `Q501` (Two-Fault Check):** If `Q501` fails open, `3V3_OUT` rises to **`5.182 V`** (`FAIL_LATENT_OPEN`) — inspect `U502` TO-92 pinout (`1=REF, 2=A, 3=K`) during assembly.
- **Aggregated Pull-Up Injection (`5 × 10 kΩ`, $R_{\text{pull}} = 2.0\text{ k}\Omega$):** Max `0.004 mA`/pin latched (`0.125 mA`/pin if `Q501` open), well below `5 mA` limit.
- **Capacitor Voltage Derating (Upgraded from Tantalum in Rev 2!):**
  - `C501` (`10 µF 50 V X7R`, `0805`): `10.0–10.4%` of `50 V` at `5.0–5.2 V` (`PASS`; note Class II X7R DC-bias & `0805` package check).
  - `C503` (`22 µF 16 V Al-Elec`, radial `D5.0mm`): `23.3–24.4%` under crowbar fault (`32.5%` latent open), well below `80%` Al-Elec derating.
