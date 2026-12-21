"""Leakage-free results and Figs. 3-7 for the manuscript.

Builds the same leakage-free features as notebooks/01_baseline_reproduction.ipynb
(split first; every derived statistic from training rows only), trains the
Random Forest and the XGBoost benchmark, writes paper/metrics/clean_results.json
and redraws figures 3-7. Run from the repository root:
    python paper/scripts/clean_results.py
"""
import json
import time
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (accuracy_score, average_precision_score, confusion_matrix, f1_score,
                             precision_recall_curve, precision_score, recall_score, roc_auc_score, roc_curve)
from sklearn.model_selection import StratifiedKFold, train_test_split
from xgboost import XGBClassifier

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "dataset" / "raw" / "IEEE_CIS_Fraud_Detection_Complete.csv"
LEAKY = ROOT / "dataset" / "raw" / "IEEE_CIS_Fraud_Detection_Cleaned_Preprocessed.csv"
FIG = ROOT / "paper"  # figures sit next to main.tex, as the template manual requires
OUT = ROOT / "paper" / "metrics" / "clean_results.json"
SEED = 42
CAT = ["product_cd", "card4", "card6", "purchaser_email_domain", "recipient_email_domain", "device_type"]

plt.rcParams.update({"font.family": ["Arial", "DejaVu Sans"], "font.size": 10, "axes.edgecolor": "#334155",
                     "axes.labelcolor": "#1e293b", "xtick.color": "#1e293b", "ytick.color": "#475569"})


# ---------------------------------------------------------------- features
raw = pd.read_csv(RAW, low_memory=False)
y = raw["is_fraud"].astype(int)
idx_train, idx_test = train_test_split(np.arange(len(raw)), test_size=0.20, random_state=SEED, stratify=y)
tr, te = raw.iloc[idx_train].copy(), raw.iloc[idx_test].copy()
y_train, y_test = y.iloc[idx_train].to_numpy(), y.iloc[idx_test].to_numpy()
card_test = te["card1"].to_numpy()
prior = y_train.mean()
for d in (tr, te):
    d["mail_key"] = d["purchaser_email_domain"].astype(str)


def rate(keys_fit, y_fit, keys_apply, m=10):
    g = pd.DataFrame({"k": keys_fit.to_numpy(), "y": y_fit}).groupby("k")["y"].agg(["sum", "count"])
    s = keys_apply.map(g["sum"]).fillna(0).to_numpy()
    n = keys_apply.map(g["count"]).fillna(0).to_numpy()
    return (s + m * prior) / (n + m)


def oof_rate(keys, yv):
    out = np.zeros(len(keys))
    for a, b in StratifiedKFold(5, shuffle=True, random_state=SEED).split(keys, yv):
        out[b] = rate(keys.iloc[a], yv[a], keys.iloc[b])
    return out


tr["card1_historical_fraud_rate"] = oof_rate(tr["card1"], y_train)
te["card1_historical_fraud_rate"] = rate(tr["card1"], y_train, te["card1"])
tr["email_historical_fraud_rate"] = oof_rate(tr["mail_key"], y_train)
te["email_historical_fraud_rate"] = rate(tr["mail_key"], y_train, te["mail_key"])
card_n = tr.groupby("card1").size()
card_amt = tr.groupby("card1")["transaction_amt"].mean()
mail_n = tr.groupby("mail_key").size()
amt_mean = tr["transaction_amt"].mean()
for d in (tr, te):
    d["card1_txn_count"] = d["card1"].map(card_n).fillna(0).to_numpy()
    d["card1_avg_amt"] = d["card1"].map(card_amt).fillna(amt_mean).to_numpy()
    d["email_txn_count"] = d["mail_key"].map(mail_n).fillna(0).to_numpy()
    d["amt_vs_card_avg_ratio"] = d["transaction_amt"] / d["card1_avg_amt"].replace(0, amt_mean)
for col in CAT:
    freq = tr[col].astype(str).value_counts()
    for d in (tr, te):
        d[col] = d[col].astype(str).map(freq).fillna(0).to_numpy()
features = [c for c in pd.read_csv(LEAKY, nrows=1).columns if c != "is_fraud"]
X_train = tr[features].astype(float).replace([np.inf, -np.inf], np.nan)
X_test = te[features].astype(float).replace([np.inf, -np.inf], np.nan)
medians = X_train.median()
X_train, X_test = X_train.fillna(medians), X_test.fillna(medians)


# ---------------------------------------------------------------- models
def scores(yv, prob, thr=0.50):
    pred = (prob >= thr).astype(int)
    tn, fp, fn, tp = confusion_matrix(yv, pred).ravel()
    return {"accuracy": accuracy_score(yv, pred), "precision": precision_score(yv, pred),
            "recall": recall_score(yv, pred), "f1": f1_score(yv, pred), "roc_auc": roc_auc_score(yv, prob),
            "pr_auc": average_precision_score(yv, prob), "tp": int(tp), "fp": int(fp), "fn": int(fn), "tn": int(tn)}


rf = RandomForestClassifier(n_estimators=100, max_depth=15, min_samples_split=10, min_samples_leaf=2,
                            class_weight="balanced", random_state=SEED, n_jobs=-1).fit(X_train, y_train)
t0 = time.perf_counter()
p_rf = rf.predict_proba(X_test)[:, 1]
rf_batch_ms = (time.perf_counter() - t0) * 1000
spw = (y_train == 0).sum() / (y_train == 1).sum()
xgb = XGBClassifier(n_estimators=200, max_depth=6, learning_rate=0.05, subsample=0.8, colsample_bytree=0.8,
                    scale_pos_weight=spw, objective="binary:logistic", eval_metric="logloss",
                    random_state=SEED, n_jobs=-1).fit(X_train, y_train)
t0 = time.perf_counter()
p_xgb = xgb.predict_proba(X_test)[:, 1]
xgb_batch_ms = (time.perf_counter() - t0) * 1000
# Test-set scores of both models, with card ids, for paper/scripts/bootstrap_ci.py (git-ignored artifact)
(ROOT / "notebooks" / "artifacts").mkdir(parents=True, exist_ok=True)
np.savez_compressed(ROOT / "notebooks" / "artifacts" / "clean_probs.npz",
                    y=y_test, p_rf=p_rf, p_xgb=p_xgb, card=card_test)

R = {"rf": scores(y_test, p_rf), "xgb": scores(y_test, p_xgb), "scale_pos_weight": float(spw)}
R["rf"]["train_accuracy"] = accuracy_score(y_train, rf.predict(X_train))
R["rf"]["train_roc_auc"] = roc_auc_score(y_train, rf.predict_proba(X_train)[:, 1])
R["xgb"]["train_accuracy"] = accuracy_score(y_train, (xgb.predict_proba(X_train)[:, 1] >= 0.5).astype(int))
R["rf"]["batch_ms_per_txn"] = rf_batch_ms / len(y_test)
R["xgb"]["batch_ms_per_txn"] = xgb_batch_ms / len(y_test)
nb1 = np.load(ROOT / "notebooks" / "artifacts" / "test_split.npz")
R["rf"]["max_diff_vs_notebook1"] = float(np.abs(nb1["prob"] - p_rf).max())

imp = pd.Series(rf.feature_importances_, index=features).sort_values(ascending=False)
R["rf_importance"] = {k: float(v) for k, v in imp.items()}

names = ["LOW", "MEDIUM", "HIGH", "CRITICAL"]
tier = np.searchsorted([0.20, 0.50, 0.80], p_rf, side="right")
legit, fraud = int((y_test == 0).sum()), int(y_test.sum())
R["tiers"] = {n: {"txns": int((tier == i).sum()), "fraud": int(((tier == i) & (y_test == 1)).sum()),
                  "legit": int(((tier == i) & (y_test == 0)).sum())} for i, n in enumerate(names)}
order = np.argsort(-p_rf)
ks = [50, 100, 250, 500, 1000, 2000]
R["p_k"] = {k: float(100 * y_test[order[:k]].mean()) for k in ks}
cards = pd.DataFrame({"card": card_test, "p": p_rf, "y": y_test}).groupby("card").agg(p=("p", "max"), y=("y", "max"))
cards = cards.sort_values("p", ascending=False)
R["cp_k"] = {k: float(100 * cards["y"].iloc[:k].mean()) for k in ks}


def saabas(forest, x):
    x32 = x.reshape(1, -1).astype(np.float32)
    contrib, bias = np.zeros(x.shape[0]), 0.0
    for est in forest.estimators_:
        t = est.tree_
        path = t.decision_path(x32).indices
        p_node = t.value[:, 0, 1] / t.value[:, 0, :].sum(axis=1)
        bias += p_node[path[0]]
        for a, b in zip(path[:-1], path[1:]):
            contrib[t.feature[a]] += p_node[b] - p_node[a]
    n = len(forest.estimators_)
    return bias / n, contrib / n


Xt = X_test.to_numpy()
fraud_idx = int(np.where((y_test == 1) & (p_rf >= 0.80))[0][0])      # first CRITICAL fraud in test order
legit_idx = int(np.where((y_test == 0) & (p_rf < 0.20))[0][0])        # first LOW authentic in test order
R["saabas_examples"] = {}
for name, i in [("fraud", fraud_idx), ("legit", legit_idx)]:
    b, c = saabas(rf, Xt[i])
    top = pd.Series(c, index=features).sort_values(key=np.abs, ascending=False).head(8)
    R["saabas_examples"][name] = {"prob": float(p_rf[i]), "bias": float(b), "amount": float(X_test.iloc[i]["transaction_amt"]),
                                  "top": {k: float(v) for k, v in top.items()}}
OUT.write_text(json.dumps(R, indent=1))
print(json.dumps({m: {k: round(v, 4) for k, v in R[m].items() if isinstance(v, float)} for m in ["rf", "xgb"]}, indent=1))
print("tiers", R["tiers"])
print("p_k", R["p_k"], "cp_k", R["cp_k"])
print("top10", list(imp.head(10).round(4).items()))
print("saabas", json.dumps(R["saabas_examples"], indent=1))

# ---------------------------------------------------------------- figures
C = {"d_rf": "#64748b", "d_t11": "#0284c7", "rf": "#15803d", "xgb": "#f59e0b"}


def finish(fig, name):
    fig.savefig(FIG / name, dpi=200, bbox_inches="tight")
    plt.close(fig)


# Fig. 3: benchmark comparison
labels = ["Accuracy", "Precision", "Recall", "F1-score", "ROC-AUC"]
series = [("Darwish et al. (2025) RF baseline (Table 7)", C["d_rf"], [88.0, 85.0, 86.0, 85.5, 89.0]),
          ("Darwish et al. (2025) IEEE-CIS (Table 11)", C["d_t11"], [93.6, 87.5, 82.0, 84.7, None]),
          ("Random Forest, leakage-free (this study)", C["rf"], [100 * R["rf"][k] for k in ["accuracy", "precision", "recall", "f1", "roc_auc"]]),
          ("XGBoost, leakage-free (this study)", C["xgb"], [100 * R["xgb"][k] for k in ["accuracy", "precision", "recall", "f1", "roc_auc"]])]
fig, ax = plt.subplots(figsize=(13, 5.2))
w = 0.2
for i, (lab, col, vals) in enumerate(series):
    for j, v in enumerate(vals):
        x = j + (i - 1.5) * w
        if v is None:
            ax.text(x, 2, "N/R", ha="center", fontsize=9, fontweight="bold", color=col)
            continue
        ax.bar(x, v, w * 0.92, color=col, label=lab if j == 0 else None, zorder=3)
        ax.text(x, v + 1, f"{v:.1f}", ha="center", va="bottom", fontsize=8.5, fontweight="bold", color="#1e293b")
ax.set_xticks(range(5), labels, fontweight="bold")
ax.set_ylim(0, 108)
ax.set_yticks(range(0, 101, 20), [f"{t}%" for t in range(0, 101, 20)])
ax.set_ylabel("Score (%)", fontweight="bold")
ax.grid(axis="y", color="#e2e8f0", zorder=0)
ax.spines[["top", "right"]].set_visible(False)
ax.set_title("Darwish et al. (2025) vs. Leakage-Free Models on IEEE-CIS (N = 118,108, 3.50% fraud)",
             fontsize=13, fontweight="bold", color="#0f172a")
ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.08), ncol=2, frameon=False, fontsize=9.5)
finish(fig, "fig3_model_comparison.png")

# Fig. 4: ROC and PR curves
fig, (a1, a2) = plt.subplots(1, 2, figsize=(12, 4.8))
for p, col, lab in [(p_rf, C["rf"], "Random Forest"), (p_xgb, C["xgb"], "XGBoost")]:
    fpr, tpr, _ = roc_curve(y_test, p)
    a1.plot(fpr, tpr, color=col, lw=2, label=f"{lab} (AUC = {roc_auc_score(y_test, p):.4f})")
    pr, rc, _ = precision_recall_curve(y_test, p)
    a2.plot(rc, pr, color=col, lw=2, label=f"{lab} (PR-AUC = {average_precision_score(y_test, p):.4f})")
a1.plot([0, 1], [0, 1], "--", color="#94a3b8", lw=1, label="Random classifier")
a2.axhline(y_test.mean(), ls="--", color="#94a3b8", lw=1, label=f"Fraud rate ({100 * y_test.mean():.2f}%)")
a1.set(xlabel="False positive rate", ylabel="True positive rate")
a2.set(xlabel="Recall", ylabel="Precision")
a1.set_title("(a) ROC curves", fontweight="bold")
a2.set_title("(b) Precision-recall curves", fontweight="bold")
for a in (a1, a2):
    a.legend(loc="lower right" if a is a1 else "upper right", fontsize=9)
    a.grid(color="#e2e8f0")
    a.spines[["top", "right"]].set_visible(False)
finish(fig, "fig4_roc_pr_curves.png")

# Fig. 5: confusion matrices
fig, axes = plt.subplots(1, 2, figsize=(11, 4.6))
for a, key, title, cmap in [(axes[0], "rf", "(a) Random Forest", "Greens"), (axes[1], "xgb", "(b) XGBoost", "Oranges")]:
    m = np.array([[R[key]["tn"], R[key]["fp"]], [R[key]["fn"], R[key]["tp"]]])
    a.imshow(np.log10(m), cmap=cmap)
    for (r, c), v in np.ndenumerate(m):
        a.text(c, r, f"{v:,}", ha="center", va="center", fontsize=14, fontweight="bold",
               color="white" if np.log10(v) > np.log10(m).mean() else "#0f172a")
    a.set_xticks([0, 1], ["Legitimate", "Fraud"])
    a.set_yticks([0, 1], ["Legitimate", "Fraud"])
    a.set_xlabel("Predicted (P \u2265 0.50)", fontweight="bold")
    a.set_ylabel("Actual", fontweight="bold")
    a.set_title(title, fontweight="bold")
finish(fig, "fig5_confusion_matrices.png")

# Fig. 6: global importance and a local Saabas explanation
fig, (a1, a2) = plt.subplots(1, 2, figsize=(13, 5.4))
top15 = imp.head(15)[::-1]
a1.barh(top15.index, top15.values, color=C["rf"], zorder=3)
for i, v in enumerate(top15.values):
    a1.text(v + 0.002, i, f"{v:.4f}", va="center", fontsize=8.5)
a1.set_xlabel("Gini importance", fontweight="bold")
a1.set_title("(a) Top 15 Random Forest features (leakage-free)", fontweight="bold")
ex = R["saabas_examples"]["fraud"]
top = pd.Series(ex["top"])[::-1]
a2.barh(top.index, top.values, color=["#dc2626" if v > 0 else "#2563eb" for v in top.values], zorder=3)
for i, v in enumerate(top.values):
    a2.text(v + (0.004 if v >= 0 else -0.004), i, f"{v:+.4f}", va="center", ha="left" if v >= 0 else "right", fontsize=8.5)
a2.axvline(0, color="#334155", lw=1)
a2.set_xlim(min(top.values.min(), 0) - 0.035, max(top.values.max(), 0) + 0.03)
a2.set_xlabel("Saabas contribution to P(fraud)", fontweight="bold")
a2.set_title(f"(b) A CRITICAL test fraud: bias {ex['bias']:.3f} \u2192 P = {ex['prob']:.3f}", fontweight="bold")
for a in (a1, a2):
    a.grid(axis="x", color="#e2e8f0", zorder=0)
    a.spines[["top", "right"]].set_visible(False)
finish(fig, "fig6_feature_importance_saabas.png")

# Fig. 7: tiers and alert precision
fig, (a1, a2) = plt.subplots(1, 2, figsize=(13, 5.2))
fs = [100 * R["tiers"][n]["fraud"] / fraud for n in names]
ls = [100 * R["tiers"][n]["legit"] / legit for n in names]
x = np.arange(4)
a1.bar(x - 0.18, fs, 0.34, color="#dc2626", label=f"Share of frauds (N={fraud:,})", zorder=3)
a1.bar(x + 0.18, ls, 0.34, color="#2563eb", label=f"Share of legitimate (N={legit:,})", zorder=3)
for i in range(4):
    a1.text(i - 0.18, fs[i] + 1, f"{fs[i]:.1f}%", ha="center", fontsize=9, fontweight="bold", color="#991b1b")
    a1.text(i + 0.18, ls[i] + 1, f"{ls[i]:.1f}%", ha="center", fontsize=9, fontweight="bold", color="#1e40af")
a1.set_xticks(x, ["LOW\n(<0.20)\nApprove", "MEDIUM\n(0.20-0.50)\n3DS + alert", "HIGH\n(0.50-0.80)\nMFA + AVS", "CRITICAL\n(\u22650.80)\nAuto-hold"])
a1.set_ylim(0, 100)
a1.set_ylabel("Class share (%)", fontweight="bold")
a1.set_title("(a) Classes across the four tiers (N = 118,108)", fontweight="bold")
a1.legend(frameon=False)
a2.plot(ks, [R["p_k"][k] for k in ks], "-o", color="#7c3aed", lw=2, label="Transaction alert precision $P_k$")
a2.plot(ks, [R["cp_k"][k] for k in ks], "-s", color="#0d9488", lw=2, label="Card precision $CP_k$")
for k in ks:
    a2.annotate(f"{R['p_k'][k]:.1f}", (k, R["p_k"][k]), textcoords="offset points", xytext=(0, 9), ha="center", fontsize=8.5, color="#6d28d9", bbox=dict(boxstyle="round,pad=0.1", fc="white", ec="none", alpha=0.85))
    a2.annotate(f"{R['cp_k'][k]:.1f}", (k, R["cp_k"][k]), textcoords="offset points", xytext=(-15, -14), ha="center", fontsize=8.5, color="#0f766e", bbox=dict(boxstyle="round,pad=0.1", fc="white", ec="none", alpha=0.85))
a2.set_xscale("log")
a2.set_xticks(ks, [str(k) for k in ks])
a2.set_ylim(min(R["cp_k"].values()) - 10, 105)
a2.set_xlabel("Investigator alert budget k (log scale)", fontweight="bold")
a2.set_ylabel("Precision (%)", fontweight="bold")
a2.set_title("(b) Alert precision vs. budget k", fontweight="bold")
a2.legend(loc="lower left", frameon=False)
for a in (a1, a2):
    a.grid(color="#e2e8f0", zorder=0)
    a.spines[["top", "right"]].set_visible(False)
finish(fig, "fig7_prevention_and_alerts.png")
print("figures written")
