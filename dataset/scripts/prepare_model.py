import time
import os
import joblib
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    roc_auc_score,
    confusion_matrix
)

print("Starting model training & bundle creation...")
start_time = time.time()

# 1-3. Leakage-free features (same pipeline as notebooks/01_baseline_reproduction.ipynb):
# split first, then compute every derived statistic from the training rows only.
from sklearn.model_selection import StratifiedKFold

print("Loading the raw dataset...")
raw = pd.read_csv("dataset/raw/IEEE_CIS_Fraud_Detection_Complete.csv", low_memory=False)
total_rows = len(raw)
y_all = raw["is_fraud"].astype(int)
idx_train, idx_test = train_test_split(np.arange(total_rows), test_size=0.20, random_state=42, stratify=y_all)
tr, te = raw.iloc[idx_train].copy(), raw.iloc[idx_test].copy()
y_train = y_all.iloc[idx_train].reset_index(drop=True)
y_test = y_all.iloc[idx_test].reset_index(drop=True)
prior = y_train.mean()
for d in (tr, te):
    d["mail_key"] = d["purchaser_email_domain"].astype(str)


def rate(keys_fit, y_fit, keys_apply, m=10):
    g = pd.DataFrame({"k": keys_fit.to_numpy(), "y": y_fit}).groupby("k")["y"].agg(["sum", "count"])
    s_ = keys_apply.map(g["sum"]).fillna(0).to_numpy()
    n_ = keys_apply.map(g["count"]).fillna(0).to_numpy()
    return (s_ + m * prior) / (n_ + m)


def oof_rate(keys, yv):
    out = np.zeros(len(keys))
    for f_idx, a_idx in StratifiedKFold(5, shuffle=True, random_state=42).split(keys, yv):
        out[a_idx] = rate(keys.iloc[f_idx], yv[f_idx], keys.iloc[a_idx])
    return out


ytr = y_train.to_numpy()
tr["card1_historical_fraud_rate"] = oof_rate(tr["card1"], ytr)
te["card1_historical_fraud_rate"] = rate(tr["card1"], ytr, te["card1"])
tr["email_historical_fraud_rate"] = oof_rate(tr["mail_key"], ytr)
te["email_historical_fraud_rate"] = rate(tr["mail_key"], ytr, te["mail_key"])
card_n = tr.groupby("card1").size()
card_amt = tr.groupby("card1")["transaction_amt"].mean()
mail_n = tr.groupby("mail_key").size()
amt_mean = tr["transaction_amt"].mean()
for d in (tr, te):
    d["card1_txn_count"] = d["card1"].map(card_n).fillna(0).to_numpy()
    d["card1_avg_amt"] = d["card1"].map(card_amt).fillna(amt_mean).to_numpy()
    d["email_txn_count"] = d["mail_key"].map(mail_n).fillna(0).to_numpy()
    d["amt_vs_card_avg_ratio"] = d["transaction_amt"] / d["card1_avg_amt"].replace(0, amt_mean)

categorical_columns = [
    "product_cd",
    "card4",
    "card6",
    "purchaser_email_domain",
    "recipient_email_domain",
    "device_type"
]

# Frequency mappings from the TRAINING rows only (unseen values map to 0 in the service).
frequency_mappings = {}
category_allowed_values = {}
for col in categorical_columns:
    val_counts = tr[col].value_counts(dropna=False).to_dict()
    str_counts = {}
    for k, v in val_counts.items():
        if pd.isna(k) or k is None:
            str_counts["missing"] = int(v)
            str_counts["None"] = int(v)
            str_counts[""] = int(v)
        else:
            str_counts[str(k).strip()] = int(v)
            str_counts[str(k).strip().lower()] = int(v)
    frequency_mappings[col] = str_counts
    category_allowed_values[col] = sorted(str(x) for x in raw[col].dropna().unique().tolist())
    freq = tr[col].astype(str).value_counts()
    for d in (tr, te):
        d[col] = d[col].astype(str).map(freq).fillna(0).to_numpy()

feature_names = [c for c in pd.read_csv("dataset/raw/IEEE_CIS_Fraud_Detection_Cleaned_Preprocessed.csv", nrows=1).columns
                 if c != "is_fraud"]
X_train = tr[feature_names].astype(float).replace([np.inf, -np.inf], np.nan)
X_test = te[feature_names].astype(float).replace([np.inf, -np.inf], np.nan)
feature_medians = {k: float(v) for k, v in X_train.median().to_dict().items()}
X_train = X_train.fillna(feature_medians).reset_index(drop=True)
X_test = X_test.fillna(feature_medians).reset_index(drop=True)
feature_stats = {col: {"min": float(X_train[col].min()), "max": float(X_train[col].max()),
                       "mean": float(X_train[col].mean()), "median": feature_medians[col]} for col in feature_names}
del raw, tr, te
print(f"X_train shape: {X_train.shape}, X_test shape: {X_test.shape}")

# 4. Train Random Forest model (same as notebook Cell 32)
print("Training RandomForestClassifier(n_estimators=100, max_depth=15, min_samples_split=10, min_samples_leaf=2, class_weight='balanced', random_state=42, n_jobs=-1)...")
t0 = time.time()
rf_model = RandomForestClassifier(
    n_estimators=100,
    max_depth=15,
    min_samples_split=10,
    min_samples_leaf=2,
    class_weight="balanced",
    random_state=42,
    n_jobs=-1
)
rf_model.fit(X_train, y_train)
t1 = time.time()
print(f"Model trained in {t1 - t0:.2f} seconds!")

# 5. Evaluate on Test Set
print("Evaluating on test set...")
rf_pred = rf_model.predict(X_test)
rf_prob = rf_model.predict_proba(X_test)[:, 1]

acc = accuracy_score(y_test, rf_pred)
prec = precision_score(y_test, rf_pred)
rec = recall_score(y_test, rf_pred)
f1 = f1_score(y_test, rf_pred)
auc = roc_auc_score(y_test, rf_prob)
cm = confusion_matrix(y_test, rf_pred)

print("="*40)
print("TRAINED MODEL EVALUATION:")
print(f"Accuracy : {acc * 100:.2f}% (Notebook 1: 94.93%)")
print(f"Precision: {prec * 100:.2f}% (Notebook 1: 38.86%)")
print(f"Recall   : {rec * 100:.2f}% (Notebook 1: 78.22%)")
print(f"F1 Score : {f1 * 100:.2f}% (Notebook 1: 51.93%)")
print(f"ROC-AUC  : {auc * 100:.2f}% (Notebook 1: 95.05%)")
print(f"Confusion Matrix:\n{cm}")
print("="*40)

# 6. Extract Feature Importances
importances = dict(zip(feature_names, rf_model.feature_importances_))
sorted_importances = sorted(importances.items(), key=lambda x: x[1], reverse=True)
print("Top 10 features by importance:")
for feat, imp in sorted_importances[:10]:
    print(f"  {feat}: {imp:.4f}")

# 7. Create ml-service/models directory and assemble model bundle
os.makedirs("ml-service/models", exist_ok=True)

model_bundle = {
    "model": rf_model,
    "feature_names": feature_names,
    "categorical_columns": categorical_columns,
    "category_allowed_values": category_allowed_values,
    "frequency_mappings": frequency_mappings,
    "feature_medians": feature_medians,
    "feature_stats": feature_stats,
    "feature_importances": importances,
    "metadata": {
        "model_name": "IEEE-CIS Fraud Detection Random Forest Classifier",
        "algorithm": "RandomForestClassifier",
        "hyperparameters": {
            "n_estimators": 100,
            "max_depth": 15,
            "min_samples_split": 10,
            "min_samples_leaf": 2,
            "class_weight": "balanced",
            "random_state": 42
        },
        "target_mapping": {
            0: "AUTHENTIC",
            1: "FRAUD"
        },
        "train_rows": int(X_train.shape[0]),
        "test_rows": int(X_test.shape[0]),
        "total_rows": int(total_rows),
        "preprocessing": "leakage-free: split first, all statistics from training rows only",
        "num_features": len(feature_names),
        "test_metrics": {
            "accuracy": float(acc),
            "precision": float(prec),
            "recall": float(rec),
            "f1_score": float(f1),
            "roc_auc": float(auc)
        }
    }
}

bundle_path = "ml-service/models/model_bundle.joblib"
print(f"Saving model bundle to {bundle_path}...")
joblib.dump(model_bundle, bundle_path, compress=3)
bundle_size_mb = os.path.getsize(bundle_path) / (1024 * 1024)
print(f"Saved model bundle: {bundle_size_mb:.2f} MB")

print(f"All done in {time.time() - start_time:.2f}s!")
