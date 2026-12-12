"""Run the three comparisons on one CPU and emit a single JSON report."""

import json
import os
import platform
import resource
import subprocess
import sys
from pathlib import Path
from time import perf_counter

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kerala
import nomography
import optics
import rns


def main():
    os.environ.update(CUDA_VISIBLE_DEVICES="", WEIGHTS="0")
    cpu = min(os.sched_getaffinity(0))
    os.sched_setaffinity(0, {cpu})
    start = perf_counter()
    results = {}
    for module in (nomography, rns, kerala, optics):
        results[module.__name__] = module.run()
        if results[module.__name__]["verdict"] not in ("WIN", "OBSTRUCTION"):
            raise ArithmeticError(f"{module.__name__} did not clear either gate")
    host = {
        "cpu": cpu,
        "architecture": platform.machine(),
        "python": platform.python_version(),
        "compiler": subprocess.check_output(["cc", "--version"], text=True).splitlines()[0],
        "elapsed_s": perf_counter() - start,
        "peak_kib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
        "child_peak_kib": resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss,
    }
    print(json.dumps({"host": host, **results}, allow_nan=False, indent=2))


if __name__ == "__main__":
    main()
