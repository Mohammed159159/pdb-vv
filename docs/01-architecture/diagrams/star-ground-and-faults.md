# Star-Ground (`NT101`) & Key Fault Paths (`FLT-01` – `FLT-08`)

How **Larry PDB (`PDB_MERGED`, Rev 2)** separates noisy high-current returns (`GNDPWR`) from quiet sensing/logic ground (`GNDA`), joined at **only one physical tie (`NT101`)**, alongside the major fault-injection paths tested in `int01`–`int05` and `sys01`–`sys03`.

```mermaid
flowchart TB
    subgraph PWR_DOM["Power & Actuation Domain (GNDPWR)"]
        B48["48V_BATT (13S 54.6V max)<br/>J103 XT90-S + R112/C116 Damper"]
        LARM["48V_LARM / RARM<br/>U101/U102 + J107-J110 + C117-C123<br/>D101/D102/D103 SMCJ58A"]
        B19J["19V_JET_BUS (J301)<br/>D301 SMBJ22A + Q301 IRF4905<br/>OVP ~19.86V (RV301)"]
        B19P["19V5_PD_BUS (J304)<br/>D308 SMBJ22A + Q303 IRF4905<br/>OVP ~20.86V (RV302)"]
        B12["12V_BUCK (J205, 25A)<br/>D201 1.5KE15A + F205 ESTOP_LOOP<br/>Q201-Q206 Relay Drivers (J212)"]
        B5["5V Rail (J405, 7.5A)<br/>D402 SMBJ6.0A + F402/F403-F406<br/>J409 Relay Module"]
    end

    subgraph ANA_DOM["Quiet Logic & Sense Domain (GNDA)"]
        LDO["3V3_RAIL (U501 AMS1117-3.3)<br/>C501 50V X7R + C503 16V Al-Elec<br/>F501 PTC + SCR Crowbar (Q501/U502)"]
        CLAMPS["11x BAT54S Clamps<br/>D104-D107, D202-D203,<br/>D304-D307, D403"]
        ESP["ESP32-S3-DevKitC-1 + ADS1115<br/>(Separate internal 3.3V reg via D601)"]
        Q401["Q401 2N7002 Low-Side Driver<br/>(Source on GNDA -> J409 GNDPWR)"]
    end

    NT["NT101 Star-Ground NetTie<br/>(ONLY GNDPWR <-> GNDA Join)<br/>Model: 5 mOhm + 5 nH (sys01)"]

    B48 --> LARM
    B48 -.->|"FLT-08a/b: Hot-plug<br/>& 60A arm release"| LARM
    B48 -.->|"FLT-01: Off-board buck short<br/>(54.6V into 19V buses)"| B19J
    B48 -.->|"FLT-01"| B19P
    B19J -.->|"FLT-02: Slow ramp<br/>FLT-07: Output short"| B19J
    B48 -.->|"FLT-04: 94V surge via R109"| CLAMPS
    B12 -.->|"FLT-03: 21-25V OV<br/>via ESTOP_OK"| CLAMPS
    B19J -.->|"ADC_V19 via R307/R308"| CLAMPS
    B5 --> LDO
    B5 -.->|"FLT-05: U501 IN-OUT short<br/>(Q501 BT151 crowbar latches)"| LDO
    B5 -.->|"FLT-07: F403 0.75A short"| B5
    CLAMPS --> ESP
    ESP -->|"GPIO14"| Q401
    Q401 -.->|"FLT-06a/b: Cross-ground<br/>bounce & brownout"| B5
    PWR_DOM --- NT --- ANA_DOM
```

> [!TIP]
> **Physical Intuition — Why does `NT101` matter so much?**
> Every PCB copper trace has resistance and inductance. If `60 A` of motor return current flows through the *same* copper strip as the `ADS1115` ground, Ohm's law ($V = IR + L\,di/dt$) makes your "0 V" reference jump by hundreds of millivolts! Separating `GNDPWR` and `GNDA` and meeting at **one** point (`NT101`) keeps motor noise out of your sensors and prevents false relay triggers.

Related: [Architecture Breakdown](../breakdown.md) · [System Tests](../../03-tests/system.md).
