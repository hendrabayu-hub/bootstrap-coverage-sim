"""Jalankan satu eksperimen dari file config, simpan hasil + metadata di results/<name>/.

Contoh:
    python experiments/run_experiment.py --config experiments/config_exponential_n20.json
"""
from __future__ import annotations

import argparse
import csv
import json
import time

from _common import ROOT, env_metadata, get_logger, write_json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

from bootsim import TRUE_MEAN, run_study, run_study_parallel, summarize  # noqa: E402


def plot_results(out: np.ndarray, cfg: dict, summ: dict, path) -> None:
    mu = TRUE_MEAN[cfg["dist"]]
    fig, axes = plt.subplots(1, 2, figsize=(11, 4), gridspec_kw={"width_ratios": [1.6, 1]})
    ax = axes[0]
    k = 60
    for i in range(k):
        lo, hi = out[i, 0], out[i, 1]
        miss = not (lo <= mu <= hi)
        ax.plot([lo, hi], [i, i], color="#d1495b" if miss else "#2a6fb0", lw=1.6)
    ax.axvline(mu, color="k", ls="--", lw=1)
    ax.set_yticks([])
    ax.set_xlabel("95% CI bootstrap persentil untuk mean")
    ax.set_title(f"{k} replikasi pertama (merah = tidak memuat mu = {mu:.3f})", fontsize=10)

    ax = axes[1]
    names = ["bootstrap_percentile", "t_interval"]
    labels = ["Bootstrap\npersentil", "t-interval"]
    cov = [summ[nm]["coverage"] for nm in names]
    err = [1.96 * summ[nm]["coverage_mcse"] for nm in names]
    ax.bar(labels, cov, yerr=err, capsize=6, color=["#2a6fb0", "#8a63b8"], alpha=0.85)
    ax.axhline(1 - cfg["alpha"], color="k", ls="--", lw=1, label="nominal 0.95")
    for i, c in enumerate(cov):
        ax.text(i, c + err[i] + 0.004, f"{c:.3f}", ha="center", fontsize=10)
    ax.set_ylim(0.8, 1.0)
    ax.set_ylabel("coverage empiris (± 1.96 MCSE)")
    ax.set_title(f"{cfg['dist']}, n = {cfg['n']}, R = {cfg['R']}, B = {cfg['B']}", fontsize=10)
    ax.legend(fontsize=8, loc="lower right")
    fig.tight_layout()
    fig.savefig(path, dpi=130)
    plt.close(fig)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    args = ap.parse_args()
    cfg_path = (ROOT / args.config) if not args.config.startswith("/") else __import__("pathlib").Path(args.config)
    cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
    outdir = ROOT / "results" / cfg["name"]
    log = get_logger(cfg["name"], outdir / "run.log")

    meta = env_metadata()
    log.info("config %s: %s", cfg_path.name, json.dumps(cfg))
    log.info("env: python %s, numpy %s, scipy %s, git %s", meta["python"], meta["numpy"], meta["scipy"], meta["git_commit"])

    t0 = time.perf_counter()
    if cfg.get("n_workers", 1) > 1:
        out = run_study_parallel(cfg, method=cfg.get("method", "fast"), n_workers=cfg["n_workers"])
    else:
        out = run_study(cfg, method=cfg.get("method", "fast"))
    runtime = time.perf_counter() - t0
    summ = summarize(out, cfg)
    log.info("selesai %d replikasi dalam %.2f s", cfg["R"], runtime)
    for nm, s in summ.items():
        log.info("%-22s coverage = %.4f (MCSE %.4f), miss bawah = %.4f, miss atas = %.4f, lebar = %.4f",
                 nm, s["coverage"], s["coverage_mcse"], s["miss_below"], s["miss_above"], s["mean_width"])

    write_json({"config": cfg, "summary": summ, "runtime_s": round(runtime, 3),
                "true_mean": TRUE_MEAN[cfg["dist"]], "metadata": meta}, outdir / "results.json")
    with open(outdir / "replications.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["rep", "boot_lo", "boot_hi", "t_lo", "t_hi"])
        for i, row in enumerate(out):
            w.writerow([i, *[f"{v:.10f}" for v in row]])
    plot_results(out, cfg, summ, outdir / "coverage.png")
    log.info("output: %s", ", ".join(p.name for p in sorted(outdir.iterdir())))


if __name__ == "__main__":
    main()
