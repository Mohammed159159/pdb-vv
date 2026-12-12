"""CLI test runner for unit, integration, and system testbenches."""

from __future__ import annotations

import argparse
import importlib.util
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))


def run_target(scope: str, target: str) -> bool:
    test_dir = REPO_ROOT / "tests" / scope / target
    runner_py = test_dir / "run.py"
    if not runner_py.exists():
        raise FileNotFoundError(f"Missing test runner: {runner_py}")

    spec = importlib.util.spec_from_file_location(f"tests.{scope}.{target}.run", runner_py)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load {runner_py}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return bool(mod.run())


def discover_targets(scope: str) -> list[str]:
    scope_dir = REPO_ROOT / "tests" / scope
    return sorted(
        d.name for d in scope_dir.iterdir() if d.is_dir() and (d / "run.py").exists()
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Run Larry PDB V&V SPICE tests")
    parser.add_argument("--scope", required=True, choices=["unit", "integration", "system"])
    parser.add_argument("--target", default="all", help="Comma-separated target(s) or 'all'")
    args = parser.parse_args()

    targets = (
        discover_targets(args.scope)
        if args.target.strip().lower() == "all"
        else [t.strip() for t in args.target.split(",") if t.strip()]
    )
    if not targets:
        raise SystemExit(f"No runnable targets found in tests/{args.scope}/")

    all_ok = True
    for tgt in targets:
        print(f"\n=== Running {args.scope}/{tgt} ===")
        ok = run_target(args.scope, tgt)
        print(f"=== {args.scope}/{tgt}: {'PASS' if ok else 'FAIL'} ===")
        if not ok:
            all_ok = False

    if not all_ok:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
