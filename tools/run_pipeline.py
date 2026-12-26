# -*- coding: utf-8 -*-
"""
BICE-KR Multi-CPU DAG Parallel Pipeline Orchestrator (macOS / Windows / Linux)

Executes the full build -> AI/Art -> Static/Balance audit pipeline as a multi-process DAG
across available CPU cores, cutting total wall-clock turnaround time while preserving strict
dependency ordering:

  Stage 1:  build_bicekr_content.py
  Stage 2:  build_stateless_ai.py   ||   generate_art.py       (parallel subprocesses)
  Stage 3:  audit_bice_kr.py        ||   audit_balance.py      (parallel subprocesses)
"""

from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
import os
import subprocess
import sys
import time
from pathlib import Path

from env_paths import get_repo_root


def _run_step(name: str, cmd: list[str], cwd: Path) -> tuple[str, int, float, str, str]:
    t0 = time.perf_counter()
    proc = subprocess.run(cmd, cwd=str(cwd), capture_output=True, text=True)
    dt = time.perf_counter() - t0
    return name, proc.returncode, dt, proc.stdout, proc.stderr


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--offline", action="store_true", help="Run offline snapshot mode (skips live-only audit_balance.py).")
    ap.add_argument("--bice", type=Path, default=None, help="Optional path to BICE 12.10.1 workshop folder.")
    ap.add_argument("--skip-build", action="store_true", help="Only run Stage 3 parallel audits.")
    args = ap.parse_args()

    root = get_repo_root()
    py = sys.executable
    common_flags: list[str] = []
    if args.offline:
        common_flags.append("--offline")
    if args.bice is not None:
        common_flags.extend(["--bice", str(args.bice)])

    stages: list[tuple[str, list[tuple[str, list[str]]]]] = []
    if not args.skip_build:
        stages.append((
            "Stage 1 (Content Gen)",
            [("build_bicekr_content.py", [py, "tools/build_bicekr_content.py", *common_flags])],
        ))
        stages.append((
            "Stage 2 (Parallel AI + GPU/DXT5 Art)",
            [
                ("build_stateless_ai.py", [py, "tools/build_stateless_ai.py", *common_flags]),
                ("generate_art.py", [py, "tools/generate_art.py"]),
                ("generate_focus_idea_art.py", [py, "tools/generate_focus_idea_art.py"]),
            ],
        ))
    stage3: list[tuple[str, list[str]]] = [
        ("audit_bice_kr.py", [py, "tools/audit_bice_kr.py", *common_flags]),
    ]
    if not args.offline:
        bal_flags = ["--bice", str(args.bice)] if args.bice is not None else []
        stage3.append(("audit_balance.py", [py, "tools/audit_balance.py", *bal_flags]))
    stages.append(("Stage 3 (Parallel Live & Balance Audits)", stage3))

    t_wall0 = time.perf_counter()
    sum_cpu_wall = 0.0
    print(f"=== BICE-KR PARALLEL PIPELINE (host CPUs: {os.cpu_count()}) ===")

    for st_name, tasks in stages:
        st_t0 = time.perf_counter()
        if len(tasks) == 1:
            results = [_run_step(tasks[0][0], tasks[0][1], root)]
        else:
            with ThreadPoolExecutor(max_workers=len(tasks)) as ex:
                futs = [ex.submit(_run_step, n, c, root) for n, c in tasks]
                results = [f.result() for f in futs]
        st_dt = time.perf_counter() - st_t0
        print(f"[{st_name}] wall={st_dt:.3f}s")
        for name, rc, dt, out, err in results:
            sum_cpu_wall += dt
            status = "OK" if rc == 0 else f"FAIL(rc={rc})"
            print(f"  - {name:26s}: {dt:.3f}s [{status}]")
            if rc != 0:
                if out:
                    print(out)
                if err:
                    print(err, file=sys.stderr)
                return rc

    total_wall = time.perf_counter() - t_wall0
    speedup = sum_cpu_wall / max(total_wall, 1e-6)
    print(f"=== PIPELINE COMPLETE: wall={total_wall:.3f}s (serial sum={sum_cpu_wall:.3f}s, {speedup:.2f}x parallel speedup) ===")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
