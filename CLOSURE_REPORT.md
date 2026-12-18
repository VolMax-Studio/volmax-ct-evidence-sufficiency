# CT-DSE-01 — S0.5.1 research closure (R6)

Date: 2026-12-18 | VolMax Studio Lab d.o.o.

## Disposition

**PASS_WITH_LIMITATIONS for the constructive, model-conditional research demonstrator.**
Freeze the candidate; do not open another research sweep. No operational acceptance,
formal proof review, field validation, novelty determination, or authorization to
publish or deploy follows from this disposition.

## Provenance (external identity anchors)

Original frozen S0.5 ZIP SHA-256:
`46b74487d78302dd37e93abad16b473390ac89ace0c7e7919eac6d634a53b09a`

Original S0.5 checker SHA-256:
`aefeef3e148da6e45bd48c53802889994700a31b86ca7ce96f62352f8249a848`

New S0.5.1 checker SHA-256:
`4c1417a170ec9e3c508b47203e500f993aedbb6c839ae1865b5a62676157ff8f`

Original S0.1 ZIP recovered locally, SHA-256:
`77a5618070079fd5c555dd1959f483184954eefdf1f89067befe005ae6e20df5`.
This matches R2's recorded source archive digest; it resolves the *archive identity*
gap, not every historical scientific or provenance question.

S0.5 ZIP manifest verified 189/189; the original upload was not altered.
All 13 receipts copied unchanged. Earlier proof documents remain historical.
S0.5.1 does not depend on an untrusted proposer or train a GNN.

## R6 finding and closure

| Finding | Disposition | Evidence |
|---|---|---|
| R6-01: reversed finite observation/trajectory interval can enter inclusion/exclusion logic | Closed for the demonstrated malformed-pair scenario | Exact finite ordering checks, only exact no-information sentinel permitted, guarded G/Y emission and tightening; 29 targeted recorded checks including injected end-to-end malformed G |
| S0.5 observation after nobs | Prior correction verified | 18/18 R5-01 adversarial matrix; historical certified contradictory-tail receipt rejected |
| S0.5 numeric-boundary controls | Prior correction reproduced within their tested scope | 7 prior fault injections, 5 out-of-domain witness controls; L2 remains conditional |
| Constructive receipt examples | Closed for all 13 shipped receipts | 13/13 anchored accepted, exact same verdict, alive-margin range and validated-witness count |
| Missing archive identity | Resolved | SHA-256 equality with R2 source archive reference |
| Unknown completeness / physical validity / formal soundness | Remaining research limitations | No broader claims made |

R6-01 was found by an artificial invalid interval, not a normal valid receipt
that produces a wrong decision. The patch is defensive and does not change
numerical formulas. Historical S0.5 independent demo replay (all 13 verdicts,
all listed facts, and all listed mutation controls) is retained in evidence/.
Full 19-test regression is not claimed for S0.5.1. The new replay is limited to
the 13 fixed receipts plus local guard and case 3 non-vacuity controls.

## Scientific interpretation

Decision determinacy does not imply unique state reconstruction. Case 3 establishes
a constructive conditional example: three admissible point states with distinct
X/R and remanence values, certified positive decision margin across all surviving
boxes, no unresolved leaf. Case 4b demonstrates certification under narrower
declared bounds for a substantially distorted reduced-model signal. The bound
justification is illustrative rather than validated on real CT equipment.
Case 6 demonstrates that an exact shared sampled ADC record can support opposite
decision signs under the modeled contract. Case 5's independent L channel alone
also certifies: no multi-channel synergy claim. INDETERMINATE is not a proof of
insufficiency.

## Remaining limits and stop rule

- Hand proofs, arithmetic and frozen model assumptions remain the trust base.
- Sampled measurements only; no commercial relay or hardware test, no real CT
  dataset, no independent metrology of the stated domains/noise, no field
  qualification. No operational protection recommendation.
- Historic S0.3 A/B/C receipt loss remains unresolved; not reconstructed.
- No coverage or statistically representative estimate, real-time guarantee,
  comparative performance, general saturation claim, or priority/novelty claim.
- No GNN training, new search, campaign, Git/GitHub action, ATLAS ingest or public
  publishing. Preserve all prior archives and evidence. If ATLAS registration is
  desired, pin and reconcile its version first; this package is not an ingest.
- Public showcase is a release candidate only; confirm licensing and public
  release scope separately. Reopen for a concrete counterexample, a decision
  to validate physically, or a separately approved new research question.

## Final replay result

S0.5.1: all 13 shipped receipts rechecked with the new anchor; identical verdicts,
alive-margin ranges and validated-witness counts relative to the S0.5 independent
replay. All three new case 3 negative controls passed. Python 3.12.16, python-flint
0.9.0, FLINT 3.6.0 and Arb precision 100 bits. No new simulation campaign.
