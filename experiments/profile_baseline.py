"""Bagian A: profiling versi baseline (slow) dan versi fast dengan cProfile.

Menulis results/profile/: profile_slow.txt, profile_fast.txt, top10_slow.csv, profile.json
    python experiments/profile_baseline.py
"""
from __future__ import annotations

import cProfile
import csv
import io
import pstats
import time

from _common import ROOT, env_metadata, write_json

from bootsim import run_study  # noqa: E402

CFG = {"name": "profile", "dist": "exponential", "n": 20, "R": 100, "B": 1000, "alpha": 0.05, "master_seed": 32}
OUT = ROOT / "results" / "profile"


def profile(method: str):
    pr = cProfile.Profile()
    t0 = time.perf_counter()
    pr.enable()
    run_study(CFG, method=method)
    pr.disable()
    wall = time.perf_counter() - t0
    s = io.StringIO()
    st = pstats.Stats(pr, stream=s).strip_dirs().sort_stats("cumulative")
    st.print_stats(15)
    rows = []
    for (file, line, func), (cc, nc, tt, ct, _) in st.stats.items():
        rows.append({"function": f"{file}:{line}({func})", "ncalls": nc, "tottime": tt, "cumtime": ct,
                     "percall_cum": ct / nc if nc else 0.0})
    rows.sort(key=lambda r: r["cumtime"], reverse=True)
    return wall, s.getvalue(), rows, st.total_calls


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    summary = {"config": CFG, "metadata": env_metadata()}
    for method in ["slow", "fast"]:
        wall, text, rows, ncalls = profile(method)
        (OUT / f"profile_{method}.txt").write_text(text, encoding="utf-8")
        with open(OUT / f"top10_{method}.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            w.writeheader()
            w.writerows(rows[:10])
        summary[method] = {"wall_s_under_profiler": round(wall, 4), "total_function_calls": ncalls,
                           "top10": [{**r, "tottime": round(r["tottime"], 5), "cumtime": round(r["cumtime"], 5),
                                      "percall_cum": round(r["percall_cum"], 8)} for r in rows[:10]]}
        print(f"[{method}] {wall:.3f} s under cProfile, {ncalls:,} function calls")
    write_json(summary, OUT / "profile.json")


if __name__ == "__main__":
    main()
