# 02 — EEE Stress & Derating Audit

Tailored IPC-9592B / ECSS-Q-ST-30-11C Rev. 2 stress audit (`80% V`, `75% Vgs`, `50% P`, `80% Al-Elec V`, $T_J \le 110\,^\circ\text{C}$).
Per `ECSS 5.3.2g–h`, protection components must maintain full derating during worst-case fault activation.

## Slice 1 (`CIR-INT01`: `19V_RAIL` OVP Components)

| RefDes | Part / Value | Class / Package | Rated Max (AMR) | Derated Limit | Worst-Case Stress (SS / Fault) | Load Ratio | Status | Engineering Notes |
| :--- | :--- | :--- | :--- | :--- | :--- | :---: | :---: | :--- |
| `Q301` | `IRF4905` | P-MOSFET / TO-220 | `-55 V`, `±20 Vgs`, `74 A` | `44.0 V`, `15.0 Vgs` | SS `0.09 V` / `0.137 W`; `FLT-01` **`49.20 V`** | **`89.5%` Vds** | **FAIL (`FLT-01`)** | Exceeds 80% (`44 V`) and approaches `-55 V` AMR; upgrade to `IRF9540N` |
| `Q301 (alt)` | `IRF9540N` | P-MOSFET / TO-220 | `-100 V`, `±20 Vgs`, `23 A` | `80.0 V`, `15.0 Vgs` | SS `0.92 W`; `FLT-01` **`49.32 V`** | **`49.3%` Vds** | **PASS (add heatsink)** | Safe `Vds` margin under `54.6 V` short; requires small TO-220 heatsink (`~1–1.4 W` at `85 °C`) |
| `Q303` | `IRF4905` | P-MOSFET / TO-220 | `-55 V`, `±20 Vgs`, `74 A` | `44.0 V`, `15.0 Vgs` | SS `0.376 W`; `FLT-01` **`52.19 V`** | **`94.9%` Vds** | **FAIL (`FLT-01`)** | Same `54.6 V` buck-short `Vds` breach; recommend `IRF9540N` + heatsink |
| `R319`, `R327` | `4.7k` | Resistor / `0805` | `0.125 W`, `150 V` | `0.0625 W`, `120 V` | SS `0 W`; `FLT-01` **`0.573 W`** | **`458%` P** | **FAIL (`FLT-01`)** | Sustained `54.6 V` fault dissipates `~0.56 W` in `0805`; upgrade to `≥ 1 W` (or add series clamp/resistor) |
| `R320`, `R328` | `10k` | Resistor / `0805` | `0.125 W`, `150 V` | `0.0625 W`, `120 V` | SS `0.005 W`; `FLT-01` **`0.298 W`** | **`238%` P** | **FAIL (`FLT-01`)** | Sustained `54.6 V` fault dissipates `~0.30 W` in `0805`; upgrade to `≥ 0.5–1 W` (or `1206` pair) |
| `Q302`, `Q304` | `BC557B` | PNP BJT / TO-92 | `Vceo=45 V`, `Vcbo=50 V`, `0.5 W` | `36.0 V`, `0.25 W` | `FLT-01` peak `Vce=11.88 V` | **`26.4%` Vce** | **CHECK** | Monitor transient turn-on `Vce` at `54.6 V`; `2N5401` (`-150 V`) eliminates `Vce` risk |
| `U301`, `U302` | `TL431` | Shunt Ref / SOT-23 | `Vka=36 V`, `Ik=100 mA` | `28.8 V`, `75 mA` | `FLT-01` peak `Vka=19.60 V` | **`54.4%` Vka** | **PASS** | Clamped near `~2–3 V` while regulating, but transient overshoot on fast `5 us` edge must stay `< 28.8 V` |
| `D302`, `D303` | `MM1Z12` | Zener / SOD-123 | `12 V`, `0.5 W` | `0.25 W` | SS `~8 mW` (`0.7 mA`); `FLT-01` `0 W` (OFF) | `1.6%` P | **PASS** | Holds `Vgs ≈ -11.5..-12 V` cleanly (`< 75%` of `20 V`) |
| `C301` | `470uF 35V` | Al-Elec / Radial | `35 V` | `28.0 V` | `19.0 V` nom (`25 V` slow ramp) | `54.3%` nom (`71.4%` @25V) | **PASS** | Well inside `80%` (`28 V`) steady rating; `54.6 V` buck fault exceeds `35 V` cap rating (non-protection part) |
| `C304`, `C306` | `100uF 35V` | Al-Elec / Radial | `35 V` | `28.0 V` | `≤ 21.0 V` protected output | `60.0%` | **PASS** | Protected downstream of OVP switches |

## Slice 2 (`CIR-INT02`: ADC, E-Stop Clamps & Telemetry Components)

| RefDes | Part / Value | Class / Package | Rated Max (AMR) | Derated Limit | Worst-Case Stress (SS / Fault) | Load Ratio | Status | Engineering Notes |
| :--- | :--- | :--- | :--- | :--- | :--- | :---: | :---: | :--- |
| `R111` | `22k` (`48V` LED) | Resistor / `1206` | `0.250 W`, `200 V` | `0.125 W`, `160 V` | SS @ `54.6 V`: **`0.1261 W`** | **`50.4%` P** | **FAIL (`SS > 50%`)** | Exceeds 50% `1206` power budget (`0.125 W`) at `54.6 V`; increase to `27k–33k` or `0.5 W` `1206` |
| `D104` | `BAT54S` | Dual Schottky / `SOT-23` | `V_R=30 V`, `I_F=200 mA` | `24.0 V`, `150 mA` | `FLT-04` `94 V`: `Vpin=3.5004 V`, `~97 uA` | `0.06%` I_F | **PASS** | Clamps `BUS_VOLTAGE` safely `<= 3.6 V` during `94 V` load dump |
| `R109` | `200k 1%` | Resistor / `0805` | `0.125 W`, `150 V` | `0.0625 W`, `120 V` | SS `54.6 V`: `0.0135 W`; `FLT-04` `94 V`: `0.041 W` | `65.6%` P / `62.7%` V | **PASS (pulse) / CHECK** | `94 V` transient pulse `< 0.5 W` pulse rating; steady `54.6 V` is `21.6%` |
| `R204/R210` | `33k / 10k` | Resistor / `0805` | `0.125 W`, `150 V` | `0.0625 W`, `120 V` | `FLT-03` `25 V`: `P_R204 ~ 13.7 mW`; `ESTOP_OK` **unclamped** | `21.9%` P (`Pin FAIL`) | **FAIL (Clamp Missing)** | `R204` power safe, but missing external `BAT54S` exposes `GPIO15` to `3.9351 V > 3.6 V` |
| `R307/R308` | `100k / 12k 1%` | Resistor / `0805` | `0.125 W`, `150 V` | `0.0625 W`, `120 V` | `FLT-01` `54.6 V`: `0.0258 W`; `ADC_V19` **unclamped** | `41.3%` P (`Pin FLAG`) | **FLAG (Clamp Missing)** | Resistor dissipation safe, but missing `BAT54S` pushes `GPIO6` to `3.9450 V > 3.6 V` |
| `R101–R108`, `TH101` | `10k`, `NTC B3950` | `0805` / `MF52` | `0.125 W` / `0.10 W` | `0.0625 W` / `0.05 W` | `< 1.1 mW` across `0..85 °C` | `< 2.5%` P | **PASS** | Well inside all static & thermal derating bounds |
