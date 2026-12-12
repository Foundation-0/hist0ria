"""Print all three measurement tables on one CPU, with freshly built C code."""

import os
import platform
import runpy
import shlex
import subprocess
from pathlib import Path


def main():
    os.environ.update(CUDA_VISIBLE_DEVICES="", WEIGHTS="0")
    if hasattr(os, "sched_getaffinity"):
        os.sched_setaffinity(0, {min(os.sched_getaffinity(0))})
    cc = shlex.split(os.environ.get("CC", "cc"))
    compiler = subprocess.check_output([*cc, "--version"], text=True).splitlines()[0]
    cpu = platform.machine()
    cpuinfo = Path("/proc/cpuinfo")
    if cpuinfo.is_file():
        for line in cpuinfo.read_text().splitlines():
            if line.startswith("model name"):
                cpu = line.partition(":")[2].strip()
                break
    print("# Wave 2 measurements\n")
    print(f"{cpu}, {compiler}, Python {platform.python_version()}. "
          "Timing varies by run. See the [methods and decision rules](README.md).")
    for name in ("laws", "sphere", "predict"):
        print()
        runpy.run_path(str(Path(__file__).with_name(name + ".py")), run_name="__main__")


if __name__ == "__main__":
    main()
