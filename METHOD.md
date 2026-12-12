# Method

How a historical source is studied in this repository. It follows Aletheia, Foundation-0's research method, and adds nothing to it; this page says how its laws apply to old texts and numbers.

## The four steps

1. **Read the source on its own terms.** State what the text claims in its own units, notation and procedure before comparing it with anything modern. Record which edition or transcription was read, and how much of it.
2. **Recompute exactly.** Whole numbers, exact fractions and certified intervals; no floating point. The result is written to a certificate with a SHA-256, and a `--check` run must reproduce it byte for byte. Every verifier has controls that must fail.
3. **If the numbers disagree, search before accepting the mismatch.** This is Aletheia's Law 2b, described below.
4. **Only then connect.** Say which Foundation-0 result the source touches and what kind of connection it is.

## Step 3 in detail: the transformational steelman

A transmitted number that differs from the computed one is not yet an error. It may be the right answer to a slightly different question: another rounding convention, another unit, another notation, another order of operations. Law 2b says to search for that question first.

The search is only worth something if it can fail. Four guards keep it honest.

| Guard | In plain terms | In Aletheia |
|---|---|---|
| The mismatch is real | The literal reading must actually fail, with a witness | `G0` |
| The fit is tested against controls | The same search is run on targets that should not fit, and the share that fit anyway is counted | `G1` |
| Fewer free choices than facts explained | A transformation with one adjustable setting must explain more than one independent figure | `G2` |
| The change of question is written down | What was modified is stated; the transformed claim is never presented as the literal one | `G3` |

A fit that passes is recorded as `TRANSFORMED_EXACT` (no gap left) or `BOUNDED_TRANSFORM_CORE` (a stated gap left). A mismatch may be closed as a real error only after all seven of Aletheia's transformation families have been searched and the same obstruction survives each.

**A fit of one figure with one free choice is not submitted.** It is reported as a candidate, with the reason. Most single-number puzzles in old texts end here, and saying so is a result.

The gate, `aletheia.gates_v2.certify_transformational_steelman`, checks that a record is well formed and that its counts satisfy the guards. It does not check that the counts are true. In this repository the verifier computes every count, the certificate stores them, and `run_law2b_gate.py` passes them to the gate.

### The seven families, as read for historical numbers

Aletheia's families were written for mathematical operators. Their use for transmitted numbers is this repository's reading and is open to correction.

| Family | Read here as | Used in |
|---|---|---|
| `T1_GAUGE_SIMILARITY` | The same rule under a rescaled constant or unit | transformed-fits F2 (the rule) |
| `T2_AFFINE_BREGMAN` | A shift or offset in the quantity tabulated | not yet |
| `T3_METRIC_CHART` | Another notation for the same value, such as a decimal written back as a fraction | transformed-fits F1 (the added term) |
| `T4_SPECTRAL_PSD_SHIFT` | No reading proposed | not yet |
| `T5_SEMIRING_TROPICAL` | No reading proposed | not yet |
| `T6_SUBSPACE_PROJECTION` | The rule holds on a stated part of the table | not yet |
| `T7_ORDER_DOMAIN_RESIDUAL` | Another order of operations or rounding convention | transformed-fits F1 (working figures), F2 (the table), F7 |

## Evidence labels

Every statement in a report carries one.

| Label | Meaning |
|---|---|
| **Computed** | Recomputed by the study's verifier. |
| **Source-checked** | Read in a named source during the study. The link is in the report. |
| **Recalled** | From the author's memory. Not checked. |
| **Reading** | An interpretation. Not a result. |

Everything in `atlas/` is Recalled unless a line says otherwise.

## Connection types

| Type | Meaning |
|---|---|
| **Same object** | The computation lands on a value or object already in a Foundation-0 repository, in a named file. |
| **Instance** | It is an instance of a statement already verified there. |
| **Same tool** | It uses the same criterion as a package there. |
| **Reading** | A correspondence stated but not run against that repository's code. |
| **Portal** | Nothing is linked yet. It is a lead. |

## What a study must contain

- `REPORT.md`: findings with labels, what did not hold, prior work and whether it was read, limits, sources.
- A verifier: Python standard library only, no floating point, no bare `assert`, a `--check` mode.
- A test file: known answers and must-fail controls, silent on success, passing under `python3 -I -B`, `-I -O -B` and `-I -B -W error`.
- A certificate: canonical JSON with a payload hash.
- A status line saying whether a person has reviewed it.

Novelty is `N0` (known, re-verified) unless a prior-work search is recorded and a person has agreed otherwise.

## Where the laws are written

`Foundation-0/aletheia`: `spec/LAWS_AND_GATES.md` (Law 2b and its guards), `spec/proposals/OWN_TERMS_FIRST.md` (step 1), `aletheia/gates_v2.py` (the gate).
