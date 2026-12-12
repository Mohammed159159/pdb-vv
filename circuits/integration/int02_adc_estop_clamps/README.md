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
$$P_{R111} \approx \frac{(54.6 - V_{F,\text{LED}})^2}{R_{111}} \approx \frac{(54.6 - 2.0)^2}{22000} = \mathbf{0.1258\text{ W}}$$
For an `0.25 W` `1206` resistor at `50%` derating (`0.125 W`), `0.1258 W` is **right at / slightly above the `50%` IPC-9592B limit** (`50.3%` load ratio) and warrants flagging (`27k–33k` or `0.5 W` `1206`).

### Fault-Injection Analytical Predictions (`sim/stimuli/adc_pin_esd.inc` Termination)
- **`FLT-04` (`V48_ACT = 94 V` surge into `BUS_VOLTAGE`):** Open-circuit divider voltage $94 \times \frac{10}{210} = 4.476\text{ V}$, clamped by external `D104` (`BAT54S` upper diode to `3.3 V`) to **`~3.52–3.56 V ≤ 3.60 V`** with $I_{D104} \approx \frac{94 - 3.55}{200\text{k}} - \frac{3.55}{10\text{k}} \approx \mathbf{97\,\mu\text{A}}$ and essentially zero MCU ESD current (`< 10 uA`).
- **`FLT-03` (`ESTOP_LOOP = 21 V` / `25 V` into unclamped `ESTOP_OK`):** Open-circuit Thevenin voltage reaches **`4.884 V`** (@ `21 V`) and **`5.814 V`** (@ `25 V`), violating the `3.6 V` ESP32-S3 AMR (**FAIL — mandate external `BAT54S`/Zener clamp**) and clamping solely via ESP32 internal ESD diode at `~3.85 V` (`~40–66 uA`). Adding a `BAT54S` holds `GPIO15 <= 3.55 V` with `I_ESD < 5 uA`.
- **`FLT-09` (`R108` open on `ACS758-050B`):** At `+50 A` (`VSNS_48I = 4.5 V`), `R101 = 10k` feeds `ADS1115` ESD clamp: $I_{\text{ESD}} \approx \frac{4.5 - 3.6}{10\text{k}} \approx \mathbf{80\text{–}90\,\mu\text{A}} \ll 10\text{ mA}$, pulling `AIN0` to `~3.65–3.70 V` (`MUX` crosstalk risk).
- **`FLT-01` Cross-Check (`ADC_V19` @ `54.6 V`):** Open-circuit $54.6 \times \frac{12}{112} = \mathbf{5.850\text{ V}}$, clamped by `GPIO6` ESD to `~3.85 V` (`~167 uA` — recommend adding `BAT54S` clamp).
