# `CIR-INT04` — 3.3 V LDO Stability & Active SCR Crowbar (`int04_3v3_ldo_crowbar`)

Extracted from `circuits/PDB_MERGED/3V3_Rail.kicad_sch` (Rev 2, 2026-12-15: `U501`, `C501=10uF 50V X7R`, `C502`, `C503=22uF 16V Al-Elec`, `C504`, `F501=WT-1206-050 0.5A`, `R501`, `LED501`, and active SCR crowbar `Q501 BT151-600R`, `U502 TL431`, `Q502 BC557`, `R502–R507`) plus the cross-sheet 3.3 V pull-up network (`R104/R105` I2C `10k` on Sheet 2, `R130` NTC `10k` on Sheet 2, `R237` NTC `10k` on Sheet 3, `R215` `ON_OFF_BTN` `10k` on Sheet 4 $\to R_{\text{pull}} = 2.0\text{ k}\Omega$) into isolated DUT `.subckt INT04_3V3_LDO_CROWBAR`.

## 1. Stage-1 Closed-Form Analytical Baseline (`25 °C` Nominal)

### 1.1 `AMS1117-3.3` Output Capacitor ESR Zero & Stability Band
For `C503 = 22 µF` solid tantalum with series ESR $R_{\text{ESR}}$:
$$f_{z,\text{ESR}} = \frac{1}{2\pi R_{\text{ESR}} C_{503}}$$
- Ceramic substitution (`R_ESR = 0.05 Ω`): $f_{z,\text{ESR}} = \mathbf{144.7\text{ kHz}}$ (`145 kHz`, and `723 kHz` at `0.01 Ω`) — zero sits above loop crossover $f_c$, yielding insufficient phase boost ($\phi_m < 45^\circ$, oscillatory).
- Nominal tantalum (`R_ESR = 0.50 Ω`): $f_{z,\text{ESR}} = \mathbf{14.47\text{ kHz}}$ (`14.5 kHz`) — well inside the `0.1–5.0 Ω` tantalum stability window ($\phi_m \ge 45^\circ$, target $\sim 60\text{–}70^\circ$).
- High-ESR boundary (`R_ESR = 5.0 Ω`): $f_{z,\text{ESR}} = \mathbf{1.45\text{ kHz}}$.

### 1.2 Steady-State Regulation, `U501` Power & `D501` Quiescent Leakage
- Nominal regulation (`V5_RAIL = 5.0 V`, `I_load = 100 mA` / `500 mA`): $V_{\text{3V3\_OUT}} = 3.30\text{ V} - I_{\text{load}} R_{F501,\text{cold}}$:
  - At `100 mA`, `F501 = 0.35 Ω`: $V_{\text{3V3\_OUT}} \approx 3.30 - 0.035 = \mathbf{3.265\text{ V}}$ (`3.20–3.40 V` target).
  - At `500 mA`, `F501 = 0.35 Ω`: $V_{\text{3V3\_OUT}} \approx 3.30 - 0.175 = \mathbf{3.125\text{ V}}$ (note: `F501 = 0.5 A` hold PTC introduces `175 mV` drop at `500 mA` full load!).
- `U501` steady dissipation at `500 mA` (`5.0 V` input):
  $$P_{U501} = (5.0 - 3.30)\times 0.500 = \mathbf{0.850\text{ W}}$$
  At $T_A = 85\,^\circ\text{C}$ and $T_{J,\max} = 110\,^\circ\text{C}$, required thermal resistance is $R_{\theta JA} \le \frac{110 - 85}{0.85} = 29.4\,^\circ\text{C/W}$ (or SOT-223 tab pour keeping $T_J \le 110\,^\circ\text{C}$ at actual PDB load `~50–150 mA`).
- `D501` (`1N4730A`, `3.9 V`) nominal leakage at `3.30 V`: $I_{D501,\text{nom}} < 100\,\mu\text{A}$ (`~28 µA`).
- `LED501` / `R501` (`1k`): $I_{LED501} = \frac{3.30 - 2.00}{1000} = \mathbf{1.30\text{ mA}}$ (`1.69 mW` in `R501`).

### 1.3 `FLT-05` 5 V Crowbar Fault & Blind-Spot Thermal Audit
Under an `U501` `VI`-to-`VO` internal short (`10 mΩ`) with `V5_RAIL = 5.0–5.2 V`, `F501` cold resistance $R_{F501} \in \{0.20, 0.35, 0.50\}\,\Omega$, and `D501` (`1N4730A`, $V_Z \approx 3.9\text{ V} + I_Z R_z$ with $R_z \approx 0.32\,\Omega$):
- **Available fault current (`5.0 V`, `0.35 Ω`):**
  $$I_{F501,\text{fault}} \approx \frac{5.0 - 3.90}{0.01 + 0.35 + 0.32} \approx \mathbf{1.62\text{ A}} \quad \implies \quad V_{\text{3V3\_OUT}} \approx \mathbf{4.42\text{ V}}, \quad P_{D501} \approx \mathbf{7.1\text{ W}}$$
- **PTC `0.95 × I_trip` Blind Spot (`I_hold = 0.50 A`, `I_trip(25°C) = 1.00 A`, `I_trip(0°C) ≈ 1.15 A`):**
  At $I_Z = 0.95\,I_{\text{trip}} \approx 0.95\text{–}1.09\text{ A}$, `F501` **never trips**, forcing sustained `D501` dissipation:
  $$P_{D501,\text{blind}} \ge 3.9\text{ V} \times 0.95\text{ A} = \mathbf{3.71\text{ W}} \quad (\text{and } \ge \mathbf{3.90\text{ W}} \text{ at } 1.0\text{ A})$$
  This exceeds `1N4730A`'s `1.0 W` steady rating by **`3.7–7.1×`**, risking `D501` thermal open-circuit failure (`45%` open mode per `RAC FMD-91`) before `F501` clears (`~0.5–3 s` at `1.6 A`). **Mitigation:** Upgrade `D501` to a `5 W` Zener (`1N5335B`) or active SCR crowbar.
- **Aggregated Pull-Up Injection (`R104/105 = 4.7k`, `R130/R237/R215 = 10k`):**
  At $V_{\text{3V3\_OUT}} \approx 4.2\text{–}4.5\text{ V}$ clamping into ESP32 ESD diode ($V_{\text{ESD}} \approx 3.95\text{ V}$):
  $$I_{\text{pin,4k7}} \approx \frac{4.42 - 3.95}{4700} \approx \mathbf{0.10\text{ mA}} \ll 5\text{ mA}$$
  (Even if `D501` opens and `3V3_OUT` reaches `5.2 V`: $\frac{5.2 - 3.95}{4700} = 0.27\text{ mA} < 5\text{ mA}$, while `ADS1115` `VDD` suffers `5.2 V > 3.6 V` destruction!)
- **Tantalum 50% Voltage Derating (`C501`, `C503`):**
  - `C501` on `5V` (`5.0–5.2 V`): requires **`>= 16 V`** rated tantalum (`5.2 / 10 V = 52% > 50%`, whereas `16 V` = `32.5% <= 50%`).
  - `C503` on `V_LDO_OUT` (`3.3 V` nom, `5.2 V` `FLT-05`): `10 V` rated = `33%` nom (`52%` fault); `16 V` rated = `20.6%` nom (`32.5%` fault).
