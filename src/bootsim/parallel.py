"""Versi paralel: replikasi dibagi ke beberapa proses (ProcessPoolExecutor).

Seed dikelola per replikasi (bukan per worker): seeds[r] = SeedSequence(master).spawn(R)[r].
Akibatnya hasil identik dengan versi serial untuk berapa pun jumlah worker.
"""
from __future__ import annotations

from concurrent.futures import ProcessPoolExecutor

import numpy as np

from .core import replication_seeds, run_reps


def _chunks(seq: list, k: int) -> list[list]:
    return [list(c) for c in np.array_split(np.arange(len(seq)), k) if len(c)]


def run_study_parallel(cfg: dict, method: str = "fast", n_workers: int = 2, chunks_per_worker: int = 4) -> np.ndarray:
    seeds = replication_seeds(cfg)
    if n_workers <= 1:
        return run_reps(cfg, method, seeds)
    idx_chunks = _chunks(seeds, n_workers * chunks_per_worker)
    with ProcessPoolExecutor(max_workers=n_workers) as ex:
        futures = [ex.submit(run_reps, cfg, method, [seeds[i] for i in ch]) for ch in idx_chunks]
        parts = [f.result() for f in futures]          # urutan chunk dipertahankan
    return np.vstack(parts)
