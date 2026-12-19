Babar Malik
Air University, Islamabad, Pakistan
ambabar72@gmail.com

20 December 2026

The Editor
*Scientific Reports*

Dear Editor,

I am submitting the manuscript "An Explainable Multi-Layer Fraud Detection and Prevention Framework for Imbalanced E-Commerce Transactions" for consideration as an Article in *Scientific Reports*.

The work starts from a recent study in your journal, Darwish et al., "Intelligent approach to detecting online fraudulent trading with solution for imbalanced data in fintech forensics" (*Scientific Reports* 15, 17983, 2025). I reproduced its Random Forest baseline on all 590,540 transactions of the public IEEE-CIS Fraud Detection dataset. I then extended it in two ways that matter in operation: exact Saabas explanations for every score, and a four-tier prevention policy based on the layered fraud detection system of Dal Pozzolo et al.

The main findings are:

- On 118,108 held-out transactions at the natural 3.50% fraud rate, the class-balanced Random Forest reached 94.93% accuracy, 78.22% recall and a ROC-AUC of 0.9505. It outperformed cost-weighted XGBoost on F1-score (51.93% vs. 36.61%) with fewer than half as many false alarms.
- Using the same model and scores, replacing a single 0.50 blocking threshold with the risk tiers raised the precision of the blocking decision from 38.86% to 81.88%. It also sent 95.14% instead of 78.22% of frauds to at least one control and cut blocked legitimate transactions by 90.58%. The cost is extra checks for 28.48% of legitimate transactions, which the manuscript reports.
- An audit found target leakage in two engineered fraud-rate features of a widely shared public feature set for this dataset. All results use features rebuilt from training data only, and the manuscript quantifies the effect of the leak.

I believe the manuscript suits *Scientific Reports* because it reports a technically careful reproduction and extension of a study published in the journal. Its main comparisons are reported with bootstrap 95% confidence intervals, all of which exclude zero. It states its limitations openly, including a precision gap against the reference study that the manuscript reports and discusses. Every result can be reproduced from two executed notebooks and scripts in a public repository. The framework is also delivered as tested, containerized services and was measured on a public cloud instance.

This manuscript has not been published and is not under consideration by another journal. I am the sole author and approve this submission. I declare no competing interests, and the work received no external funding. The dataset is publicly available, and all code is available at https://github.com/Babar-Malik-18/ieee-cis-fraud-detection.

Thank you for considering this manuscript.

Yours sincerely,

Babar Malik
