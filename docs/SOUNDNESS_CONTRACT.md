# CT-DSE-01 S0.5 - Soundness contract of the trusted checker

**What a verdict means.** The checker (`ctrig/checker.py`) issues verdicts about *one contract*: a frozen reduced single-valued CT model, one decision mechanism, a domain box, and observation channels (BAND or exact ADC bins). Nothing is said about real current transformers, hysteretic cores, field data or any other model.

## Verdicts

| Verdict | Meaning (conditional on the trust base below) |
|---|---|
| `CERTIFIED_TRIP` | every leaf of the declared partition is proven inadmissible or has margin lower bound >= 0, **no leaf is unproven**, at least one validated admissible witness exists (non-emptiness) |
| `CERTIFIED_NO_TRIP` | same with margin upper bound < 0 |
| `DEMONSTRATED_CONFLICT` | two validated admissible witnesses (strict interior inclusion in every observed band) with margins of certain opposite sign exist. **Existential statement; says nothing about how typical such records are.** |
| `INCONSISTENT_EVIDENCE` | every leaf proven inadmissible (the record is not reproducible by any parameter of the domain) |
| `INDETERMINATE` | none of the above, or `NO_DECISION_WINDOW` after full integrity validation |
| `INVALID_RECEIPT` | anchor mismatch, schema/physical-domain violation, digest or frozen-model mismatch, partition defect, or an internal soundness alarm. Never accepted, whatever the claim. |

`accepted = (verdict == verdict_claim) and verdict != INVALID_RECEIPT`. The checker's verdict is the only authority; every leaf claim (`EXCL_*`, `ALIVE`, `FRONTIER`) is a hint that is re-evaluated or, for `FRONTIER`, counted as unproven.

## Fixed processing order (R4-04)
0 anchor -> 1 schema + physical domain (R4-03) -> 2 frozen model + digests -> 3 exact partition coverage -> 4 decision window -> 5 numerics (every leaf, every witness; no partial mode, R4-02). A defect at stages 0-3 ends in `INVALID_RECEIPT` before any numerical evaluation. Static return-path enumeration: `tests/test_r4_04_precedence.py`.

## Contract validation (R4-03; `validate`, `_chan`, `_witness`)
Strict, before any numerics: supported receipt format; exact key sets; decision in the supported set; integer `n` in 1..4096 and `nobs` in 0..n; positive integer subdivisions; every domain interval ordered, finite, bounded; `I`, `XR`, `kappa`, `ik` strictly positive; alpha width <= two periods; channel ids in {A,B,L}; mechanism in {BAND, ADC}; **channel length exactly n+1 (None = unobserved sample)**; finite z, non-negative finite `e`; ADC `lsb` > 0 and integer codes; split dimension in 0..6, split path and leaf path syntax, supported leaf claims; witnesses with 7 finite hex-float entries. 86 schema mutations, 12 integrity mutations and 14 malformed L2 records are rejected without any numerical entry point being reached (tripwires on every numeric function in `tests/test_r4_03_contract_validation.py`).
Note (found during this gate): the S0.3 proposer emitted `z` of length `nobs+1`; the strict schema rejects that. The untrusted `search.py::contract()` was adapted to pad with `None`. Until that adaptation, `test_r3_06_collision` passed *vacuously* (INVALID_RECEIPT is also "not accepted"); `tests/audit_nonvacuous.py` now asserts that the tests that must reach a specific scientific verdict actually reach it.

## Observation contract (R5-01, S0.5)
`nobs` = last observable sample index. Every channel array (BAND `z`, ADC `codes`) has exactly n+1 entries and **every entry at index > nobs MUST be null**. A non-null entry beyond `nobs` is a stage-1 schema error (`INVALID_RECEIPT`, message names `nobs`) raised before any numerical evaluation. Rationale: the checker evaluates observations only through `nobs`; S0.4 silently ignored declared observations beyond it, so a CERTIFIED receipt could contradict its own declared evidence. After S0.5 the set of declared observations equals the set evaluated.

## Numeric-boundary invariants and fail-closed behaviour (R5-03, S0.5)
Every enclosure that crosses into a decision is a pair of finite floats with lo<=hi (`_fo`, `InvariantError`); a violation makes the leaf EXCEPTION (unproven; blocks every positive certificate) and a witness WIT_FAIL. A state enclosure that is disordered or non-finite makes `_step` return None ("no information", +-inf sentinel, can only widen). A witness outside the declared domain is rejected (WIT_OUTSIDE) before any numerics. Inventory per boundary: `PROOF_OBLIGATIONS_S0_5.md`.

## L2 is not a decision certificate (R5-03, S0.5)
`check_l2` returns `scope='L2_CONDITIONAL_SIGN_ONLY'`, `nonemptiness_established=False`, `decision_certificate=False`. The words CERTIFIED_* are produced only by `check`, which additionally requires every leaf proven and a validated admissible witness.

## Trust base
* **T1** python-flint / arb ball arithmetic (recorded environment: Python 3.13.18, python-flint 0.9.0, FLINT 3.6.0, arb precision 100 bits; reported in every checker report as `environment`) and Python `fractions`, `math.nextafter` behave as documented.
* **T2** float -> `arb` and float -> `Fraction` conversions are exact (hex floats in the contract are parsed with `float.fromhex`).
* **T3** the hand proofs PO-1..PO-10 in `PROOF_OBLIGATIONS_S0_4.md` (numerics, unchanged) and `PROOF_OBLIGATIONS_S0_5.md` (S0.5 delta). **They are not machine-checked and not independently reviewed. Passing tests are not a proof.**
* **T4** the frozen model and decision definitions re-typed in the checker equal the contract's model; the contract is checked against `FROZEN` (model digest is also compared).
* **T5** the external anchor value (CHECKER_IDENTITY.md) is the one the reviewer intends to trust.

## Not covered
Proposer correctness (irrelevant to soundness by design, but it determines how often a certificate is *found*); any physical validity of the reduced model; estimator/relay behaviour outside the five frozen mechanisms; continuous-time observation contracts (the checker handles **sampled** observation records only); nonlinear JA analog/ADC cases (none constructed; no claim).
