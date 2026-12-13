"""Studi simulasi coverage 95% CI bootstrap persentil untuk mean.

Tiga implementasi dengan hasil numerik yang sama:
  - run_study(cfg, method="slow")  : baseline, loop Python per resample bootstrap
  - run_study(cfg, method="fast")  : resample bootstrap dibuat sekaligus (batched/vectorized)
  - run_study_parallel(...)        : versi "fast" yang replikasinya dibagi ke beberapa proses

Setiap replikasi r memakai stream RNG sendiri: SeedSequence(master_seed).spawn(R)[r].
Karena itu hasilnya tidak bergantung pada urutan eksekusi atau jumlah worker.
"""
from __future__ import annotations

import numpy as np
from scipy import stats

TRUE_MEAN = {
    "exponential": 1.0,                 # Exp(1)
    "lognormal": float(np.exp(0.5)),    # LogNormal(0, 1)
    "normal": 0.0,                      # N(0, 1)
}


def draw_sample(dist: str, n: int, rng: np.random.Generator) -> np.ndarray:
    if dist == "exponential":
        return rng.exponential(1.0, size=n)
    if dist == "lognormal":
        return rng.lognormal(0.0, 1.0, size=n)
    if dist == "normal":
        return rng.normal(0.0, 1.0, size=n)
    raise ValueError(f"distribusi tidak dikenal: {dist}")


# ---------------------------------------------------------------- bootstrap CI
def boot_ci_slow(x: np.ndarray, B: int, alpha: float, rng: np.random.Generator) -> tuple[float, float]:
    """Baseline: satu resample per iterasi loop Python."""
    n = len(x)
    means = []
    for _ in range(B):
        idx = rng.integers(0, n, size=n)
        xb = x[idx]
        means.append(np.mean(xb))
    means = np.array(means)
    lo, hi = np.percentile(means, [100 * alpha / 2, 100 * (1 - alpha / 2)])
    return float(lo), float(hi)


def boot_ci_fast(x: np.ndarray, B: int, alpha: float, rng: np.random.Generator) -> tuple[float, float]:
    """Optimasi: B resample dibuat dalam satu panggilan (matriks indeks B x n).

    rng.integers(0, n, size=(B, n)) menghasilkan bilangan yang sama persis dengan
    B panggilan rng.integers(0, n, size=n) berurutan, sehingga hasilnya identik dengan
    boot_ci_slow untuk stream RNG yang sama.
    """
    n = len(x)
    idx = rng.integers(0, n, size=(B, n))
    means = x[idx].mean(axis=1)
    lo, hi = np.percentile(means, [100 * alpha / 2, 100 * (1 - alpha / 2)])
    return float(lo), float(hi)


CI_FUNCS = {"slow": boot_ci_slow, "fast": boot_ci_fast}


# ---------------------------------------------------------------- satu replikasi
def one_replication(seed_seq: np.random.SeedSequence, cfg: dict, method: str, t_q: float) -> tuple:
    rng = np.random.default_rng(seed_seq)
    x = draw_sample(cfg["dist"], cfg["n"], rng)
    lo, hi = CI_FUNCS[method](x, cfg["B"], cfg["alpha"], rng)
    xbar, se = x.mean(), x.std(ddof=1) / np.sqrt(cfg["n"])
    return lo, hi, xbar - t_q * se, xbar + t_q * se


def replication_seeds(cfg: dict) -> list[np.random.SeedSequence]:
    return np.random.SeedSequence(cfg["master_seed"]).spawn(cfg["R"])


def run_reps(cfg: dict, method: str, seeds: list) -> np.ndarray:
    """Jalankan sekumpulan replikasi; kembalikan array (len(seeds), 4)."""
    t_q = stats.t.ppf(1 - cfg["alpha"] / 2, cfg["n"] - 1)
    return np.array([one_replication(s, cfg, method, t_q) for s in seeds])


def run_study(cfg: dict, method: str = "fast") -> np.ndarray:
    """Serial: semua replikasi dalam satu proses."""
    return run_reps(cfg, method, replication_seeds(cfg))


# ---------------------------------------------------------------- ringkasan
def summarize(out: np.ndarray, cfg: dict) -> dict:
    mu = TRUE_MEAN[cfg["dist"]]
    R = out.shape[0]
    res = {}
    for name, lo, hi in [("bootstrap_percentile", out[:, 0], out[:, 1]), ("t_interval", out[:, 2], out[:, 3])]:
        cov = np.mean((lo <= mu) & (mu <= hi))
        res[name] = {
            "coverage": float(cov),
            "coverage_mcse": float(np.sqrt(cov * (1 - cov) / R)),
            "miss_below": float(np.mean(hi < mu)),     # interval seluruhnya di bawah mu
            "miss_above": float(np.mean(lo > mu)),     # interval seluruhnya di atas mu
            "mean_width": float(np.mean(hi - lo)),
        }
    return res
