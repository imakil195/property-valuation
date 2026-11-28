"""
Risk-based lending decision engine for Hero Housing Finance / Mortgage Lenders.

Translates ML valuation + quantile uncertainty + circle-rate benchmarks into:
1. Confidence Score (0-100) & Confidence Tier
2. RBI/NHB-aligned LTV recommendation & Maximum Safe Loan Amount
3. Physical Valuation Trigger (Automated Desktop vs Hybrid vs Full Physical)
4. Auditable Decision Rationale
"""

from __future__ import annotations

from typing import Dict, List


def evaluate_lending_decision(
    estimated_price_inr: float,
    low_price_inr: float,
    high_price_inr: float,
    circle_rate_total_inr: float,
    tx_density: int,
    age_years: float,
    rera_registered: bool,
    requested_loan_inr: float | None = None,
) -> Dict[str, object]:
    """Compute confidence score, safe LTV, loan amount, and physical inspection flag."""
    # 1. Interval tightness score (narrower P90-P10 relative to P50 -> higher confidence)
    spread_ratio = max(0.0, (high_price_inr - low_price_inr) / max(estimated_price_inr, 1.0))
    # Typical well-behaved spread_ratio is ~0.12 - 0.18
    interval_score = max(0.0, min(100.0, 100.0 - (spread_ratio - 0.10) * 260.0))

    # 2. Comparable transaction density score
    density_score = max(40.0, min(100.0, (tx_density / 450.0) * 100.0))

    # 3. Government circle rate alignment score
    circle_ratio = estimated_price_inr / max(circle_rate_total_inr, 1.0)
    if 1.15 <= circle_ratio <= 2.15:
        circle_score = 95.0
    elif 0.90 <= circle_ratio < 1.15 or 2.15 < circle_ratio <= 2.60:
        circle_score = 78.0
    else:
        circle_score = 52.0

    # 4. Structural / regulatory completeness score
    reg_score = 92.0 if rera_registered else 72.0
    if age_years > 20:
        reg_score -= 15.0

    confidence_score = round(
        0.45 * interval_score + 0.25 * density_score + 0.20 * circle_score + 0.10 * reg_score,
        1,
    )
    confidence_score = max(35.0, min(98.0, confidence_score))

    if confidence_score >= 78.0:
        confidence_tier = "High"
    elif confidence_score >= 62.0:
        confidence_tier = "Medium"
    else:
        confidence_tier = "Low"

    # RBI / NHB-aligned base LTV slabs
    if estimated_price_inr <= 3_000_000:       # <= 30 Lakhs
        base_ltv = 0.85
    elif estimated_price_inr <= 7_500_000:     # 30L - 75 Lakhs
        base_ltv = 0.80
    else:                                      # > 75 Lakhs
        base_ltv = 0.75

    # Risk haircut based on confidence & age
    ltv_haircut = 0.0
    if confidence_tier == "Medium":
        ltv_haircut += 0.05
    elif confidence_tier == "Low":
        ltv_haircut += 0.10
    if age_years > 20:
        ltv_haircut += 0.05
    if not rera_registered:
        ltv_haircut += 0.03

    recommended_ltv = round(max(0.55, base_ltv - ltv_haircut), 2)
    safe_loan_amount_inr = round(estimated_price_inr * recommended_ltv, -3)

    # Risk grade
    if confidence_tier == "High" and age_years <= 15:
        risk_grade = "Low Risk"
    elif confidence_tier in ("High", "Medium") and age_years <= 22:
        risk_grade = "Moderate Risk"
    else:
        risk_grade = "Elevated Risk"

    # Physical valuation trigger
    reasons: List[str] = []
    if confidence_score < 62.0:
        physical_status = "REQUIRED"
        reasons.append(f"Model confidence ({confidence_score}%) is below the 62% automated threshold.")
    elif estimated_price_inr > 30_000_000:
        physical_status = "REQUIRED"
        reasons.append("High-value collateral (> ₹3 Cr) mandates physical inspection per credit policy.")
    elif age_years > 22:
        physical_status = "REQUIRED"
        reasons.append(f"Property age ({age_years:.0f} yrs) requires structural condition verification.")
    elif requested_loan_inr is not None and requested_loan_inr > safe_loan_amount_inr * 1.02:
        physical_status = "HYBRID_REVIEW"
        reasons.append(
            f"Requested loan exceeds safe LTV cap ({int(recommended_ltv * 100)}%); hybrid/desktop credit review advised."
        )
    elif confidence_score < 78.0 or not rera_registered:
        physical_status = "HYBRID_REVIEW"
        if confidence_score < 78.0:
            reasons.append(f"Moderate confidence ({confidence_score}%) — eligible for fast video/drive-by check.")
        if not rera_registered:
            reasons.append("Non-RERA property — verify title/completion certificate digitally.")
    else:
        physical_status = "NOT_REQUIRED"
        reasons.append(
            f"High model confidence ({confidence_score}%), strong comparable density ({tx_density} txns), and normal circle-rate alignment ({circle_ratio:.2f}x)."
        )

    if requested_loan_inr is not None:
        requested_ltv = round(requested_loan_inr / max(estimated_price_inr, 1.0), 3)
        if requested_loan_inr <= safe_loan_amount_inr:
            reasons.append(
                f"Requested loan is within safe {int(recommended_ltv * 100)}% LTV limit (actual LTV: {requested_ltv * 100:.1f}%)."
            )
    else:
        requested_ltv = None

    return {
        "confidence_score": confidence_score,
        "confidence_tier": confidence_tier,
        "confidence_breakdown": {
            "interval_tightness": round(interval_score, 1),
            "comparable_density": round(density_score, 1),
            "circle_rate_alignment": round(circle_score, 1),
            "regulatory_completeness": round(reg_score, 1),
        },
        "recommended_ltv_pct": round(recommended_ltv * 100, 1),
        "safe_loan_amount_inr": safe_loan_amount_inr,
        "requested_ltv_pct": round(requested_ltv * 100, 1) if requested_ltv is not None else None,
        "risk_grade": risk_grade,
        "physical_valuation": physical_status,
        "decision_reasons": reasons,
    }
