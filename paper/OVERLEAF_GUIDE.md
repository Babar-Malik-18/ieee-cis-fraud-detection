# Overleaf, Submission and Viva Guide

This `paper/` folder holds the manuscript in the Springer Nature `sn-jnl` template (Nature Portfolio style, prepared for *Scientific Reports*), the figures, the scripts that make them, the measured metrics and an Overleaf upload archive.

---

## 1. Contents of the `paper/` folder

| File / folder | Purpose |
| :--- | :--- |
| `main.tex` | The manuscript: `\documentclass[pdflatex,sn-nature,referee]{sn-jnl}`, with the reference list pasted in as `thebibliography` |
| `sn-jnl.cls` | Springer Nature document class (from the template in `docs/journal-template/`) |
| `sn-nature.bst`, `sn-bibliography.bib` | Style and source used to generate the reference list; not needed to compile `main.tex` and not uploaded |
| `fig*.png` | 9 figures, next to `main.tex` as the template manual requires (no subfolders) |
| `scripts/` | `clean_results.py` (leakage-free results and figs 3–7), `bootstrap_ci.py` (95% confidence intervals, Table S2), `fig2_site_working.py`, `fig8_devops_pipeline.py`, `fig9_three_stage_comparison.py` |
| `metrics/` | `clean_results.json` and `local_compose_latency.json` (add `ec2_latency.json` after an EC2 run) |
| `Journal_Manuscript.pdf` | Compiled manuscript |
| `diagrams/` | Editable Mermaid sources of early diagrams |
| `overleaf_bundle.zip` | Upload package (git-ignored; rebuild with the command in section 2) |

## 2. How the manuscript follows the template manual

- Order: title, abstract (unstructured, under 200 words), Introduction, Results, Discussion, Methods, back matter (`\bmhead`), References, Supplementary Information (`appendices`).
- Main text (Introduction to Discussion) is about 2,000 words, well under the 4,500-word limit of *Scientific Reports*. It has 8 display items: 4 figures and 4 tables. Everything else is in the Supplementary Information.
- No footnotes; table notes are in the captions.
- No extra packages and no `\vspace` or `\clearpage`.
- `referee` option for double spacing in peer review.
- References pasted into `main.tex` from the BibTeX output, so no `.bib` file is uploaded.

## 3. Overleaf

1. Go to <https://www.overleaf.com>, then **New Project → Upload Project** and choose `paper/overleaf_bundle.zip`. To rebuild the zip, run this from `paper/`:
   `python -c "import zipfile,glob;z=zipfile.ZipFile('overleaf_bundle.zip','w',zipfile.ZIP_DEFLATED);[z.write(f) for f in ['main.tex','sn-jnl.cls']+sorted(glob.glob('fig*.png'))]"`
2. In **Menu**, set the compiler to `pdfLaTeX` and the main document to `main.tex`, then click **Recompile**.

To compile locally with Docker, run this from `paper/`:
`docker run --rm -v "$PWD:/work" -w /work texlive/texlive:latest latexmk -pdf main.tex`

## 4. Viva quick reference (leakage-free numbers)

- **Three stages (same Random Forest, 118,108 test transactions):**

  | Stage | Accuracy | Precision | Recall | F1 |
  |---|---|---|---|---|
  | Darwish et al., IEEE-CIS | 93.60 | 87.50 | 82.00 | 84.70 |
  | Single P ≥ 0.50 block (Notebook 1) | 94.93 | 38.86 | 78.22 | 51.93 |
  | Hold at P ≥ 0.80 with the four tiers (Notebook 2) | 97.93 | 81.88 | 52.38 | 63.89 |

- **Why is precision below Darwish et al.?** Every test transaction is scored at the natural 3.50% fraud rate, with no resampling of the test set. At that rate a 0.50 threshold flags 1.6 legitimate transactions per fraud caught.
- **Why does hold recall fall?** The 1,068 frauds in `HIGH` get step-up MFA instead of a block. Frauds routed to some control rise from 78.22% to 95.14%.
- **Cost of the tiers:** legitimate transactions with no added check fall from 95.54% to 71.52%. Blocked legitimate transactions fall from 5,086 to 479 (−90.58%).
- **Alert precision:** P₅₀₀ = 98.6%, CP₅₀₀ = 96.0%.
- **Leakage audit:** the downloaded `card1_historical_fraud_rate` and `email_historical_fraud_rate` were label means over the whole dataset, including test rows. The pipeline now splits first and uses out-of-fold target encoding. No metric changed by more than 2.64 points (ROC-AUC 0.9582 → 0.9505).
- **Is the improvement real?** Bootstrap 95% confidence intervals (1,000 resamples of the test set) exclude zero for every comparison: precision +43.0 points (41.7 to 44.4), F1 +12.0 (10.7 to 13.3), Random Forest over XGBoost F1 +15.3 (14.7 to 15.9). They cover test-set sampling, not retraining with other seeds.
- **Random Forest vs XGBoost:** F1 51.93% vs 36.61%, ROC-AUC 0.9505 vs 0.9417, false positives 5,086 vs 11,152.
- **Latency:** 46.77 ms in-process (scoring, Saabas and tier, mean of 500 transactions). Through the whole container stack: mean 145.5 ms, p95 170.8 ms.
- **Deployment gate:** `integration-e2e.yml` runs 38 end-to-end checks and Ansible twice (second run `changed=0`). Image publishing and `deploy-ec2` depend on it.
