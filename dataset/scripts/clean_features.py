"""Leakage-free versions of the six engineered aggregate columns.

The downloaded IEEE-CIS feature export computes card/e-mail aggregates over the
whole dataset; its two fraud-rate columns are the mean label of every row of a
card or e-mail domain, test rows and the row's own label included. This module
rebuilds them the way notebooks/01_baseline_reproduction.ipynb does:

* stratified 80/20 split first (random_state=42, the split used everywhere);
* fraud rates by smoothed target encoding (m = 10, prior = training fraud rate),
  5-fold out-of-fold for training rows, training statistics for test rows;
* counts, average amount and the amount ratio from training rows only.

Categorical columns stay as raw strings; the ML service encodes them.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.model_selection import StratifiedKFold, train_test_split

SEED = 42
TARGET = "is_fraud"
DERIVED = ["card1_txn_count", "card1_avg_amt", "card1_historical_fraud_rate",
           "email_txn_count", "email_historical_fraud_rate", "amt_vs_card_avg_ratio"]


def split_indices(y: pd.Series) -> tuple[np.ndarray, np.ndarray]:
    return train_test_split(np.arange(len(y)), test_size=0.20, random_state=SEED, stratify=y)


def rebuild_aggregates(raw: pd.DataFrame) -> tuple[pd.DataFrame, np.ndarray, np.ndarray]:
    """Return a copy of ``raw`` with the derived columns recomputed, plus train/test row positions."""
    y = raw[TARGET].astype(int)
    idx_train, idx_test = split_indices(y)
    out = raw.copy()
    tr = raw.iloc[idx_train]
    y_tr = y.iloc[idx_train].to_numpy()
    prior = y_tr.mean()
    mail = raw["purchaser_email_domain"].astype(str)

    def rate(keys_fit: pd.Series, y_fit: np.ndarray, keys_apply: pd.Series, m: int = 10) -> np.ndarray:
        g = pd.DataFrame({"k": keys_fit.to_numpy(), "y": y_fit}).groupby("k")["y"].agg(["sum", "count"])
        s = keys_apply.map(g["sum"]).fillna(0).to_numpy()
        n = keys_apply.map(g["count"]).fillna(0).to_numpy()
        return (s + m * prior) / (n + m)

    def oof(keys: pd.Series) -> np.ndarray:
        res = np.zeros(len(keys))
        for fit, app in StratifiedKFold(5, shuffle=True, random_state=SEED).split(keys, y_tr):
            res[app] = rate(keys.iloc[fit], y_tr[fit], keys.iloc[app])
        return res

    col = out.columns.get_loc
    for name, keys in [("card1_historical_fraud_rate", raw["card1"]), ("email_historical_fraud_rate", mail)]:
        k_tr = keys.iloc[idx_train]
        out.iloc[idx_train, col(name)] = oof(k_tr)
        out.iloc[idx_test, col(name)] = rate(k_tr, y_tr, keys.iloc[idx_test])

    amt_mean = tr["transaction_amt"].mean()
    out["card1_txn_count"] = raw["card1"].map(tr.groupby("card1").size()).fillna(0).to_numpy()
    out["card1_avg_amt"] = raw["card1"].map(tr.groupby("card1")["transaction_amt"].mean()).fillna(amt_mean).to_numpy()
    out["email_txn_count"] = mail.map(mail.iloc[idx_train].value_counts()).fillna(0).to_numpy()
    out["amt_vs_card_avg_ratio"] = out["transaction_amt"] / out["card1_avg_amt"].replace(0, amt_mean)
    return out, idx_train, idx_test
