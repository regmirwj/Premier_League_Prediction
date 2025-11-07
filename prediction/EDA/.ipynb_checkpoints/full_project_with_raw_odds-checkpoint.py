"""
full_project_with_raw_odds.py

This is a single-file version of your workflow with the ONLY change you asked for:
- we KEEP the raw bookmaker odds (B365H ... BSA)
- we ADD them to the features
- we TRAIN on base features + raw odds
- we PREDICT with base features + raw odds
- at prediction time you can supply SOME odds, not all; missing ones are filled with 0

Drop this next to your `match_result_data/` folder and run:

    python full_project_with_raw_odds.py

You can then copy parts of it back into your notebook if you want.
"""

import pandas as pd
import numpy as np
from pathlib import Path
from glob import glob

from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report
import joblib

# -------------------------------------------------
# 1. LOAD ALL MATCH CSVs AND KEEP ALL COLUMNS
# -------------------------------------------------
MATCH_CSV_GLOB = "match_result_data/*.csv"

csv_paths = sorted(glob(MATCH_CSV_GLOB))
if not csv_paths:
    raise FileNotFoundError(f"No CSVs found at {MATCH_CSV_GLOB}")

frames = []
for p in csv_paths:
    df = pd.read_csv(p)
    # trim spaces from column names so "B365H " -> "B365H"
    df.columns = [c.strip() for c in df.columns]
    frames.append(df)

dataset = (
    pd.concat(frames, ignore_index=True)
      .dropna(subset=["Date","HomeTeam","AwayTeam"])
      .reset_index(drop=True)
)

# add Season like in your code
dataset["Date"] = pd.to_datetime(dataset["Date"], errors="coerce")
years = dataset["Date"].dt.year
months = dataset["Date"].dt.month
start_year = np.where(months >= 7, years, years - 1)
dataset["Season"] = start_year.astype(str) + "-" + (start_year + 1).astype(str)

print(f"Loaded dataset shape: {dataset.shape}")

# -------------------------------------------------
# 2. DEFINE BASE FEATURES (your 99-ish) + RAW ODDS
# -------------------------------------------------
base_feature_cols = [
    'home_form_pts_avg_w5', 'home_gf_avg_w5', 'home_gf_sum_w5', 'home_ga_avg_w5', 'home_ga_sum_w5',
    'home_shots_avg_w5', 'home_shots_sum_w5', 'home_sot_avg_w5', 'home_sot_sum_w5',
    'home_fouls_avg_w5', 'home_fouls_sum_w5', 'home_corners_avg_w5', 'home_corners_sum_w5',
    'home_yel_avg_w5', 'home_yel_sum_w5', 'home_red_avg_w5', 'home_red_sum_w5',
    'home_std_pts_avg', 'home_std_gf_avg', 'home_std_ga_avg', 'home_std_shots_avg',
    'home_std_sot_avg', 'home_std_fouls_avg', 'home_std_corners_avg', 'home_std_yel_avg',
    'home_std_red_avg', 'away_form_pts_avg_w5', 'away_gf_avg_w5', 'away_gf_sum_w5',
    'away_ga_avg_w5', 'away_ga_sum_w5', 'away_shots_avg_w5', 'away_shots_sum_w5',
    'away_sot_avg_w5', 'away_sot_sum_w5', 'away_fouls_avg_w5', 'away_fouls_sum_w5',
    'away_corners_avg_w5', 'away_corners_sum_w5', 'away_yel_avg_w5', 'away_yel_sum_w5',
    'away_red_avg_w5', 'away_red_sum_w5', 'away_std_pts_avg', 'away_std_gf_avg',
    'away_std_ga_avg', 'away_std_shots_avg', 'away_std_sot_avg', 'away_std_fouls_avg',
    'away_std_corners_avg', 'away_std_yel_avg', 'away_std_red_avg', 'h2h_pts_avg_last5',
    'home_days_rest', 'home_matches_14d', 'away_days_rest', 'away_matches_14d',
    'home_lineup_starters_count', 'home_lineup_bench_count', 'home_lineup_avg_age',
    'home_lineup_formation_len', 'home_lineup_formation_sum', 'home_lineup_formation_d1',
    'home_lineup_formation_d2', 'home_lineup_formation_d3', 'home_lineup_formation_d4',
    'away_lineup_starters_count', 'away_lineup_bench_count', 'away_lineup_avg_age',
    'away_lineup_formation_len', 'away_lineup_formation_sum', 'away_lineup_formation_d1',
    'away_lineup_formation_d2', 'away_lineup_formation_d3', 'away_lineup_formation_d4',
    'home_lineup_returning_starters_count', 'home_lineup_new_starters_count',
    'home_lineup_new_starters_share', 'home_lineup_xi_overlap_vs_last_match',
    'away_lineup_returning_starters_count', 'away_lineup_new_starters_count',
    'away_lineup_new_starters_share', 'away_lineup_xi_overlap_vs_last_match',
    'home_lineup_recent_g_per90_mean', 'home_lineup_recent_a_per90_mean',
    'home_lineup_recent_ga_per90_wavg', 'home_lineup_recent_minutes_avg',
    'home_lineup_used_crossclub_fallback', 'home_lineup_cross_league_recent',
    'home_lineup_days_since_join_avg', 'away_lineup_recent_g_per90_mean',
    'away_lineup_recent_a_per90_mean', 'away_lineup_recent_ga_per90_wavg',
    'away_lineup_recent_minutes_avg', 'away_lineup_used_crossclub_fallback',
    'away_lineup_cross_league_recent', 'away_lineup_days_since_join_avg',
    'home_lineup_formation_d5', 'away_lineup_formation_d5'
]

raw_odds_cols = [
    "B365H","B365D","B365A",
    "BWH","BWD","BWA",
    "GBH","GBD","GBA",
    "IWH","IWD","IWA",
    "LBH","LBD","LBA",
    "SBH","SBD","SBA",
    "WHH","WHD","WHA",
    "SJH","SJD","SJA",
    "VCH","VCD","VCA",
    "BSH","BSD","BSA",
]

# only use odds that actually exist
present_odds = [c for c in raw_odds_cols if c in dataset.columns]

feature_cols = list(base_feature_cols) + [c for c in present_odds if c not in base_feature_cols]

print(f"Base feature count: {len(base_feature_cols)}")
print(f"Raw odds present: {present_odds}")
print(f"TOTAL features used: {len(feature_cols)}")

# make sure all feature cols exist in dataset
for c in feature_cols:
    if c not in dataset.columns:
        dataset[c] = np.nan

# -------------------------------------------------
# 3. BUILD TRAINING DATAFRAME
# -------------------------------------------------
TARGET_COL = "FTR"   # change if your target is named differently

train_df = dataset.dropna(subset=[TARGET_COL]).copy()

# coerce to numeric + fill
for c in feature_cols:
    train_df[c] = pd.to_numeric(train_df[c], errors="coerce").fillna(0.0)

X = train_df[feature_cols]
y = train_df[TARGET_COL]

X_train, X_val, y_train, y_val = train_test_split(
    X, y, test_size=0.2, random_state=42, stratify=y
)

# -------------------------------------------------
# 4. TRAIN MODEL (you can swap this with RF/XGB)
# -------------------------------------------------
model = Pipeline([
    ("scaler", StandardScaler(with_mean=False)),
    ("clf", LogisticRegression(max_iter=300))
])
model.fit(X_train, y_train)

y_pred = model.predict(X_val)
print("\n=== Validation report ===")
print(classification_report(y_val, y_pred))

# save
joblib.dump(model, "model_with_raw_odds.joblib")
joblib.dump(feature_cols, "feature_cols_with_raw_odds.joblib")
print("Saved model_with_raw_odds.joblib and feature_cols_with_raw_odds.joblib")

# -------------------------------------------------
# 5. PREDICTION THAT ACCEPTS PARTIAL ODDS
# -------------------------------------------------
def predict_upcoming(fixtures_df: pd.DataFrame,
                     model,
                     feature_cols: list) -> pd.DataFrame:
    df = fixtures_df.copy()
    # ensure all features exist; fill missing odds with 0
    for c in feature_cols:
        if c not in df.columns:
            df[c] = 0.0
    # numeric
    for c in feature_cols:
        df[c] = pd.to_numeric(df[c], errors="coerce").fillna(0.0)
    X_new = df[feature_cols]
    probs = model.predict_proba(X_new)
    classes = model.classes_
    for i, cl in enumerate(classes):
        df[f"pred_{cl}"] = probs[:, i]
    df["pred_label"] = df[[f"pred_{cl}" for cl in classes]].idxmax(axis=1).str.replace("pred_","")
    return df

# demo usage
demo = pd.DataFrame([
    {
        "Date":"2025-11-10",
        "HomeTeam":"Manchester City",
        "AwayTeam":"Liverpool",
        # you can give SOME odds, not all:
        "B365H":1.95,
        "B365D":3.80,
        "WHH":2.00,
    }
])

demo_preds = predict_upcoming(demo, model, feature_cols)
print("\n--- Demo prediction ---")
print(demo_preds[["Date","HomeTeam","AwayTeam","pred_label"] + [c for c in demo_preds.columns if c.startswith("pred_")]])
