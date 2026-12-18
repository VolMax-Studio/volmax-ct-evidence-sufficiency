# Evidence Sufficiency for Grid Protection

### Certified Protection Decisions Without Unique Current Reconstruction

**A constructive, model-conditional research demonstration (CT-DSE-01, S0.5.1). Not field validation, not a relay implementation, not an industrial certificate, and not a claim of superiority over any estimator.**

VolMax Studio Lab — open research showcase.

## The question

Recent work on physics-informed state estimation for current transformers (CTs) motivates reconstructing the primary current when the CT saturates (see [Research motivation](#research-motivation)). This repository asks a different, narrower question:

> **Is accurate reconstruction of the physical state necessary to establish a correct protection decision?**

For a *declared* reduced CT model, a *declared* measurement contract and a *declared* protection rule, the answer can be checked directly, without selecting a unique best-fit reconstruction:

- If every physical state that is consistent with the record gives the **same** decision, the decision is determined, even if the state itself is not.
- If two states that give the **same** record give **opposite** decisions, the record is insufficient, and this is demonstrated by explicit witnesses.

## Four distinct notions

| Notion | Meaning here |
|---|---|
| **Physical-state identifiability** | Whether the record pins down one state (parameters of the primary current and of the core). In the showcase cases it does not. |
| **Decision determinacy** | Whether all admissible states agree on the decision of the specified protection rule. |
| **Evidence sufficiency** | Whether the declared evidence (model, bounds, record, rule) is enough to justify the conclusion drawn. Determinacy is how sufficiency is established or refuted here. |
| **Demonstrated decision conflict** | A validated pair of admissible states with opposite decisions: concrete proof of insufficiency. Absence of a certificate (INDETERMINATE) is **not** such a proof. |

Unique state reconstruction is therefore not necessarily required to determine the *specified* protection decision *under the declared model and measurement contract*.

## How it works

A proposer (not trusted, not shipped here) emits a **receipt**: a partition of the admissible parameter box into leaves, plus witness parameters. The frozen checker (`ctrig/checker.py`) trusts nothing in the receipt:

1. it re-integrates the model on every leaf with rigorous interval/ball arithmetic (python-flint, Arb, 100-bit enclosures, exact rational bands);
2. a **certified** verdict requires that the decision margin has one proven sign over all leaves **and** a validated witness showing the admissible set is non-empty;
3. a **demonstrated conflict** requires two validated witnesses with strictly opposite margin signs;
4. verdicts: `CERTIFIED_TRIP`, `CERTIFIED_NO_TRIP`, `DEMONSTRATED_CONFLICT`, `INDETERMINATE` (no certificate, possibly a budget or window limit), `INCONSISTENT_EVIDENCE` (empty admissible set), `INVALID_RECEIPT`.

Frozen model: x = λ/λk, F(x) = x + x⁷, dx/dt = κ(i_p − I_k(F(x) − F(x0))), secondary output y = i_p − I_k(F(x) − F(x0)); primary i_p = √2 I [sin(ωt + α) − sin α · e^(−ωt/(X/R))], 60 Hz, 1920 Hz sampling, pickup 25 A. Details: `docs/SOUNDNESS_CONTRACT.md`, `docs/PROOF_OBLIGATIONS*.md`.

## Showcase results

All three figures use only the frozen receipts (and the frozen checker's re-proof of their witnesses); see `figures/make_figures.py` and `figures/figure_data.json`. Simulated waveforms are numerical displays of the frozen model for the witness parameters, not rigorous bounds; each simulated sample is asserted to lie inside its observation band.

### Figure 1 — Different states, one certified decision (case 3)

![Figure 1](figures/figure1_different_states_one_decision.png)

Three distinct admissible states reproduce the same 65-sample record within the declared ±138 mA band. Their FC_ZP margins are +2.503, +2.445 and +2.548 A, and the checker certifies a global lower bound of **+0.238 A** over the whole admissible domain (verdict `CERTIFIED_TRIP`).

### Figure 2 — Distorted measurement, certified decision (case 4b)

![Figure 2](figures/figure2_distorted_measurement_certified_decision.png)

Only the first 25 samples are observed (12.5 ms). With the declared, narrower parameter bounds the checker certifies a trip with margin ≥ **+0.146 A**. A numerical simulation of one witness shows a maximum primary-minus-secondary difference of about 28.13 A (numerical, not a rigorous bound). The declared decision concerns the maximum over the specified 64-sample horizon; the largest illustrated distortion occurs after the last observation, and no real-time relay performance is established. The same record with wider bounds (case 4a) is `INDETERMINATE`; the narrower bounds here are an illustrative assumption, not field-validated.

### Figure 3 — Identical ADC record, opposite decisions (case 6)

![Figure 3](figures/figure3_identical_adc_record_opposite_decisions.png)

The exact quantized record (17 codes, 1 LSB = 46 mA) is reproduced by two admissible states whose RMS_ZP margins are **+4.62 mA** and **−4.98 mA**: opposite decisions from the same record, very close to the decision threshold. This is a validated `DEMONSTRATED_CONFLICT`.

### All 13 frozen cases

| Case | Evidence | Verdict |
|---|---|---|
| 1, 2 | Single CT channel | CERTIFIED_TRIP, CERTIFIED_NO_TRIP |
| 3 | Same record, three distinct admissible states | CERTIFIED_TRIP |
| 4a / 4b | Same record, wide vs narrower declared domain | INDETERMINATE / CERTIFIED_TRIP |
| 4c | Opposite-sign validated witnesses | DEMONSTRATED_CONFLICT |
| 5a / 5b / 5c | A / A+L / L alone | INDETERMINATE / CERTIFIED_TRIP / CERTIFIED_TRIP |
| 6 | Same ADC record, opposite RMS_ZP outcomes | DEMONSTRATED_CONFLICT |
| 7 | No admissible state | INCONSISTENT_EVIDENCE |
| 8a / 8b | Search frontier / absent decision window | INDETERMINATE / INDETERMINATE |

These are constructive examples, not a performance benchmark or a population estimate. Case 5c shows that L alone also certifies, so no multi-channel synergy is claimed.

## Verify

Requires Python 3.12+ and `python-flint==0.9.0` (FLINT 3.6.0, Arb 100 bits). Replayed on Python 3.13.18 and 3.12.x.

```sh
python -m pip install -r requirements.txt
python -I tests/test_interval_guard.py
python -I tests/test_case3_negative.py
python -I replay.py --expect-sha256 4c1417a170ec9e3c508b47203e500f993aedbb6c839ae1865b5a62676157ff8f --jobs 2
sha256sum -c SHA256SUMS
# optional: regenerate the figures (adds numpy, scipy, matplotlib)
python -m pip install -r requirements-figures.txt
python -I figures/make_figures.py --expect-sha256 4c1417a170ec9e3c508b47203e500f993aedbb6c839ae1865b5a62676157ff8f
```

The replay re-checks the 13 byte-identical receipts against `demo/index.json` and reruns the proofs; it imports no proposer and regenerates no scenario. The checker anchor establishes source identity, not mathematical correctness (`docs/CHECKER_IDENTITY.md`). Regenerated figures may differ in bytes from the committed ones across matplotlib versions; `figures/figure_data.json` holds the numbers behind them.

## Research motivation

This work was motivated by, and is **not** a reproduction of, nor a comparison with:

> M. A. Boateng, G. Gauderman, N. Uwamahoro, "Physics-Informed Dynamic State Estimation for Current Transformers Using Graph Neural Networks," arXiv:2607.02679 [eess.SY], v1, 2 July 2026.

That paper addresses reconstructing the primary current under CT saturation. We have not benchmarked against it, trained any neural network, or evaluated any estimator, and we make no claim that this approach is better than, or an alternative to, GNN-based estimation. The relation is only in the research question: reconstruction accuracy versus decision determinacy.

## Link to the P10 direction

Across VolMax's P10 work the guiding question is: *when does the available evidence truly justify the conclusion we want to draw?* This repository is one instance for a protection decision on a CT record.

## Limitations (summary; full text in `docs/LIMITATIONS.md`)

- Model-conditional: reduced single-valued CT model, declared bounds, sampled data only; no hardware or real CT data.
- Hand proofs (`docs/PROOF_OBLIGATIONS*.md`) and trust assumptions have been examined in separate AI-assisted review sessions; no independent human or formal proof review is claimed.
- No novelty, priority, superiority, coverage, industrial-validation, timing or operational-readiness claim.
- INDETERMINATE does not prove insufficiency.
- The full 19-test regression of S0.5 is not claimed for S0.5.1; the targeted S0.5.1 checks are in `tests/`.
- S0.3 A/B/C receipt loss remains unresolved.

## Provenance and license

See `docs/PROVENANCE.md`. Disposition of the research package: PASS_WITH_LIMITATIONS (`CLOSURE_REPORT.md`). Original repository materials are released under the [MIT License](LICENSE). The research used AI-assisted implementation and review; the checked results and limitations are provided for independent reproduction. Dependencies retain their own licenses.

Contact: VolMax Studio Lab d.o.o. — volmax.core@gmail.com — www.volmax-studio.rs
