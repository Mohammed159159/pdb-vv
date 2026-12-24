# Reference Library (`docs/resources/`)

Curated local archive of **16 authoritative PDFs** (standards, textbooks, technical guides, and papers) plus curated web links in [Links.md](Links.md) backing the methodology in [Standards Tailoring](../standards.md) and [V&V Design](../design.md).

---

## 1. Standards & Aerospace Guides

| Exact Filename | Size | What It Covers & Where It Applies in Larry PDB V&V |
| :--- | :---: | :--- |
| [Derating - EEE components.pdf](Derating%20-%20EEE%20components.pdf) | 0.99 MB | **ECSS-Q-ST-30-11C Rev. 2** — Official EEE component derating standard (load ratios, thermal $T_J$, protection-mode `5.3.2g–h`, transient/pulse `5.4.2`, fuse `6.17.3c`). Anchors [standards.md](../standards.md) §4 and Report 02. |
| [Electrical Design Worst-Case Circuit Analysis - Guidelines.pdf](Electrical%20Design%20Worst-Case%20Circuit%20Analysis%20-%20Guidelines.pdf) | 1.65 MB | **Aerospace / NASA `TOR-2013-00297 Rev A`** — Core WCCA process standard (functional partitioning, dual-method gate, PDD `T_i/T_t/T_a/T_o/T_r`, EVA Option 1, MC PI/DFI Option 5). Governs [standards.md](../standards.md) §3 and `int01`–`int05`. |
| [Worst Case Circuit Analysis (WCCA).pdf](Worst%20Case%20Circuit%20Analysis%20%28WCCA%29.pdf) | 0.11 MB | Concise NASA WCCA quick-reference overview summarizing EVA, RSS, and Monte Carlo workflows. Used as a rapid student entry reference alongside `TOR-2013-00297`. |
| [Failure Mode, Effects, and Criticality Analysis (FMECA).pdf](Failure%20Mode%2C%20Effects%2C%20and%20Criticality%20Analysis%20%28FMECA%29.pdf) | 6.59 MB | **ECSS-Q-ST-30-02C** — European space FMECA procedure defining functional/interface/piece-part analysis and criticality classification. Supports [standards.md](../standards.md) §5 and `FLT-01`–`FLT-09`. |
| [Procedures for performing a Failure Mode, Effects, and Criticality Analysis.pdf](Procedures%20for%20performing%20a%20Failure%20Mode%2C%20Effects%2C%20and%20Criticality%20Analysis.pdf) | 0.84 MB | **MIL-STD-1629A** (U.S. Department of Defense) — Classic FMECA worksheet structure separating function, failure mode, 3-tier effects, cause, and controls. Shapes our fault matrix in [docs/03-tests/README.md](../03-tests/README.md). |
| [Space Vehicle Failure Modes, Effects, and Criticality Analysis (FMECA) Guide.pdf](Space%20Vehicle%20Failure%20Modes%2C%20Effects%2C%20and%20Criticality%20Analysis%20%28FMECA%29%20Guide.pdf) | 2.68 MB | **Aerospace `TOR-2009(8591)-13`** — Practical guide for spacecraft FMECA scoping ("to level necessary"), severity-first review, and latent failure checks. Anchors our two-fault latent-TVS check (`FLT-01` with `D301` open). |
| [Recommended Failure Modes and Effects Analysis (FMEA) Practices for Non-Automobile Applications.pdf](Recommended%20Failure%20Modes%20and%20Effects%20Analysis%20%28FMEA%29%20Practices%20for%20Non-Automobile%20Applications.pdf) | 0.66 MB | **SAE ARP5580** — Non-automotive FMEA standard explaining why raw `RPN = S × O × D` gating is hazardous and must not replace severity-first / SPF prioritization. Cited in [standards.md](../standards.md) §5.2. |

## 2. Textbooks & Reliability References

| Exact Filename | Size | What It Covers & Where It Applies in Larry PDB V&V |
| :--- | :---: | :--- |
| [Effective FMEAs - Achieving Safe, Reliable, and Economical Products and Processes Using Failure Mode and Effects Analysis.pdf](Effective%20FMEAs%20-%20Achieving%20Safe%2C%20Reliable%2C%20and%20Economical%20Products%20and%20Processes%20Using%20Failure%20Mode%20and%20Effects%20Analysis.pdf) | 10.28 MB | Comprehensive practitioner textbook on structuring high-value FMEAs, including **Ch. 5 Interface FMEA** (power, thermal, signal, test/EGSE, HW/SW). Basis for the 5-domain matrix in [breakdown.md](../01-architecture/breakdown.md) §2. |
| [Fundamentals of Power Electronics.pdf](Fundamentals%20of%20Power%20Electronics.pdf) | 20.86 MB | Classic power-electronics textbook (Erickson & Maksimović) covering Middlebrook input filter design, LC damping ratio $\zeta$, and small-signal loop stability. Applied in `int01` (`19 V` LC), `int04` (`AMS1117` ESR zero), and `int05` (`48 V` filter + `R112` damper). |
| [The Designer Guide to Spice and Spectre.pdf](The%20Designer%20Guide%20to%20Spice%20and%20Spectre.pdf) | 18.53 MB | Ken Kundert's reference on SPICE Newton-Raphson convergence, integration methods (`trap` vs. `gear` numerical damping), tolerances (`reltol`/`vntol`/`abstol`), and charge conservation. Drives our `.inc` solver presets and `tmax/10` ringing gate. |
| [Reliability Analysis Methods.pdf](Reliability%20Analysis%20Methods.pdf) | 2.35 MB | Reliability engineering methods reference covering quantitative stress, failure-rate/mode concepts, and analytical verification techniques supporting [standards.md](../standards.md). |

## 3. WCCA Tutorials, Simulator Manual & Research Papers

| Exact Filename | Size | What It Covers & Where It Applies in Larry PDB V&V |
| :--- | :---: | :--- |
| [The Who, What, When, and Why of WCCA.pdf](The%20Who%2C%20What%2C%20When%2C%20and%20Why%20of%20WCCA.pdf) | 0.54 MB | Industry overview (Charles Hymowitz / AEi Systems style primer) explaining the purpose, workflow, and pitfalls of Worst-Case Circuit Analysis. Great conceptual intro for students. |
| [Electronic Designs Verification by Worst Case Circuit Analysis Method.pdf](Electronic%20Designs%20Verification%20by%20Worst%20Case%20Circuit%20Analysis%20Method.pdf) | 0.16 MB | Academic paper (`SINTES 2005`) demonstrating electronic design verification using Worst-Case Circuit Analysis. Cited in [design.md](../design.md). |
| [Worst-Case Analysis.pdf](Worst-Case%20Analysis.pdf) | 1.61 MB | Practical application note covering SPICE-based worst-case / binary EVA corner stepping and tolerance analysis. Supports our screened $2^k$ workflow in `sim/engines/`. |
| [ngspice-manual.pdf](ngspice-manual.pdf) | 2.72 MB | Official **ngspice User's Manual** documenting `.control` scripting, `.meas` extraction, compatibility modes (`ltpsa`), CLI flags (`-b` caveats), and solver options. Primary reference for `tests/**/*.cir` and `scripts/run_all.py`. |
| [From Natural Language to Real Schematics - An Automated Workflow for Power Electronics Schematic Synthesis.pdf](From%20Natural%20Language%20to%20Real%20Schematics%20-%20An%20Automated%20Workflow%20for%20Power%20Electronics%20Schematic%20Synthesis.pdf) | 5.10 MB | Research paper (Su et al., arXiv) exploring automated power-electronics schematic synthesis and verification workflows. Background reference for structured schematic/verification automation. |

---

## 4. Curated Web Links

See **[Links.md](Links.md)** for online links to:
- NASA SSRI Circuit Analysis Knowledge Base
- KiCad Official SPICE Discovery & Documentation
- NASA `LLIS 782` (*Part Electrical Stress Analysis*) & `LLIS 786` (*Independent Review of Reliability Analyses*)
- Holger Vogt's KiCon Europe 2024 talk & ngspice-Eeschema tutorial

---

Related: [ONBOARDING.md](../ONBOARDING.md) · [Standards Tailoring](../standards.md) · [V&V Design](../design.md).
