"""Build, time and independently check the three C11 experiments on one CPU."""

import argparse
import json
import os
from pathlib import Path
import platform
import resource
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import audit

KERNELS = (
    ("chord", [], audit.audit_chord),
    ("mirror", ["-lgmp", "-llapack", "-lblas"], audit.audit_mirror),
    ("tails", ["-lgmp"], audit.audit_tails),
)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    options = parser.add_mutually_exclusive_group()
    options.add_argument("--sanitize", action="store_true")
    options.add_argument("--cycles", action="store_true")
    args = parser.parse_args()
    os.environ.update(CUDA_VISIBLE_DEVICES="", WEIGHTS="0", OPENBLAS_NUM_THREADS="1",
                      OMP_NUM_THREADS="1", MKL_NUM_THREADS="1")
    cpu = min(os.sched_getaffinity(0))
    os.sched_setaffinity(0, {cpu})
    flags = ["-std=c11", "-D_POSIX_C_SOURCE=200809L", "-Wall", "-Wextra", "-Werror",
             "-O3", "-ffp-contract=off"]
    if args.sanitize:
        flags.extend(["-g", "-fsanitize=address,undefined", "-fno-omit-frame-pointer",
                      "-fno-sanitize-recover=all", "-no-pie"])
        os.environ.update(ASAN_OPTIONS="detect_leaks=1:quarantine_size_mb=16:halt_on_error=1",
                          UBSAN_OPTIONS="halt_on_error=1:print_stacktrace=1")
    if args.cycles:
        flags.extend(["-D_GNU_SOURCE", "-DBENCH_CYCLES"])
    cc = os.getenv("CC", "cc")
    version = subprocess.check_output([cc, "--version"], text=True).splitlines()[0]
    print(platform.machine(), "cpu", cpu, version, *flags, flush=True)
    with tempfile.TemporaryDirectory() as tmp:
        for name, libs, verify in KERNELS:
            exe = Path(tmp) / name
            subprocess.run([cc, *flags, HERE / (name + ".c"), "-o", exe, *libs, "-lm"],
                           check=True, timeout=60)
            subprocess.run([exe], check=True, timeout=90)
            output = subprocess.check_output([exe, "--dump"], text=True, timeout=90)
            print("PASS", name, json.dumps(verify(output.splitlines()), sort_keys=True), flush=True)
            del output
    own = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    child = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
    print(f"peak KiB runner={own} largest_child={child}")
    if own + child >= 800*1024:
        raise MemoryError("combined RSS bound exceeds budget")


if __name__ == "__main__":
    main()
