# WCCA Verification Funnel

Every critical block passes through these ordered gates before hardware can be considered simulation-verified — and physical **HIL bench testing** is still required to close method **`T`** requirements.

```mermaid
flowchart TD
    G0["1. Hand Math & Model Qualification<br/>(u01–u05 curve tracers + Sim.Pins audit)"]
    G1{"2. Stage-1 Dual-Method Gate<br/>|SPICE - Hand Math| <= 5% ?"}
    G1_FIX["STOP: Fix netlist, pin map,<br/>parasitics, or model error"]
    G2["3. OAT Sensitivity Sweep (2N runs)<br/>Rank dominant parameters & sign"]
    G3["4. Option 1: Deterministic EVA<br/>(0 / 25 / 85 °C, coupled globals)"]
    G4{"EVA passes<br/>all limits?"}
    G5["5. Option 5: Screened 2^k + MC<br/>(k <= 5, n=200–500 PI or n>=2223 DFI)<br/>Quantify exceedance & ECO fix"]
    G6["6. FMEA Fault Injection (FLT-01..09)<br/>+ Single-Point / Latent 2-Fault Checks"]
    G7["7. EEE Derating & Thermal Audit<br/>(IPC-9592B + ECSS 5.3.2g-h protection rule)"]
    G8["8. Physical HIL Bench Bring-Up<br/>(Report 03: SIM_PASS -> PASS)"]

    G0 --> G1
    G1 -- "No (> 5%)" --> G1_FIX --> G0
    G1 -- "Yes (<= 5%)" --> G2 --> G3 --> G4
    G4 -- "Yes" --> G6
    G4 -- "No" --> G5 --> G6
    G6 --> G7 --> G8
```

> [!TIP]
> **Physical Intuition — Why not just run 10,000 random Monte Carlo shots right away?**
> Random Monte Carlo alone often *misses* rare extreme corners and gives you zero insight into *which* part caused a problem. By doing hand math → OAT sensitivity → deterministic EVA first, you immediately know both the worst-case boundary **and** which single resistor or reference to upgrade.

Related: [Standards Tailoring](../../standards.md) · [Master Test Plan](../../03-tests/README.md).
