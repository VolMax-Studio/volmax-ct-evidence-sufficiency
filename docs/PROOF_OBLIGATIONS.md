# Proof obligations and S0.5.1 scope

The historical hand-written arguments are retained verbatim in
[PROOF_OBLIGATIONS_S0_4.md](PROOF_OBLIGATIONS_S0_4.md) and
[PROOF_OBLIGATIONS_S0_5.md](PROOF_OBLIGATIONS_S0_5.md).
They describe the earlier checker; source hashes and line numbers there are historical.
They are not formal machine-checked proofs or a new independent proof review.

## R6-01 local hardening

A malformed trajectory enclosure could previously pass the interval-membership
predicate: for the band [-0.1, 0.1], (1.0, -1.0) was both included and excluded.
No valid receipt triggering this state in ordinary arithmetic was demonstrated.

The S0.5.1 delta checks finite ordered G and Y intervals before consuming them,
checks both channel predicates, and checks G again at tightening. The only exempt
pair is exactly (-inf, +inf), the existing no-information sentinel. It gives neither
inclusion nor exclusion for an observed sample, and cannot tighten the primary interval.
An invalid pair raises InvariantError; the existing exception handling marks an
affected leaf unproven or witness unvalidated. No enclosure formula, decision
mechanism, search algorithm, data, or receipt format is changed.

The reporting comment for alive_margin_range now explicitly requires zero
unproven leaves before treating the alive-leaf range as global. A valid conflict
requires two independently validated opposite-sign witnesses; it does not require
a completed tree. This is not a claim that every conceivable arithmetic fault
is detected, or that the underlying hand proofs have been independently discharged.

Executable evidence: tests/test_interval_guard.py and evidence/r6_01_interval_guard.json.
