# Checker identity and environment

- File: `ctrig/checker.py` (frozen, S0.5.1; unmodified from the reviewed archive)
- SHA-256: `4c1417a170ec9e3c508b47203e500f993aedbb6c839ae1865b5a62676157ff8f`
- Anchor use: `replay.py --expect-sha256 <digest>` and `checker.check(rec, expect_sha256=<digest>)` refuse to accept if the running source differs.
- Change from S0.5 (`aefeef3e148da6e45bd48c53802889994700a31b86ca7ce96f62352f8249a848`): the R6-01 interval-pair guard only (`docs/R6_01.patch`); numerical formulas unchanged.
- Environment used for replay: Python 3.13.18 (release check), python-flint 0.9.0, FLINT 3.6.0, Arb 100-bit precision. The independent reviewer used Python 3.12.16.
- Receipts: 13 files `demo/*/receipt.json`, SHA-256 listed in `demo/index.json`, byte-identical to the S0.5 receipts.
- An anchor proves *which source* ran. It does not prove the source is mathematically correct.
