"""Compile each benchmark once per process, outside the source tree."""

import atexit
import os
import shlex
import subprocess
import tempfile
from functools import cache
from pathlib import Path

HERE = Path(__file__).resolve().parent
os.environ.update(CUDA_VISIBLE_DEVICES="", WEIGHTS="0")


@cache
def compile_c(name):
    directory = tempfile.TemporaryDirectory(prefix="hist0ria-")
    atexit.register(directory.cleanup)
    binary = Path(directory.name) / name
    flags = ["-std=c11", "-O3", "-Wall", "-Wextra", "-Werror"]
    if os.environ.get("SANITIZE") == "1":
        flags.extend(["-fsanitize=address,undefined", "-fno-sanitize-recover=all",
                      "-fno-omit-frame-pointer"])
    subprocess.run([*shlex.split(os.environ.get("CC", "cc")), *flags,
                    HERE / f"{name}.c", "-lm", "-o", binary], check=True)
    return binary


def run_c(name, *args):
    return subprocess.check_output([compile_c(name), *args], text=True)
