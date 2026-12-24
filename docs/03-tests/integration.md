# Integration Test Specifications (`CIR-INT01` – `CIR-INT05`)

Detailed nominal, 3-step WCCA, and FMEA fault-injection specifications for all five partitioned integration testbenches of **Larry PDB (`PDB_MERGED`, Rev 2 / `v2.1.0`, 273 parts)**, ordered by hardware destruction risk. Every testbench enforces:
1. **Stage-1 Dual-Method Gate ($\le 5\%$):** Nominal `25 °C` SPICE outputs must agree with the closed-form equations below within $\le 5\%$ before running WCCA or faults.
2. **DUT Isolation:** `circuits/integration/<target>/*.kicad_sch` contains zero `GND` symbols and zero stimuli; `scripts/export_subckts.py` exports `sim/dut/<target>.sub` with deterministic ports matching [Functional Breakdown](../01-architecture/breakdown.md) §3.4.
3. **Solver & Ringing Integrity:** Default to [default_trap.inc](../../sim/options/default_trap.inc) (`method=trap`); confirm any oscillation via the **`tmax/10` check** before opting a stiff switching fault into [stiff_gear.inc](../../sim/options/stiff_gear.inc).
4. **3-Step WCCA (`sim/engines/`):** OAT sensitivity ($2N$) $\to$ Option 1 EVA (`0/25/85 °C`, coupled global $T_A$/bus $V$) $\to$ screened $2^k$ ($k \le 5$) + 300-run Monte Carlo (Gaussian PI $u \pm SF \cdot K_p \cdot \sigma$, or DFI $n \ge 2223$ if clipped/skewed).

---

## 1. `int01_19v_ovp` — 19 V Discrete Over-Voltage Cut-Offs (`CIR-INT01`, Priority 1)

* **Verifies:** `REQ-FUNC-19V-01`, `REQ-FUNC-19V-02`, `REQ-FUNC-19V-03`, `REQ-FUNC-19V-04`, `REQ-SAFE-19V-01`, `REQ-SAFE-19V-02`, `REQ-SAFE-19V-03`, `REQ-SAFE-19V-04`, `REQ-SAFE-19V-05`, `REQ-SAFE-19V-06`, `REQ-SAFE-DER-01`, `REQ-SAFE-DER-02`, `REQ-SAFE-DER-03`

> [!TIP]
> **Physical Intuition (`int01` — `FLT-01` & `FLT-02`):**
> A `48 → 19 V` buck converter is normally safe because its high-side MOSFET chops `48 V` into pulses. If that MOSFET fails **short-circuit**, the full `54.6 V` battery slams straight onto the `19 V` bus in microseconds! That is why we test both a sudden `54.6 V` slam (`FLT-01`) *and* a slow drift (`FLT-02`, which can stall a linear pass-FET halfway ON and cook it with heat).
* **DUT Ports:** `19V_BUS 19V_JET 19V_PD JET_PWR_OK PD_PWR_OK GNDPWR GNDA`
* **Stage-1 Closed-Form Hand Equations (`25 °C` Nominal):**
  * Jetson trip: $V_{\text{trip,JET}} = V_{\text{ref}}\dfrac{R_{315} + R_{316} + R_{317}}{R_{317}} = 2.495 \times \dfrac{68 + 1.2 + 10}{10} = \mathbf{19.760\text{ V}}$ (`0.76 V` above `19.0 V`, `0.24 V` below `20.0 V` Jetson abs. max).
  * ProDesk trip: $V_{\text{trip,PD}} = V_{\text{ref}}\dfrac{R_{323} + R_{324} + R_{325}}{R_{325}} = 2.495 \times \dfrac{68 + 6.2 + 10}{10} = \mathbf{21.008\text{ V}}$.
  * `PWR_OK` dividers at `19.0 V`: $V_{\text{PWR\_OK}} = 19.0 \times \dfrac{18}{100 + 18} = \mathbf{2.898\text{ V}}$ (`3.051 V` at `20.0 V`).
  * Pass-MOSFET steady loss at `19.0 V`: `IRF4905` ($20\text{ m}\Omega$) $\to 0.18\text{ W}$ (`3.0 A` Jetson), $0.23\text{ W}$ (`3.4 A` ProDesk); `IRF9540N` ($117\text{–}200\text{ m}\Omega$) $\to 1.05\text{–}1.80\text{ W}$ (Jetson), $1.35\text{–}2.31\text{ W}$ (ProDesk — requires heatsink at $T_A = 85\,^\circ\text{C}$).
  * Input LC resonance (`C301 = 470 µF` + `2×10 µF`, `L_har = 250 nH`, `R_s ≈ 55 mΩ`): $f_f \approx 14.4\text{ kHz}$, $R_0 \approx 22.6\text{ m}\Omega$, $\zeta = \frac{R_s}{2 R_0} \approx 1.22 > 0.5$ (well damped).
  * Secondary `FLT-01` (`54.6 V`) steady stress: $P_{R319} \approx \frac{(54.6 - 0.7 - 2.5)^2}{4.7\text{k}} \approx \mathbf{0.56\text{ W}}$ (`4.5×` 0805 `0.125 W` rating); $P_{R320} \approx \frac{54.4^2}{10\text{k}} \approx \mathbf{0.30\text{ W}}$ (`2.4×` 0805 rating).

| Test ID | Analyses & Stimulus | Key `.meas` Metrics | Pass / Fail Acceptance Criterion |
| :--- | :--- | :--- | :--- |
| **`TC-INT01-NOM`** | `.op` (`19.0 V`, `3.0 A` / `3.4 A` loads); `.dc V19 18 25 0.01`; `.ac` (`10 Hz–1 MHz`, `L_har = 100–500 nH`) | `v_trip_jet`, `v_trip_pd`, `p_q301_ss`, `p_q303_ss`, `v_jet_pwrok`, `v_pd_pwrok`, `lc_peak_db` | Trip points `19.76 V ± 1%` & `21.01 V ± 1%` ($\le 5\%$ vs. hand math); `IRF4905` $P_D < 0.25\text{ W}$; `PWR_OK` $\in [2.80, 3.10]\text{ V}$; LC peaking $< 3\text{ dB}$ ($\zeta > 0.5$) |
| **`TC-INT01-WCCA`** | 3-step WCCA across $N \approx 14$ params (`R315–R325`, `TL431` $V_{\text{ref}}$, `MM1Z12` $V_Z$, `BC557` $V_{BE}$, `Q301/Q303` $V_{th}/R_{DS}$, `C304/C306` $C/\text{ESR}$, $T_A \in \{0, 25, 85\}\,^\circ\text{C}$): OAT $\to$ Option 1 EVA $\to$ screened $2^k$ ($k \le 5$) + 300-run MC | `v_trip_jet_eva_min`, `v_trip_jet_eva_max`, `v_trip_jet_mc_pi997`, `v_trip_pd_eva_max` | EVA-min $> 19.0\text{ V} + V_{\text{ripple}}$ (zero nuisance trips); EVA-max $< 20.0\text{ V}$ (Jetson) & $\le 21.0\text{ V}$ (ProDesk). *If Option 1 exceeds `20.0 V`, compute Option 5 MC PI exceedance and specify `0.1%` R / `TL431A` remediation.* |
| **`TC-INT01-FLT`** | **`FLT-01`:** `PWL` `19.0 → 54.6 V` in `5 µs` via `L_har = 200–500 nH`, `R_har = 20–50 mΩ` (`D301` intact AND latent-open; run for **both** `IRF4905` & `IRF9540N`).<br/>**`FLT-02`:** Slow ramp `19.0 → 25.0 V` over `10 ms` under `default_trap.inc` + `tmax/10` check.<br/>**`FLT-07`:** `50 mΩ` short on `19V_JET` (`F303`) & `19V_PD` (`F302`). | `v_jet_pk`, `v_pd_pk`, `vds_q301_pk`, `vds_q303_pk`, `p_q301_pk`, `e_q301`, `p_r319_pk`, `p_r320_pk`, `vce_q302_pk`, `vka_u301_pk`, `i2t_f303`, `i2t_f302` | Peak $\|V_{DS}\| \le 80\%$ AMR (`44 V` `IRF4905`, `80 V` `IRF9540N`); $P(t)$ inside single-pulse SOA; zero `FLT-02` limit-cycle chatter; `19V_JET`/`19V_PD` never breach abs. max; log `R319/R320/Q302/U301` derating violations; Python $I^2t$ confirms `F302`/`F303` clear before SOA breach. |

---

## 2. `int02_adc_estop_clamps` — ADC, Logic & E-Stop Clamps (`CIR-INT02`, Priority 2)

* **Verifies:** `REQ-FUNC-SENS-01`, `REQ-FUNC-SENS-02`, `REQ-FUNC-SENS-03`, `REQ-FUNC-SENS-04`, `REQ-FUNC-SENS-05`, `REQ-FUNC-SENS-06`, `REQ-SAFE-SENS-01`, `REQ-SAFE-SENS-02`, `REQ-SAFE-SENS-03`, `REQ-SAFE-SENS-04`, `REQ-SAFE-DER-01`, `REQ-SAFE-DER-03`

> [!TIP]
> **Physical Intuition (`int02` — `FLT-03`, `FLT-04`, `FLT-09`):**
> Voltage dividers look harmless until something breaks! If the *bottom* resistor of an `ACS758` divider snaps open (`FLT-09`), the `5 V` sensor drives straight into a `3.3 V` ADC pin. External `BAT54S` Schottky clamps (`11` total in Rev 2!) steer that fault current safely around the fragile silicon inside the ESP32 and `ADS1115`.
* **DUT Ports:** `48V_ACTUATOR 19V_BUS 12V_BUCK ESTOP_LOOP 5V 3V3_RAIL VSNS_48I VSNS_12I VSNS_19I VSNS_5I BUS_VOLTAGE ESTOP_OK ADC_V19 ADC_V5 ACT_I 12V_I 19V_I 5V_I NTC_48V GNDA`
* **Boundary Requirement:** Every sense output (`BUS_VOLTAGE`, `ESTOP_OK`, `ADC_V19`, `ADC_V5`, `ACT_I`, `12V_I`, `19V_I`, `5V_I`, `NTC_48V`) **must** terminate into `sim/stimuli/adc_pin_esd.inc` tied to `3V3_RAIL` / `GNDA` (never floating).
* **Stage-1 Closed-Form Hand Equations (`25 °C` Nominal):**
  * `BUS_VOLTAGE` (`200k/10k`, `100nF`): gain `10/210 = 0.04762` (`2.600 V` at `54.6 V`), $f_c = 167.1\text{ Hz}$.
  * `ACS758` (`10k/10k`, `1 µF`): gain `0.500`, $f_c = 31.83\text{ Hz}$.
  * `ACS712-30A` (`10k/20k`, `10nF`): gain `0.6667`, $f_c = 2.387\text{ kHz}$.
  * `ACS712-05B` (`10k/20k`, `100nF`): gain `0.6667`, $f_c = 238.7\text{ Hz}$.
  * `5V ACS712` (`10k/10k`, `1 µF`): gain `0.500`, $f_c = 31.83\text{ Hz}$.
  * `ADC_V19` (`100k/12k`, `100nF`): gain `12/112 = 0.10714` (`2.036 V` at `19.0 V`), $f_c = 148.5\text{ Hz}$.
  * `ADC_V5` (`10k/10k`, `100nF`): gain `0.500` (`2.500 V` at `5.0 V`), $f_c = 318.3\text{ Hz}$.
  * `ESTOP_OK` (`33k/10k`, `100nF`): gain `10/43 = 0.2326` (`2.791 V` at `12.0 V`; `4.884 V` unclamped at `21.0 V`), $f_c = 207.4\text{ Hz}$.
  * `TH101`/`TH201` (`10k` NTC + `10k 1%` pull-up): `1.650 V` at `25 °C`, `~0.36 V` at `85 °C`.

| Test ID | Analyses & Stimulus | Key `.meas` Metrics | Pass / Fail Acceptance Criterion |
| :--- | :--- | :--- | :--- |
| **`TC-INT02-NOM`** | `.op`, `.dc` across full operating rail ranges, `.ac` (`1 Hz–100 kHz`) on every sense divider + `R111` power audit | `gain_*`, `fc_*`, `v_ntc_25c`, `v_ntc_85c`, `p_r111_54v6` | All divider gains match firmware constants within $\le 2\%$; $-3\text{ dB}$ cutoffs within $\le 5\%$ of hand math; flag `R111` if $P_D > 50\%$ package rating (`0.125 W` on `0.25 W` 1206). |
| **`TC-INT02-FLT`** | **`FLT-03`:** Sweep/step `12V_BUCK` to `21 V` (`D201` clamp) & `25 V` into `ESTOP_OK`.<br/>**`FLT-04`:** Inject `94 V` surge (`SMCJ58A` max) through `R109` into `D104` (`BAT54S`).<br/>**`FLT-09`:** Open `R106`/`R107`/`R108` (`100 MΩ`) with `ACS758 = 2.5 V` & `4.5 V`.<br/>**`ADC_V19` Cross-Check:** `19V_BUS = 54.6 V` into `R307/R308`. | `v_bus_v_pk`, `i_d104_pk`, `v_estop_ok_21v`, `i_esd_gpio15`, `v_acs758_open`, `i_esd_ads1115`, `v_adcv19_54v6`, `i_esd_gpio6` | `BUS_VOLTAGE` $\le 3.6\text{ V}$; `ACS758` open-leg $V_{\text{pin}} \le 3.6\text{ V}$ with $I_{\text{ESD}} \ll 10\text{ mA}$ (`~80–90 µA`, assess MUX crosstalk); **flag `ESTOP_OK` (`~4.88 V` unclamped at `21 V`) > `3.6 V` to mandate adding a `BAT54S`/Zener clamp**; log `ADC_V19` `I_esd` at `54.6 V`. |

---

## 3. `int03_relay_drivers` — 12 V Servo & 5 V Relay Drivers (`CIR-INT03`, Priority 3)

* **Verifies:** `REQ-FUNC-12V-01`, `REQ-FUNC-12V-02`, `REQ-FUNC-5V-01`, `REQ-FUNC-5V-02`, `REQ-SAFE-12V-01`, `REQ-SAFE-12V-02`, `REQ-SAFE-5V-01`, `REQ-SAFE-5V-02`

> [!TIP]
> **Physical Intuition (`int03` — `FLT-06a` & `FLT-07`):**
> During the first few milliseconds of robot boot—or while you flash firmware—ESP32 GPIOs float in **High-Z** (neither `0 V` nor `3.3 V`). Pull-down resistors and non-inverting active-HIGH drivers guarantee servos and arm logic stay **dead OFF** until your firmware explicitly takes control.
* **DUT Ports:** `5V 12V_BUCK RLY_LGRIP LGRIP_IN RELAY_PIN RELAY_IN 5V_CTRL_IN 5V_ARM_L GNDA GNDPWR`
* **Stage-1 Closed-Form Hand Equations (`25 °C` Nominal):**
  * 12 V driver ON (`GPIO11 = 3.3 V`): $I_{B,Q201} \approx \frac{3.3 - 0.7}{4.7\text{k}} - \frac{0.7}{10\text{k}} = \mathbf{0.48\text{ mA}}$ $\to$ saturates `Q201` ($V_{CE} \approx 0.1\text{ V}$) $\to$ $I_{B,Q204} \approx \frac{5.0 - 0.7 - 0.1}{4.7\text{k}} - \frac{0.7}{10\text{k}} = \mathbf{0.82\text{ mA}}$ $\to$ saturates `Q204`, delivering $> 50\text{ mA}$ through `R224` (`100 Ω`) to `RM4V`.
  * 12 V driver OFF (`GPIO11 = 0 V` or High-Z): `R201` (`10k`) holds $V_{BE,Q201} \approx 0\text{ V}$; `R228` (`10k`) holds `Q204` OFF; `R234` (`10k`) pulls `LGRIP_IN` to `0 V`.
  * `Q401` (`2N7002`): `R404` (`10k`) pulls gate to `0 V` on High-Z; ON at `GPIO14 = 3.3 V` pulls `RELAY_IN` $< 0.3\text{ V}$ across `1 kΩ–10 kΩ` load.

| Test ID | Analyses & Stimulus | Key `.meas` Metrics | Pass / Fail Acceptance Criterion |
| :--- | :--- | :--- | :--- |
| **`TC-INT03-NOM`** | `.dc` & `.tran` switching (`GPIO11` & `GPIO14` `0 ↔ 3.3 V`), sweep off-board load `R_relay` $\in \{1\text{k}, 3.3\text{k}, 10\text{k}\}\,\Omega$, plus OAT/EVA across `0/25/85 °C` (cold min $h_{FE}$, hot $I_{CBO}$) | `v_lgrip_hi`, `v_lgrip_lo`, `v_relay_in_on`, `i_relay_in_off`, `p_q204_max`, `p_q401_max`, `p_r227_ss` | `LGRIP_IN` $\ge 4.2\text{ V}$ (HIGH) and $\le 0.2\text{ V}$ (LOW) across `1–10 kΩ` and `0–85 °C`; `RELAY_IN` $\le 0.3\text{ V}$ (ON) and $I_{\text{leak}} \le 10\,\mu\text{A}$ (OFF); all BJT/FET/R stresses within derating. |
| **`TC-INT03-FLT`** | **`FLT-06a`:** MCU reset / High-Z (`R_gpio = 10M`), dead `3.3 V` (`0 V`), dead `5 V` (`0 V`), ramping `12 V` / `5 V`.<br/>**`FLT-07`:** `50 mΩ` output short on `5V_ARM_L` (`F403` `0.75 A` PTC cold $R = 0.25\,\Omega$). | `v_lgrip_boot_max`, `i_q401_boot_max`, `i_f403_pk`, `i2t_f403` | `LGRIP_IN` stays strictly **`< 0.3 V`** and `Q401` strictly OFF across all boot/brownout states; Python $I^2t$ check verifies `F403` clears before `F402` (`4 A`) or relay contact / trace damage. |

---

## 4. `int04_3v3_ldo_crowbar` — 3.3 V LDO Stability & 5 V Crowbar (`CIR-INT04`, Priority 4)

* **Verifies:** `REQ-FUNC-3V3-01`, `REQ-FUNC-3V3-02`, `REQ-SAFE-3V3-01`, `REQ-SAFE-3V3-02`, `REQ-SAFE-3V3-03`, `REQ-SAFE-DER-01`, `REQ-SAFE-DER-02`

> [!TIP]
> **Physical Intuition (`int04` — ESR Stability & Active SCR Crowbar):**
> `AMS1117` is an older linear regulator that *needs* a small bit of output-capacitor resistance (ESR `0.1–5 Ω`) to stay stable—swap in a shiny ultra-low-ESR ceramic and it can oscillate! And if `U501` ever shorts `5 V → 3.3 V`, Rev 2's **SCR crowbar (`Q501 BT151-600R`)** intentionally *shorts the `3.3 V` rail to ~`1.2 V`* so PTC `F501` trips quickly instead of frying your `3.3 V` chips.
* **DUT Ports:** `5V 3V3_OUT V_LDO_OUT GPIO_PULLUPS GNDA`
* **Stage-1 Closed-Form Hand Equations (`25 °C` Nominal):**
  * Tantalum output ESR zero (`C503 = 22 µF`): $f_{z,\text{ESR}} = \dfrac{1}{2\pi R_{\text{ESR}} C_{503}}$ (`145 kHz` at `0.05 Ω`, `14.5 kHz` at `0.5 Ω`, `1.45 kHz` at `5.0 Ω`).
  * `U501` steady dissipation at `500 mA`: $P_{U501} = (5.0 - 3.3)\times 0.5 = 0.85\text{ W}$ (requires PCB tab copper pour at $T_A = 85\,^\circ\text{C}$ to hold $T_J \le 110\,^\circ\text{C}$).
  * Crowbar blind-spot power (`FLT-05`): at `F501` (`0.5 A` hold, `~1.0 A` trip) with `D501` (`1N4730A`, `3.9 V 1 W`): $P_{D501} \ge 3.9\text{ V} \times 1.0\text{ A} = \mathbf{3.9\text{ W}}$ (`3.9×` steady `1 W` rating; even worse at $0.95\,I_{\text{trip}}(0\,^\circ\text{C})$).
  * Pull-up current into ESP32 (`V_rail = 4.2 V` during crowbar): $I_{\text{pin,I2C}} \approx \frac{4.2 - 3.95}{4.7\text{k}} \approx 0.05\text{ mA}$ (at `5.0 V` if `D501` opens: $\frac{5.0 - 3.95}{4.7\text{k}} \approx 0.22\text{ mA}$ per `4.7k` pin, while `ADS1115` sees full `5.0 V > 3.6 V` destructive over-voltage!).

| Test ID | Analyses & Stimulus | Key `.meas` Metrics | Pass / Fail Acceptance Criterion |
| :--- | :--- | :--- | :--- |
| **`TC-INT04-NOM`** | `.op`; `.tran` load step (`10 mA ↔ 500 mA`, `5 µs` edge) under `default_trap.inc`; `.ac` Middlebrook loop-gain sweep across **interior ESR points** `{0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0} Ω` and `0/25/85 °C` | `v3v3_min`, `v3v3_max`, `pm_esr_*`, `gm_esr_*`, `i_d501_nom`, `p_u501_500ma` | Output within **$3.30\text{ V} \pm 3\%$** (`3.20–3.40 V`); $\phi_m \ge 45^\circ$ and GM $\ge 6\text{ dB}$ inside tantalum ESR band (`0.1–5 Ω`); zero sustained ringing; $I_{D501,\text{nom}} < 100\,\mu\text{A}$. |
| **`TC-INT04-FLT`** | **`FLT-05`:** Short `U501` `VI`-to-`VO` (`10 mΩ`) feeding `5.0–5.2 V` through `F501` cold $R \in \{0.2, 0.35, 0.5\}\,\Omega$ into `D501` (`1N4730A`) + aggregated pull-ups (`R104/105`, `R130`, `R237`, `R215`) into `adc_pin_esd.inc`. | `v3v3_crowbar`, `i_f501_fault`, `p_d501_fault`, `i2t_f501`, `i_gpio_pullup_max` | Compare `p_d501_fault` & energy against `F501` datasheet time-to-trip curve in Python: verify `D501` survives until `F501` trips (**or formally flag upgrade to `5 W` Zener / SCR crowbar**); GPIO pull-up injection $< 5\text{ mA}$; verify `C501`/`C503` $\le 50\%$ rated $V$. |

---

## 5. `int05_48v_hotplug_tvs` — 48 V Hot-Plug, LC Damping & TVS Surge (`CIR-INT05`, Priority 5)

* **Verifies:** `REQ-FUNC-48V-01`, `REQ-FUNC-48V-02`, `REQ-SAFE-48V-01`, `REQ-SAFE-48V-02`, `REQ-SAFE-48V-03`, `REQ-SAFE-DER-01`, `REQ-SAFE-DER-03`

> [!TIP]
> **Physical Intuition (`int05` — `FLT-08a` Hot-Plug & `FLT-08b` Load Dump):**
> Plugging a `54.6 V` battery into empty capacitors through wire inductance forms an **LC tank** that can ring toward $2 \times 54.6 \approx 109\text{ V}$! Conversely, when an arm suddenly stops drawing `60 A`, magnetic energy ($\frac{1}{2} L I^2$) stored in the cables tries to kick the voltage up. Bulk capacitors (`C117–C123`) plus damping (`R112/C116`) soak up that kick so the bus stays below the `60 V` motor limit.
* **DUT Ports:** `48V_BATTERY 48V_ACTUATOR 48V_LARM_FUSED 48V_RARM_FUSED GNDPWR`
* **Topology Note:** Explicitly models live [MOTOR_RAIL.kicad_sch](../../circuits/PDB_MERGED/MOTOR_RAIL.kicad_sch) layout — `C103`/`C109` (`2×470 µF 100 V` + `4×4.7 µF` + `2×100 nF`) and `D103` (`SMCJ58A`) sit on `48V_ACTUATOR`, while `D101` and `D102` (`SMCJ58A`) sit downstream of `U101`/`U102` and the external `J107–J110` 32 A gPV fuse loops (`L_fuse_loop = 50–150 nH`).
* **Stage-1 Closed-Form Hand Equations (`25 °C` Nominal):**
  * Total bus capacitance $C_{\text{tot}} \approx 959\,\mu\text{F}$; with `L_har = 250 nH`: $f_f = \frac{1}{2\pi\sqrt{L_{\text{har}} C_{\text{tot}}}} \approx \mathbf{10.3\text{ kHz}}$, $R_0 = \sqrt{\frac{L_{\text{har}}}{C_{\text{tot}}}} \approx \mathbf{16.1\text{ m}\Omega}$.
  * With parallel electrolytic ESR (`50 mΩ / 2 = 25 mΩ`) + harness `R_har` (`25 mΩ`): $\zeta = \frac{R_s}{2 R_0} \approx \mathbf{1.55} > 0.5$ (check low-ESR corner `20 mΩ` + `L_har = 500 nH` where $R_0 = 22.8\text{ m}\Omega$, $\zeta \approx 0.44$!).
  * Load-dump stored harness energy (`60 A`, `500 nH`): $W_L = \frac{1}{2} (500\text{ nH})(60\text{ A})^2 = 0.90\text{ mJ}$ (plus motor phase/cable inductance sweep up to `5–20 µH` for arm-stall surge stress).
  * `R111` (`33k 1206` in Rev 2; upgraded from Rev 1 `22k`) at `54.6 V`: $P_{R111} = \frac{(54.6 - 2.0)^2}{33\text{k}} = \mathbf{0.0838\text{ W}}$ (`33.5%` of `0.25 W` 1206 rating — `PASS`!).

| Test ID | Analyses & Stimulus | Key `.meas` Metrics | Pass / Fail Acceptance Criterion |
| :--- | :--- | :--- | :--- |
| **`TC-INT05-NOM`** | `.op` (`54.6 V`); `.ac` (`10 Hz–1 MHz`) across `L_har` `100–500 nH`, `ESR` `20–150 mΩ`, and Al-Elec dry-out (`C×0.3`, `ESR×10`) | `p_r111_54v6`, `i_d103_54v6`, `lc_peak_db`, `z_out_max` | LC damping $\zeta > 0.5$ (resonant peaking $< 3\text{ dB}$); `D101–D103` standoff leakage $< 5\,\mu\text{A}$ at `54.6 V`; flag `R111` if $P_D > 50\%$ rated. |
| **`TC-INT05-FLT`** | **`FLT-08a`:** `54.6 V` XT90-S hot-plug (`1 µs` rise) through `100–500 nH` / `10–50 mΩ` into discharged `C103`/`C109` (both nominal & `20 mΩ` low-ESR).<br/>**`FLT-08b`:** `60 A → 0 A` total arm-stall release & `32 A → 0 A` single-arm release through `J107–J110` loop inductance under `default_trap.inc`. | `v_48v_pk`, `v_larm_pk`, `i_inrush_pk`, `p_d103_pk`, `p_d101_pk`, `e_tvs_tot` | `C103`/`C109` peak voltage **$\le 80\text{ V}$** (`80%` of `100 V`); `SMCJ58A` pulse power **$\le 65\%$** of datasheet $P_{PP}(t_p)$ curve; log bus peak vs. `60 V` motor limit for `GAP-A-04`. |
