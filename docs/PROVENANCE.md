# Provenance and attribution

- Research package: VolMax Studio Lab, CT-DSE-01 (stages S0 to S0.5.1), closure disposition PASS_WITH_LIMITATIONS (`../CLOSURE_REPORT.md`). Findings R1 to R6 were examined in separate AI-assisted review sessions, with remaining limitations recorded in the staged packages. No independent human review is claimed.
- Source archive used for this release: `VolMax_CT_Evidence_Sufficiency_S0_5_1.zip`, SHA-256 `f3d3109661cd35e0e29a2ad74d20b6d7bfe74045964bbc3fef42030043faa215`; its internal manifest is kept as `S0_5_1_ARCHIVE_SHA256SUMS.txt` (33 files; README replaced for this release).
- Earlier anchors: S0.5 package ZIP `46b74487d78302dd37e93abad16b473390ac89ace0c7e7919eac6d634a53b09a`; S0.5 checker `aefeef3e148da6e45bd48c53802889994700a31b86ca7ce96f62352f8249a848`; original S0.1 ZIP `77a5618070079fd5c555dd1959f483184954eefdf1f89067befe005ae6e20df5`.
- Added for this release (no change to checker or receipts): `README.md`, `docs/CHECKER_IDENTITY.md`, `docs/LIMITATIONS.md`, `docs/PROVENANCE.md`, `figures/`, `requirements-figures.txt`, `SHA256SUMS`.
- Research motivation: arXiv:2607.02679v1 (Boateng, Gauderman, Uwamahoro). Cited as motivation only; no data, code or results from it are used.
- Frozen reduced model and decision rules are VolMax's own definitions; no third-party code is included besides the dependency python-flint installed from PyPI, and figures use numpy, scipy and matplotlib (not vendored).
- License: MIT for original repository materials (see ../LICENSE). Historical source archives and third-party dependencies retain their own terms.
