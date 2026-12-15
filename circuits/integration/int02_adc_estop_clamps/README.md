# `CIR-INT02` — ADC, Logic & E-Stop Clamp Protection (`int02_adc_estop_clamps`)

Extracted from `circuits/PDB_MERGED` (`MOTOR_RAIL.kicad_sch`, `12V_RAIL.kicad_sch`, `ESTOP_ONOFF.kicad_sch`, `rail_19v.kicad_sch`, `5V_Rail.kicad_sch`) for isolated DUT `.subckt` simulation (`INT02_ADC_ESTOP_CLAMPS`).

## 1. Stage-1 Closed-Form Analytical Baseline (`25 °C` Nominal)

Every sense divider reduces to $G = \frac{R_{\text{bot}}}{R_{\text{top}} + R_{\text{bot}}}$ and $f_{-3\text{ dB}} = \frac{1}{2\pi (R_{\text{top}} \parallel R_{\text{bot}}) C}$:

| Channel | Divider (`R_top / R_bot`) | Cap | Gain $G$ | Nominal Out @ Typ Rail | $R_{\text{eq}} = R_{\text{top}} \parallel R_{\text{bot}}$ | Cutoff $f_c$ | Target |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| **`BUS_VOLTAGE`** | `R109=200k` / `R110=10k` | `C115=100n` | `0.04762` | `2.600 V` @ `54.6 V` | `9.5238 kΩ` | **`167.1 Hz`** | `ADS1115 AIN3` |
| **`ACT_I`** (`ACS758`) | `R101=10k` / `R108=10k` | `C102=1u` | `0.5000` | `1.250 V` @ `2.5 V` (`2.25 V` @ `4.5 V`) | `5.000 kΩ` | **`31.83 Hz`** | `ADS1115 AIN0` |
| **`V12_I`** (`ACS712-30A`) | `R205=10k` / `R206=20k` | `C206=10n` | `0.6667` | `1.667 V` @ `2.5 V` (`2.933 V` @ `4.4 V`) | `6.6667 kΩ` | **`2.387 kHz`** | `ESP32 GPIO5` |
| **`V19_I`** (`ACS712-05B`) | `R313=10k` / `R314=20k` | `C314=100n` | `0.6667` | `1.667 V` @ `2.5 V` | `6.6667 kΩ` | **`238.7 Hz`** | `ESP32 GPIO3` |
| **`V5_I`** (`ACS712-05B`) | `R401=10k` / `R402=10k` | `C401=1u` | `0.5000` | `1.250 V` @ `2.5 V` | `5.000 kΩ` | **`31.83 Hz`** | `ESP32 GPIO4` |
| **`ADC_V19`** | `R307=100k` / `R308=12k` | `C311=100n` | `0.10714` | `2.036 V` @ `19.0 V` | `10.7143 kΩ` | **`148.55 Hz`** | `ESP32 GPIO6` |
| **`ADC_V5`** | `R309=10k` / `R310=10k` | `C312=100n` | `0.5000` | `2.500 V` @ `5.0 V` | `5.000 kΩ` | **`318.3 Hz`** | `ESP32 GPIO7` |
| **`ESTOP_OK`** | `R204=33k` / `R210=10k` | `C202=100n` | `0.23256` | `2.791 V` @ `12.0 V` | `7.6744 kΩ` | **`207.4 Hz`** | `ESP32 GPIO15` |
| **`NTC_48V`** (`TH101`) | `R130=10k` pull-up + `B3950` | `C120=100n` | — | `1.650 V` @ `25 °C`; `0.323 V` @ `85 °C` | `5.000 kΩ` (@`25°C`) | **`318.3 Hz`** | `ESP32 GPIO1` |
| **`ON_OFF_BTN`** | `R215=10k` pull-up + `R214=1k` | `C214=100n` | — | `3.300 V` rel / `0.300 V` pressed (`0 V` in) | `0.909–10 kΩ` | **`159–1751 Hz`** | `ESP32 GPIO16` |

### `R111` Steady-State Power Audit (`48V_ACTUATOR = 54.6 V`)
$$P_{R111} \approx \frac{(54.6 - V_{F,\text{LED}})^2}{R_{111}} \approx \frac{(54.6 - 2.0)^2}{33000} = \mathbf{0.0838\text{ W}}$$
For a `0.25 W` `1206` resistor at `50%` derating (`0.125 W`), `0.0838 W` (`33.5%` load ratio) satisfies IPC-9592B derating cleanly.

### Fault-Injection Analytical Predictions (`sim/stimuli/adc_pin_esd.inc` Termination)
- **`FLT-04` (`V48_ACT = 94 V` surge into `BUS_VOLTAGE`):** Open-circuit divider voltage $94 \times \frac{10}{210} = 4.476\text{ V}$, clamped by external `D104` (`BAT54S` upper diode to `3.3 V`) to **`~3.52–3.56 V ≤ 3.60 V`** with $I_{D104} \approx \mathbf{97\,\mu\text{A}}$ and essentially zero MCU ESD current (`< 10 uA`).
- **`FLT-03` (`ESTOP_LOOP = 21 V` / `25 V` into `ESTOP_OK`):** Rev 2 adds external `D202` (`BAT54S`), holding `GPIO15 <= 3.55 V` with `I_ESD < 10 uA`.
- **`FLT-09` (`R108` open on `ACS758-050B`):** At `+50 A` (`VSNS_48I = 4.5 V`), Rev 2 adds `D105` (`BAT54S`) on `ACT_I` (`D305`/`D203`/`D403` on the other current sense channels), clamping `AIN0 <= 3.55 V`.
- **`FLT-01` Cross-Check (`ADC_V19` @ `54.6 V`):** Rev 2 adds `D304` (`BAT54S`), holding `GPIO6 <= 3.55 V` during a `54.6 V` buck short on `19V_JET_BUS`.
