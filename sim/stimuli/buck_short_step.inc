* Reusable 19V Buck Hard-Short Step Stimulus (19.0V -> 54.6V in 5us via harness L/R)
* Ports: OUT GND  (override params on instantiation if needed)
.subckt BUCK_SHORT_STEP OUT GND v_nom=19.0 v_fault=54.6 t_delay=200u t_rise=5u l_har=250n r_har=25m
V_src N_SRC GND PWL(0 {v_nom} {t_delay} {v_nom} {t_delay+t_rise} {v_fault} 5m {v_fault})
L_har N_SRC N_IND {l_har}
R_har N_IND OUT {r_har}
.ends BUCK_SHORT_STEP
