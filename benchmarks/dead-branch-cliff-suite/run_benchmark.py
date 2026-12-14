#!/usr/bin/env python3
"""Runner and deterministic certificate verifier for the dead-branch cliff suite.

Compiles exact_engine.c (pure C11, zero -lm, zero GMP/LAPACK) and
binary64_engine.c (C11 -ffp-contract=off -lm) into a temporary directory,
verifies byte-identical parity against exact_oracle.py across isolated Python
modes and C11 builds (including ASan/UBSan under --sanitize), enforces all
preregistered kill gates, and checks or writes certificate.json.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
from typing import Any

SUITE_DIR = Path(__file__).resolve().parent
if str(SUITE_DIR) not in sys.path:
    sys.path.insert(0, str(SUITE_DIR))

import exact_oracle as eo  # noqa: E402


CERT_PATH = SUITE_DIR / "certificate.json"
PREREG_PATH = SUITE_DIR / "preregistration.json"
LEAN_DIR = SUITE_DIR / "lean"

ALLOWED_LEAN_AXIOMS = {"propext"}
FORBIDDEN_LEAN_TOKENS = ("sorry", "admit", "axiom ", "native_decide", "implemented_by", "extern ")
PRINT_AXIOMS_RE = re.compile(r"^'([^']+)'\s+depends on axioms:\s*\[([^\]]*)\]\s*$", re.MULTILINE)
PRINT_AXIOMS_NONE_RE = re.compile(r"^'([^']+)'\s+does not depend on any axioms\s*$", re.MULTILINE)
DECL_THM_RE = re.compile(r"^\s*theorem\s+([A-Za-z0-9_']+)\b", re.MULTILINE)


def canonical_json_bytes(obj: dict[str, Any]) -> bytes:
    return (json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True) + "\n").encode("ascii")


def pretty_json_text(obj: dict[str, Any]) -> str:
    return json.dumps(obj, sort_keys=True, indent=2, ensure_ascii=True) + "\n"


def compile_c(src: Path, dst: Path, *, link_math: bool, sanitize: bool) -> None:
    cmd = [
        "gcc",
        "-std=c11",
        "-Wall",
        "-Wextra",
        "-Werror",
    ]
    if link_math:
        cmd.append("-ffp-contract=off")
    if sanitize:
        cmd.extend(["-O1", "-g", "-fsanitize=address,undefined", "-fno-sanitize-recover=all"])
    else:
        cmd.append("-O2")
    cmd.extend(["-o", str(dst), str(src)])
    if link_math:
        cmd.append("-lm")
    res = subprocess.run(cmd, capture_output=True, text=True, check=False)
    eo.require(
        res.returncode == 0,
        "C11_BUILD_FAIL",
        f"gcc failed for {src.name} (sanitize={sanitize}): {res.stderr.strip()}",
    )


def run_binary(bin_path: Path, stdin_text: str, timeout: int = 120) -> str:
    env = dict(os.environ)
    env["CUDA_VISIBLE_DEVICES"] = ""
    res = subprocess.run(
        [str(bin_path)],
        input=stdin_text,
        capture_output=True,
        text=True,
        env=env,
        timeout=timeout,
        check=False,
    )
    eo.require(
        res.returncode == 0,
        "C11_RUN_FAIL",
        f"{bin_path.name} exited {res.returncode}: {res.stderr.strip()}",
    )
    return res.stdout


def verify_lean_static(lean_dir: Path) -> dict[str, Any]:
    """Static verification of the Pure-Init Lean 4.36.0 certificate package."""
    eo.require(lean_dir.is_dir(), "LEAN_DIR_MISSING", "lean directory missing")
    tc = (lean_dir / "lean-toolchain").read_text(encoding="utf-8").strip()
    eo.require(tc == "leanprover/lean4:v4.36.0", "LEAN_TOOLCHAIN", f"unexpected toolchain {tc!r}")
    lakefile = (lean_dir / "lakefile.toml").read_text(encoding="utf-8")
    eo.require("leanOptions" not in lakefile, "LEAN_OPTS", "leanOptions forbidden")
    manifest = json.loads((lean_dir / "lake-manifest.json").read_text(encoding="utf-8"))
    eo.require(
        isinstance(manifest, dict) and manifest.get("packages") == [],
        "LEAN_PACKAGES",
        "lake-manifest.json packages must be []",
    )

    lean_files = sorted(p for p in lean_dir.rglob("*.lean") if ".lake" not in p.parts)
    eo.require(len(lean_files) >= 6, "LEAN_FILE_COUNT", f"expected >= 6 lean files, got {len(lean_files)}")

    public_thms: list[str] = []
    for lf in lean_files:
        raw = lf.read_text(encoding="utf-8")
        eo.require("\r" not in raw, "LEAN_CRLF", f"CRLF in {lf.name}")
        for tok in FORBIDDEN_LEAN_TOKENS:
            eo.require(tok not in raw, "LEAN_FORBIDDEN", f"forbidden token {tok!r} in {lf.name}")
        if lf.name != "VerifyAxioms.lean":
            ns_match = re.search(r"^\s*namespace\s+([A-Za-z0-9_.]+)", raw, re.MULTILINE)
            ns = ns_match.group(1) if ns_match else ""
            for m in DECL_THM_RE.finditer(raw):
                name = m.group(1)
                public_thms.append(f"{ns}.{name}" if ns else name)

    va_txt = (lean_dir / "VerifyAxioms.lean").read_text(encoding="utf-8")
    va_printed = sorted(re.findall(r"^\s*#print\s+axioms\s+([A-Za-z0-9_.']+)\s*$", va_txt, re.MULTILINE))
    public_thms_sorted = sorted(public_thms)
    eo.require(
        va_printed == public_thms_sorted,
        "LEAN_VERIFY_MISMATCH",
        f"VerifyAxioms.lean theorem list mismatch: {len(va_printed)} vs {len(public_thms_sorted)}",
    )
    eo.require(len(public_thms_sorted) >= 20, "LEAN_THM_COUNT", f"expected >= 20 theorems, got {len(public_thms_sorted)}")
    return {
        "toolchain": tc,
        "packages_empty": True,
        "lean_file_count": len(lean_files),
        "public_theorem_count": len(public_thms_sorted),
        "public_theorems": public_thms_sorted,
    }


def parse_axiom_output(stdout_text: str, expected_thms: list[str]) -> dict[str, list[str]]:
    ax_map: dict[str, list[str]] = {}
    for m in PRINT_AXIOMS_NONE_RE.finditer(stdout_text):
        ax_map[m.group(1)] = []
    for m in PRINT_AXIOMS_RE.finditer(stdout_text):
        axs = [x.strip() for x in m.group(2).split(",") if x.strip()]
        ax_map[m.group(1)] = axs
    for thm in expected_thms:
        eo.require(thm in ax_map, "LEAN_AXIOM_MISSING", f"missing axiom report for {thm}")
        bad = [a for a in ax_map[thm] if a not in ALLOWED_LEAN_AXIOMS]
        eo.require(not bad, "LEAN_AXIOM_FORBIDDEN", f"{thm} uses forbidden axioms {bad}")
    return ax_map


def verify_lean_live(lean_dir: Path) -> dict[str, Any]:
    static_info = verify_lean_static(lean_dir)
    env = dict(os.environ)
    env["CUDA_VISIBLE_DEVICES"] = ""
    ver = subprocess.run(["lean", "--version"], capture_output=True, text=True, env=env, timeout=30, check=False)
    eo.require(ver.returncode == 0 and "version 4.36.0," in ver.stdout, "LEAN_VER", f"bad lean version: {ver.stdout!r}")

    with tempfile.TemporaryDirectory(prefix="historia_deadbranch_lean_") as td:
        work = Path(td) / "lean"
        shutil.copytree(lean_dir, work, ignore=shutil.ignore_patterns(".lake", ".git"))
        b_res = subprocess.run(["lake", "build"], cwd=str(work), capture_output=True, text=True, env=env, timeout=300, check=False)
        eo.require(b_res.returncode == 0, "LEAN_BUILD", f"lake build failed: {b_res.stderr}")
        lc_main = subprocess.run(
            ["lake", "env", "leanchecker", "--fresh", "DeadBranchCerts"],
            cwd=str(work), capture_output=True, text=True, env=env, timeout=300, check=False,
        )
        eo.require(lc_main.returncode == 0, "LEANCHECKER_MAIN", f"leanchecker DeadBranchCerts failed: {lc_main.stderr}")
        lc_va = subprocess.run(
            ["lake", "env", "leanchecker", "--fresh", "VerifyAxioms"],
            cwd=str(work), capture_output=True, text=True, env=env, timeout=300, check=False,
        )
        eo.require(lc_va.returncode == 0, "LEANCHECKER_VA", f"leanchecker VerifyAxioms failed: {lc_va.stderr}")
        va_res = subprocess.run(
            ["lake", "env", "lean", "-DwarningAsError=true", "VerifyAxioms.lean"],
            cwd=str(work), capture_output=True, text=True, env=env, timeout=300, check=False,
        )
        eo.require(va_res.returncode == 0, "LEAN_VA", f"VerifyAxioms.lean failed: {va_res.stderr}")

    ax_map = parse_axiom_output(va_res.stdout, static_info["public_theorems"])
    zero_ax_cnt = sum(1 for v in ax_map.values() if v == [])
    propext_only_cnt = sum(1 for v in ax_map.values() if v == ["propext"])
    return {
        "lean_version": ver.stdout.strip(),
        "public_theorem_count": static_info["public_theorem_count"],
        "zero_axiom_count": zero_ax_cnt,
        "propext_only_count": propext_only_cnt,
        "lake_build_rc": 0,
        "leanchecker_fresh_rc": 0,
        "verify_axioms_rc": 0,
        "raw_axiom_stdout": va_res.stdout,
    }


def evaluate_suite(*, sanitize: bool = False, five_way: bool = False) -> tuple[dict[str, Any], dict[str, Any]]:
    """Run exact Python + C11 and binary64 C11, returning (certificate, live_extras)."""
    prereg = json.loads(PREREG_PATH.read_text(encoding="utf-8"))
    prereg_sha = hashlib.sha256(PREREG_PATH.read_bytes()).hexdigest()

    data = eo.build_canonical_inputs()
    in_stream = eo.serialize_input_stream(data)
    ex_py_stream, ex_state = eo.run_exact_stream_python(data)
    inputs_sha = hashlib.sha256(in_stream.encode("ascii")).hexdigest()
    exact_sha = hashlib.sha256(ex_py_stream.encode("ascii")).hexdigest()

    if five_way:
        env = dict(os.environ)
        env["CUDA_VISIBLE_DEVICES"] = ""
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        for mode_flags in (["-I", "-B"], ["-I", "-O", "-B"], ["-I", "-B", "-W", "error"]):
            p_res = subprocess.run(
                [sys.executable, *mode_flags, str(SUITE_DIR / "exact_oracle.py"), "--emit-exact"],
                capture_output=True, text=True, env=env, timeout=120, check=False,
            )
            eo.require(p_res.returncode == 0, "PY_MODE_FAIL", f"mode {mode_flags}: {p_res.stderr}")
            eo.require(p_res.stdout == ex_py_stream, "PY_MODE_PARITY", f"parity mismatch in {mode_flags}")

    with tempfile.TemporaryDirectory(prefix="historia_deadbranch_c11_") as td:
        tdir = Path(td)
        exact_bin = tdir / "exact_engine_o2"
        b64_bin = tdir / "binary64_engine_o2"
        compile_c(SUITE_DIR / "exact_engine.c", exact_bin, link_math=False, sanitize=False)
        compile_c(SUITE_DIR / "binary64_engine.c", b64_bin, link_math=True, sanitize=False)

        ex_c_stream = run_binary(exact_bin, in_stream)
        eo.require(ex_c_stream == ex_py_stream, "C11_EXACT_PARITY", "C11 -O2 exact stream != Python exact stream")
        b64_stream = run_binary(b64_bin, in_stream)

        if sanitize:
            exact_san = tdir / "exact_engine_san"
            b64_san = tdir / "binary64_engine_san"
            compile_c(SUITE_DIR / "exact_engine.c", exact_san, link_math=False, sanitize=True)
            compile_c(SUITE_DIR / "binary64_engine.c", b64_san, link_math=True, sanitize=True)
            ex_san_stream = run_binary(exact_san, in_stream)
            eo.require(ex_san_stream == ex_py_stream, "C11_SAN_EXACT_PARITY", "C11 ASan/UBSan exact stream mismatch")
            b64_san_stream = run_binary(b64_san, in_stream)
            eo.require(b64_san_stream == b64_stream, "C11_SAN_B64_PARITY", "C11 ASan/UBSan binary64 stream mismatch")

    scored = eo.score_binary64_stream(b64_stream, ex_state)

    # Enforce all preregistered kill gates (fail closed)
    eo.require(scored["tusi"]["exact_flips"] == 0, "GATE_TUSI_EXACT", "exact flips nonzero")
    eo.require(scored["haytham"]["exact_flips"] == 0, "GATE_HAYTHAM_EXACT", "exact flips nonzero")
    eo.require(scored["kashi"]["exact_fails"] == 0, "GATE_KASHI_EXACT", "exact fails nonzero")
    eo.require(scored["biruni"]["exact_fails"] == 0, "GATE_BIRUNI_EXACT", "exact fails nonzero")

    # Controls: 0/250 failures across all baselines
    eo.require(scored["tusi"]["ctrl_cardano_flips"] == 0, "GATE_CTRL_TUSI_CARD", "control fail")
    eo.require(scored["tusi"]["ctrl_expanded_flips"] == 0, "GATE_CTRL_TUSI_EXP", "control fail")
    eo.require(scored["tusi"]["ctrl_companion_qr_flips"] == 0, "GATE_CTRL_TUSI_QR", "control fail")
    eo.require(scored["haytham"]["ctrl_companion_qr_flips"] == 0, "GATE_CTRL_HAY_QR", "control fail")
    eo.require(scored["haytham"]["ctrl_float_disc_flips"] == 0, "GATE_CTRL_HAY_DISC", "control fail")
    eo.require(scored["kashi"]["ctrl_b64_iter_fails"] == 0, "GATE_CTRL_KASHI_ITER", "control fail")
    eo.require(scored["kashi"]["ctrl_b64_trig_fails"] == 0, "GATE_CTRL_KASHI_TRIG", "control fail")
    eo.require(scored["biruni"]["ctrl_naive_rel_gt_1e6"] == 0, "GATE_CTRL_BIR_NAIVE", "control fail")
    eo.require(scored["biruni"]["ctrl_rationalized_rel_gt_1e12"] == 0, "GATE_CTRL_BIR_RAT", "control fail")

    # All 7 algebraic Holm-adjusted p-values must reject alpha = 1e-30
    for name, entry in scored["exact_mcnemar_holm_7"].items():
        eo.require(entry["reject_alpha_1e30"], "GATE_HOLM_MCNEMAR", f"{name} failed Holm 1e-30")
    for name, entry in scored["exact_fisher_holm_7"].items():
        eo.require(entry["reject_alpha_1e30"], "GATE_HOLM_FISHER", f"{name} failed Fisher Holm 1e-30")

    # Live libm trig kill gate (separate from platform-invariant certificate fields)
    min_trig_fails = int(prereg["kill_gates"]["libm_kashi_trig_min_cliff_failures"])
    eo.require(
        scored["kashi"]["b64_trig_fails"] >= min_trig_fails,
        "GATE_LIBM_TRIG",
        f"libm trig fails {scored['kashi']['b64_trig_fails']} < {min_trig_fails}",
    )

    # Build platform-invariant certificate payload (excludes only libm sin/asin raw count)
    kashi_portable = {
        "cliff_n": scored["kashi"]["cliff_n"],
        "exact_fails": scored["kashi"]["exact_fails"],
        "b64_iter_fails": scored["kashi"]["b64_iter_fails"],
        "ctrl_n": scored["kashi"]["ctrl_n"],
        "ctrl_b64_iter_fails": scored["kashi"]["ctrl_b64_iter_fails"],
        "ctrl_b64_trig_fails": scored["kashi"]["ctrl_b64_trig_fails"],
        "libm_trig_min_cliff_fails_gate": min_trig_fails,
        "libm_trig_gate_passed": True,
    }

    payload: dict[str, Any] = {
        "schema_version": "dead-branch-cliff-suite/v1",
        "preregistration_sha256": prereg_sha,
        "inputs_sha256": inputs_sha,
        "exact_stream_sha256": exact_sha,
        "counts": {
            "near_cliff_total": 4000,
            "controls_total": 1000,
            "families": 4,
            "canonical_60_neg12_certifications": 2,
        },
        "canonical_certifications": {
            "kashi_sin_1deg": ex_state["kashi_cert"],
            "biruni_nonagon": ex_state["biruni_cert"],
        },
        "benchmarks": {
            "tusi": scored["tusi"],
            "haytham": scored["haytham"],
            "kashi": kashi_portable,
            "biruni": scored["biruni"],
        },
        "statistics": {
            "exact_mcnemar_holm_7": scored["exact_mcnemar_holm_7"],
            "exact_fisher_holm_7": scored["exact_fisher_holm_7"],
        },
    }
    if LEAN_DIR.is_dir():
        lean_static = verify_lean_static(LEAN_DIR)
        payload["lean_static"] = {
            "toolchain": lean_static["toolchain"],
            "packages_empty": lean_static["packages_empty"],
            "lean_file_count": lean_static["lean_file_count"],
            "public_theorem_count": lean_static["public_theorem_count"],
            "allowed_axioms": sorted(ALLOWED_LEAN_AXIOMS),
        }

    payload_sha = hashlib.sha256(canonical_json_bytes(payload)).hexdigest()
    cert = {
        "payload": payload,
        "payload_sha256": payload_sha,
    }
    live_extras = {
        "libm_kashi_b64_trig_fails": scored["kashi"]["b64_trig_fails"],
        "libm_kashi_b64_trig_ctrl_fails": scored["kashi"]["ctrl_b64_trig_fails"],
        "libm_kashi_trig_mcnemar_p_sci": scored["libm_kashi_trig_mcnemar_p_sci"],
        "sanitize_verified": sanitize,
        "five_way_verified": five_way and sanitize,
    }
    return cert, live_extras


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Verify and run the dead-branch cliff suite")
    parser.add_argument("--check", action="store_true", help="Verify recomputed certificate matches certificate.json")
    parser.add_argument("--write", action="store_true", help="Write recomputed certificate.json")
    parser.add_argument("--json", action="store_true", help="Print certificate JSON to stdout")
    parser.add_argument("--report-live", action="store_true", help="Print live extras (including libm trig count)")
    parser.add_argument("--sanitize", action="store_true", help="Also compile and verify C11 engines with ASan/UBSan")
    parser.add_argument("--five-way", action="store_true", help="Also verify Python -I -B, -I -O -B, -I -B -W error parity")
    parser.add_argument("--live-lean", action="store_true", help="Also run live Lean 4.36.0 lake build + leanchecker --fresh")
    args = parser.parse_args(argv)

    cert, live = evaluate_suite(sanitize=args.sanitize, five_way=args.five_way)

    if args.live_lean:
        lean_live = verify_lean_live(LEAN_DIR)
        audit_log_path = LEAN_DIR / "axiom_audit.log"
        eo.require(audit_log_path.is_file(), "LEAN_AUDIT_LOG_MISSING", "lean/axiom_audit.log missing")
        pinned_log = audit_log_path.read_text(encoding="utf-8")
        eo.require(
            lean_live["raw_axiom_stdout"] == pinned_log,
            "LEAN_AUDIT_LOG_DRIFT",
            "live VerifyAxioms.lean output differs from pinned lean/axiom_audit.log",
        )
        live["lean_live"] = {k: v for k, v in lean_live.items() if k != "raw_axiom_stdout"}

    cert_text = pretty_json_text(cert)
    if args.write:
        CERT_PATH.write_text(cert_text, encoding="utf-8")

    if args.check:
        eo.require(CERT_PATH.is_file(), "CERT_MISSING", f"{CERT_PATH.name} missing")
        disk_text = CERT_PATH.read_text(encoding="utf-8")
        eo.require(disk_text == cert_text, "CERT_MISMATCH", "recomputed certificate differs from certificate.json")
        disk_obj = json.loads(disk_text)
        re_sha = hashlib.sha256(canonical_json_bytes(disk_obj["payload"])).hexdigest()
        eo.require(re_sha == disk_obj["payload_sha256"], "CERT_SHA_MISMATCH", "payload_sha256 mismatch")

    if args.json:
        sys.stdout.write(cert_text)
    elif args.report_live:
        sys.stdout.write(pretty_json_text({"payload_sha256": cert["payload_sha256"], "live": live}))
    elif not args.check and not args.write:
        sys.stdout.write(cert_text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
