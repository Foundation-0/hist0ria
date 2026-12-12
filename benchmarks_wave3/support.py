"""Temporary builds for the CPU experiments."""

import atexit
import os
import shlex
import subprocess
import tempfile
from functools import cache
from pathlib import Path

HERE = Path(__file__).resolve().parent
os.environ.update(CUDA_VISIBLE_DEVICES="", WEIGHTS="0", OPENBLAS_NUM_THREADS="1",
                  OMP_NUM_THREADS="2", PYTHONDONTWRITEBYTECODE="1")


def compiler():
    return shlex.split(os.environ.get("CC", "cc"))


def flags():
    opts = ["-std=c11", "-O3", "-Wall", "-Wextra", "-Werror", "-pedantic"]
    if os.environ.get("NATIVE") == "1":
        opts.append("-march=native")
    if os.environ.get("SANITIZE") == "1":
        opts.extend(["-fsanitize=address,undefined", "-fno-sanitize-recover=all",
                     "-fno-omit-frame-pointer"])
    return opts


@cache
def compile_c(name):
    directory = tempfile.TemporaryDirectory(prefix="hist0ria-")
    atexit.register(directory.cleanup)
    binary = Path(directory.name) / name
    libs = []
    if name == "activations" and os.environ.get("MPFR") == "1":
        libs = ["-DUSE_MPFR", "-lmpfr"]
    if name == "matrix":
        try:
            import scipy_openblas32 as blas
        except ImportError:
            libs = ["-llapacke", "-lblas"]
        else:
            libs = ["-DSCIPY_BLAS", "-isystem", blas.get_include_dir(),
                    "-L" + blas.get_lib_dir(), "-Wl,-rpath," + blas.get_lib_dir(),
                    "-l" + blas.get_library()]
    subprocess.run([*compiler(), *flags(), HERE / f"{name}.c", *libs, "-lm", "-o", binary],
                   check=True)
    return binary


def run_c(name, *args):
    return subprocess.check_output([compile_c(name), *args], text=True)
