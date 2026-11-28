export interface FeatureDriver {
  feature: string;
  label: string;
  value: number;
  impact_inr: number;
  impact_pct: number;
  direction: "positive" | "negative";
}

export interface LendingDecision {
  confidence_score: number;
  confidence_tier: string;
  confidence_breakdown: Record<string, number>;
  recommended_ltv_pct: number;
  safe_loan_amount_inr: number;
  requested_ltv_pct: number | null;
  risk_grade: string;
  physical_valuation: "NOT_REQUIRED" | "HYBRID_REVIEW" | "REQUIRED";
  decision_reasons: string[];
}

export interface GeoBenchmarks {
  zone: string;
  circle_rate_psf: number;
  circle_rate_total_inr: number;
  estimated_psf: number;
  circle_rate_premium_pct: number;
  market_base_psf: number;
  metro_dist_km: number;
  it_hub_dist_km: number;
  cbd_dist_km: number;
  ndvi_green_index: number;
  social_poi_score: number;
  trend_12m_pct: number;
  infra_catalyst_score: number;
  tx_density: number;
}

export interface ValuationResponse {
  locality: string;
  property_type: string;
  area_sqft: number;
  estimated_price_inr: number;
  low_price_inr: number;
  high_price_inr: number;
  estimated_psf: number;
  top_drivers: FeatureDriver[];
  lending_decision: LendingDecision;
  benchmarks: GeoBenchmarks;
  inference_ms: number;
}

export interface BatchValuationResponse {
  count: number;
  total_portfolio_value_inr: number;
  auto_approved_count: number;
  hybrid_review_count: number;
  physical_required_count: number;
  results: ValuationResponse[];
}

export interface ModelMetrics {
  dataset: {
    raw_records: number;
    duplicates_removed: number;
    outliers_removed: number;
    clean_records: number;
  };
  train_samples: number;
  test_samples: number;
  baseline_avm: {
    mape_pct: number;
    mdape_pct: number;
    r2: number;
    rmse_lakhs: number;
    within_10_pct: number;
    within_15_pct: number;
  };
  lightgbm_avm: {
    mape_pct: number;
    mdape_pct: number;
    r2: number;
    rmse_lakhs: number;
    within_10_pct: number;
    within_15_pct: number;
  };
  mape_reduction_pct: number;
  p10_p90_coverage_pct: number;
  top_features: Array<{
    feature: string;
    label: string;
    importance_pct: number;
  }>;
}

export interface LocalityMeta {
  name: string;
  zone: string;
  circle_rate_psf: number;
  market_base_psf: number;
  metro_dist_km: number;
  trend_12m_pct: number;
}

export function formatINR(amount: number): string {
  const abs = Math.abs(amount);
  const sign = amount < 0 ? "-" : "";
  if (abs >= 10_000_000) {
    return `${sign}₹${(abs / 10_000_000).toFixed(2)} Cr`;
  }
  if (abs >= 100_000) {
    return `${sign}₹${(abs / 100_000).toFixed(2)} L`;
  }
  return `${sign}₹${Math.round(abs).toLocaleString("en-IN")}`;
}
