# Verification Pipeline Overview

How **Larry PDB (`PDB_MERGED`, Rev 2 / `v2.1.0`)** flows reproducibly from KiCad schematics through `ngspice` simulations to auditable PDR/CDR reports.

```mermaid
flowchart LR
    subgraph SRC["1. Source Design & Models"]
        KC["KiCad Schematics<br/>circuits/PDB_MERGED/<br/>(273 parts, 7 active sheets)"]
        DUT_SCH["Isolated DUT Schematics<br/>circuits/integration/*"]
        TOL["models/tolerances.yaml<br/>+ vendor/*.lib + wrappers/*.sub"]
    end

    subgraph EXP["2. Netlist Export"]
        EXP_PY["scripts/export_subckts.py<br/>(kicad-cli -> sanitized .subckt)"]
        SUB["sim/dut/*.sub<br/>(parameterized passives, no GND=0)"]
    end

    subgraph RUN["3. Automated Simulation"]
        RUN_PY["scripts/run_all.py<br/>(cwd=REPO_ROOT, .spiceinit)"]
        HARN["tests/**/*.cir + config.yaml<br/>+ sim/stimuli/ + sim/options/"]
        MET["results/metrics/*.csv<br/>(tracked; results/raw/ gitignored)"]
    end

    subgraph REP["4. Reports, Plots & Audit"]
        BLD["scripts/build_reports.py<br/>(metrics + tolerances.yaml)"]
        AUD["scripts/audit_traceability.py --strict<br/>+ pytest tests/pipeline/"]
        R12["Reports 01 & 02 + SVG/HTML Plots<br/>(WCCA Matrix & Derating Audit)"]
        R34["Curated Reports 03 & 04<br/>(HIL Protocol & ECO Register)"]
    end

    KC -.->|"Reference topology<br/>& BOM/ERC audit"| DUT_SCH
    DUT_SCH --> EXP_PY --> SUB
    SUB --> RUN_PY
    TOL --> RUN_PY
    HARN --> RUN_PY
    RUN_PY --> MET
    MET --> BLD --> R12
    TOL --> BLD
    R12 --> AUD
    R34 --> AUD
```

> [!TIP]
> **Physical Intuition — Why automate everything instead of clicking "Run" in KiCad GUI?**
> KiCad GUI is fantastic for debugging *one* waveform visually. But WCCA needs hundreds of repeatable runs across temperatures (`0/25/85 °C`), tolerances, and fault modes. Keeping the pipeline CLI-driven guarantees that if someone swaps a resistor or updates a model, one command regenerates every metric, plot, and report with **zero copy-paste errors**.

Related: [scripts/README.md](../../../scripts/README.md) · [ONBOARDING.md](../../ONBOARDING.md).
