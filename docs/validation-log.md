# Validation checkpoint — 2026-12-26

- Python simulation: 10,453 total generated records (train 4,480; validation 1,489; test 2,240; stress 2,244), 56 campaigns / 3,360 unique actors, disjoint day intervals. Fixed seeded generation and logistic C selected by validation (C=10).
- Exact paired per-campaign review capacity: test 396 slots, shifted stress 399. Rule/ML model comparison and separate small-cap stress verified.
- Held-out ROC AUC: test 0.982631 vs rule 0.925681; shifted stress 0.916326 vs rule 0.836649. Model Brier: 0.036830/0.075846. Synthetic, not deployment.
- Test abuse approved $13.20→$8.10 and good value held $11.70→$6.60. Shifted stress abuse approved $13.60→$10.00, good held $21.50→$17.90.
- 4,000 campaign-cluster paired resamples: test abuse approved reduction percentile interval 20.54%–61.70%; shifted 17.69%–34.72%. Conditional on generator, not real population inference.
- Notebook: all 6 code cells executed locally in order; exported model and metrics exact byte-identical to source artifacts. No network.
- 17/17 Node tests: 16 accounting/model behavior tests including persistent rejects and prototype-like ID, plus 213 sample Python/JS inference score pairs at 1e-12 absolute tolerance. Syntax check passed.
- Local Node v24.24.0 V8 scorer: 6 batches of 200,000 calls, per-call averages 0.158–0.245 microseconds; benchmark uses same JS core but is not hosted/browser timing. Compact minified model JSON 411 bytes. Do not quote as deployment latency.
- Browser interaction tests prepared in browser_test.py. In this child sandbox, /usr/bin/chromium points to an absent executable, so the actual browser test could not start and no genuine screenshot was produced. Run script in a working Chromium host or test actual hosted URL before submission. No online project published or formal submission yet.
