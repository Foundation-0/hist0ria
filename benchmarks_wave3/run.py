"""Time the three CPU experiments, or rebuild the tables from saved observations."""

import argparse
import json
import os
import platform
import subprocess
import sys
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from support import HERE, compiler, flags

import activations
import lns
import matrix


def environment():
    cpu = platform.machine()
    cpuinfo = Path("/proc/cpuinfo")
    if cpuinfo.exists():
        for line in cpuinfo.read_text().splitlines():
            if line.startswith("model name"):
                cpu = line.partition(":")[2].strip()
                break
    cc = subprocess.check_output([*compiler(), "--version"], text=True).splitlines()[0]
    try:
        blas = "scipy-openblas32 " + version("scipy-openblas32")
    except PackageNotFoundError:
        blas = "system BLAS and LAPACKE"
    return dict(cpu=cpu, compiler=cc, flags=" ".join(flags()), python=platform.python_version(),
                numpy=version("numpy"), blas=blas)


def report(data):
    env = data["environment"]
    header = ("# Wave 3 measurements\n\n"
              f"{env['cpu']}, {env['compiler']}, Python {env['python']}, "
              f"NumPy {env['numpy']}, {env['blas']}.\n"
              f"Common compiler options were `{env['flags']}`. "
              "These are sample maxima and median times on one logical CPU. "
              "[Reproduction notes](README.md) and [measurement records](results.json).")
    return "\n\n".join([header, matrix.report(data["matrix"]), lns.report(data["lns"]),
                         activations.report(data["activations"])]) + "\n"


def serialize(data):
    """One line per matrix case, arithmetic format or activation task."""
    def line(obj):
        return json.dumps(obj, allow_nan=False, separators=(",", ":"))

    def entries(obj):
        return ",\n".join(f"    {line(key)}: {line(v)}" for key, v in obj.items())

    cases = ",\n".join("    " + line(case) for case in data["matrix"])
    acts = data["activations"]
    return ('{\n  "environment": ' + line(data["environment"]) +
            ',\n  "matrix": [\n' + cases + '\n  ],\n  "lns": {\n' +
            entries(data["lns"]) + '\n  },\n  "activations": {"oracle": ' +
            line(acts["oracle"]) + ', "rows": {\n' + entries(acts["rows"]) +
            '\n  }}\n}\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--save", action="store_true", help="replace results.json and RESULTS.md")
    modes.add_argument("--check", action="store_true", help="render the stored data and compare")
    args = parser.parse_args()
    raw, table = HERE / "results.json", HERE / "RESULTS.md"
    if args.check:
        if report(json.loads(raw.read_text(encoding="utf8"))) != table.read_text(encoding="utf8"):
            raise SystemExit("results table disagrees with saved measurements")
        return
    if hasattr(os, "sched_getaffinity"):
        os.sched_setaffinity(0, {min(os.sched_getaffinity(0))})
    data = dict(environment=environment(), matrix=matrix.measure(), lns=lns.measure(),
                activations=activations.measure())
    text = report(data)
    if args.save:
        raw.write_text(serialize(data), encoding="utf8")
        table.write_text(text, encoding="utf8")
    else:
        print(text, end="")


if __name__ == "__main__":
    main()
