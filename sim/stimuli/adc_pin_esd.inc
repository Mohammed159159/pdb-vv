* Reusable MCU / ADC pin ESD protection diode + parasitic capacitance stub
* Models internal silicon PN clamp diodes to VDD and GND + ~8pF pin capacitance.
* Ports: PIN VDD GND
.subckt ADC_PIN_ESD PIN VDD GND
D_up PIN VDD D_PIN_ESD
D_dn GND PIN D_PIN_ESD
C_pin PIN GND 8p
.model D_PIN_ESD D (IS=1e-14 N=1.05 RS=2.0 CJO=2p BV=25 IBV=1m)
.ends ADC_PIN_ESD
