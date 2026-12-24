"""Export KiCad DUT schematics via kicad-cli into clean, parameterized SPICE .subckt files."""

from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import tempfile
from pathlib import Path
import yaml

REPO_ROOT = Path(__file__).resolve().parents[1]
FALLBACK_KICAD_CLI = Path(
    r"C:\Users\Mohammed Hany\AppData\Local\Programs\KiCad\10.0\bin\kicad-cli.exe"
)

_VAL_TOKEN_RE = re.compile(
    r"^([0-9]+(?:\.[0-9]+)?)\s*([pnuµmkMgG]?)(?:[FfHhVvAaRr]|ohm|ohms|Ω)?\b",
    re.IGNORECASE,
)


def find_kicad_cli() -> Path:
    found = shutil.which("kicad-cli") or shutil.which("kicad-cli.exe")
    if found:
        return Path(found)
    if FALLBACK_KICAD_CLI.exists():
        return FALLBACK_KICAD_CLI
    raise FileNotFoundError("kicad-cli.exe not found in PATH or fallback location.")


def sanitize_passive_value(raw_val: str) -> str:
    """Sanitize KiCad passive strings like '470uF 35V low-ESR' or '68k 1%' into SPICE values."""
    s = raw_val.strip().replace("Ω", "").replace("µ", "u")
    # Guard Megaohm: explicit M or Mohm -> MEG (case-sensitive check before lowercasing)
    m_meg = re.match(r"^([0-9]+(?:\.[0-9]+)?)\s*M(?:ohm|ohms)?(?:\s|$)", s)
    if m_meg:
        return f"{m_meg.group(1)}MEG"
    m = _VAL_TOKEN_RE.match(s)
    if not m:
        raise ValueError(f"Cannot parse passive SPICE value from: {raw_val!r}")
    num, prefix = m.group(1), m.group(2)
    if prefix == "M":
        prefix = "MEG"
    elif prefix in {"K"}:
        prefix = "k"
    elif prefix in {"G"}:
        prefix = "g"
    else:
        prefix = prefix.lower()
    return f"{num}{prefix}"


def _clean_net(node: str, ports_set: set[str] | None = None) -> str:
    node = node.strip()
    if node.startswith("/"):
        node = node[1:]
    node = node.replace("-", "_")
    if node.upper() == "GND" or node == "0":
        raise ValueError(
            "Global GND/0 detected inside DUT schematic! Use GNDA/GNDPWR net labels only."
        )
    if node and node[0].isdigit() and (ports_set is None or node not in ports_set):
        node = f"N_{node}"
    return node


def export_target(scope: str, target: str) -> Path:
    """Export circuits/<scope>/<target>/<target>.kicad_sch -> sim/dut/<target>.sub."""
    sch_path = REPO_ROOT / "circuits" / scope / target / f"{target}.kicad_sch"
    cfg_path = REPO_ROOT / "tests" / scope / target / "config.yaml"
    out_path = REPO_ROOT / "sim" / "dut" / f"{target}.sub"

    if not sch_path.exists():
        raise FileNotFoundError(f"DUT schematic not found: {sch_path}")
    if not cfg_path.exists():
        raise FileNotFoundError(f"Test config not found: {cfg_path}")

    cfg = yaml.safe_load(cfg_path.read_text(encoding="utf-8"))
    ports: list[str] = cfg["ports"]
    ports_set = set(ports)
    subckt_name: str = cfg.get("subckt_name", target.upper())
    esr_caps: dict[str, str] = cfg.get("esr_caps", {})
    device_rewrites: dict[str, dict] = cfg.get("device_rewrites", {})
    fuse_shorts: dict[str, str] = cfg.get("fuse_resistances", {})

    kicad_cli = find_kicad_cli()
    with tempfile.TemporaryDirectory() as tmpdir:
        raw_cir = Path(tmpdir) / f"{target}.cir"
        proc = subprocess.run(
            [
                str(kicad_cli),
                "sch",
                "export",
                "netlist",
                "--format",
                "spice",
                "-o",
                str(raw_cir),
                str(sch_path),
            ],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            check=True,
        )
        raw_lines = raw_cir.read_text(encoding="utf-8", errors="replace").splitlines()

    body_lines: list[str] = []
    hoisted_includes: list[str] = []
    subckt_params: list[str] = []
    seen_nets: set[str] = set()

    for line in raw_lines:
        s = line.strip()
        if not s or s.startswith("*"):
            continue
        low = s.lower()
        if low.startswith((".title", ".end", ".save", ".probe", ".options")):
            continue
        if low.startswith((".include", ".lib", ".model")):
            hoisted_includes.append(s)
            continue

        tokens = s.split()
        ref = tokens[0]

        # Handle fuse placeholder R/X lines
        for f_ref, f_val in fuse_shorts.items():
            if ref in {f_ref, f"X{f_ref}", f"R{f_ref}"}:
                # Expected 2-node netlist entry or rewrite
                n1, n2 = _clean_net(tokens[1], ports_set), _clean_net(tokens[2], ports_set)
                seen_nets.update([n1, n2])
                pname = f"{f_ref.lower()}_r"
                subckt_params.append(f"{pname}={f_val}")
                body_lines.append(f"R_{f_ref} {n1} {n2} {{{pname}}}")
                ref = "__HANDLED__"
                break
        if ref == "__HANDLED__":
            continue

        # Handle explicit active-device wrapper rewrites declared in config.yaml
        matched_rewrite = None
        for rw_ref, rw_cfg in device_rewrites.items():
            norm_ref = re.sub(r"^X(?=[A-Z])", "", ref.upper())
            if norm_ref == rw_ref.upper() or ref.upper() == rw_ref.upper():
                matched_rewrite = (rw_ref, rw_cfg)
                break
        if matched_rewrite:
            rw_ref, rw_cfg = matched_rewrite
            n_nodes = rw_cfg["num_nodes"]
            nodes = [_clean_net(tok, ports_set) for tok in tokens[1 : 1 + n_nodes]]
            seen_nets.update(nodes)
            if "pin_order" in rw_cfg:
                nodes = [nodes[i] for i in rw_cfg["pin_order"]]
            model_expr = rw_cfg["wrapper"]
            params_map: dict[str, str] = rw_cfg.get("params", {})
            p_assigns = []
            for p_arg, p_default in params_map.items():
                hdr_p = f"{rw_ref.lower()}_{p_arg}"
                subckt_params.append(f"{hdr_p}={p_default}")
                p_assigns.append(f"{p_arg}={{{hdr_p}}}")
            prefix = rw_cfg.get("prefix", "X")
            line_out = f"{prefix}_{rw_ref} {' '.join(nodes)} {model_expr}"
            if p_assigns:
                line_out += " " + " ".join(p_assigns)
            body_lines.append(line_out)
            continue

        # Handle R / C / L passives: auto-parameterize and optionally inject ESR
        if ref[0].upper() in {"R", "C", "L"} and len(tokens) >= 4:
            n1, n2 = _clean_net(tokens[1], ports_set), _clean_net(tokens[2], ports_set)
            seen_nets.update([n1, n2])
            val_str = sanitize_passive_value(" ".join(tokens[3:]))
            scale_param = f"{ref.lower()}_scale"
            subckt_params.append(f"{scale_param}=1.0")
            if ref.upper() in esr_caps:
                esr_param = f"{ref.lower()}_esr"
                subckt_params.append(f"{esr_param}={esr_caps[ref.upper()]}")
                esr_node = f"{ref}_esr_int"
                body_lines.append(f"R_esr_{ref} {n1} {esr_node} {{{esr_param}}}")
                body_lines.append(f"{ref} {esr_node} {n2} {{{val_str} * {scale_param}}}")
            else:
                body_lines.append(f"{ref} {n1} {n2} {{{val_str} * {scale_param}}}")
            continue

        # Fallback: sanitize net names on remaining SPICE lines
        cleaned_toks = [ref]
        param_start = next(
            (i for i, t in enumerate(tokens[1:], start=1) if "=" in t or t.startswith("{")),
            len(tokens),
        )
        for idx, tok in enumerate(tokens[1:], start=1):
            if idx >= param_start:
                cleaned_toks.append(tok)
            elif idx == param_start - 1 and param_start > 2:
                cleaned_toks.append(tok[1:] if tok.startswith("/") else tok)
            else:
                node = _clean_net(tok, ports_set)
                seen_nets.add(node)
                cleaned_toks.append(node)
        body_lines.append(" ".join(cleaned_toks))

    missing_ports = [p for p in ports if p not in seen_nets]
    if missing_ports:
        raise RuntimeError(
            f"Exported netlist for {target} is missing required ports: {missing_ports}"
        )

    out_path.parent.mkdir(parents=True, exist_ok=True)
    header_parts = [".subckt", subckt_name, *ports, *subckt_params]
    lines_out = [
        f"* Auto-generated DUT subcircuit from {sch_path.relative_to(REPO_ROOT).as_posix()}",
        *hoisted_includes,
        " ".join(header_parts),
        *[f"  {bl}" for bl in body_lines],
        f".ends {subckt_name}",
        "",
    ]
    out_path.write_text("\n".join(lines_out), encoding="utf-8")
    return out_path


def main() -> None:
    parser = argparse.ArgumentParser(description="Export KiCad DUT schematics to .subckt")
    parser.add_argument("--scope", default="integration", choices=["unit", "integration", "system"])
    parser.add_argument("--target", required=True, help="Comma-separated DUT target folder(s)")
    args = parser.parse_args()

    for tgt in [t.strip() for t in args.target.split(",") if t.strip()]:
        out = export_target(args.scope, tgt)
        print(f"Exported {tgt} -> {out.relative_to(REPO_ROOT).as_posix()}")


if __name__ == "__main__":
    main()
