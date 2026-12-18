# CT-DSE-01 S0.5 - Proof obligations: the S0.5 delta, the invariant inventory and the trust boundary

Scope: `ctrig/checker.py` only. Source SHA-256 is the anchor stated in `CHECKER_IDENTITY.md` and in the delivery message. Line numbers refer to that exact file.
**Status: hand arguments by the same author who wrote the checker. They have not been machine-checked and have not been reviewed by anyone else.
Passing tests is evidence against gross errors, never a proof of soundness.** The mathematical content of PO-1 ... PO-10 is **unchanged** from S0.4 (`PROOF_OBLIGATIONS_S0_4.md` is shipped unchanged and still applies to the numerical routines `_step`, `run_channel`, `g_range`, `ip_ball`, `margin_enclosure`, `check_tree`, `Chan`); its line numbers are stale (the file grew), use the function names. The brief said "do not introduce additional certificate mechanisms": none was introduced. S0.5 adds validation (schema rejection) and fail-closed guards only.

## What S0.5 adds

| id | statement | where | evidence |
|---|---|---|---|
| PO-11 | **Observation contract.** Every channel array has exactly n+1 entries; entries at index > nobs MUST be null. A violation is a stage-1 schema error (INVALID_RECEIPT) raised before any numerical evaluation. | `_chan` l.360-376 (BAND `z`, ADC `codes`) | `tests/test_r5_01_nobs_contract.py` |
| PO-12 | **Numeric-boundary invariants.** Every enclosure that crosses a boundary into a decision is a pair of finite `float` with lo<=hi, otherwise `InvariantError`; the leaf is then EXCEPTION (unproven), a witness WIT_FAIL; `_step` returns None (no information) on a disordered or non-finite state enclosure. | `_fo` l.48-51, `Chan` l.126, `_step` l.193-218, `analyze` l.284/305/316/319, `check_l2` l.549 | `tests/test_r5_03_boundary.py` (7 fault injections) |
| PO-13 | **Witness domain.** A witness outside the declared domain is rejected (WIT_OUTSIDE) before any numerics. | `check` l.486 | `tests/test_r5_03_boundary.py` (5 cases, zero numerics calls) |
| PO-14 | **Positive verdicts only in `check`.** `check_l2` returns `scope='L2_CONDITIONAL_SIGN_ONLY'`, `nonemptiness_established=False`, `decision_certificate=False`; the strings CERTIFIED_* occur only inside `check`. | `check_l2` | `tests/test_r5_03_boundary.py` |

### PO-11 (R5-01). Why the observation contract is sound and what it fixes
Evaluation of channel k only uses observations with index <= nobs (the horizon over which `run_channel` integrates the trajectory; the decision margin is evaluated over the full horizon n from the ip enclosure, which is observation-independent). In S0.4 the schema allowed non-null entries at k > nobs, which `analyze` silently ignored: a receipt could therefore *declare* evidence that is contradictory to its own certificate and still be CERTIFIED (reproduced: `receipts/adversarial_r5/` and `out/r5_01_nobs_contract_result.json`, S0.4 accepted all 18 mechanism x channel x position variants and a re-declared historical CERTIFIED_TRIP). Two contracts were possible: (a) evaluate every declared observation; (b) forbid declared observations beyond nobs. (b) was chosen as the user's brief preferred it. Soundness argument: after (b) the set of observations declared by the receipt equals the set evaluated, so the admissible set the checker reasons about equals the admissible set the receipt declares; there is no declared-but-unused evidence. Completeness is not affected for honest receipts (the proposer pads with null, `contract()`). The digests are recomputed in every adversarial test so that rejection is by the schema rule, not by a stale digest; the rejection precedes numerics (tripwire on `analyze/prep/ip_ball/run_channel/margin_of_centre` never fires).

### PO-12 (R5-03). Invariant inventory per numerical boundary
Invariant I-F = "finite float bounds"; I-O = "lo<=hi".

| boundary | invariant | violation outcome |
|---|---|---|
| contract floats (`_hexf`) | I-F | schema error -> INVALID_RECEIPT |
| observation bands (`Chan.__init__`) | I-F and I-O (exact Fractions; e>=0 enforced by schema) | `InvariantError` -> leaf EXCEPTION |
| `_step` result for d(t_k) (hull) | I-F, I-O | returns None -> channel gives no information (G,Y = +-inf sentinel, documented) -> the leaf cannot be excluded, therefore never certified on that basis |
| ip enclosure at every sample (`analyze`) | I-F, I-O (`_fo`) | EXCEPTION |
| tightened ip bounds after channel intersection | I-F, I-O | EXCEPTION (an empty intersection is *not* an error: it is the exclusion `EXCL_*`, decided from the exact bands, before tightening) |
| margin enclosure (`margin_enclosure`, `analyze`) | I-F, I-O | EXCEPTION |
| witness margin enclosure | I-F, I-O | WIT_FAIL (not validated) |
| `check_tree` boxes | finite and ordered | INVALID_RECEIPT (coverage stage) |
| `check_l2` margin | I-F, I-O | `valid=False` |

The only intended non-finite value inside the checker is the +-inf pair that `run_channel` outputs for "no information" (G,Y). It is consumed by comparisons that can only widen the enclosure, never by exclusion or inclusion tests that would make a leaf certified (an exclusion requires a finite hull strictly beyond a finite band edge; an inclusion requires finite strict containment).

### Trust boundary (R5-03), exact
| item | value | recorded where |
|---|---|---|
| Python | 3.13.18 | `rep['environment']`, `rep['python']` in every report |
| python-flint | 0.9.0 | same, `rep['flint_version']` |
| FLINT C library | 3.6.0 | `rep['environment']['flint_c_library']` |
| arb precision | 100 bits for all ball arithmetic | `environment()` |
| float format | IEEE-754 binary64; contract values are hex floats; float<->Fraction conversions are exact | `environment()` |
| checker source | SHA-256 `aefeef3e148da6e45bd48c53802889994700a31b86ca7ce96f62352f8249a848` | `rep['checker_source_sha256']`; anchor via `--expect-sha256` |
| dependencies | Python standard library (`fractions`, `hashlib`, `json`, `math`) and `python-flint`; **no numpy/scipy/torch in the trusted path** | `import` block of `checker.py` |

Assumptions that are *not* verified by anything in the package (T1-T4 of `SOUNDNESS_CONTRACT.md`): FLINT's `arb` returns rigorous enclosures; Python `float`/`Fraction`/`hashlib` behave as specified; the hex-float parser is exact; the hand proofs PO-1..PO-10 are correct. A different `python-flint`/FLINT version is not covered by this record; a verdict is reproducible only for the recorded environment.

### L2 is not a decision certificate (R5-03)
`check_l2` proves a statement conditional on a recorded sample set and bound constants: "if the generating state satisfies the stated bounds, the margin has this sign". It does **not** establish that any admissible state exists (non-emptiness) and does not consume the declared domain and bands as the main checker does. Hence its output is kept in a separate vocabulary (`L2_CONDITIONAL_SIGN_ONLY`, `decision_certificate=False`). `tests/test_r5_03_boundary.py` demonstrates the vacuity concretely: on an all-zero record L2 reports sign NO_TRIP, while `check` reports INCONSISTENT_EVIDENCE (no admissible state). A complete decision certificate in this package is only a verdict of `check` (all leaves proven + a validated witness).

## What this document does NOT establish
1. No obligation has been machine-checked or independently reviewed; all arguments are by the same author as the checker.
2. PO-7 (L2 continuation) remains a hand proof for a restricted (light-load) regime; PO-1/2 are hand proofs for `_step`.
3. The proposer kernel (`ctrig.c`, `kernel.py`, `search.py`) is untrusted, not re-audited, and unchanged except the receipt format label.
4. The demonstrations in `demo/` are constructive instances on the reduced single-valued model with sampled, seeded observations; they are not a coverage study, not a validation on real current transformers and not a statement about field data. The noise models and "justified" bounds are illustrative.
5. The absence of other vacuous tests beyond those in `tests/audit_nonvacuous.py` and the new R5 non-vacuity controls is not established.
