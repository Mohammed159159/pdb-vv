"""Level-1 EOL tolerance bounds and OAT sensitivity analysis (TOR-2013-00297)."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Callable


@dataclass
class ParameterSpec:
    """Constituent EOL tolerance specification for a single SPICE parameter."""

    name: str
    nominal: float
    distribution: str = "normal_3sigma"  # normal_3sigma | uniform
    mode: str = "scale"  # scale (multiplier around nominal) | offset (additive in unit)
    ti_neg: float = 0.0
    ti_pos: float = 0.0
    ti_type: str = "random"  # random | bias
    tt_ppm_per_c: float = 0.0
    tt_neg: float = 0.0
    tt_pos: float = 0.0
    tt_type: str = "bias"
    ta_neg: float = 0.0
    ta_pos: float = 0.0
    ta_type: str = "random"
    tr_neg: float = 0.0
    tr_pos: float = 0.0
    tr_type: str = "bias"
    to_neg: float = 0.0
    to_pos: float = 0.0
    to_type: str = "random"
    abs_min: float | None = None
    abs_max: float | None = None
    phys_min: float | None = None
    phys_max: float | None = None

    @property
    def is_temp_sensitive(self) -> bool:
        """Return True if this parameter declares any temperature drift term."""
        return (
            self.tt_ppm_per_c != 0.0
            or self.tt_neg != 0.0
            or self.tt_pos != 0.0
        )

    def clamp_physical(self, value: float) -> float:
        """Clamp a sampled value to explicit physical bounds (if configured)."""
        if self.phys_min is not None and value < self.phys_min:
            value = self.phys_min
        if self.phys_max is not None and value > self.phys_max:
            value = self.phys_max
        return float(value)

    def eol_bounds(
        self,
        temp_c: float,
        l1_mode: str = "eva",
        t_nom_c: float = 25.0,
    ) -> tuple[float, float]:
        """Compute (P_min, P_max) at temp_c using TOR-2013-00297 Level-1 EVA or RSS."""
        if self.abs_min is not None and self.abs_max is not None:
            lo, hi = float(self.abs_min), float(self.abs_max)
            if lo > hi:
                raise ValueError(
                    f"Invalid abs_min > abs_max for '{self.name}': {lo} > {hi}"
                )
            return self.clamp_physical(lo), self.clamp_physical(hi)

        dt = temp_c - t_nom_c
        tcr_shift = self.tt_ppm_per_c * 1e-6 * dt
        tcr_neg = max(0.0, -tcr_shift) if self.tt_type == "bias" else abs(tcr_shift)
        tcr_pos = max(0.0, tcr_shift) if self.tt_type == "bias" else abs(tcr_shift)

        terms = [
            (self.ti_neg, self.ti_pos, self.ti_type),
            (self.tt_neg + tcr_neg, self.tt_pos + tcr_pos, self.tt_type),
            (self.ta_neg, self.ta_pos, self.ta_type),
            (self.tr_neg, self.tr_pos, self.tr_type),
            (self.to_neg, self.to_pos, self.to_type),
        ]

        if l1_mode == "eva":
            frac_neg = sum(neg for neg, _, _ in terms)
            frac_pos = sum(pos for _, pos, _ in terms)
        elif l1_mode == "rss":
            nb = sum(neg for neg, _, typ in terms if typ == "bias")
            pb = sum(pos for _, pos, typ in terms if typ == "bias")
            rt_neg = math.sqrt(sum(neg**2 for neg, _, typ in terms if typ == "random"))
            rt_pos = math.sqrt(sum(pos**2 for _, pos, typ in terms if typ == "random"))
            frac_neg = nb + rt_neg
            frac_pos = pb + rt_pos
        else:
            raise ValueError(f"Unsupported l1_mode: {l1_mode}")

        if self.mode == "offset":
            base = abs(self.nominal) if self.nominal != 0.0 else 1.0
            lo, hi = -base * frac_neg, +base * frac_pos
        else:
            lo, hi = self.nominal * (1.0 - frac_neg), self.nominal * (1.0 + frac_pos)

        lo_c, hi_c = self.clamp_physical(lo), self.clamp_physical(hi)
        if lo_c > hi_c:
            lo_c, hi_c = hi_c, lo_c
        return lo_c, hi_c


def load_param_specs(raw_specs: list[dict]) -> list[ParameterSpec]:
    """Build ParameterSpec objects from config.yaml parameter dicts."""
    return [ParameterSpec(**item) for item in raw_specs]


def run_oat(
    params: list[ParameterSpec],
    eval_fn: Callable[[dict[str, float], float], float],
    temp_c: float,
    l1_mode: str = "eva",
) -> tuple[float, dict[str, tuple[float, float]], list[dict]]:
    """Run 2N One-at-a-Time sensitivity perturbations at temp_c."""
    nom_vec = {p.name: (0.0 if p.mode == "offset" else p.nominal) for p in params}
    y_nom = eval_fn(nom_vec, temp_c)
    bounds = {p.name: p.eol_bounds(temp_c, l1_mode=l1_mode) for p in params}

    oat_rows: list[dict] = []
    for p in params:
        lo, hi = bounds[p.name]
        v_lo = dict(nom_vec)
        v_lo[p.name] = lo
        y_lo = eval_fn(v_lo, temp_c)

        v_hi = dict(nom_vec)
        v_hi[p.name] = hi
        y_hi = eval_fn(v_hi, temp_c)

        span = abs(y_hi - y_lo)
        sign_for_max = 1 if y_hi >= y_lo else -1
        oat_rows.append(
            {
                "name": p.name,
                "p_min": lo,
                "p_max": hi,
                "y_at_pmin": y_lo,
                "y_at_pmax": y_hi,
                "span": span,
                "sign_for_max": sign_for_max,
            }
        )

    oat_rows.sort(key=lambda r: r["span"], reverse=True)
    return y_nom, bounds, oat_rows
