# Overleaf, Submission and Viva Guide

This `paper/` folder holds the manuscript for *Scientific Reports*, the figures, the scripts that make them, the measured metrics and an Overleaf upload archive. The layout follows the published article format of the base paper (Darwish et al., *Sci. Rep.* 15, 17983, 2025), and the writing follows the instructor's guide in `docs/Research_Paper_Mistakes_Guide.pdf`.

---

## 1. Contents of the `paper/` folder

| File / folder | Purpose |
| :--- | :--- |
| `main.tex` | The manuscript (`article` class, base-paper layout), with the reference list pasted in as `thebibliography` |
| `232048-Babar Ali-Research Paper.pdf` | Compiled manuscript, 12 pages including the appendix |
| `fig1_research_overview.png`, `fig2_proposed_methodology.png`, `fig3_detailed_methodology.png` | Introductory view and the two system diagrams, drawn by `scripts/fig_methodology.py` |
| `fig4_roc_pr_curves.png`, `fig6_feature_importance_saabas.png`, `fig7_prevention_and_alerts.png` | Result figures, drawn by `scripts/clean_results.py` |
| `scripts/` | `clean_results.py` (leakage-free results and result figures), `bootstrap_ci.py` (95% confidence intervals), `fig_methodology.py` (Figs. 1 to 3) |
| `metrics/` | `clean_results.json`, `bootstrap_ci.json` and the latency measurements |
| `cover_letter.md` | Cover letter to the editor |
| `overleaf_bundle.zip` | Upload package: `main.tex` and the six figures (git-ignored; rebuild with the command in section 3) |

## 2. How the manuscript follows the base paper and the guide

- Sections as in the base paper: unheaded Introduction, Related work, The proposed model, Evaluation parameters, Experimental results, Conclusions; then Data availability, References, Author contributions, Funding and Declarations.
- Base-paper look: left-aligned sans-serif title block, bold abstract, superscript citations, bold sans-serif headings, captions below tables and figures.
- Guide: 12 pages in total; Introduction about 800 words; Related work 1,500 to 2,000 words; three research questions in bullets; leakage and its prevention inside the methodology; formulas; two algorithms; glossary; 30 references numbered in order of first appearance, at most 2 per paragraph; exactly two system diagrams; a comparison table that marks the base paper; other results in the appendix.

## 3. Overleaf

1. Go to <https://www.overleaf.com>, then **New Project → Upload Project** and choose `paper/overleaf_bundle.zip`. To rebuild the zip, run this from `paper/`:
   `python -c "import zipfile,glob;z=zipfile.ZipFile('overleaf_bundle.zip','w',zipfile.ZIP_DEFLATED);[z.write(f) for f in ['main.tex','fig1_research_overview.png','fig2_proposed_methodology.png','fig3_detailed_methodology.png','fig4_roc_pr_curves.png','fig6_feature_importance_saabas.png','fig7_prevention_and_alerts.png']]"`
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
- **Where does the precision gain come from?** A single 0.80 threshold gives the same 81.88% blocking precision. The tiers add coverage: 95.14% of frauds meet a control, against 52.38% for that threshold.
- **Is the improvement real?** Bootstrap 95% confidence intervals (1,000 resamples of the test set) exclude zero for every comparison: precision +43.0 points (41.7 to 44.4), F1 +12.0 (10.7 to 13.3), Random Forest over XGBoost F1 +15.3 (14.7 to 15.9). They cover test-set sampling, not retraining with other seeds.
- **Random Forest vs XGBoost:** F1 51.93% vs 36.61%, ROC-AUC 0.9505 vs 0.9417, false positives 5,086 vs 11,152.
- **Latency:** 46.77 ms in-process (scoring, Saabas and tier, mean of 500 transactions). Through the whole container stack: mean 145.5 ms, p95 170.8 ms.
- **Deployment gate:** `integration-e2e.yml` runs 38 end-to-end checks and Ansible twice (second run `changed=0`). Image publishing and `deploy-ec2` depend on it.
