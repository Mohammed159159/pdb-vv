* Reusable 50 mOhm Fault Short Switch Stimulus
* Ports: NODE_POS NODE_NEG
.subckt OUTPUT_SHORT NODE_POS NODE_NEG t_short=200u t_edge=2u r_on=50m r_off=10Meg
V_ctrl CTRL 0 PWL(0 0 {t_short} 0 {t_short+t_edge} 1 5m 1)
S_flt NODE_POS NODE_NEG CTRL 0 SW_FLT
.model SW_FLT VSWITCH(Vt=0.5 Vh=0.05 Ron={r_on} Roff={r_off})
.ends OUTPUT_SHORT
