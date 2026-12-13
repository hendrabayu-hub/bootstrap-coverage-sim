"""bootsim — studi simulasi coverage CI bootstrap (Tugas Individu P14, DSC5111)."""
from .core import TRUE_MEAN, boot_ci_fast, boot_ci_slow, draw_sample, run_study, summarize
from .parallel import run_study_parallel

__all__ = ["TRUE_MEAN", "boot_ci_fast", "boot_ci_slow", "draw_sample", "run_study", "summarize",
           "run_study_parallel"]
__version__ = "1.0.0"
