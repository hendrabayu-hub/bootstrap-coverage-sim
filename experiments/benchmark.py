"""Bagian B & C: benchmark slow vs fast (optimasi) dan serial vs parallel.

Aturan benchmark yang adil: konfigurasi & seed sama, satu warm-up run (tidak dihitung),
lalu `repeats` run dan dilaporkan median serta min; output dicek identik.
    python experiments/benchmark.py
"""
from __future__ import annotations

import csv
import os
import statistics
import time

from _common import ROOT, env_metadata, write_json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

from bootsim import run_study, run_study_parallel  # noqa: E402

OUT = ROOT / "results" / "benchmark"
BASE = {"dist": "exponential", "n": 20, "alpha": 0.05, "master_seed": 32}


def timeit(fn, repeats: int):
    fn()                                            # warm-up (import, cache, pool start-up path)
    ts, res = [], None
    for _ in range(repeats):
        t0 = time.perf_counter(); res = fn(); ts.append(time.perf_counter() - t0)
    return res, statistics.median(ts), min(ts), ts


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []

    # ---- B. optimasi: slow vs fast (serial)
    cfg = {**BASE, "R": 300, "B": 1000}
    slow, t_slow, t_slow_min, _ = timeit(lambda: run_study(cfg, "slow"), 3)
    fast, t_fast, t_fast_min, _ = timeit(lambda: run_study(cfg, "fast"), 5)
    diff = float(np.max(np.abs(slow - fast)))
    rows += [dict(part="B", workload="R=300,B=1000", variant="slow (loop)", workers=1, median_s=t_slow, min_s=t_slow_min),
             dict(part="B", workload="R=300,B=1000", variant="fast (batched)", workers=1, median_s=t_fast, min_s=t_fast_min)]
    print(f"B: slow {t_slow:.3f}s, fast {t_fast:.3f}s, speedup {t_slow / t_fast:.1f}x, max|diff| = {diff:.1e}, "
          f"identik = {np.array_equal(slow, fast)}")

    # ---- C. parallel: serial vs n_workers pada beberapa ukuran beban
    par = {}
    for label, R, B, method in [("kecil", 100, 1000, "fast"), ("besar", 2000, 2000, "fast"), ("slow", 300, 1000, "slow")]:
        cfg = {**BASE, "R": R, "B": B}
        ser, t_ser, t_ser_min, _ = timeit(lambda: run_study(cfg, method), 3)
        rows.append(dict(part="C", workload=f"{label}: R={R},B={B},{method}", variant="serial", workers=1,
                         median_s=t_ser, min_s=t_ser_min))
        par[label] = {"serial_s": t_ser}
        for w in [2, 4]:
            out, t_par, t_par_min, _ = timeit(lambda: run_study_parallel(cfg, method, n_workers=w), 3)
            same = bool(np.array_equal(ser, out))
            rows.append(dict(part="C", workload=f"{label}: R={R},B={B},{method}", variant="parallel", workers=w,
                             median_s=t_par, min_s=t_par_min))
            par[label][f"workers_{w}"] = {"median_s": t_par, "speedup": t_ser / t_par, "identical_to_serial": same}
            print(f"C[{label}] workers={w}: serial {t_ser:.3f}s, parallel {t_par:.3f}s, speedup {t_ser / t_par:.2f}x, "
                  f"identik = {same}")

    with open(OUT / "benchmark.csv", "w", newline="", encoding="utf-8") as f:
        wtr = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        wtr.writeheader()
        for r in rows:
            wtr.writerow({**r, "median_s": f"{r['median_s']:.4f}", "min_s": f"{r['min_s']:.4f}"})
    write_json({"metadata": env_metadata(), "cpu_count": os.cpu_count(),
                "optimization": {"slow_median_s": t_slow, "fast_median_s": t_fast, "speedup": t_slow / t_fast,
                                 "max_abs_diff": diff, "identical": bool(np.array_equal(slow, fast))},
                "parallel": par}, OUT / "benchmark.json")

    # plot
    fig, axes = plt.subplots(1, 2, figsize=(11, 3.8))
    ax = axes[0]
    ax.bar(["slow\n(loop)", "fast\n(batched)"], [t_slow, t_fast], color=["#d1495b", "#2a6fb0"])
    ax.set_ylabel("runtime (s, median)")
    ax.set_title(f"Optimasi: speedup {t_slow / t_fast:.0f}x (R=300, B=1000)", fontsize=10)
    for i, v in enumerate([t_slow, t_fast]):
        ax.text(i, v, f"{v:.3f}s", ha="center", va="bottom")
    ax.set_ylim(0, t_slow * 1.15)
    ax = axes[1]
    labels = list(par.keys())
    xs = np.arange(len(labels)); wdt = 0.27
    for k, (key, col) in enumerate([("serial", "#888888"), ("workers_2", "#2a6fb0"), ("workers_4", "#8a63b8")]):
        vals = [1.0 if key == "serial" else par[l][key]["speedup"] for l in labels]
        ax.bar(xs + (k - 1) * wdt, vals, wdt, color=col, label=key.replace("_", " = ").replace("workers", "workers"))
    ax.axhline(1, color="k", lw=0.8)
    tick = {"kecil": "kecil (fast)\nR=100, B=1000", "besar": "besar (fast)\nR=2000, B=2000",
            "slow": "baseline loop\nR=300, B=1000"}
    ax.set_xticks(xs, [tick[l] for l in labels])
    ax.set_ylabel("speedup vs serial")
    ax.set_title(f"Parallel (ProcessPool, {os.cpu_count()} core)", fontsize=10)
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(OUT / "benchmark.png", dpi=130)


if __name__ == "__main__":
    main()
