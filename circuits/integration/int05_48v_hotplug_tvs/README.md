# `CIR-INT05` — 48 V Hot-Plug, LC Filter Damping & `SMCJ58A` TVS Clamping (`int05_48v_hotplug_tvs`)

Extracted from `circuits/PDB_MERGED/MOTOR_RAIL.kicad_sch` for isolated DUT `.subckt` simulation (`INT05_48V_HOTPLUG_TVS`).

## 1. Extracted Topology & Global Interface Ports

**Subcircuit Ports (5):**
1. `V48_BATTERY` — XT90-S battery input (`J103.2`) feeding primary current shunt `U104` (`0.1 mΩ` `ACS758xCB-050B`).
2. `V48_ACTUATOR` — Main 48 V actuator bus downstream of `U104`, hosting bulk electrolytics `C103`/`C109` (`2 × 470 µF 100 V`), damping leg `R112` (`0.22 Ω 7 W`) + `C116` (`47 µF 100 V`), MLCC bypasses `C104/C105/C110/C111` (`4 × 4.7 µF 100 V X7R`) + `C106/C112` (`2 × 100 nF 100 V X7R`), bus TVS `D103` (`SMCJ58A`), and indicator `R111` (`33 kΩ 1206`) + `LED101`.
3. `V48_LARM_FUSED` — Left arm output (`J101.2`) downstream of `U101` (`0.1 mΩ`), off-board `32 A` gPV fuse loop `J107–J108` (`F101 = 2 mΩ`, `L101 = 100 nH`), local TVS `D101` (`SMCJ58A`), and post-fuse caps `C117/C118` (`2 × 470 µF 100 V`) + `C122` (`4.7 µF 100 V X7R`).
4. `V48_RARM_FUSED` — Right arm output (`J102.2`) downstream of `U102` (`0.1 mΩ`), off-board `32 A` gPV fuse loop `J109–J110` (`F102 = 2 mΩ`, `L102 = 100 nH`), local TVS `D102` (`SMCJ58A`), and post-fuse caps `C119/C121` (`2 × 470 µF 100 V`) + `C123` (`4.7 µF 100 V X7R`).
5. `GNDPWR` — High-current power ground return (tied to `0` externally in test harnesses).

## 2. Stage-1 Hand-Calculation Baseline (Before SPICE)

### 2.1 Total Bus Capacitance & Input LC Filter Damping
$$C_{\text{tot}} = 2 \times 470\,\mu\text{F} + 4 \times 4.7\,\mu\text{F} + 2 \times 100\text{ nF} = 940 + 18.8 + 0.2 = \mathbf{959.0\,\mu\text{F}}$$

- **Nominal harness (`L_har = 250 nH`, `R_har = 25 mΩ`, `C103`/`C109` `ESR = 50 mΩ` each $\to 25\text{ m}\Omega$ parallel):**
  $$f_f = \frac{1}{2\pi\sqrt{L_{\text{har}} C_{\text{tot}}}} = \frac{1}{2\pi\sqrt{250\text{ nH} \times 959\,\mu\text{F}}} = \mathbf{10.28\text{ kHz}} \approx 10.3\text{ kHz}$$
  $$R_0 = \sqrt{\frac{L_{\text{har}}}{C_{\text{tot}}}} = \sqrt{\frac{250\text{ nH}}{959\,\mu\text{F}}} = \mathbf{16.15\text{ m}\Omega} \approx 16.1\text{ m}\Omega$$
  $$\zeta_{\text{nom}} = \frac{R_{\text{har}} + \text{ESR}_{\parallel}}{2 R_0} = \frac{25\text{ m}\Omega + 25\text{ m}\Omega}{2 \times 16.15\text{ m}\Omega} = \mathbf{1.55} > 0.5 \quad (\text{well damped, } < 3\text{ dB peaking})$$

- **Low-ESR / high-inductance corner (`L_har = 500 nH`, `R_har = 10 mΩ`, `C103`/`C109` `ESR = 20 mΩ` each $\to 10\text{ m}\Omega$ parallel):**
  $$R_{0,500\text{nH}} = \sqrt{\frac{500\text{ nH}}{959\,\mu\text{F}}} = \mathbf{22.83\text{ m}\Omega}$$
  $$\zeta_{\text{low-ESR}} = \frac{10\text{ m}\Omega + 10\text{ m}\Omega}{2 \times 22.83\text{ m}\Omega} = \mathbf{0.438} \approx 0.44 < 0.5 \quad (\text{underdamped resonant peaking risk!})$$

- **Al-Elec dry-out corner (`C_elec × 0.3 = 282 µF`, `ESR × 10 = 500 mΩ` each $\to 250\text{ m}\Omega$ parallel):**
  Bulk capacitance drops to $282 + 19 = 301\,\mu\text{F}$, pushing bulk resonance toward $\sim 18.4\text{ kHz}$ with heavy electrolytic resistive damping ($\zeta_{\text{bulk}} > 3$), while the $19\,\mu\text{F}$ MLCC bank creates a secondary high-frequency impedance peak near $51.6\text{ kHz}$ ($R_{0,\text{MLCC}} \approx 162\text{ m}\Omega$ at $500\text{ nH}$).

### 2.2 Quiescent Power & TVS Standoff Leakage (`54.6 V` 13S Full Charge)
- **`R111` (`22 kΩ`, `1206` `0.25 W` rated, `0.125 W` 50% derated limit) + `LED101` (`V_F ≈ 2.0 V`):**
  $$P_{R111} = \frac{(54.6 - 2.0)^2}{22000} = \mathbf{0.1258\text{ W}} \quad (\mathbf{50.3\%}\text{ of }0.25\text{ W} \text{ — borderline } > 0.125\text{ W})$$
- **`D101–D103` (`SMCJ58A`, `V_RWM = 58.0 V`):**
  At `54.6 V` (`< 58.0 V` standoff), $I_R \approx 0.55\,\mu\text{A} \ll 5\,\mu\text{A}$ (zero nuisance TVS heating).

### 2.3 Inductive Load-Dump Energy & `SMCJ58A` $P_{PP}(t_p)$ Margin (`FLT-08b`)
- **Total arm stall release (`60 A → 0 A`, `L_har = 500 nH`):**
  $$W_{L,500\text{nH}} = \frac{1}{2} L_{\text{har}} I^2 = \frac{1}{2} (500\text{ nH})(60\text{ A})^2 = \mathbf{0.90\text{ mJ}}$$
- **Single-arm `5 µH` motor-lead inductive release (`32 A → 0 A`):**
  $$W_{L,5\mu\text{H}} = \frac{1}{2} (5\,\mu\text{H})(32\text{ A})^2 = \mathbf{2.56\text{ mJ}}$$
  Because `D101`/`D102` sit downstream of `U101`/`U102` and `J107–J110` (`L_fuse_loop = 100 nH`) with zero local bulk capacitance on `V48_LARM_FUSED`/`V48_RARM_FUSED`, inductive arm release forces current directly through `D101`/`D102` (`V_clamp ~ 70–105 V > 60 V` motor limit, cross-referenced to `GAP-A-04`), while `C103`/`C109` (`959 µF`) buffers `V48_ACTUATOR` (`0.90 mJ` raises `54.6 V` bus by $< 0.02\text{ V}$).
