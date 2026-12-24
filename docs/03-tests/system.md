# System Interaction Test Specifications (`CIR-SYS01` – `CIR-SYS03`)

Tightly scoped cross-domain system testbenches verifying interactions that isolated single-sheet simulations cannot detect. Per [V&V Design](../design.md) and [Functional Breakdown](../01-architecture/breakdown.md) §3.5, every system test combines **strictly 2 to 3 interacting blocks** (never an 8-sheet monolith) and enforces mandatory non-ideal boundary models (`NT101` impedance, `adc_pin_esd.inc`, and non-sinking `AMS1117-3.3` LDO).

**Execution rule:** Run via `uv run python scripts/run_all.py --scope system --target <folder>` using [default_trap.inc](../../sim/options/default_trap.inc) (with `tmax/10` verification on any transient ringing).

---

## 1. `sys01_star_ground_coupling` — Star-Ground Bounce & Cross-Domain Immunity (`CIR-SYS01`, Priority 1)

* **Verifies:** `REQ-SAFE-SYS-01`, `REQ-SAFE-DER-03` · **Test Case:** `TC-SYS01-GND` · **Fault:** `FLT-06b`

> [!TIP]
> **Physical Intuition (`sys01` — Ground Bounce):**
> "Ground" is never really `0 V` everywhere on a PCB when `60 A` switches through copper traces and net-ties. Even a `0.3–1.0 V` jump between `GNDPWR` and `GNDA` can look like a fake button press or a fake GPIO HIGH signal to a transistor crossing the boundary!
* **Coupled Blocks:** `int01_19v_ovp` (`19V_RAIL`, `TL431` on `GNDPWR`, `PWR_OK` on `GNDA`) + `int03_relay_drivers` (`Q401` `2N7002` source on `GNDA` driving `J409` on `GNDPWR`; `Q201/Q204` on `GNDPWR` driven by `GNDA`-referenced ESP32 GPIO) + **`NT101` parasitic model (`R = 5 mΩ` + `L = 5 nH`)** bridging `GNDPWR` to `GNDA` (`node 0`).
* **Hazard Mechanism:** A sudden `48 V` arm surge or `12 V` servo stall injects high $di/dt$ return current into `GNDPWR`, creating a voltage difference $\Delta V_{GND} = V(\text{GNDPWR}) - V(\text{GNDA})$ across `NT101` and PCB power return copper. Because `Q401` is grounded to `GNDA` while its relay module (`J409.2`) sits on `GNDPWR` — and `Q201` is grounded to `GNDPWR` while `GPIO11` is referenced to `GNDA` — ground bounce can false-trigger relays, corrupt `PWR_OK`, or push `TL431` into nuisance OVP tripping.
* **Stimulus & Sweep Matrix:**
  1. Inject bidirectional ground-bounce pulses `ΔV_gndpwr ∈ {-1.0 V, -0.5 V, +0.5 V, +1.0 V}` (`5 µs` edges, `50 µs` & `1 ms` pulse widths) into `GNDPWR` while `GPIO14 = 0 V` (5 V relay OFF), `GPIO11 = 0 V` (servo relay OFF), and `19V_BUS = 19.0 V` (nominal ON).
  2. Inject a realistic `60 A` (`10 µs` rise/fall) return current step across `NT101` (`5 mΩ + 5 nH` plus corner `20 mΩ + 15 nH` sensitivity check).
  3. Repeat with `GPIO14 = 3.3 V` (ON) to measure steady cross-ground current flowing through `NT101` from `Q401`.
* **Automated `.meas` & Pass/Fail Criteria:**
  * `v_gnda_shift_pk` (local `GNDA` shift relative to quiet reference): **`< 50 mV`**.
  * `i_q401_false_pk` / `v_relay_in_drop` (with `GPIO14 = 0 V`): **zero false relay energization** ($I_{D,Q401} < 100\,\mu\text{A}$).
  * `v_lgrip_in_bounce_pk` (with `GPIO11 = 0 V`): **`< 0.3 V`** (stays strictly OFF).
  * `v_19v_jet_droop_min` (with `19V_BUS = 19.0 V`): **zero nuisance OVP trip** ($V(\text{19V\_JET}) > 18.5\text{ V}$).
  * `i_nt101_pk`: logged for PCB `NT101` pad/trace sizing (`GAP-C-01`).
* **Outputs:** `results/metrics/sys01_gnd_coupling.csv`, `results/plots/sys01_gnd_bounce.svg` & `.html`.

---

## 2. `sys02_brownout_sequencing` — Multi-Rail Power-Up & Brownout Safety (`CIR-SYS02`, Priority 2)

* **Verifies:** `REQ-SAFE-SYS-02`, `REQ-SAFE-DER-03` · **Test Case:** `TC-SYS02-SEQ` · **Fault:** `FLT-06a`

> [!TIP]
> **Physical Intuition (`sys02` — Rail Sequencing & Brownout):**
> With three separate off-board bucks (`19 V`, `12 V`, `5 V`) plus two separate `3.3 V` domains (PDB `U501` vs. ESP32 DevKit internal regulator), rails will turn on and collapse at *different* speeds. `sys02` proves your robot never twitches a servo or back-powers an unpowered chip during startup or shutdown.
* **Coupled Blocks:** `12V_RAIL` (`int03` `Q201/Q204` relay driver) + `ESTOP_ONOFF` (`F205`, `ESTOP_LOOP`, `R204/R210`, `J211`/`R215`) + `5V_RAIL` (`Q401`, `5V_CONTROLLED`) + `3V3_RAIL` (`int04` `U501` `AMS1117-3.3`) + `MCU` boundary (`ESP32-S3` internal `3.3 V` rail modeled separately from PDB `3.3V`, GPIOs High-Z when $V_{DD,\text{ESP}} < 2.8\text{ V}$).
* **Hazard Mechanism:** Off-board `48→12 V` and `48→5 V` bucks ramp at independent rates and collapse at different times during battery disconnect or brownout. Under `ISO 13849-1`, no rail-ordering permutation or MCU reset may momentarily energize servo relays (`J212`) or switched `5V` (`J409`) or back-drive unpowered MCU GPIOs above `3.6 V`.
* **Stimulus Permutations (6 Transient Scenarios, `1 ms`–`20 ms` ramps, `0/25/85 °C`):**
  1. **12 V First:** `12V_BUCK` ramps `0 → 12 V` while `5V = 0 V` and `3.3V = 0 V` (MCU unpowered, High-Z).
  2. **5 V + 12 V Live, 3.3 V Dead:** `12V = 12 V`, `5V = 5 V`, `U501` / `3.3V = 0 V` (or `F501` open), MCU High-Z.
  3. **3.3 V Brownout During Operation:** Steady ON state (`GPIO11 = 3.3 V`, `GPIO14 = 3.3 V`) $\to$ `3.3V` drops `3.3 → 0 V` in `1 ms` while `12 V` & `5 V` stay live; MCU drops to High-Z at brownout (`2.8 V`).
  4. **5 V Brownout With 12 V Live:** `5V` collapses `5 → 0 V` in `2 ms` while `12V_BUCK` remains `12 V`.
  5. **E-Stop Open/Close During Ramp:** `ESTOP_LOOP` opens and closes while `12 V`/`5 V` ramp up (`J206` switch).
  6. **Separate `3.3 V` Domain Skew:** PDB `3.3V` (`U501`) rises `5 ms` ahead of `ESP32-S3` internal `3.3 V` — verify pull-up current via `R104/105`, `R130`, `R237`, `R215` into unpowered ESP32 GPIOs.
* **Automated `.meas` & Pass/Fail Criteria:**
  * `v_lgrip_seq_max` (whenever `3.3V` `< 2.8 V`, MCU High-Z, or `ESTOP_OK` LOW): **`< 0.30 V`** (strictly OFF, zero chatter).
  * `i_q401_seq_max` (whenever `3.3V` `< 2.8 V` or MCU High-Z): **`< 100 µA`** (`5V_CONTROLLED` strictly OFF).
  * `v_gpio_unpowered_max` & `i_esd_seq_max`: pin voltage **$\le 3.6\text{ V}$** and unpowered ESD injection **$< 2\text{ mA}$** (zero latch-up risk).
* **Outputs:** `results/metrics/sys02_sequencing.csv`, `results/plots/sys02_brownout_seq.svg` & `.html`.

---

## 3. `sys03_fault_propagation` — High-Voltage Fault Cascading into 3.3 V Logic (`CIR-SYS03`, Priority 3)

* **Verifies:** `REQ-SAFE-SYS-03`, `REQ-SAFE-SENS-01`, `REQ-SAFE-SENS-02`, `REQ-SAFE-SENS-04`, `REQ-SAFE-DER-01` · **Test Case:** `TC-SYS03-PROP` · **Faults:** `FLT-03`, `FLT-04`, `ADC_V19` cross-check

> [!TIP]
> **Physical Intuition (`sys03` — Why a Clamp Diode Can Pump Up a Linear Regulator):**
> Most LDOs like `AMS1117` can only **source** current — they cannot **sink** it backwards. If a fault pushes `2 mA` through a `BAT54S` clamp *into* a `3.3 V` rail while the load is sleeping at `2 mA` (or less), the excess current charges `C503` upward and raises the *entire* `3.3 V` rail! That is why `sys03` tests simultaneous high-voltage faults against a lightly loaded, non-sinking LDO.
* **Coupled Blocks:** `int02_adc_estop_clamps` (`R109/R110/C115` + `D104` `BAT54S`, `R204/R210/C202` `ESTOP_OK`, `R307/R308/C311` `ADC_V19`) + `int04_3v3_ldo_crowbar` (**lightly loaded `10 mA` non-sinking `U501` `AMS1117-3.3`**, `C503`/`C504`, `F501`, `D501` `1N4730A`) + `adc_pin_esd.inc` on `BUS_VOLTAGE` (`ADS1115`), `ESTOP_OK` (`GPIO15`), and `ADC_V19` (`GPIO6`).
* **Hazard Mechanism:** When a `48 V` surge (`94 V`) drives current through `R109` (`200k`) into `D104`'s upper Schottky diode (`BUS_VOLTAGE → 3.3V`), or when a `12 V` buck fault (`21–25 V`) injects ESD current from `ESTOP_OK` into the MCU/clamp rail, a lightly loaded linear regulator (`AMS1117` cannot sink current!) can be pumped upward above `3.6 V`, cascading damage across `ADS1115` and every `3.3 V`-pulled ESP32 GPIO.
* **Stimulus & Runs (Baseline + Post-Remediation):**
  1. **Scenario A (`48 V` Surge Alone — `FLT-04`):** `48V_ACTUATOR` pulsed `54.6 → 94 V` (`10 µs` rise, `10 ms` hold) with `I_load(3.3V) = 10 mA` (and extreme `2 mA` sleep corner).
  2. **Scenario B (`12 V` Buck OV Alone — `FLT-03`):** `12V_BUCK` stepped `12 → 21 V` (and `25 V`) into `ESTOP_OK` (`GPIO15`) — run **as-built (unclamped)** and **with recommended `BAT54S` clamp** to `3.3V` to prove the clamp itself does not pump up `3.3V`.
  3. **Scenario C (Combined Worst-Case Fault Propagation):** Simultaneous `94 V` `48 V` surge + `21 V` `12 V` OV + `54.6 V` `19 V` buck short (`ADC_V19`) into `10 mA` lightly loaded `3.3V` rail.
* **Automated `.meas` & Pass/Fail Criteria:**
  * `v_3v3_peak`: **`≤ 3.45 V`** (proves zero destructive LDO reverse back-feed; `D501` stays off).
  * `v_bus_voltage_pk`, `v_estop_ok_pk`, `v_adcv19_pk`: all `ADS1115` and `ESP32-S3` pins **`≤ 3.60 V`** (*log baseline `ESTOP_OK` failure and verify `PASS` with `BAT54S` clamp fix*).
  * `i_esd_gpio15_pk`, `i_esd_gpio6_pk`, `i_esd_ads1115_pk`: strictly below abs. max (`< 10 mA` `ADS1115`, `< 1 mA` preferred to prevent ADC1/ADS1115 MUX crosstalk).
* **Outputs:** `results/metrics/sys03_fault_prop.csv`, `results/plots/sys03_fault_prop.svg` & `.html`.
