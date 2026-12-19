Babar Malik
Air University, Islamabad, Pakistan
ambabar72@gmail.com

20 December 2026

The Editor
*Scientific Reports*

Dear Editor,

I am submitting the manuscript "An Explainable Multi-Layer Fraud Detection and Prevention Framework for Imbalanced E-Commerce Transactions" for consideration as an Article in *Scientific Reports*.

The work starts from a recent study in your journal, Darwish et al., "Intelligent approach to detecting online fraudulent trading with solution for imbalanced data in fintech forensics" (*Scientific Reports* 15, 17983, 2025). I reproduced its Random Forest baseline on all 590,540 transactions of the public IEEE-CIS Fraud Detection dataset. I then extended it with exact Saabas explanations for every score and a four-tier prevention policy based on the layered fraud detection system of Dal Pozzolo et al.

The main findings are:

- On 118,108 held-out transactions at the natural 3.50% fraud rate, the class-balanced Random Forest reached 94.93% accuracy, 78.22% recall and a ROC-AUC of 0.9505. Its F1-score was 51.93%, against 36.61% for cost-weighted XGBoost, and it raised fewer than half as many false alarms.
- With the same model and scores, replacing a single 0.50 blocking threshold with the risk tiers raised the precision of the blocking decision from 38.86% to 81.88%. The tiers also sent 95.14% of frauds to at least one control, against 78.22%, and cut blocked legitimate transactions by 90.58%. In exchange, 28.48% of legitimate transactions received an extra check, and the manuscript reports this cost.
- An audit found target leakage in two engineered fraud-rate features of a public feature set for this dataset. All results use features rebuilt from training data only, and the manuscript quantifies the effect of the leak.

The manuscript fits *Scientific Reports* because it reproduces and extends a study published in the journal, on a public dataset that the study also used. Bootstrap 95% confidence intervals for the main comparisons all exclude zero. The manuscript reports a precision gap against the reference study and discusses its limitations. Two executed notebooks and the scripts in a public repository reproduce every result. I also deliver the framework as tested, containerized services and measured it on a public cloud instance.

This manuscript has not been published and is not under consideration by another journal. I am the sole author and approve this submission. I declare no competing interests, and the work received no external funding. The use of an AI assistant for code and text editing is declared in the Methods. The dataset is publicly available, and all code is available at https://github.com/Babar-Malik-18/ieee-cis-fraud-detection.

Thank you for considering this manuscript.

Yours sincerely,

Babar Malik
