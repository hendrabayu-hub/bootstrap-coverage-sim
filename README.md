# bootstrap-coverage-sim

Mini project Tugas Individu Pertemuan 14 — **DSC5111 Statistika Komputasional pada Sains Data**
(Hendra Bayu, NIM 267056032). Tema: *Make it fast, make it correct, make it reproducible.*

Program statistik yang diprofil dan dioptimasi adalah **studi simulasi coverage 95% CI bootstrap persentil untuk mean**: untuk setiap replikasi $r = 1, \dots, R$, dibangkitkan sampel berukuran $n$ dari distribusi yang mean-nya diketahui, lalu dibuat CI bootstrap persentil dengan $B$ resample. Setelah itu dicek apakah CI memuat mean sebenarnya. Sebagai pembanding, dihitung juga t-interval klasik.

## Struktur

```
bootstrap-coverage-sim/
├── README.md
├── requirements.txt          # versi paket yang dipakai (pinned)
├── .gitignore
├── src/bootsim/
│   ├── core.py               # DGP, boot_ci_slow (baseline), boot_ci_fast (optimasi), run_study, summarize
│   └── parallel.py           # run_study_parallel (ProcessPoolExecutor + SeedSequence per replikasi)
├── experiments/
│   ├── _common.py            # metadata environment (versi, git commit), logging, writer JSON
│   ├── config_exponential_n20.json
│   ├── config_lognormal_n50.json
│   ├── config_normal_n20.json
│   ├── run_experiment.py     # baca config -> jalankan -> results/<name>/
│   ├── profile_baseline.py   # Bagian A: cProfile -> results/profile/
│   └── benchmark.py          # Bagian B & C: slow vs fast, serial vs parallel -> results/benchmark/
├── tests/test_consistency.py # fast == slow, parallel == serial, reproducibility seed
├── notebooks/                # notebook laporan (memanggil fungsi dari src/)
└── results/                  # output yang di-commit (JSON, CSV, PNG, log)
```

## Repo GitHub

https://github.com/hendrabayu-hub/bootstrap-coverage-sim

```bash
git clone https://github.com/hendrabayu-hub/bootstrap-coverage-sim.git
cd bootstrap-coverage-sim
```

## Setup

Dibutuhkan Python 3.11 atau lebih baru (hasil dibuat dengan Python 3.13.18).

```bash
python -m venv .venv
# Linux/macOS: source .venv/bin/activate     Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Menjalankan

Semua perintah dijalankan dari root repo.

```bash
# 0. cek correctness (fast == slow, parallel == serial)
python -m pytest -q

# 1. Bagian A — profiling baseline dan versi optimasi
python experiments/profile_baseline.py

# 2. Bagian B & C — benchmark optimasi dan parallel
python experiments/benchmark.py

# 3. Bagian D — eksperimen dari config (masing-masing menulis ke results/<name>/)
python experiments/run_experiment.py --config experiments/config_exponential_n20.json
python experiments/run_experiment.py --config experiments/config_lognormal_n50.json
python experiments/run_experiment.py --config experiments/config_normal_n20.json
```

Setiap eksperimen menghasilkan `results/<name>/results.json` (ringkasan, config, runtime, dan metadata: versi Python/NumPy/SciPy, platform, git commit), `replications.csv` (CI per replikasi), `coverage.png`, dan `run.log`.

## Reproducibility

- **Seed:** `master_seed` di config (32, tiga digit terakhir NIM). Replikasi ke-$r$ memakai `SeedSequence(master_seed).spawn(R)[r]`, sehingga hasil **identik untuk berapa pun jumlah worker** dan urutan eksekusi (diuji di `tests/`).
- **Versi:** `requirements.txt` berisi versi yang dipakai. Metadata versi dan commit git juga ditulis ke setiap `results.json`.
- **Config:** semua parameter eksperimen ada di `experiments/*.json`; tidak ada angka "ajaib" di kode runner.
- **Catatan:** angka runtime di `results/benchmark/` bergantung pada mesin (hasil di repo diukur pada mesin 2 core). Angka statistik (coverage, CI) harus sama persis di mesin mana pun dengan versi NumPy yang sama.

## Ringkasan hasil

Coverage 95% CI untuk mean (R = 2000 replikasi, B = 2000 resample, nominal 0.95; ± = MCSE):

| Eksperimen | Bootstrap persentil | Miss bawah / atas | t-interval | Runtime (2 worker) |
|---|---|---|---|---|
| exponential_n20 | 0.901 ± 0.007 | 0.084 / 0.015 | 0.917 ± 0.006 | 0.28 s |
| lognormal_n50 | 0.904 ± 0.007 | 0.087 / 0.009 | 0.907 ± 0.006 | 0.57 s |
| normal_n20 | 0.931 ± 0.006 | 0.034 / 0.035 | 0.953 ± 0.005 | 0.27 s |

Kinerja (mesin 2 core; lihat `results/benchmark/`):

| Pengukuran | Hasil |
|---|---|
| Optimasi (R=300, B=1000): slow → fast | 1.565 s → 0.048 s (**32.8×**), output identik (max diff 0e+00) |
| Parallel beban besar (fast, R=2000, B=2000) | 2 worker 1.79×, 4 worker 2.09× |
| Parallel beban kecil (fast, R=100, B=1000) | 2 worker 0.62×, 4 worker 0.48× (lebih lambat: overhead proses) |
| Parallel baseline loop (slow, R=300, B=1000) | 2 worker 2.11×, 4 worker 2.03× |

Semua versi parallel menghasilkan output **identik** dengan serial.
