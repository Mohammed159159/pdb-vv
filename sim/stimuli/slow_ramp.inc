* Reusable Slow-Ramp Drift Stimulus (19.0V -> 25.0V over 10ms)
* Ports: OUT GND
.subckt SLOW_RAMP_19V OUT GND v_start=19.0 v_end=25.0 t_delay=200u t_ramp=10m r_src=25m
V_src N_SRC GND PWL(0 {v_start} {t_delay} {v_start} {t_delay+t_ramp} {v_end})
R_src N_SRC OUT {r_src}
.ends SLOW_RAMP_19V
