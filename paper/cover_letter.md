Babar Malik
Air University, Islamabad, Pakistan
ambabar72@gmail.com

21 December 2026

The Editor
*Scientific Reports*

Dear Editor,

I am submitting the manuscript "An Explainable Multi-Layer Fraud Detection and Prevention Framework for Imbalanced E-Commerce Transactions" for consideration as an Article in *Scientific Reports*.

The work starts from a recent study in your journal, Darwish et al., "Intelligent approach to detecting online fraudulent trading with solution for imbalanced data in fintech forensics" (*Scientific Reports* 15, 17983, 2025). I applied its reference learner, the Random Forest, to all 590,540 transactions of the public IEEE-CIS Fraud Detection dataset, after removing target leakage found in a public feature set. I then extended it with exact Saabas explanations for every score and a four-tier prevention policy based on the layered fraud detection system of Dal Pozzolo et al.

The main findings are:

- On 118,108 held-out transactions at the natural 3.50% fraud rate, the class-balanced Random Forest reached 94.93% accuracy, 78.22% recall and a ROC-AUC of 0.9505. Its precision at a 0.50 threshold was 38.86%, below the 87.5% that the reference study reported for its hybrid model on the same dataset, and the manuscript states this gap.
- With the same model and scores, the risk tiers kept the 81.88% blocking precision of a 0.80 cut-off, while the share of frauds that met at least one control rose to 95.14%, against 52.38% for a single 0.80 threshold and 78.22% for a 0.50 threshold. Blocked legitimate transactions fell by 90.58% against the 0.50 threshold. In exchange, 28.48% of legitimate transactions received an extra check, and the manuscript reports this cost.
- An audit found target leakage in two engineered fraud-rate features of a public feature set for this dataset. All results use features rebuilt from training data only, and the manuscript quantifies the effect of the leak.

The manuscript fits *Scientific Reports* because it builds on a study published in the journal, on a public dataset that the study also used. Bootstrap 95% confidence intervals for the main comparisons all exclude zero. The manuscript also states four limitations of the work. Two executed notebooks and the scripts in a public repository reproduce every result. I also deliver the framework as tested, containerized services and measured it on a public cloud instance.

This manuscript has not been published and is not under consideration by another journal. I am the sole author and approve this submission. I declare no competing interests, and the work received no external funding. The use of an AI assistant for code and text editing is declared in the methodology, under "Use of AI tools". The dataset is publicly available, and all code is available at https://github.com/Babar-Malik-18/ieee-cis-fraud-detection.

Thank you for considering this manuscript.

Yours sincerely,

Babar Malik
