from __future__ import annotations

from typing import Dict, List, Optional

from pydantic import BaseModel, Field


class ValuationRequest(BaseModel):
    locality: str = Field(..., description="Bengaluru micro-market name")
    property_type: str = Field("Apartment", description="Apartment | Gated Villa Apartment | Penthouse")
    area_sqft: float = Field(..., ge=300, le=15000, description="Built-up area in sq.ft")
    bhk: int = Field(..., ge=1, le=6)
    floor: int = Field(2, ge=0, le=60)
    total_floors: int = Field(10, ge=1, le=60)
    age_years: float = Field(3.0, ge=0, le=50)
    builder_tier: str = Field("Tier 2 (Mid-Market)", description="Tier 1 (Grade A) | Tier 2 (Mid-Market) | Tier 3 (Standalone)")
    facing: str = Field("East", description="East | North | North-East | West | South | South-West")
    parking_count: int = Field(1, ge=0, le=5)
    rera_registered: bool = True
    metro_dist_km: Optional[float] = Field(None, ge=0.05, le=20.0)
    requested_loan_inr: Optional[float] = Field(None, ge=0)


class FeatureDriver(BaseModel):
    feature: str
    label: str
    value: float
    impact_inr: float
    impact_pct: float
    direction: str  # "positive" | "negative"


class LendingDecision(BaseModel):
    confidence_score: float
    confidence_tier: str
    confidence_breakdown: Dict[str, float]
    recommended_ltv_pct: float
    safe_loan_amount_inr: float
    requested_ltv_pct: Optional[float]
    risk_grade: str
    physical_valuation: str  # NOT_REQUIRED | HYBRID_REVIEW | REQUIRED
    decision_reasons: List[str]


class GeoBenchmarks(BaseModel):
    zone: str
    circle_rate_psf: float
    circle_rate_total_inr: float
    estimated_psf: float
    circle_rate_premium_pct: float
    market_base_psf: float
    metro_dist_km: float
    it_hub_dist_km: float
    cbd_dist_km: float
    ndvi_green_index: float
    social_poi_score: float
    trend_12m_pct: float
    infra_catalyst_score: float
    tx_density: int


class ValuationResponse(BaseModel):
    locality: str
    property_type: str
    area_sqft: float
    estimated_price_inr: float
    low_price_inr: float
    high_price_inr: float
    estimated_psf: float
    top_drivers: List[FeatureDriver]
    lending_decision: LendingDecision
    benchmarks: GeoBenchmarks
    inference_ms: float


class BatchValuationResponse(BaseModel):
    count: int
    total_portfolio_value_inr: float
    auto_approved_count: int
    hybrid_review_count: int
    physical_required_count: int
    results: List[ValuationResponse]
