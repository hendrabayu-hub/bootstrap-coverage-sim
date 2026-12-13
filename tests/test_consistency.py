"""Uji bahwa optimasi dan paralelisasi tidak mengubah hasil numerik.

    python -m pytest -q
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from bootsim import boot_ci_fast, boot_ci_slow, run_study, run_study_parallel, summarize  # noqa: E402

CFG = {"dist": "exponential", "n": 20, "R": 40, "B": 500, "alpha": 0.05, "master_seed": 32}


def test_ci_fast_equals_slow_same_stream():
    x = np.random.default_rng(1).exponential(size=25)
    a = boot_ci_slow(x, 800, 0.05, np.random.default_rng(7))
    b = boot_ci_fast(x, 800, 0.05, np.random.default_rng(7))
    assert np.allclose(a, b, rtol=0, atol=1e-12)


def test_study_fast_equals_slow():
    assert np.allclose(run_study(CFG, "slow"), run_study(CFG, "fast"), rtol=0, atol=1e-12)


def test_parallel_identical_to_serial_for_any_worker_count():
    ser = run_study(CFG, "fast")
    for w in (2, 3):
        assert np.array_equal(ser, run_study_parallel(CFG, "fast", n_workers=w))


def test_same_master_seed_reproducible_and_different_seed_differs():
    a, b = run_study(CFG, "fast"), run_study(CFG, "fast")
    c = run_study({**CFG, "master_seed": 33}, "fast")
    assert np.array_equal(a, b) and not np.array_equal(a, c)


def test_summary_coverage_in_unit_interval():
    s = summarize(run_study(CFG, "fast"), CFG)
    assert 0.0 <= s["bootstrap_percentile"]["coverage"] <= 1.0
