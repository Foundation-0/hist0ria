#!/usr/bin/env python3
"""Feed the Law 2b records in the certificate to Aletheia's own gate.

The verifier next to this file needs nothing but Python. This script additionally needs the
Aletheia package (https://github.com/Foundation-0/aletheia) importable:

    PYTHONPATH=/path/to/aletheia python3 -B run_law2b_gate.py

It prints one line per record. The gate checks that a record is well formed and that its counts
satisfy the Law 2b guards. It does not check that the counts are true: verify_transformed_fits.py
recomputes them.
"""
from __future__ import annotations

import json
import os
import sys


def main() -> int:
    try:
        from aletheia.gates_v2 import certify_transformational_steelman
    except ImportError:
        sys.stderr.write("SKIP LAW2B_GATE aletheia is not importable; set PYTHONPATH to an Aletheia checkout\n")
        return 2
    here = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(here, "transformed_fits_certificate.json"), "r", encoding="ascii") as fh:
        payload = json.load(fh)["payload"]
    failed = 0
    for name, record in sorted(payload["law2b_records"].items()):
        try:
            result = certify_transformational_steelman(record)
            sys.stdout.write(f"{name} {result['status']} null_false_pass_rate={result['null_false_pass_rate']} "
                             f"dof_margin={result['dof_margin']}\n")
        except ValueError as exc:
            failed += 1
            sys.stdout.write(f"{name} REFUSED {exc}\n")
    for name, reason in sorted(payload["law2b_not_submitted"].items()):
        sys.stdout.write(f"{name} NOT_SUBMITTED {reason}\n")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
