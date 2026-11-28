"""
FastAPI service for the AI-Powered Digital Property Valuation Engine.
"""

from __future__ import annotations

import csv
import io
import json
import time
from pathlib import Path
from typing import Any, Dict, List

import joblib
import numpy as np
import pandas as pd
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware

from app.data_sources import BENGALURU_LOCALITIES, BUILDER_TIER_MAP, FACING_MAP, PROPERTY_TYPE_MAP, build_feature_row
from app.lending import evaluate_lending_decision
from app.schemas import BatchValuationResponse, ValuationRequest, ValuationResponse
from app.train import ARTIFACTS_DIR, train_and_save

app = FastAPI(
    title="Property Valuation Engine API",
    description="AI/ML property valuation & risk-based lending decision API for India (Phase 1: Bengaluru).",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

_BUNDLE: Dict[str, Any] | None = None
_METRICS: Dict[str, Any] | None = None


def _ensure_artifacts() -> None:
    global _BUNDLE, _METRICS
    bundle_path = ARTIFACTS_DIR / "valuation_bundle.joblib"
    metrics_path = ARTIFACTS_DIR / "metrics.json"
    if not bundle_path.exists() or not metrics_path.exists():
        _METRICS = train_and_save()
    _BUNDLE = joblib.load(bundle_path)
    _METRICS = json.loads(metrics_path.read_text())


@app.on_event("startup")
def startup_event() -> None:
    _ensure_artifacts()


def _predict_single(req: ValuationRequest) -> ValuationResponse:
    if _BUNDLE is None:
        _ensure_artifacts()
    assert _BUNDLE is not None

    t0 = time.perf_counter()
    if req.locality not in BENGALURU_LOCALITIES:
        raise HTTPException(status_code=400, detail=f"Unsupported locality '{req.locality}'.")

    prof = BENGALURU_LOCALITIES[req.locality]
    feats = build_feature_row(
        locality_name=req.locality,
        area_sqft=req.area_sqft,
        bhk=req.bhk,
        floor=min(req.floor, req.total_floors),
        total_floors=req.total_floors,
        age_years=req.age_years,
        builder_tier=req.builder_tier,
        facing=req.facing,
        parking_count=req.parking_count,
        rera_registered=req.rera_registered,
        property_type=req.property_type,
        metro_dist_override_km=req.metro_dist_km,
    )

    feature_cols: List[str] = _BUNDLE["feature_columns"]
    feature_labels: Dict[str, str] = _BUNDLE["feature_labels"]
    X_row = pd.DataFrame([[feats[c] for c in feature_cols]], columns=feature_cols)

    p50_psf = float(_BUNDLE["model_p50"].predict(X_row)[0])
    p10_psf = float(_BUNDLE["model_p10"].predict(X_row)[0])
    p90_psf = float(_BUNDLE["model_p90"].predict(X_row)[0])

    # Enforce monotonic quantiles
    low_psf = min(p10_psf, p50_psf * 0.96)
    high_psf = max(p90_psf, p50_psf * 1.04)

    est_inr = round(p50_psf * req.area_sqft, -3)
    low_inr = round(low_psf * req.area_sqft, -3)
    high_inr = round(high_psf * req.area_sqft, -3)

    # SHAP explainability (TreeExplainer on psf -> scale by area_sqft to get INR impact)
    shap_vals = _BUNDLE["explainer"].shap_values(X_row)
    if isinstance(shap_vals, list):
        shap_vals = shap_vals[0]
    shap_arr = np.asarray(shap_vals).reshape(-1)

    drivers = []
    for col, sv in zip(feature_cols, shap_arr):
        impact_inr = float(sv * req.area_sqft)
        if abs(impact_inr) < 15_000:
            continue
        drivers.append(
            {
                "feature": col,
                "label": feature_labels.get(col, col),
                "value": round(float(feats[col]), 2),
                "impact_inr": round(impact_inr, -3),
                "impact_pct": round(impact_inr / max(est_inr, 1.0) * 100.0, 2),
                "direction": "positive" if impact_inr >= 0 else "negative",
            }
        )
    drivers.sort(key=lambda d: abs(d["impact_inr"]), reverse=True)
    top_drivers = drivers[:6]

    circle_total_inr = round(prof.circle_rate_psf * req.area_sqft, -3)
    lending = evaluate_lending_decision(
        estimated_price_inr=est_inr,
        low_price_inr=low_inr,
        high_price_inr=high_inr,
        circle_rate_total_inr=circle_total_inr,
        tx_density=prof.tx_density,
        age_years=req.age_years,
        rera_registered=req.rera_registered,
        requested_loan_inr=req.requested_loan_inr,
    )

    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    return ValuationResponse(
        locality=req.locality,
        property_type=req.property_type,
        area_sqft=req.area_sqft,
        estimated_price_inr=est_inr,
        low_price_inr=low_inr,
        high_price_inr=high_inr,
        estimated_psf=round(p50_psf, 0),
        top_drivers=top_drivers,
        lending_decision=lending,
        benchmarks={
            "zone": prof.zone,
            "circle_rate_psf": prof.circle_rate_psf,
            "circle_rate_total_inr": circle_total_inr,
            "estimated_psf": round(p50_psf, 0),
            "circle_rate_premium_pct": round((p50_psf / prof.circle_rate_psf - 1.0) * 100.0, 1),
            "market_base_psf": prof.market_base_psf,
            "metro_dist_km": round(feats["metro_dist_km"], 2),
            "it_hub_dist_km": prof.it_hub_dist_km,
            "cbd_dist_km": round(feats["cbd_dist_km"], 2),
            "ndvi_green_index": prof.ndvi_green_index,
            "social_poi_score": prof.social_poi_score,
            "trend_12m_pct": prof.trend_12m_pct,
            "infra_catalyst_score": prof.infra_catalyst_score,
            "tx_density": prof.tx_density,
        },
        inference_ms=elapsed_ms,
    )


@app.get("/api/v1/health")
def health() -> Dict[str, str]:
    return {"status": "ok", "scope": "Bengaluru Residential (Phase 1)"}


@app.get("/api/v1/localities")
def list_localities() -> Dict[str, Any]:
    return {
        "localities": [
            {
                "name": p.name,
                "zone": p.zone,
                "circle_rate_psf": p.circle_rate_psf,
                "market_base_psf": p.market_base_psf,
                "metro_dist_km": p.metro_dist_km,
                "trend_12m_pct": p.trend_12m_pct,
            }
            for p in BENGALURU_LOCALITIES.values()
        ],
        "builder_tiers": list(BUILDER_TIER_MAP.keys()),
        "facings": list(FACING_MAP.keys()),
        "property_types": list(PROPERTY_TYPE_MAP.keys()),
    }


@app.get("/api/v1/model-metrics")
def model_metrics() -> Dict[str, Any]:
    if _METRICS is None:
        _ensure_artifacts()
    assert _METRICS is not None
    return _METRICS


@app.post("/api/v1/valuate", response_model=ValuationResponse)
def valuate_property(req: ValuationRequest) -> ValuationResponse:
    return _predict_single(req)


@app.post("/api/v1/valuate/batch", response_model=BatchValuationResponse)
def valuate_batch(items: List[ValuationRequest]) -> BatchValuationResponse:
    results = [_predict_single(item) for item in items]
    return _summarize_batch(results)


@app.post("/api/v1/valuate/csv", response_model=BatchValuationResponse)
async def valuate_csv(file: UploadFile = File(...)) -> BatchValuationResponse:
    raw = await file.read()
    text = raw.decode("utf-8-sig")
    reader = csv.DictReader(io.StringIO(text))
    results: List[ValuationResponse] = []
    for row in reader:
        req = ValuationRequest(
            locality=row["locality"].strip(),
            property_type=row.get("property_type", "Apartment").strip() or "Apartment",
            area_sqft=float(row["area_sqft"]),
            bhk=int(row["bhk"]),
            floor=int(row.get("floor", 2) or 2),
            total_floors=int(row.get("total_floors", 10) or 10),
            age_years=float(row.get("age_years", 3) or 3),
            builder_tier=row.get("builder_tier", "Tier 2 (Mid-Market)").strip() or "Tier 2 (Mid-Market)",
            facing=row.get("facing", "East").strip() or "East",
            parking_count=int(row.get("parking_count", 1) or 1),
            rera_registered=str(row.get("rera_registered", "true")).strip().lower() in ("true", "1", "yes"),
            requested_loan_inr=float(row["requested_loan_inr"]) if row.get("requested_loan_inr") else None,
        )
        results.append(_predict_single(req))
    return _summarize_batch(results)


def _summarize_batch(results: List[ValuationResponse]) -> BatchValuationResponse:
    total_val = sum(r.estimated_price_inr for r in results)
    auto = sum(1 for r in results if r.lending_decision.physical_valuation == "NOT_REQUIRED")
    hybrid = sum(1 for r in results if r.lending_decision.physical_valuation == "HYBRID_REVIEW")
    phys = sum(1 for r in results if r.lending_decision.physical_valuation == "REQUIRED")
    return BatchValuationResponse(
        count=len(results),
        total_portfolio_value_inr=total_val,
        auto_approved_count=auto,
        hybrid_review_count=hybrid,
        physical_required_count=phys,
        results=results,
    )
