# Limitations

1. **Declared-model scope.** All verdicts hold only for the frozen reduced single-valued CT model, the declared parameter bounds, the stated measurement contract (BAND or ADC), the sampled record and the specified decision rule (FC_ZP, RMS_ZP, ...). Nothing is claimed outside that contract.
2. **No field data, no hardware.** No real CT, relay or recorded fault data is used.
3. **Hand proofs.** The soundness arguments (`PROOF_OBLIGATIONS*.md`, `SOUNDNESS_CONTRACT.md`) are hand-written, with separate AI-assisted review sessions; no independent human review or formal verification is claimed. The checker anchor identifies source, not correctness.
4. **INDETERMINATE is not insufficiency.** It may reflect a search or proof budget or an absent decision window. Only DEMONSTRATED_CONFLICT demonstrates insufficiency.
5. **Illustrative bounds.** The narrower bounds of case 4b are an assumption chosen for the demonstration, not a field-validated range.
6. **No synergy claim.** In case 5 channel L alone also certifies.
7. **Numerical figures.** Plotted waveforms and the ~28.13 A primary-minus-secondary difference are numerical simulations; only checker enclosures and the certified lower bounds are rigorous.
8. **Regression.** The 19-test regression of S0.5 is not claimed for S0.5.1; targeted tests only (`tests/`).
9. **Open item.** S0.3 A/B/C receipt loss remains unresolved.
10. **Not claimed:** superiority over, or benchmarking against, GNN or any other state estimator; mathematical novelty or priority; coverage; protection timing; industrial certification; operational readiness.
