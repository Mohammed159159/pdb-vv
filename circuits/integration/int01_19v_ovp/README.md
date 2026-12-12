# `CIR-INT01` — 19V Dual OVP & Pass-Switch Integration Circuit (`int01_19v_ovp`)

Extracted verbatim from `circuits/PDB_MERGED/rail_19v.kicad_sch` for isolated DUT `.subckt` simulation (`INT01_19V_OVP`).

## 1. Extracted Topology & Global Interface Ports

**Subcircuit Ports (7):**
1. `19V_BUS` — Unprotected 19 V input bus after bulk bank (`C301=470u`, `C302=10u`, `C303=10u`) and bus TVS (`D301=SMBJ20A`).
2. `19V_JET` — Protected Jetson Orin Nano / NX output (`F303 -> Q301 -> C306/C307`, bled by `R302=10k`).
3. `19V_PD` — Protected ProDesk output (`F302 -> Q303 -> C304/C305`, bled by `R301=10k`).
4. `JET_PWR_OK` — Jetson power-good sense divider (`R321=100k` / `R322=18k` / `C315=100n`, ref `GNDA`).
5. `PD_PWR_OK` — ProDesk power-good sense divider (`R329=100k` / `R330=18k` / `C316=100n`, ref `GNDA`).
6. `GNDPWR` — Power ground return.
7. `GNDA` — Analog sense return (tied to `GNDPWR` externally in test harnesses).

## 2. Stage-1 Hand-Calculation Baseline (Before SPICE)

### 2.1 Nominal OVP Trip Thresholds (`TL431` `Vref = 2.495 V`, 25 °C)
Neglecting pre-trip `I_KA` and fuse drop at zero load:
$$V_{\text{trip}} = V_{\text{ref}} \left(1 + \frac{R_{\text{top}}}{R_{\text{bot}}}\right)$$

- **Jetson branch (`U301`, `R315 = 68 kΩ`, `R316 = 1.2 kΩ`, `R317 = 10 kΩ`):**
  $$V_{\text{trip,jet}} = 2.495 \left(1 + \frac{68000 + 1200}{10000}\right) = 2.495 \times 7.92 = 19.7604\text{ V} \approx \mathbf{19.760\text{ V}}$$
  Note: At `3.0 A` load, `F303` (`30 mΩ`) adds `90 mV` upstream between `19V_BUS` and `19V_JET_F`.
- **ProDesk branch (`U302`, `R323 = 68 kΩ`, `R324 = 6.2 kΩ`, `R325 = 10 kΩ`):**
  $$V_{\text{trip,pd}} = 2.495 \left(1 + \frac{68000 + 6200}{10000}\right) = 2.495 \times 8.42 = 21.0079\text{ V} \approx \mathbf{21.008\text{ V}}$$

### 2.2 `PWR_OK` Telemetry Dividers (`19V_BUS = 19.0 V`)
$$V_{\text{PWR\_OK}} = V_{\text{OUT}} \cdot \frac{R_{322}}{R_{321} + R_{322}} = 19.0 \cdot \frac{18000}{100000 + 18000} = \mathbf{2.898\text{ V}}$$
Same divider (`R329 = 100 kΩ`, `R330 = 18 kΩ`) gives `2.898 V` on `PD_PWR_OK`.

### 2.3 Pass-MOSFET Steady-State Dissipation (`19.0 V`, Gate Clamped by `MM1Z12` at `~11.8–12.0 V`)
- **Jetson (`I_JET = 3.0 A` nominal):**
  - `IRF4905` (`R_DS(on),25C ≈ 20 mΩ` max, `~15.3 mΩ` SPICE `u02`): $P_{Q301} = 3.0^2 \times 0.020 = \mathbf{0.180\text{ W}}$ (`0.138 W` SPICE typ).
  - `IRF9540N` (`R_DS(on),25C ≈ 117 mΩ` max, `~106.3 mΩ` SPICE `u02`): $P_{Q301,9540} = 3.0^2 \times 0.117 = \mathbf{1.053\text{ W}}$ (`0.957 W` SPICE typ).
- **ProDesk (`I_PD = 4.74 A` / `90 W` max, or `5.0 A` test load):**
  - `IRF4905` at `5.0 A`: $P_{Q303} = 5.0^2 \times 0.020 = \mathbf{0.500\text{ W}}$ (`0.383 W` SPICE typ).

### 2.4 Input Filter & Cable Harness Resonance (`L_src = 250 nH`, `C301 = 470 uF`, `ESR = 30 mΩ`)
- Resonant frequency: $f_0 = \frac{1}{2\pi\sqrt{L_{\text{src}} C_{\text{tot}}}} \approx \frac{1}{2\pi\sqrt{250\text{ nH} \times 490\,\mu\text{F}}} \approx \mathbf{14.4\text{ kHz}}$
- Characteristic impedance: $Z_0 = \sqrt{L_{\text{src}} / C_{\text{tot}}} \approx \mathbf{22.6\text{ m}\Omega}$
- Damping ratio (dominated by ceramic + bulk ESR): $\zeta = \frac{\text{ESR}}{2 Z_0} > 0.65 \implies$ resonant peaking **< 3 dB** (unpeaked).

### 2.5 `FLT-01` Buck-Short Stress Estimates (`54.6 V` Fault on `19V_BUS`, `D301` Open or Clamped)
- With `D301` open (or failed short-open under sustained upstream supply), `19V_BUS` rises to `54.6 V`:
  - `Q301`/`Q303` open pass-FETs see `|V_DS| ≈ 54.6 V` (exceeding `IRF4905` `80%` derated `44.0 V` limit and right at `-55 V` AMR; safe for `IRF9540N` `-100 V` / `80 V` derated).
  - Active OVP divider (`Q302` ON, `U301` regulating `V_KA ≈ 2.5 V`, `V_BE ≈ 0.7 V`):
    - `R319` (`4.7 kΩ`, `0805` `0.125 W`): $P_{R319} \approx \frac{(54.6 - 0.7 - 2.5)^2}{4700} \approx \mathbf{0.562\text{ W}}$ (`450%` of `0.125 W` rated!).
    - `R320` (`10 kΩ`, `0805` `0.125 W`): $P_{R320} \approx \frac{54.6^2}{10000} \approx \mathbf{0.298\text{ W}}$ (`238%` of `0.125 W` rated!).
    - `U301` `V_KA` / `Q302` `V_CE` transient overshoot on `5 us` rising edge must also be checked against `28.8 V` (`80% × 36 V`) and `36.0 V` (`80% × 45 V`).
