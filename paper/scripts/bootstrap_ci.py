"""Bootstrap 95% confidence intervals for the headline test-set results.

Resamples the 118,108 test transactions with replacement (B = 1,000, seed 42) and
recomputes every measure on each resample from the saved test-set scores, so the
models are not retrained: the intervals reflect test-set sampling uncertainty.
Paired differences (Stage 3 - Stage 2, Random Forest - XGBoost) use the same resample
for both terms. Percentile intervals.

Needs notebooks/artifacts/clean_probs.npz, written by paper/scripts/clean_results.py.
Run from the repository root:  python paper/scripts/bootstrap_ci.py
Writes paper/metrics/bootstrap_ci.json.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from sklearn.metrics import average_precision_score, roc_auc_score

ROOT = Path(__file__).resolve().parents[2]
D = np.load(ROOT / "notebooks" / "artifacts" / "clean_probs.npz")  # numeric arrays only, no pickle
Y, P_RF, P_XGB = D["y"].astype(int), D["p_rf"], D["p_xgb"]
B, SEED = 1000, 42


def block(y, p, thr):
    """Accuracy, precision, recall and F1 of the decision p >= thr."""
    pred = p >= thr
    tp = np.sum(pred & (y == 1)); fp = np.sum(pred & (y == 0)); fn = np.sum(~pred & (y == 1))
    prec = tp / (tp + fp) if tp + fp else 0.0
    rec = tp / (tp + fn) if tp + fn else 0.0
    return {"accuracy": np.mean(pred == (y == 1)), "precision": prec, "recall": rec,
            "f1": 2 * prec * rec / (prec + rec) if prec + rec else 0.0}


def measures(y, p_rf, p_xgb):
    s2, s3, xg = block(y, p_rf, 0.50), block(y, p_rf, 0.80), block(y, p_xgb, 0.50)
    fraud, legit = y == 1, y == 0
    top = np.argsort(-p_rf, kind="stable")[:500]
    m = {f"stage2_{k}": v for k, v in s2.items()}
    m.update({f"stage3_{k}": v for k, v in s3.items()})
    m.update({
        "rf_roc_auc": roc_auc_score(y, p_rf), "rf_pr_auc": average_precision_score(y, p_rf),
        "xgb_roc_auc": roc_auc_score(y, p_xgb), "xgb_pr_auc": average_precision_score(y, p_xgb),
        "xgb_f1": xg["f1"],
        "stage2_frauds_routed": np.mean(p_rf[fraud] >= 0.50),
        "stage3_frauds_routed": np.mean(p_rf[fraud] >= 0.20),
        "stage2_legit_no_check": np.mean(p_rf[legit] < 0.50),
        "stage3_legit_no_check": np.mean(p_rf[legit] < 0.20),
        "blocked_legit_reduction": 1 - np.sum(p_rf[legit] >= 0.80) / np.sum(p_rf[legit] >= 0.50),
        "p_500": np.mean(y[top] == 1),
    })
    m["diff_stage3_minus_stage2_precision"] = m["stage3_precision"] - m["stage2_precision"]
    m["diff_stage3_minus_stage2_f1"] = m["stage3_f1"] - m["stage2_f1"]
    m["diff_stage3_minus_stage2_accuracy"] = m["stage3_accuracy"] - m["stage2_accuracy"]
    m["diff_stage3_minus_stage2_frauds_routed"] = m["stage3_frauds_routed"] - m["stage2_frauds_routed"]
    m["diff_rf_minus_xgb_f1"] = m["stage2_f1"] - m["xgb_f1"]
    m["diff_rf_minus_xgb_roc_auc"] = m["rf_roc_auc"] - m["xgb_roc_auc"]
    m["diff_rf_minus_xgb_pr_auc"] = m["rf_pr_auc"] - m["xgb_pr_auc"]
    return {k: float(v) for k, v in m.items()}


point = measures(Y, P_RF, P_XGB)
rng = np.random.default_rng(SEED)
boot = {k: [] for k in point}
for b in range(B):
    i = rng.integers(0, len(Y), len(Y))
    for k, v in measures(Y[i], P_RF[i], P_XGB[i]).items():
        boot[k].append(v)
    if (b + 1) % 100 == 0:
        print(f"{b + 1}/{B}", flush=True)

out = {"method": f"nonparametric bootstrap of the {len(Y):,} test transactions, B={B}, seed {SEED}, "
                 "percentile 95% intervals; paired differences on the same resample",
       "results": {k: {"point": point[k], "ci95_low": float(np.percentile(v, 2.5)),
                       "ci95_high": float(np.percentile(v, 97.5))} for k, v in boot.items()}}
path = ROOT / "paper" / "metrics" / "bootstrap_ci.json"
path.write_text(json.dumps(out, indent=1), encoding="utf-8")
for k, r in out["results"].items():
    print(f"{k:42s} {r['point']:.4f}  [{r['ci95_low']:.4f}, {r['ci95_high']:.4f}]")
print("written", path)
