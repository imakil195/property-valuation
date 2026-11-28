"""
Training & evaluation script for the Bengaluru AI Property Valuation Engine.

Trains:
1. Baseline AVM (locality median price/sqft * area) for benchmark comparison.
2. LightGBM P50 point model + P10/P90 quantile models for calibrated price ranges.
3. SHAP TreeExplainer for per-property feature attribution.

Saves artifacts to backend/artifacts/.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, List

import joblib
import lightgbm as lgb
import numpy as np
import pandas as pd
import shap
from sklearn.metrics import mean_absolute_percentage_error, median_absolute_error, r2_score, root_mean_squared_error
from sklearn.model_selection import train_test_split

from app.data_sources import generate_and_clean_dataset

ARTIFACTS_DIR = Path(__file__).resolve().parent.parent / "artifacts"

FEATURE_COLUMNS: List[str] = [
    "area_sqft",
    "bhk",
    "floor",
    "total_floors",
    "floor_ratio",
    "sqft_per_bhk",
    "age_years",
    "builder_tier_code",
    "facing_score",
    "parking_count",
    "rera_registered",
    "property_type_code",
    "circle_rate_psf",
    "market_base_psf",
    "metro_dist_km",
    "it_hub_dist_km",
    "cbd_dist_km",
    "social_poi_score",
    "ndvi_green_index",
    "built_up_density",
    "trend_12m_pct",
    "infra_catalyst_score",
    "livability_index",
    "tx_density",
]

FEATURE_LABELS: Dict[str, str] = {
    "area_sqft": "Built-up Area (sq.ft)",
    "bhk": "Configuration (BHK)",
    "floor": "Floor Level",
    "total_floors": "Total Floors in Tower",
    "floor_ratio": "Relative Floor Height",
    "sqft_per_bhk": "Room Spatiousness (sq.ft/BHK)",
    "age_years": "Property Age (Years)",
    "builder_tier_code": "Builder Grade / Tier",
    "facing_score": "Unit Facing / Vastu",
    "parking_count": "Covered Parking Slots",
    "rera_registered": "RERA Registration",
    "property_type_code": "Property Sub-Type",
    "circle_rate_psf": "Govt Circle Rate (IGR/Kaveri)",
    "market_base_psf": "Micro-Market Benchmark",
    "metro_dist_km": "Distance to Namma Metro",
    "it_hub_dist_km": "Proximity to IT Corridor",
    "cbd_dist_km": "Distance to City Centre (CBD)",
    "social_poi_score": "OSM Social Infra (Schools/Hospitals)",
    "ndvi_green_index": "Satellite Green Cover (NDVI)",
    "built_up_density": "Satellite Urban Density",
    "trend_12m_pct": "12M Micro-Market Trend",
    "infra_catalyst_score": "Upcoming Infra Catalyst",
    "livability_index": "Geo-Spatial Livability Index",
    "tx_density": "Comparable Transaction Density",
}


def _eval_metrics(y_true_inr: np.ndarray, y_pred_inr: np.ndarray) -> Dict[str, float]:
    mape = float(mean_absolute_percentage_error(y_true_inr, y_pred_inr) * 100.0)
    ape = np.abs(y_true_inr - y_pred_inr) / np.maximum(y_true_inr, 1.0) * 100.0
    mdape = float(np.median(ape))
    within_10 = float(np.mean(ape <= 10.0) * 100.0)
    within_15 = float(np.mean(ape <= 15.0) * 100.0)
    r2 = float(r2_score(y_true_inr, y_pred_inr))
    rmse_lakhs = float(root_mean_squared_error(y_true_inr, y_pred_inr) / 100_000.0)
    mae_lakhs = float(median_absolute_error(y_true_inr, y_pred_inr) / 100_000.0)
    return {
        "mape_pct": round(mape, 2),
        "mdape_pct": round(mdape, 2),
        "r2": round(r2, 4),
        "rmse_lakhs": round(rmse_lakhs, 2),
        "median_ae_lakhs": round(mae_lakhs, 2),
        "within_10_pct": round(within_10, 1),
        "within_15_pct": round(within_15, 1),
    }


def train_and_save() -> Dict[str, object]:
    ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
    df, cleaning_stats = generate_and_clean_dataset(n_samples=4800, seed=42)

    X = df[FEATURE_COLUMNS]
    y_psf = df["price_psf"].values
    y_inr = df["price_inr"].values

    X_train, X_test, y_psf_train, y_psf_test, idx_train, idx_test = train_test_split(
        X, y_psf, df.index.values, test_size=0.20, random_state=42
    )
    train_df = df.loc[idx_train]
    test_df = df.loc[idx_test]

    # 1. Baseline AVM: Locality median price/sqft * area
    loc_medians = train_df.groupby("locality")["price_psf"].median().to_dict()
    global_median = float(train_df["price_psf"].median())
    baseline_psf_pred = test_df["locality"].map(loc_medians).fillna(global_median).values
    baseline_inr_pred = baseline_psf_pred * test_df["area_sqft"].values
    baseline_metrics = _eval_metrics(test_df["price_inr"].values, baseline_inr_pred)

    # 2. LightGBM P50 (Point Estimate)
    model_p50 = lgb.LGBMRegressor(
        objective="regression",
        n_estimators=360,
        learning_rate=0.045,
        num_leaves=31,
        subsample_for_bin=50000,
        colsample_bytree=0.85,
        subsample=0.85,
        random_state=42,
        verbose=-1,
    )
    model_p50.fit(X_train, y_psf_train)

    # 3. LightGBM Quantile Models (P10, P90)
    model_p10 = lgb.LGBMRegressor(
        objective="quantile",
        alpha=0.10,
        n_estimators=300,
        learning_rate=0.045,
        num_leaves=31,
        random_state=42,
        verbose=-1,
    )
    model_p10.fit(X_train, y_psf_train)

    model_p90 = lgb.LGBMRegressor(
        objective="quantile",
        alpha=0.90,
        n_estimators=300,
        learning_rate=0.045,
        num_leaves=31,
        random_state=42,
        verbose=-1,
    )
    model_p90.fit(X_train, y_psf_train)

    # Evaluate LightGBM P50 on test set
    lgb_psf_pred = model_p50.predict(X_test)
    lgb_inr_pred = lgb_psf_pred * test_df["area_sqft"].values
    lgb_metrics = _eval_metrics(test_df["price_inr"].values, lgb_inr_pred)

    # Quantile coverage check
    p10_inr = model_p10.predict(X_test) * test_df["area_sqft"].values
    p90_inr = model_p90.predict(X_test) * test_df["area_sqft"].values
    interval_coverage = float(
        np.mean((test_df["price_inr"].values >= p10_inr) & (test_df["price_inr"].values <= p90_inr)) * 100.0
    )

    # 4. SHAP TreeExplainer
    explainer = shap.TreeExplainer(model_p50)

    # Global feature importance (normalized %)
    raw_imp = model_p50.feature_importances_.astype(float)
    total_imp = max(raw_imp.sum(), 1.0)
    top_features = sorted(
        [
            {
                "feature": col,
                "label": FEATURE_LABELS.get(col, col),
                "importance_pct": round(float(imp / total_imp * 100.0), 2),
            }
            for col, imp in zip(FEATURE_COLUMNS, raw_imp)
        ],
        key=lambda x: x["importance_pct"],
        reverse=True,
    )[:10]

    mape_improvement = round(
        (baseline_metrics["mape_pct"] - lgb_metrics["mape_pct"]) / max(baseline_metrics["mape_pct"], 0.1) * 100.0,
        1,
    )

    metrics_payload = {
        "dataset": cleaning_stats,
        "train_samples": int(len(X_train)),
        "test_samples": int(len(X_test)),
        "baseline_avm": baseline_metrics,
        "lightgbm_avm": lgb_metrics,
        "mape_reduction_pct": mape_improvement,
        "p10_p90_coverage_pct": round(interval_coverage, 1),
        "top_features": top_features,
    }

    bundle = {
        "model_p50": model_p50,
        "model_p10": model_p10,
        "model_p90": model_p90,
        "explainer": explainer,
        "feature_columns": FEATURE_COLUMNS,
        "feature_labels": FEATURE_LABELS,
    }
    joblib.dump(bundle, ARTIFACTS_DIR / "valuation_bundle.joblib")
    (ARTIFACTS_DIR / "metrics.json").write_text(json.dumps(metrics_payload, indent=2))
    return metrics_payload


if __name__ == "__main__":
    result = train_and_save()
    print(json.dumps(result, indent=2))
