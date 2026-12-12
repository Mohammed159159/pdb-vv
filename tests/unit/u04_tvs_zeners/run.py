"""Unit qualification runner for u04 (MM1Z12, SMBJ20A, BAT54S)."""

from __future__ import annotations

import csv
from pathlib import Path
import yaml
from sim.engines.ngspice_runner import REPO_ROOT, run_deck_text

WORK_DIR = REPO_ROOT / "results" / "raw" / "unit" / "u04_tvs_zeners"
OUT_CSV = REPO_ROOT / "results" / "metrics" / "u04_tvs_zeners_qual.csv"


def run() -> bool:
    cfg = yaml.safe_load((Path(__file__).parent / "config.yaml").read_text(encoding="utf-8"))
    acc = cfg["acceptance"]

    deck = """* TC-U04-QUAL (Slice 1+2+3+4+5): MM1Z12, SMBJ20A, BAT54S, 1.5KE15A, SMBJ6.0A, 1N4730A & SMCJ58A Qualification @ 25 C
.include "sim/options/default_trap.inc"
.include "models/vendor/MM1Z12.lib"
.include "models/vendor/SMBJ20A.lib"
.include "models/vendor/BAT54S.lib"
.include "models/vendor/1_5KE15A.lib"
.include "models/vendor/SMBJ6_0A.lib"
.include "models/vendor/1N4730A.lib"
.include "models/vendor/SMCJ58A.lib"
.include "models/wrappers/zener_tol.sub"
.temp 25.0

* 1. MM1Z12 (A=0, K driven by current source I_z)
I_z 0 K_Z DC 5m
X_z 0 K_Z MM1Z12_TOL vz_err=0

* 2. SMBJ20A standoff leakage @ 20V & breakdown/clamping
V_tvs K_TVS 0 DC 20
X_tvs 0 K_TVS SMBJ20A_TOL open_fault=0
I_tvs 0 K_TVS_I DC 1m
X_tvs_i 0 K_TVS_I SMBJ20A_TOL open_fault=0

* 3. BAT54S lower (1->3) and upper (3->2) forward curves + 25V leakage
I_lo 0 A_LO DC 1m
X_lo A_LO K_HI_NC 0 BAT54S_TOL vf_err=0
R_nc1 K_HI_NC 0 100Meg

I_hi 0 COM_HI DC 1m
X_hi A_LO_NC 0 COM_HI BAT54S_TOL vf_err=0
R_nc2 A_LO_NC 0 100Meg

V_b_rev K_REV 0 DC 25
X_b_rev 0 K_REV COM_REV_NC BAT54S_TOL vf_err=0
R_nc3 COM_REV_NC 0 100Meg

* 4. 1.5KE15A (12V rail TVS) & SMBJ6.0A (5V rail TVS)
I_15k 0 K_15K DC 1m
X_15k 0 K_15K TVS_1_5KE15A_TOL open_fault=0
I_6v0 0 K_6V0 DC 1m
X_6v0 0 K_6V0 SMBJ6_0A_TOL open_fault=0

* 5. 1N4730A (3.3V crowbar Zener): leakage @ 3.3V, Vz @ 64mA, and +195 mV wrapper check
V_z30_r K_Z30_R 0 DC 3.3
X_z30_r 0 K_Z30_R ZENER_1N4730A_TOL vz_err=0 open_fault=0
I_z30 0 K_Z30 DC 64m
X_z30 0 K_Z30 ZENER_1N4730A_TOL vz_err=0 open_fault=0
I_z30_w 0 K_Z30_W DC 64m
X_z30_w 0 K_Z30_W ZENER_1N4730A_TOL vz_err=0.195 open_fault=0

* 6. SMCJ58A (48V rail TVS): 58V standoff leakage & breakdown/clamping
V_58a K_58A_V 0 DC 58
X_58a_v 0 K_58A_V SMCJ58A_TOL open_fault=0
I_58a 0 K_58A DC 1m
X_58a 0 K_58A SMCJ58A_TOL open_fault=0

.control
  unset askquit
  option numdgt=7

  op
  if $sim_status = 1
    quit 1
  end
  let vz_5ma = v(K_Z)
  let ir_20v = abs(i(V_tvs))
  let vbr_1ma = v(K_TVS_I)
  let bat_vf_lo_1ma = v(A_LO)
  let bat_vf_hi_1ma = v(COM_HI)
  let bat_ir_25v = abs(i(V_b_rev))
  let vbr_15k = v(K_15K)
  let vbr_6v0 = v(K_6V0)
  let d4730_ir_3v3 = abs(i(V_z30_r))
  let d4730_vz_64ma = v(K_Z30)
  let d4730_vz_wrap = v(K_Z30_W)
  let ir_58v = abs(i(V_58a))
  let vbr_58a = v(K_58A)
  print vz_5ma ir_20v vbr_1ma bat_vf_lo_1ma bat_vf_hi_1ma bat_ir_25v vbr_15k vbr_6v0 d4730_ir_3v3 d4730_vz_64ma d4730_vz_wrap ir_58v vbr_58a

  alter I_z = 0.7m
  alter I_tvs = 18.6
  alter I_lo = 10m
  alter I_hi = 10m
  alter I_15k = 71.0
  alter I_6v0 = 58.3
  alter I_58a = 16.0
  op
  if $sim_status = 1
    quit 1
  end
  let vz_0p7ma = v(K_Z)
  let vc_18p6a = v(K_TVS_I)
  let bat_vf_lo_10ma = v(A_LO)
  let bat_vf_hi_10ma = v(COM_HI)
  let vc_15k = v(K_15K)
  let vc_6v0 = v(K_6V0)
  let vc_58a = v(K_58A)
  print vz_0p7ma vc_18p6a bat_vf_lo_10ma bat_vf_hi_10ma vc_15k vc_6v0 vc_58a
  quit 0
.endc
.end
"""
    res = run_deck_text(deck, WORK_DIR, "u04_slice2_qual")
    m = res.measurements

    # Also check BAT54S at 85 C (max temp leakage & forward Vf)
    deck_85 = """* TC-U04-QUAL BAT54S @ 85 C
.include "sim/options/default_trap.inc"
.include "models/vendor/BAT54S.lib"
.include "models/wrappers/zener_tol.sub"
.temp 85.0

I_lo 0 A_LO DC 1m
X_lo A_LO K_NC 0 BAT54S_TOL vf_err=0
R_nc1 K_NC 0 100Meg

I_hi 0 COM_HI DC 1m
X_hi A_NC 0 COM_HI BAT54S_TOL vf_err=0
R_nc2 A_NC 0 100Meg

.control
  unset askquit
  option numdgt=7
  op
  if $sim_status = 1
    quit 1
  end
  let bat_vf_lo_1ma_85c = v(A_LO)
  let bat_vf_hi_1ma_85c = v(COM_HI)
  print bat_vf_lo_1ma_85c bat_vf_hi_1ma_85c
  quit 0
.endc
.end
"""
    res85 = run_deck_text(deck_85, WORK_DIR, "u04_bat54s_85c")
    m85 = res85.measurements

    vz_5ma = m["vz_5ma"]
    vz_0p7 = m["vz_0p7ma"]
    ir_20v = m["ir_20v"]
    vbr = m["vbr_1ma"]
    vc = m["vc_18p6a"]
    vf_lo_1 = m["bat_vf_lo_1ma"]
    vf_hi_1 = m["bat_vf_hi_1ma"]
    vf_lo_10 = m["bat_vf_lo_10ma"]
    vf_hi_10 = m["bat_vf_hi_10ma"]
    bat_ir = m["bat_ir_25v"]
    vf_lo_85 = m85["bat_vf_lo_1ma_85c"]
    vf_hi_85 = m85["bat_vf_hi_1ma_85c"]
    vbr_15k = m["vbr_15k"]
    vc_15k = m["vc_15k"]
    vbr_6v0 = m["vbr_6v0"]
    vc_6v0 = m["vc_6v0"]
    d4730_ir = m["d4730_ir_3v3"]
    d4730_vz = m["d4730_vz_64ma"]
    d4730_shift = m["d4730_vz_wrap"] - d4730_vz
    ir_58v = m["ir_58v"]
    vbr_58a = m["vbr_58a"]
    vc_58a = m["vc_58a"]

    ok = (
        acc["mm1z12_min"] <= vz_5ma <= acc["mm1z12_max"]
        and ir_20v <= acc["smbj20a_ir_max"]
        and acc["smbj20a_vbr_min"] <= vbr <= acc["smbj20a_vbr_max"]
        and vc <= acc["smbj20a_vc_max"]
        and vf_lo_1 <= acc["bat54s_vf_1ma_max"]
        and vf_hi_1 <= acc["bat54s_vf_1ma_max"]
        and vf_lo_85 <= acc["bat54s_vf_1ma_max"]
        and vf_hi_85 <= acc["bat54s_vf_1ma_max"]
        and bat_ir <= acc["bat54s_ir_25v_max"]
        and acc["tvs15ke15a_vbr_min"] <= vbr_15k <= acc["tvs15ke15a_vbr_max"]
        and vc_15k <= acc["tvs15ke15a_vc_max"]
        and acc["smbj6a_vbr_min"] <= vbr_6v0 <= acc["smbj6a_vbr_max"]
        and vc_6v0 <= acc["smbj6a_vc_max"]
        and d4730_ir < acc["d1n4730a_ir_3v3_max"]
        and acc["d1n4730a_vz_min"] <= d4730_vz <= acc["d1n4730a_vz_max"]
        and abs(d4730_shift - 0.195) < 0.005
        and ir_58v <= acc["smcj58a_ir_max"]
        and acc["smcj58a_vbr_min"] <= vbr_58a <= acc["smcj58a_vbr_max"]
        and vc_58a <= acc["smcj58a_vc_max"]
    )

    OUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    with OUT_CSV.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["device", "metric", "value", "limit", "status"])
        w.writerow(["MM1Z12", "Vz_5mA_V", f"{vz_5ma:.4f}", f"[{acc['mm1z12_min']}, {acc['mm1z12_max']}]", "PASS" if acc["mm1z12_min"] <= vz_5ma <= acc["mm1z12_max"] else "FAIL"])
        w.writerow(["MM1Z12", "Vz_0p7mA_V", f"{vz_0p7:.4f}", "info (in-circuit knee)", "INFO"])
        w.writerow(["SMBJ20A", "Ir_20V_A", f"{ir_20v:.4e}", f"<= {acc['smbj20a_ir_max']}", "PASS" if ir_20v <= acc["smbj20a_ir_max"] else "FAIL"])
        w.writerow(["SMBJ20A", "Vbr_1mA_V", f"{vbr:.4f}", f"[{acc['smbj20a_vbr_min']}, {acc['smbj20a_vbr_max']}]", "PASS" if acc["smbj20a_vbr_min"] <= vbr <= acc["smbj20a_vbr_max"] else "FAIL"])
        w.writerow(["SMBJ20A", "Vc_18p6A_V", f"{vc:.4f}", f"<= {acc['smbj20a_vc_max']}", "PASS" if vc <= acc["smbj20a_vc_max"] else "FAIL"])
        w.writerow(["BAT54S", "Vf_lo_1mA_25C_V", f"{vf_lo_1:.4f}", f"<= {acc['bat54s_vf_1ma_max']}", "PASS" if vf_lo_1 <= acc["bat54s_vf_1ma_max"] else "FAIL"])
        w.writerow(["BAT54S", "Vf_hi_1mA_25C_V", f"{vf_hi_1:.4f}", f"<= {acc['bat54s_vf_1ma_max']}", "PASS" if vf_hi_1 <= acc["bat54s_vf_1ma_max"] else "FAIL"])
        w.writerow(["BAT54S", "Vf_lo_10mA_25C_V", f"{vf_lo_10:.4f}", "info (~0.35-0.45 V)", "INFO"])
        w.writerow(["BAT54S", "Vf_hi_10mA_25C_V", f"{vf_hi_10:.4f}", "info (~0.35-0.45 V)", "INFO"])
        w.writerow(["BAT54S", "Vf_lo_1mA_85C_V", f"{vf_lo_85:.4f}", f"<= {acc['bat54s_vf_1ma_max']}", "PASS" if vf_lo_85 <= acc["bat54s_vf_1ma_max"] else "FAIL"])
        w.writerow(["BAT54S", "Vf_hi_1mA_85C_V", f"{vf_hi_85:.4f}", f"<= {acc['bat54s_vf_1ma_max']}", "PASS" if vf_hi_85 <= acc["bat54s_vf_1ma_max"] else "FAIL"])
        w.writerow(["BAT54S", "Ir_25V_25C_A", f"{bat_ir:.4e}", f"<= {acc['bat54s_ir_25v_max']}", "PASS" if bat_ir <= acc["bat54s_ir_25v_max"] else "FAIL"])
        w.writerow(["1.5KE15A", "Vbr_1mA_V", f"{vbr_15k:.4f}", f"[{acc['tvs15ke15a_vbr_min']}, {acc['tvs15ke15a_vbr_max']}]", "PASS" if acc["tvs15ke15a_vbr_min"] <= vbr_15k <= acc["tvs15ke15a_vbr_max"] else "FAIL"])
        w.writerow(["1.5KE15A", "Vc_71A_V", f"{vc_15k:.4f}", f"<= {acc['tvs15ke15a_vc_max']}", "PASS" if vc_15k <= acc["tvs15ke15a_vc_max"] else "FAIL"])
        w.writerow(["SMBJ6.0A", "Vbr_1mA_V", f"{vbr_6v0:.4f}", f"[{acc['smbj6a_vbr_min']}, {acc['smbj6a_vbr_max']}]", "PASS" if acc["smbj6a_vbr_min"] <= vbr_6v0 <= acc["smbj6a_vbr_max"] else "FAIL"])
        w.writerow(["SMBJ6.0A", "Vc_58p3A_V", f"{vc_6v0:.4f}", f"<= {acc['smbj6a_vc_max']}", "PASS" if vc_6v0 <= acc["smbj6a_vc_max"] else "FAIL"])
        w.writerow(["1N4730A", "Ir_3p3V_A", f"{d4730_ir:.4e}", f"< {acc['d1n4730a_ir_3v3_max']}", "PASS" if d4730_ir < acc["d1n4730a_ir_3v3_max"] else "FAIL"])
        w.writerow(["1N4730A", "Vz_64mA_V", f"{d4730_vz:.4f}", f"[{acc['d1n4730a_vz_min']}, {acc['d1n4730a_vz_max']}]", "PASS" if acc["d1n4730a_vz_min"] <= d4730_vz <= acc["d1n4730a_vz_max"] else "FAIL"])
        w.writerow(["1N4730A", "Wrapper_shift_V", f"{d4730_shift:.4f}", "0.195 +/- 0.005", "PASS" if abs(d4730_shift - 0.195) < 0.005 else "FAIL"])
        w.writerow(["SMCJ58A", "Ir_58V_A", f"{ir_58v:.4e}", f"<= {acc['smcj58a_ir_max']}", "PASS" if ir_58v <= acc["smcj58a_ir_max"] else "FAIL"])
        w.writerow(["SMCJ58A", "Vbr_1mA_V", f"{vbr_58a:.4f}", f"[{acc['smcj58a_vbr_min']}, {acc['smcj58a_vbr_max']}]", "PASS" if acc["smcj58a_vbr_min"] <= vbr_58a <= acc["smcj58a_vbr_max"] else "FAIL"])
        w.writerow(["SMCJ58A", "Vc_16A_V", f"{vc_58a:.4f}", f"<= {acc['smcj58a_vc_max']}", "PASS" if vc_58a <= acc["smcj58a_vc_max"] else "FAIL"])

    print(f"u04 MM1Z12 : Vz(5mA)={vz_5ma:.3f} V, Vz(0.7mA)={vz_0p7:.3f} V")
    print(f"u04 SMBJ20A: Ir(20V)={ir_20v*1e6:.3f} uA, Vbr(1mA)={vbr:.3f} V, Vc(18.6A)={vc:.3f} V")
    print(f"u04 BAT54S : Vf_lo(1mA/10mA)={vf_lo_1:.3f}/{vf_lo_10:.3f} V, Vf_hi(1mA/10mA)={vf_hi_1:.3f}/{vf_hi_10:.3f} V, @85C={vf_hi_85:.3f} V, Ir(25V)={bat_ir*1e6:.3f} uA")
    print(f"u04 1.5KE15A: Vbr={vbr_15k:.3f} V, Vc(71A)={vc_15k:.3f} V | SMBJ6.0A: Vbr={vbr_6v0:.3f} V, Vc(58.3A)={vc_6v0:.3f} V")
    print(f"u04 1N4730A: Ir(3.3V)={d4730_ir*1e6:.2f} uA, Vz(64mA)={d4730_vz:.3f} V, +195mV_shift={d4730_shift*1e3:.1f} mV")
    print(f"u04 SMCJ58A : Ir(58V)={ir_58v*1e6:.3f} uA, Vbr(1mA)={vbr_58a:.3f} V, Vc(16A)={vc_58a:.3f} V")
    return ok
