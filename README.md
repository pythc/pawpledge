# PawPledge — Verified engagement, accountable funding

PawPledge is an independent prototype for the [PetFinder.my AI Fur Good](https://www.petfinder.my/AIFurGood) competition. Sponsor-funded micro-actions become accounted-for synthetic cents, using deterministic receipt gates, a compact risk model, a bounded review queue, and transparent sponsor/shelter reconciliation.

**No donations or real payments are collected.** All event records, campaign IDs, model labels, and amounts are synthetic; the local lesson is a simulated verified activity. This is a functional ledger prototype, not PetFinder.my software or endorsement.

## Try it

Open `index.html` directly in a modern browser or serve the directory statically:

```bash
python3 -m http.server 8080
```

- Complete the local adoption lesson; its receipt is processed immediately. Repeat the same lesson to observe exact deduplication.
- In the campaign workspace, adjust sponsor cap, cents per activity, review capacity and risk policy, then replay.
- Add a fresh synthetic activity or a retry. Inspect model signal contributions. Approve/reject a held receipt and compare resulting balance.
- Export a synthetic ledger CSV and vary the unit-economics scenario.
- All data and operations stay in the tab. A reset is explicit. No remote model/API key is required.

## Reproduce

Python 3, NumPy, scikit-learn, pandas (notebook table), matplotlib (notebook chart); Node.js 18+.

```bash
python3 experiment.py
python3 verify_model.py
node --test ledger.test.js parity.test.js
```

`pawpledge-kaggle.ipynb` is the standalone submission notebook, requiring no datasets or Internet. It generates everything independently, fits a logistic model, evaluates equal-budget policies, resamples campaign-level pairs and exports the exact browser model. The browser imports `model.js`. `model.json` is the raw compact artifact. `metrics.json` and `validation_details.json` are reproducible synthetic outputs.

For a local Chromium environment with Python Playwright:

```bash
python3 browser_test.py
```

The provided script tests real UI interaction and captures screenshots; it needs a locally available Chromium executable. See the validation log for confirmed vs pending checks.

## Matched synthetic results

| Held-out split | Records | Eligible | Review slots (both) | Abuse approved: rules → ML | Legitimate held: rules → ML |
|---|---:|---:|---:|---:|---:|
| Test | 2,240 | 2,014 | 396 | $13.20 → $8.10 | $11.70 → $6.60 |
| Shifted stress | 2,244 | 2,018 | 399 | $13.60 → $10.00 | $21.50 → $17.90 |

The test and stress splits have distinct campaign, actor and day partitions. Abuse intent is sampled before noisy features, with different regime behavior. Results demonstrate comparative behavior on simulation assumptions only. The fixed 20% per-campaign review slots include rounding. Neither policy overrides receipt gates or sponsor cap. The main comparison is a nonbinding-cap ranking study, with a separate $7-per-campaign cap stress.

## Files and licenses

- `index.html`, `style.css`, `app.js`, `ledger.js`: zero-dependency static app.
- `experiment.py`, `verify_model.py`, `build_notebook.py`: source, simulation and notebook builder.
- `pawpledge-kaggle.ipynb`: standalone reproducible notebook.
- `ledger.test.js`, `parity.test.js`, `parity_fixture.json`: invariant tests and Python/JS parity.
- `docs/`: validation evidence summary and cover generator.
- `cover.png`: independently generated product title graphic (not a screenshot), labeled synthetic results.

Source: MIT (see LICENSE). Submission text: CC BY 4.0, subject to competition rules. No restricted PetFinder data or assets included.

## Production pilot path

A sponsor pre-commits a capped digital amount with a designated welfare beneficiary; the approved collector issues consented, authenticated immutable event receipts. The reviewer resolves holds, and settlement is routed through the sponsor's audited payment system with a receipt-level reconciliation and distinct money-transfer authorization. A real pilot requires independently labeled review data, calibration, monitoring and consent/retention rules. This prototype does not purport to perform the real settlement or certify true fraud rates.
