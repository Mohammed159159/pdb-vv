# MOTOR_RAIL_48V sheet notes

Word-for-word copy of the text notes on `MOTOR_RAIL.kicad_sch` (same order, same line breaks), updated 2026-12-15.
The sheet is the master: change a note on the sheet and here together.

- CHANGED: J101/J102 – XT60 footprint has pad 1 = (–), pad 2 = (+).
  Symbols mirrored/shifted 2.54mm so pin 2 = 48V_LARM/48V_RARM, pin 1 = GNDPWR.
- ARM FUSES (off-board 32 A gPV 10x38 mm 1000
  VDC): 48V_LARM -> J107 FUSE L IN -> fuse ->
  J108 FUSE L OUT -> 48V_LARM_FUSED -> J101.
  Right arm the same: 48V_RARM -> J109 -> fuse
  -> J110 -> 48V_RARM_FUSED -> J102.
  MAIN BREAKER: 63 A 2-pole DC (>= 80 VDC) in
  the battery + cable before J103 (BATTERY IN).
- ADDED: D103 –
  bus TVS SMCJ58A
  on 48V_ACTUATOR
- ADDED: D104 BAT54S clamp on BUS_VOLTAGE.
- ADDED: #FLG101/#FLG102 –
  PWR_FLAG: GNDPWR enters
  at J103, GNDA via NT101
- ADDED: NT101 – the
  only GNDA–GNDPWR
  join (NT201 on
  12V_RAIL removed)
- ADDED: R109/R110/C115 – 48V bus-voltage monitor -> BUS_VOLTAGE
  -> J104 pin 1 (AIN3). 54.6V x 10k/210k = 2.60V < ADS1115 VDD 3.3V
- ADDED: TH101 NTC near U104 -> NTC_48V (ESP GPIO1).
- ADDED: LED101/R111/TP101/TP102 – 48V power LED (33k, ~1.6mA, 0.085W @ 54.6V) + test points
- LAYOUT: NT101 is the
  only GNDA–GNDPWR join.
  Keep it ≤ 5 mΩ + 5 nH:
  short, wide copper at
  the star point, never
  a thin trace. (SYS01:
  a -1 V ground shift
  falsely turns on
  Q201.)
- FW: ADS1115 PGA = +/-4.096 V
  (+/-2.048 V clips at ~40 A).
- ACS758-050B clips
  above 50 A.
- ADDED: C117/C118 470uF 100V
  bulk on 48V_LARM_FUSED;
  C119/C121 on 48V_RARM_FUSED
  (after the arm fuses).
- ADDED: C122/C123 4.7uF 100V
  X7R HF caps at J101/J102.
- ADDED: R112 0.22R
  7W + C116 47uF
  100V damping leg:
  48V_ACTUATOR ->
  R112 -> DAMP_MID
  -> C116 -> GNDPWR.
- ADDED: D105/D106/D107 BAT54S
  clamps (wired as D104) on
  the *_RAIL_CURRENT ADC inputs,
  A = GNDA, K = 3.3V.
- ADDED: R111 22k -> 33k,
  1206 (LED ~1.6 mA).
- ADDED: 3.3V = PDB 3.3V rail
  (AMS1117, 3V3_RAIL sheet):
  R104/R105 tops, J104 pin 10,
  D104–D107 K and R130. The devkit
  3V3 pins (J601.1/.2) stay NC.
- CHANGED: R104/R105 4.7k → 10k,
  pulled up to the PDB 3.3V rail
  (kept on purpose). Limits ESP32
  power-up injection to ~0.26 mA/pin
  (SYS02: 2.18 mA → ~1.0 mA, limit 2
  mA). I2C at 100 kHz. If the
  ADS1115 module has on-board
  pull-ups, leave R104/R105
  unpopulated.
