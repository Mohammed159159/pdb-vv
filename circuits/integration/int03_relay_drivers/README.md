# `CIR-INT03` — 12 V Servo & 5 V Switched Relay Drivers (`int03_relay_drivers`)

Extracted from `circuits/PDB_MERGED/THE_12V.kicad_sch` (`Q201/Q204` servo channel, `R227/LED201`, `D201`) and `circuits/PDB_MERGED/5V_Rail.kicad_sch` (`Q401`, `F402`, `F403`, `D402`, `R405/LED401`, `R406/LED402`) into isolated DUT `.subckt INT03_RELAY_DRIVERS`.

## 1. Stage-1 Closed-Form Analytical Baseline (`25 °C` Nominal)

### 1.1 12 V Servo Non-Inverting BJT Driver (`Q201 PN2222A` + `Q204 BC557B`)
- **ON (`RLY_LGRIP = 3.3 V`):**
  $$I_{B,Q201} \approx \frac{3.3 - 0.7}{4.7\text{k}} - \frac{0.7}{10\text{k}} = \mathbf{0.483\text{ mA}}$$
  $Q_{201}$ saturates ($V_{CE(\text{sat})} \approx 0.04\text{ V}$):
  $$I_{B,Q204} \approx \frac{5.0 - 0.7 - 0.04}{4.7\text{k}} - \frac{0.7}{10\text{k}} = \mathbf{0.836\text{ mA}}$$
  $Q_{204}$ saturates ($V_{EC(\text{sat})} \approx 0.04\text{ V}$), driving `LGRIP_IN` through `R224 = 100 Ω`:
  - At `R_relay = 1.0 kΩ`: $V_{\text{LGRIP\_IN}} \approx (5.0 - 0.05) \times \frac{1000 \parallel 10000}{100 + (1000 \parallel 10000)} = \mathbf{4.46\text{ V}} \ge 4.2\text{ V}$.
  - At `R_relay = 10.0 kΩ`: $V_{\text{LGRIP\_IN}} \approx 4.95 \times \frac{5000}{5100} = \mathbf{4.85\text{ V}} \ge 4.2\text{ V}$.
- **OFF / High-Z (`RLY_LGRIP = 0 V` or floating):** `R201 = 10k` holds $V_{BE,Q201} \approx 0\text{ V}$; `R228 = 10k` holds $Q_{204}$ OFF; `R234 = 10k` pulls `LGRIP_IN` to `0.00 V <= 0.2 V`.

### 1.2 5 V Switched Low-Side Driver (`Q401 2N7002`)
- **ON (`RELAY_PIN = 3.3 V`, `R_relay = 1 kΩ` pull-up to `5 V`):** Gate $V_{GS} = 3.3 \times \frac{10000}{10000 + 220} = \mathbf{3.229\text{ V}}$, $R_{DS(\text{on})} \approx 2.6\,\Omega$ $\implies$ $V_{\text{RELAY\_IN}} \approx 5.0 \times \frac{2.6}{1002.6} = \mathbf{0.013\text{ V}} \le 0.30\text{ V}$.
- **OFF / High-Z (`RELAY_PIN = 0 V` or floating):** `R404 = 10k` pulls $V_{GS} \approx 0\text{ V}$, holding $I_{\text{leak}} \ll 10\,\mu\text{A}$.

### 1.3 Status Indicators & `FLT-07` 5 V Branch Short (`F403` `0.75 A` PTC)
- `R227` (`4.7k` on `12V_BUCK`): $I = \frac{12.0 - 2.0}{4700} = 2.13\text{ mA}$, $P_{R227} = \mathbf{21.3\text{ mW}}$ (`17%` of `0.125 W`).
- `R405`/`R406` (`1k` on `5 V`): $I = \frac{5.0 - 2.0}{1000} = \mathbf{3.00\text{ mA}}$, $P = \mathbf{9.0\text{ mW}}$.
- `FLT-07` (`50 mΩ` short on `5V_ARM_L` through `R_src=25m`, `F402=25m`, `F403_cold=250m`):
  $$I_{\text{short}} \approx \frac{5.0}{0.025 + 0.025 + 0.250 + 0.050} = \mathbf{14.29\text{ A}}$$
  ($19.0\times$ `0.75 A` PTC hold vs only $3.6\times$ `F402` `4 A` — clears `F403` in `< 5 ms` without blowing `F402`).
