# Larry PDB — Functional Breakdown & Testbench Partitioning

This document defines the functional architecture, 100% component accounting, cross-domain interface boundaries, testbench decomposition (`CIR-U01`–`CIR-SYS03`), and parasitic/grounding modeling baseline for **Larry PDB (`PDB_MERGED`, Rev 2 / `v2.1.0`, 7 active sheets + root, 273 unique non-power RefDes components)**. All partitioning and modeling rules follow [Standards Tailoring](../standards.md) (`TOR-2013-00297`, *Effective FMEAs* Ch. 5, and `ngspice` DUT isolation).

> [!TIP]
> **Physical Intuition — Why split one PCB into 13 tiny circuits?**
> If you simulate all 273 parts together, a microsecond hot-plug spike on the `48 V` rail fights with millisecond thermal ramps on `19 V` and kilohertz feedback loops on `3.3 V` — the solver either stalls or hides local failures. Partitioning lets every critical rail run in under a second so we can hammer it with hundreds of tolerance and fault sweeps!

---

## 1. System Power, Protection & Grounding Architecture

### 1.1 Block & Boundary Diagram (`PDB_MERGED` Rev 2)

```mermaid
flowchart LR
    subgraph EXT["Off-Board Sources & Loads (Outside PDB Boundary)"]
        BATT["13S Li-Ion Pack (54.6V max)<br/>+ F103 63A DC Breaker"]
        B19["Off-Board 48->19V Bucks<br/>(Split: Jetson & ProDesk)"]
        B12["Off-Board 48->12V Buck"]
        B5["Off-Board 48->5V Buck"]
        F_ARM["Off-Board 2x 32A gPV Fuses<br/>(via M5 Lugs J107-J110)"]
        ARMS["Left / Right 48V Arms (J101/J102)"]
        COMP["ProDesk (J302) & Jetson (J303)"]
        RM4V["Off-Board RM4V Relays (J212-J215)<br/>+ 3x 12V Servos (J201-J203)"]
        ESTOP_SW["E-Stop NC (J206) + Base PDB (J207)"]
        R5V_MOD["Off-Board 5V Relay (J408/J409)<br/>+ 4x Robot Logic Boards (J410-J413)"]
    end

    subgraph PDB["Larry PDB (PDB_MERGED Rev 2 — 273 On-Board Parts)"]
        subgraph S2["MOTOR_RAIL (59 parts)"]
            M48["J103 XT90-S -> U104 -> 48V_ACTUATOR<br/>C103/C109 (2x470uF) + R112/C116 Damper<br/>U101/U102 -> J107-J110 -> C117-C123 + D101-D103 (SMCJ58A)<br/>R111 = 33k 1206"]
            SENSE48["BUS_VOLTAGE (200k/10k + D104 BAT54S)<br/>3x ACS758 (/2 + D105-D107) -> J104 ADS1115 (I2C)<br/>R104/R105 = 10k; TH101 NTC -> GPIO1"]
            NT["NT101 NetTie_2<br/>(ONLY GNDA <-> GNDPWR Join)"]
        end

        subgraph S5["rail_19v (81 parts)"]
            OVP19["J301 -> 19V_JET_BUS (D301 SMBJ22A, Q301, RV301)<br/>J304 -> 19V5_PD_BUS (D308 SMBJ22A, Q303, RV302)<br/>Hyst (R331-334) + OVP Jumpers (J305/J308)"]
            SENSE19["PWR_OK (100k/18k) -> GPIO10/21<br/>ADC_V19 (100k/12k + D304), ADC_V5 (10k/10k + D306)<br/>ACS712-05B (+ D305/D307) -> GPIO4/5"]
        end

        subgraph S3["THE_12V (57) + ESTOP_ONOFF (12)"]
            R12["J205 XT60 -> F206 25A -> 12V_BUCK<br/>ACS712-30A (x2/3 + D203) -> D201 (1.5KE15A)<br/>3x 7.5A ATO + 470uF; TH201 -> GPIO2"]
            DRV12["3x Fail-Safe Drivers (GNDPWR)<br/>PN2222A + BC557 (Active-HIGH)"]
            ESTOP["F205 0.75A PTC -> ESTOP_LOOP<br/>R204/R210 (33k/10k + D202) -> ESTOP_OK (GPIO15)<br/>J211 ON/OFF Btn -> GPIO16"]
        end

        subgraph S6["5V_Rail (38 parts)"]
            R5["J405 XT60 -> F407 7.5A -> D402 (SMBJ6.0A) -> 5V<br/>Q401 (2N7002 on GNDA) -> J409 (GNDPWR)<br/>F402 4A -> 4x 0.75A PTC + LEDs; D403 BAT54S"]
        end

        subgraph S7["3V3_Rail (20 parts, GNDA)"]
            LDO33["U501 AMS1117-3.3 (C501 10uF 50V X7R,<br/>C503 22uF 16V Al-Elec) -> F501 WT-1206-050<br/>-> Active SCR Crowbar (Q501 BT151-600R, U502 TL431, Q502 BC557)"]
        end

        subgraph S8["MCU (6 parts, GNDA)"]
            ESP["5V -> F601 0.5A PTC -> D601 SS34 -> 5V_ESP<br/>ESP32-S3-DevKitC-1 (J601/J602)<br/>(Own internal 3.3V reg; NOT tied to PDB 3.3V)"]
        end
    end

    BATT -->|"E: 48V / 63A"| M48
    M48 <-->|"E: 48V_L/RARM"| F_ARM
    M48 -->|"E: 48V Fused"| ARMS
    B19 -->|"E: Split 19V"| OVP19
    OVP19 -->|"E: OVP-Protected"| COMP
    B12 -->|"E: 12V / 20A"| R12
    R12 -->|"E: 12V_BUCK"| ESTOP
    ESTOP <-->|"E: ESTOP_LOOP"| ESTOP_SW
    DRV12 -->|"D: L/RGRIP, HEAD_IN"| RM4V
    R12 -->|"E: 3x 7.5A"| RM4V
    B5 -->|"E: 5V / 7.5A"| R5
    R5 -->|"E: 5V_CONTROLLED"| R5V_MOD
    R5 -->|"E: 5V"| LDO33
    R5 -->|"E: 5V"| ESP
    LDO33 -->|"E: 3.3V Pull-ups & ADS1115"| SENSE48
    LDO33 -->|"E: 3.3V Pull-ups"| ESTOP
    SENSE48 -->|"D: I2C / NTC_48V"| ESP
    SENSE19 -->|"D: ADC1 / PWR_OK"| ESP
    ESTOP -->|"D: ESTOP_OK / BTN"| ESP
    ESP -->|"D: GPIO11-14"| DRV12
    ESP -->|"D: GPIO14 RELAY_PIN"| R5
```

> [!NOTE]
> **Schematic Rev 2 Highlights (Cross-Checked Against `PDB_MERGED_BOM_safety.csv`, 273 Parts):**
> - **Total `BAT54S` dual-Schottky clamps:** **11** (`D104–D107`, `D202–D203`, `D304–D307`, `D403`) — protecting every external/internal ADC and E-stop pin.
> - **Split `19 V` input & calibration:** `19V_JET_BUS` (`D301 SMBJ22A`, `RV301`) and `19V5_PD_BUS` (`D308 SMBJ22A`, `RV302`) with positive-feedback hysteresis (`R331–R334`) and OVP jumpers (`J305`/`J308`).
> - **`48 V` damping & arm release:** `R112` (`0.22 Ω 7 W`) + `C116` (`47 µF 100 V`), `R111 = 33 kΩ 1206`, and post-fuse arm caps `C117–C123` (`4×470 µF` + `2×4.7 µF 100 V`).
> - **`3.3 V` active SCR crowbar:** `Q501` (`BT151-600R`), `U502` (`TL431` TO-92), `Q502` (`BC557`), `C501` (`10 µF 50 V X7R 0805`), `C503` (`22 µF 16 V Al-Elec`), `F501` (`WT-1206-050 0.5A`).

### 1.2 100% Schematic Component Accounting (`TOR-2013-00297 §3.D`)

Every component in `PDB_MERGED` Rev 2 (**`273` unique non-power RefDes** — `0` discrepancies between schematics and [PDB_MERGED_BOM_safety.csv](../../circuits/PDB_MERGED/PDB_MERGED_BOM_safety.csv)) is assigned to a verification testbench or an out-of-SPICE inspection/derating audit:

| Sheet File | Parts | Functional Sub-Blocks | Primary Verification Assignment | Non-SPICE / Auxiliary Coverage |
| :--- | :---: | :--- | :--- | :--- |
| **`PDB_MERGED.kicad_sch`** *(Root)* | **0** | Hierarchy root sheet only | ERC & netlist integration check (`0` errors, `0` warnings) | Sheet connectivity audit (`I`) |
| **`MOTOR_RAIL.kicad_sch`** | **59** | 48 V input/bulk/damper/TVS (`J103`, `C103–C106`, `C109–C112`, `R112/C116`, `C117–C123`, `D101–D103`, `J101–J102`, `J107–J110`); current & voltage sense (`U101/102/104`, `R101–R110`, `D104–D107`, `J104`); `R104/105=10k`; NTC (`TH101/R130/C120`); star tie (`NT101`); indicator (`R111=33k`, `LED101`, `TP101–102`) | `CIR-INT05`, `CIR-INT02`, `CIR-SYS01`, `CIR-SYS03` | `R111`/`LED101` DC stress (`int05` `.op`); `J101–J103`, `J107–J110` ampacity & XT60/XT90 polarity (`I + A`) |
| **`THE_12V.kicad_sch`** | **57** | 12 V input/TVS/fuses/reservoirs (`J205`, `F206`, `C201`, `D201`, `F202–F204`, `C208–C213`, `J201–J203`, `J213–J215`); 3× relay drivers (`Q201–Q206`); current/NTC sense + `D203` (`BAT54S`) | `CIR-INT03`, `CIR-INT02`, `CIR-SYS02` | `R227`/`LED201` DC stress (`int03` `.op`); `F202–F204`, `F206` Python $I^2t$ check; `J205` XT60 polarity (`I`) |
| **`ESTOP_ONOFF.kicad_sch`** | **12** | E-stop loop (`F205`, `J206`, `J207`, `TP204`); `ESTOP_OK` divider + `D202` (`BAT54S`); ON/OFF button (`J211`, `R214/R215/C214`) | `CIR-INT02` (`FLT-03`), `CIR-SYS02`, `CIR-SYS03` | `F205` PTC curve (`A`); ERC clean (`ECO-10` closed) |
| **`rail_19v.kicad_sch`** | **81** | Split inputs (`J301` `19V_JET_BUS`, `J304` `19V5_PD_BUS`), `C301/C308`, `D301/D308` (`SMBJ22A`); Jetson & ProDesk OVP with hysteresis (`R331–334`), trimmers (`RV301–302`), jumpers (`J305/J308`); monitors + `D304–D307` (`BAT54S`) | `CIR-INT01`, `CIR-INT02`, `CIR-SYS01`, `CIR-SYS03` | `F302`/`F303` Python $I^2t$ check; `IRF4905` vs. `IRF9540N` comparison (`S + A`); `C301/C308` `35 V` rating FAIL flagged (`ECO-01`/Additional) |
| **`5V_Rail.kicad_sch`** | **38** | 5 V input/TVS/caps (`J405`, `F407`, `D402`, `C403–C405`, `R405`, `LED401`); switched 5 V driver & split (`Q401`, `F402–F406`, `LED402–405`); current sense + `D403` (`BAT54S`) | `CIR-INT03`, `CIR-INT02`, `CIR-SYS01`, `CIR-SYS02` | `F402`, `F403–F407` Python PTC/fuse curves (`A`); `LED401–405` DC stress |
| **`3V3_Rail.kicad_sch`** | **20** | LDO (`U501`), `C501` (`10uF 50V X7R 0805`), `C503` (`22uF 16V Al-Elec`), `C502/C504`, `F501` (`WT-1206-050`), active SCR crowbar (`Q501 BT151-600R`, `U502 TL431`, `Q502 BC557`, `R502–R507`), `R501`/`LED501` | `CIR-INT04`, `CIR-SYS02`, `CIR-SYS03` | `U502` TO-92 pinout check (`I`); `C503` ESR window check (`S + T`); `U501` Cu thermal path (`A + I`) |
| **`MCU.kicad_sch`** | **6** | ESP32-S3 sockets (`J601`, `J602`); anti-backfeed power entry (`F601`, `D601`, `C601–C602`) | Modeled as `adc_pin_esd.inc` boundary in `CIR-INT02/04`, `CIR-SYS02/03` | Pin assignment & strap/ADC1 compliance audit (`I`); `D601` Schottky hot leakage (`A`) |
| **Total** | **273** | **All 7 active sheets + root (`0` mismatches vs. BOM)** | **5 Unit + 5 Integration + 3 System DUTs** | **100% accounted for** |

---

## 2. Cross-Domain Interface Matrix (5 FMEA Domains)

Per *Effective FMEAs* Ch. 5 (`>= 50%` of field failures originate at interfaces), every cross-sheet interaction among the 24 global nets is classified as **`1` (Intended link — must be present)** or **`2` (Sneak / parasitic hazard — must NOT occur)** across Power (`P`), Thermal (`Th`), Signal (`S`), Test/EGSE (`E`), and HW/SW (`SW`) domains:

| Source \ Target | `MOTOR_RAIL_48V` | `19V_RAIL` | `12V_RAIL` + `ESTOP` | `5V_RAIL` | `3V3_RAIL` | `MCU` (`ESP32-S3`) |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **`MOTOR_RAIL_48V`** | — | **2 (P):** Shared `GNDPWR` return bounce across `NT101` (`sys01`) | **2 (P):** `60 A` step bounce on `GNDPWR` (`sys01`) | **2 (P):** `NT101` shift coupling into `Q401` (`sys01`) | **2 (P):** `94 V` surge through `R109`→`D104` back-feeding non-sinking `3.3V` (`FLT-04`, `sys03`) | **1 (S):** `I2C_SDA/SCL`, `NTC_48V`<br/>**2 (S):** `BUS_VOLTAGE` > `3.6 V` into `ADS1115` (`FLT-04`), open `R106–108` (`FLT-09`) |
| **`19V_RAIL`** | **2 (P):** Buck input returns to `48 V` battery | — | — | **1 (S):** `5V` sensed by `ADC_V5` (`R309/R310`) | — | **1 (S):** `JET/PD_PWR_OK`, `ADC_V19`, `ADC_V5`, `ADC_I_PD/JET`<br/>**2 (S):** `54.6 V` buck short pushes `ADC_V19` (`R307/R308`, unclamped) to `5.85 V` Thevenin at `GPIO6` |
| **`12V_RAIL` + `ESTOP`** | — | — | **1 (P):** `12V_BUCK` → `F205` → `ESTOP_LOOP` → `J212.1` | **1 (P):** `5V` supplies `Q204–Q206` emitters & `J216` (`ACS712`) | **1 (P):** `3.3V` feeds `R237` (`TH201`) & `R215` (`J211`) | **1 (S):** `ESTOP_OK`, `ON_OFF_BTN`, `12V_RAIL_CURRENT`, `NTC_12V`<br/>**2 (S):** `12V_BUCK` OV (`21–25 V`) drives `ESTOP_OK` to `~4.88 V > 3.6 V` (`FLT-03`, `sys03`) |
| **`5V_RAIL`** | **1 (P):** `5V` powers `U101/102/104` (`ACS758`) | **1 (P):** `5V` powers `J306/J307` (`ACS712-05B`) & `ADC_V5` | **1 (P):** `5V` powers `Q204–Q206` & `J216` | — | **1 (P):** `5V` feeds `U501` (`AMS1117-3.3`) | **1 (P/S):** `5V` → `F601`→`D601`→`5V_ESP`; `5V_RAIL_CURRENT`<br/>**2 (P/S):** `Q401` (`GNDA`) sinking `J409.3` (`GNDPWR`) across `NT101` (`sys01`) |
| **`3V3_RAIL`** | **1 (P):** `3.3V` powers `J104` (`ADS1115`), `R104/105`, `R130`, `D104` | — | **1 (P):** `3.3V` feeds `R237` & `R215` | **2 (P):** `U501` IN-OUT short dumps `5V` into `D501`/`F501` (`FLT-05`) | — | **2 (P/S):** Separate `3.3V` domain vs. ESP devkit's internal `3.3V` reg — `3.3V` fault pushes current through pull-ups `R104/105/130/215/237` into GPIOs (`FLT-05`, `sys02`, `sys03`) |
| **`MCU` (`ESP32-S3`)** | **1 (SW):** Reads `ADS1115` & `NTC_48V` (`85 °C` cutoff) | **1 (SW):** Logs `JET/PD_PWR_OK` LOW alarms | **1 (S):** `GPIO11–13` (`RLY_*`)<br/>**2 (S):** High-Z / boot / brownout must hold relays OFF (`FLT-06a`, `sys02`) | **1 (S):** `GPIO14` (`RELAY_PIN`)<br/>**2 (E):** USB cable `5V` blocked from back-feeding `5V` by `D601` | — | — |

---

## 3. Testbench Partitioning Rationale & `.subckt` Boundary Contract

### 3.1 Why Monolithic Simulation Is Rejected
Simulating all 8 sheets (`231` parts) as one SPICE deck fails for three engineering reasons:
1. **Multi-Timescale Stiffness:** Simultaneous `µs` hot-plug/buck-short edges (`int01`, `int05`), `ms` thermal/slow-ramp sweeps (`FLT-02`), and `kHz–MHz` LDO stability dynamics (`int04`) cause Newton-Raphson step collapse.
2. **Masked Local Hazards:** Monolithic power rails hide localized ESD back-feed (`FLT-04`), ground-bounce false triggers (`sys01`), and linear-region SOA hot-spots (`FLT-02`).
3. **Intractable WCCA Scaling:** Running OAT, EVA, $2^k$, and 300-run Monte Carlo sweeps requires fast, deterministic subcircuit runtimes (`< 1 s` per DC/AC run, a few seconds per transient).

### 3.2 Strict `.subckt` Isolation Contract (`circuits/` vs. `sim/` vs. `tests/`)
- **`circuits/` (DUT Only):** Contains pure KiCad DUT schematics with **zero test voltage sources, zero `.control` blocks, and zero `GND` power symbols** (preventing global node `0` from shorting `GNDA` to `GNDPWR`). All external connections use plain hierarchical/global labels matching the port tables below.
- **`sim/dut/` (Auto-Exported `.subckt`):** Generated deterministically by `scripts/export_subckts.py` via `kicad-cli sch export netlist --format spice`, sanitizing values (`MEG`, `u`, stripping `Ω`), hoisting `.include`/`.model`, and auto-parameterizing passives (`{val * ref_scale}`).
- **`tests/` (Harnesses & Config):** Instantiates the DUT `.subckt`, ties `GNDA` to node `0`, bridges `GNDPWR` via `0 V` DC ammeter (`V_nt101`) or `5 mΩ + 5 nH` (`sys01`), attaches reusable stimuli from `sim/stimuli/`, and declares requirements/pass-fail bounds in `config.yaml`.

### 3.3 Unit Qualification Circuits (`CIR-U01` – `CIR-U05`)
Run strictly at nominal (`25 °C` plus temperature corners for active checks) to verify vendor `.subckt` curves against datasheets, audit `Sim.Pins`, and populate `models/tolerances.yaml`:

| Circuit ID | Order | Folder | Target Parts | Explicit `.subckt` Ports | Risk Retired |
| :--- | :---: | :--- | :--- | :--- | :--- |
| **`CIR-U01`** | 1 | `circuits/unit/u01_tl431/` | `TL431` (TI DBZ / Onsemi) | `K A REF` | Validates $V_{\text{ref}} = 2.495\text{ V} \pm 1\%$, $I_K \le 1\text{ mA}$ knee, and SOT-23 pin mapping for `int01` |
| **`CIR-U02`** | 1 | `circuits/unit/u02_irf4905_irf9540n/` | `IRF4905` + fallback `IRF9540N` | `D G S` | Compares `-55 V / ~20 mΩ` vs. `-100 V / ~117–200 mΩ` $V_{GS(\text{th})}$ and $R_{DS(\text{on})}$ |
| **`CIR-U04`** | 2 | `circuits/unit/u04_tvs_zeners/` | `SMCJ58A`, `SMBJ20A`, `1.5KE15A`, `1N4730A`, `MM1Z12`, `BAT54S` | `A K` (`A K COM` for `BAT54S`) | Validates breakdown $V_{BR}$, clamping $V_C$, and Schottky $V_F$ across all protection diodes |
| **`CIR-U03`** | 3 | `circuits/unit/u03_bc557_pn2222a_2n7002/` | `BC557`, `PN2222A`, `2N7002` | `C B E` / `D G S` | Verifies $V_{CE(\text{sat})}$, cold/hot $\beta$, and `2N7002` $V_{GS(\text{th})}$ for `int01` and `int03` |
| **`CIR-U05`** | 4 | `circuits/unit/u05_ams1117/` | `AMS1117-3.3` | `VI VO GND` | Verifies dropout, regulation, and output-cap ESR stability window (`0.05–5 Ω`) |

### 3.4 Integration Testbenches (`CIR-INT01` – `CIR-INT05`, Ordered by Destruction Risk)

| Circuit ID | Pri. | Folder | Source Sheet(s) | Scope / Included Components | Deterministic `.subckt` Ports |
| :--- | :---: | :--- | :--- | :--- | :--- |
| **`CIR-INT01`** | **1** | `int01_19v_ovp` | Sheet 5 (`19V_RAIL`) | Input filter (`C301–C303`, `D301`); **both** Jetson (`Q301/Q302/U301/D302`, `R315–R322`, `C306–C307`, `C315`, `R302/LED302`) and ProDesk (`Q303/Q304/U302/D303`, `R323–R330`, `C304–C305`, `C316`, `R301/LED301`) OVP branches + fuse stubs (`F302/F303` modeled as cold $R$ + `Vmeas`) | `19V_BUS 19V_JET 19V_PD JET_PWR_OK PD_PWR_OK GNDPWR GNDA` |
| **`CIR-INT02`** | **2** | `int02_adc_estop_clamps` | Sheets 2, 3, 4, 5, 6 | `BUS_VOLTAGE` (`R109/R110/C115` + `D104` `BAT54S`); `ESTOP_OK` (`R204/R210/C202`); `ACS758` divider (`R101/R108/C102` rep.); `ACS712-30A` (`R205/R206/C206`); `ACS712-05B` (`R312/R311/C313` rep.); `5V ACS712` (`R401/R402/C401`); `ADC_V19` (`R307/R308/C311`), `ADC_V5` (`R309/R310/C312`), `NTC` (`TH101/R130/C120`) | `48V_ACTUATOR 19V_BUS 12V_BUCK ESTOP_LOOP 5V 3V3_RAIL VSNS_48I VSNS_12I VSNS_19I VSNS_5I BUS_VOLTAGE ESTOP_OK ADC_V19 ADC_V5 ACT_I 12V_I 19V_I 5V_I NTC_48V GNDA` |
| **`CIR-INT03`** | **3** | `int03_relay_drivers` | Sheets 3 & 6 | 1× representative 12 V 2-stage driver (`Q201`, `Q204`, `R211`, `R201`, `R231`, `R228`, `R234`, `R224`, `R227/LED201`); 5 V low-side driver (`Q401`, `R403`, `R404`) + switched branch (`F402`, `F403`, `R406/LED402`, `D402`, `C403–C405`) | `5V 12V_BUCK RLY_LGRIP LGRIP_IN RELAY_PIN RELAY_IN 5V_CTRL_IN 5V_ARM_L GNDA GNDPWR` |
| **`CIR-INT04`** | **4** | `int04_3v3_ldo_crowbar` | Sheet 7 (+ pull-ups) | `U501` (`AMS1117-3.3`), `C501` (`10 µF` Ta), `C502` (`100 nF`), `C503` (`22 µF` Ta), `C504` (`100 nF`), `F501` (`0.5 A` PTC cold $R$ + `Vmeas`), `D501` (`1N4730A`), `R501`/`LED501`, plus aggregated 3.3 V pull-up loads (`R104/105`, `R130`, `R237`, `R215`) | `5V 3V3_OUT V_LDO_OUT GPIO_PULLUPS GNDA` |
| **`CIR-INT05`** | **5** | `int05_48v_hotplug_tvs` | Sheet 2 (`MOTOR_RAIL`) | `J103` entry → `U104` shunt ($R_{\text{shunt}} \approx 0.1\text{ m}\Omega$) → `48V_ACTUATOR` (`C103`/`C109` `2×470 µF`, `4×4.7 µF`, `2×100 nF`, `D103` `SMCJ58A`, `R111/LED101`) → `U101` shunt + `J107–J108` fuse loop → `D101` (`SMCJ58A`) → `48V_LARM_FUSED` (symmetric right arm represented) | `48V_BATTERY 48V_ACTUATOR 48V_LARM_FUSED 48V_RARM_FUSED GNDPWR` |

### 3.5 Tightly Scoped System Testbenches (`CIR-SYS01` – `CIR-SYS03`, 2–3 Blocks Max)

| Circuit ID | Pri. | Folder | Coupled Blocks | Specific Cross-Domain Mechanism Tested |
| :--- | :---: | :--- | :--- | :--- |
| **`CIR-SYS01`** | **1** | `sys01_star_ground_coupling` | `int01` + `int03` (`Q401` + `Q201/Q204`) + `NT101` (`5 mΩ + 5 nH`) | Ground bounce (`±0.5–1.0 V`) on `GNDPWR` during high-current switching causing false trigger of `Q401` (`GNDA` source vs. `J409.2` `GNDPWR`) or `19 V` OVP (`TL431` on `GNDPWR`, `PWR_OK` on `GNDA`). |
| **`CIR-SYS02`** | **2** | `sys02_brownout_sequencing` | `int03` + `ESTOP_ONOFF` + `int04` (`3.3V`) + `5V` | Asymmetric rail power-up/down (`12 V` / `5 V` live while `3.3 V` = `0 V` or ESP32 GPIOs High-Z) proving ISO 13849-1 fail-safe de-energized relay state and safe MCU pin voltages. |
| **`CIR-SYS03`** | **3** | `sys03_fault_propagation` | `int02` (`D104` + `ESTOP_OK` + `ADC_V19`) + `int04` (lightly loaded non-sinking `U501`, `10 mA`) | `94 V` 48 V surge (`FLT-04`) and `21–25 V` 12 V buck fault (`FLT-03`) checking `3.3V` rail pump-up (`≤ 3.45 V`) and ESP32/ADS1115 ESD pin stress (`≤ 3.6 V`). |

### 3.6 Multiple-Instance Reduction Rationale (`TOR-2013-00297 §3.D`)
- **48 V Left & Right Arms (`2×`):** Electrically identical (`U101`/`U102`, `32 A` gPV fuse loop, `D101`/`D102`). Both bulk banks (`C103` + `C109` = `940 µF`) are retained on `48V_ACTUATOR` for `int05` inrush/LC resonance; single-arm load-dump covers both symmetric arms.
- **12 V Servo Relay Drivers (`3×`):** `LGRIP` (`Q201/Q204`), `RGRIP` (`Q202/Q205`), and `HEAD` (`Q203/Q206`) are identical circuits with identical component values and ground (`GNDPWR`). One channel verifies all three; total `3×` base-drive current is accounted for on the `5V` rail.
- **5 V Switched Outputs (`4×`):** `J410–J413` (`F403–F406` `0.75 A` PTC + `1k`/Green LED) are identical. One branch (`F403` → `J410`) verifies short-circuit let-through and indicator load, with total `4 × 0.75 A = 3.0 A < F402 (4 A)` checked analytically.
- **19 V OVP Cut-Offs (`2×` — NOT Reduced):** Jetson (`19.76 V` trip, `0.76 V` headroom, `3 A`) and ProDesk (`21.0 V` trip, `5 A`) have distinct dividers, tolerances, margins, and loads; **both** are simulated in `CIR-INT01`.
- **Sensor Dividers:** The 3 identical `ACS758` dividers (`R101/R108`, `R102/R107`, `R103/R106`, `10k/10k + 1 µF`) and 2 identical `ACS712-05B` dividers (`10k/20k + 100 nF`) reduce to one representative channel each; all other dividers have distinct ratios or RC cutoffs (`ACS712-30A` `2.39 kHz`, `5V ACS712` `31.8 Hz`, `ADC_V19`, `ADC_V5`, `ESTOP_OK`, `BUS_VOLTAGE`, `NTC`) and are modeled individually.

---

## 4. Parasitic, Grounding & Pin-Mapping Modeling Baseline

### 4.1 Star-Ground (`NT101`) & Parasitic Injection Table

| Element / Domain | Nominal Value | WCCA / Sweep Range | Where Applied | Engineering Purpose |
| :--- | :--- | :--- | :--- | :--- |
| **Star-Ground Tie (`NT101`)** | `0 V` DC source (`V_nt101`) | `5 mΩ + 5 nH` (`sys01` bounce) | Top-level `tests/**/*.cir` | Measures cross-ground leakage (`I(V_nt101)`) nominally; models PCB trace/net-tie bounce in `sys01`. |
| **Power Input Harnesses (`J103`, `J205`, `J301`)** | `L = 250 nH`, `R = 25 mΩ` | `L: 100–500 nH`, `R: 10–50 mΩ` | `sim/stimuli/` (`int01`, `int05`) | Models XT90/XT60 battery & off-board buck cable inductance causing hot-plug & buck-short overshoot. |
| **Al-Electrolytic ESR** (`C103/109`, `C208/210/212`, `C301/304/306`, `C403`) | `50 mΩ` (`C301` low-ESR `30 mΩ`) | `20–150 mΩ` EOL (`×10` dry-out + `C×0.3` fault) | `sim/dut/` (injected by `export_subckts.py`) | Governs LC input filter damping $\zeta$, hot-plug peak current, and OVP load-step transient. |
| **Tantalum Cap ESR (`C501`, `C503`)** | `0.5 Ω` | `0.05 Ω – 5.0 Ω` (5–10 interior pts) | `int04_3v3_ldo_crowbar` | Verifies `AMS1117-3.3` phase margin ($\ge 45^\circ$) across cold-to-hot tantalum ESR stability window. |
| **Fuse / PTC Cold Resistance** | `F302/303: 30 mΩ`, `F501: 0.35 Ω`, `F403: 0.25 Ω` | `F501: 0.2–0.5 Ω` cold | `int01`, `int03`, `int04` | Models realistic fault-current limiting before thermal clearing (trip time checked in Python vs. vendor curves). |
| **ACS758 Primary Path (`U101/102/104`)** | `R = 0.1 mΩ`, `L = 2 nH` | `0.1–0.2 mΩ` | `int05` | Preserves bus series impedance without ideal-short singularities. |
| **Stimulus Edges & Fault Impedances** | Rise/fall `5 µs`, short `50 mΩ` | Edges `1–10 µs`; shorts `1–100 mΩ`; opens `1G` | `sim/stimuli/` | Prevents unphysical $dV/dt \to \infty$ impulses and `R=0` matrix ill-conditioning. |
| **Off-Board Relay Logic Loads (`J212`, `J409`)** | `3.3 kΩ` (`RM4V` / `5V` opto input) | `1 kΩ – 10 kΩ` sweep | `int03`, `sys01`, `sys02` | Proves `Q201–Q206` and `Q401` cross logic thresholds cleanly across unknown off-board module input Z. |
| **MCU / ADC Pin ESD Stub (`adc_pin_esd.inc`)** | Dual silicon PN diodes (`VF≈0.65 V, RS=2 Ω`) + `8 pF` | Active on every sense pin | `int01`, `int02`, `int04`, `sys03` | Quantifies pin over-voltage and ESD injection current $I_{\text{ESD}}$ (catches MUX crosstalk & rail back-feed). |
| **Non-Sinking `3.3V` LDO Boundary** | Series ideal/Schottky diode + `C503/504` + `10 mA` sleep load | `5–500 mA` (`10 mA` light load for back-feed) | `int04`, `sys03` | Prevents an ideal voltage source from silently sinking `D104` clamp current during `FLT-04`. |

### 4.2 Active Component KiCad-to-SPICE Pinout Audit (`Sim.Pins` Baseline)

Verified directly from the exported `PDB_MERGED` netlist (`126` nets). Currently **zero** `Sim.Pins` attributes exist on the source schematics, so every DUT schematic and `models/wrappers/*.sub` must enforce these exact mappings:

| RefDes | Part / Library Symbol | KiCad Symbol Pins (from Netlist) | Standard SPICE Pin Order | Required `Sim.Pins` / Mapping Note |
| :--- | :--- | :--- | :--- | :--- |
| `U301`, `U302` | `TL431` (`Reference_Voltage:TL431DBZ`) | `1=K`, `2=REF`, `3=A` | Varies by vendor (`K A REF` / `REF A K`) | **Always read vendor `.SUBCKT` header**; map in `models/wrappers/tl431_tol.sub` and verify TI DBZ physical pinout on PCB |
| `Q301`, `Q303` | `IRF4905` (`Transistor_FET:IRF4905`) / `IRF9540N` | `1=G`, `2=D`, `3=S` | `D G S` (`2 1 3`) | KiCad `1=G,2=D,3=S` ≠ SPICE `D G S`! |
| `Q401` | `2N7002` (`Transistor_FET:2N7002`) | `1=G`, `2=S`, `3=D` | `D G S` (`3 1 2`) | **Different from `IRF4905`!** (`2=S, 3=D`) |
| `Q201–Q203` | `PN2222A` (`Transistor_BJT:PN2222A`) | `1=E`, `2=B`, `3=C` | `C B E` (`3 2 1`) | Reversed relative to SPICE `C B E`! |
| `Q204–Q206`, `Q302`, `Q304` | `BC557` (`Transistor_BJT:BC557`) | `1=C`, `2=B`, `3=E` | `C B E` (`1 2 3`) | Matches SPICE `C B E` directly |
| `D101–D103`, `D201`, `D301–D303`, `D402`, `D501`, `D601` | `Device:D_Zener` / `Device:D_Schottky` / `Device:LED` | `1=K`, `2=A` | `A K` (`2 1`) | Reversed relative to SPICE diode `A K`! |
| `D104` | `BAT54S` (`Diode:BAT54S`) | `1=A (GNDA)`, `2=K (3.3V)`, `3=COM (BUS_VOLTAGE)` | Dual series diode (`1->3`, `3->2`) | Verify upper (`3->2`) and lower (`1->3`) diode orientation in `u04` |
| `U501` | `AMS1117-3.3` (`Regulator_Linear:AMS1117-3.3`) | `1=GND`, `2=VO`, `3=VI` | Varies (`IN GND OUT` typical) | Match vendor `.SUBCKT` header explicitly in `u05` |

---

## 5. Rev 2 Schematic Status & Open Architectural Items

1. **`ECO-10` Closed (`PDB_MERGED-erc_safety.rpt`):** Stray `ON_OFF_BTN` global label and the 6 library symbol mismatches are fixed (`0 errors, 0 warnings` in `kicad-cli 9.0.9`). `PDB_MERGED_BOM_safety.csv` (`273` parts) matches the live schematic sheets 1:1.
2. **Resolved in Rev 2 SPICE (`CLOSED IN SPICE`):** `BAT54S` clamps on all ADC/E-stop/sensor pins (`ECO-04`, `FLT-09`), active SCR crowbar + `C501`/`C503` cap upgrades (`ECO-05`), `R111 = 33 kΩ` (`ECO-06`), `48 V` arm bulk caps resolving `GAP-A-04` (`56.19 V ≤ 60 V`, `ECO-07`), and `R112/C116` input damper (`Additional INT05`).
3. **Remaining Open Rev 2 Hardware Items (see [Report 04](../../results/reports/04-recommendations.md)):**
   - **`Q301`/`Q303` (`IRF4905`) & `R319/R320/R327/R328` (`0805`):** Sustained `FLT-01` `54.6 V` buck short still fails derating (`ECO-01`, `ECO-02`).
   - **`C301`/`C308` (`470 µF 35 V`):** Exposed to `53.3–54.6 V` (`156%` AMR) during `FLT-01` — upgrade to `>= 63 V` before lifting the safety hold.
   - **Out-of-SPICE Priority A/B/C gaps:** Tracked formally in [docs/02-requirements/gaps.md](../02-requirements/gaps.md).
