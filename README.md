# cbam-compliance-cost-repro

Reproduction material for the manuscript "Pricing the evidence gap: a transparent method and synthetic cost scenarios for Chinese exporters under the definitive EU Carbon Border Adjustment Mechanism" by Qi Chen (submitted to *Climate Policy*).

**All plant-level data are synthetic/illustrative (virtual factories). No customer data are included.**

## Contents

- `recompute.py` - standalone recomputation of every cost figure in the Results (Tables 3-5, evidence-item values, sensitivity cases, golden example). Uses Python `decimal`; values are rounded once, at the end.
- `recompute-results.json` - output of `recompute.py`.

## Run

```
python3 recompute.py
```

Requires Python 3.8+ and only the standard library. The script writes `recompute-results.json` in this folder.

## Not included

The source code of the author's commercial CBAM tool is proprietary and is not included. Regulatory texts are available from EUR-Lex.

## Licence

Scripts are licensed under the MIT License. Data, tables and this README are licensed under CC BY 4.0. See `LICENSE`.
