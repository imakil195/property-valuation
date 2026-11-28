"""
Multi-source reference data and data-cleaning/merging pipeline for Bengaluru
residential properties (Phase 1), with extensible schema for Pan-India
residential & commercial rollout.

Sources modeled:
1. Structured: Transaction/listing records, Karnataka IGR/Kaveri guidance values
   (circle rates), property attributes.
2. Unstructured & Alternative: OpenStreetMap (OSM) geospatial POIs (metro, IT
   corridors, hospitals, schools), satellite-derived indices (NDVI greenness,
   built-up density), micro-market 12m price momentum, and upcoming
   infrastructure catalysts (Namma Metro Phase 2/2A/2B, Peripheral Ring Road).
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Dict, List, Tuple

import numpy as np
import pandas as pd


@dataclass(frozen=True)
class LocalityProfile:
    name: str
    zone: str
    lat: float
    lon: float
    circle_rate_psf: float          # Govt guidance value (INR / sq.ft)
    market_base_psf: float          # Typical market rate (INR / sq.ft)
    metro_dist_km: float            # OSM nearest operational/near-term metro
    it_hub_dist_km: float           # OSM distance to nearest major IT park
    social_poi_score: float         # 0-100 OSM schools/hospitals/retail density
    ndvi_green_index: float         # 0.0-1.0 Satellite vegetation index
    built_up_density: float         # 0.0-1.0 Satellite urban density
    trend_12m_pct: float            # 12-month micro-market appreciation (%)
    infra_catalyst_score: float     # 0-100 upcoming metro/ORR/airport corridor
    tx_density: int                 # Historical comparable transactions count


BENGALURU_LOCALITIES: Dict[str, LocalityProfile] = {
    "Indiranagar": LocalityProfile(
        name="Indiranagar", zone="East-Central", lat=12.9784, lon=77.6408,
        circle_rate_psf=9800, market_base_psf=15200,
        metro_dist_km=0.6, it_hub_dist_km=4.5, social_poi_score=94,
        ndvi_green_index=0.38, built_up_density=0.82, trend_12m_pct=9.4,
        infra_catalyst_score=78, tx_density=340,
    ),
    "Koramangala": LocalityProfile(
        name="Koramangala", zone="South-East", lat=12.9352, lon=77.6245,
        circle_rate_psf=9500, market_base_psf=14600,
        metro_dist_km=1.8, it_hub_dist_km=3.8, social_poi_score=95,
        ndvi_green_index=0.36, built_up_density=0.84, trend_12m_pct=8.9,
        infra_catalyst_score=74, tx_density=390,
    ),
    "Whitefield": LocalityProfile(
        name="Whitefield", zone="East", lat=12.9698, lon=77.7500,
        circle_rate_psf=5800, market_base_psf=9400,
        metro_dist_km=1.1, it_hub_dist_km=1.5, social_poi_score=84,
        ndvi_green_index=0.31, built_up_density=0.72, trend_12m_pct=13.2,
        infra_catalyst_score=91, tx_density=620,
    ),
    "HSR Layout": LocalityProfile(
        name="HSR Layout", zone="South-East", lat=12.9121, lon=77.6446,
        circle_rate_psf=7600, market_base_psf=11800,
        metro_dist_km=1.9, it_hub_dist_km=2.9, social_poi_score=89,
        ndvi_green_index=0.34, built_up_density=0.78, trend_12m_pct=11.0,
        infra_catalyst_score=84, tx_density=410,
    ),
    "Jayanagar": LocalityProfile(
        name="Jayanagar", zone="South", lat=12.9308, lon=77.5838,
        circle_rate_psf=8900, market_base_psf=13400,
        metro_dist_km=0.7, it_hub_dist_km=6.8, social_poi_score=92,
        ndvi_green_index=0.45, built_up_density=0.79, trend_12m_pct=7.5,
        infra_catalyst_score=70, tx_density=280,
    ),
    "Malleswaram": LocalityProfile(
        name="Malleswaram", zone="North-West", lat=13.0031, lon=77.5643,
        circle_rate_psf=9100, market_base_psf=13800,
        metro_dist_km=0.8, it_hub_dist_km=7.4, social_poi_score=91,
        ndvi_green_index=0.44, built_up_density=0.80, trend_12m_pct=7.2,
        infra_catalyst_score=72, tx_density=250,
    ),
    "Sarjapur Road": LocalityProfile(
        name="Sarjapur Road", zone="South-East", lat=12.9107, lon=77.6848,
        circle_rate_psf=5400, market_base_psf=8900,
        metro_dist_km=3.4, it_hub_dist_km=2.4, social_poi_score=79,
        ndvi_green_index=0.29, built_up_density=0.65, trend_12m_pct=14.1,
        infra_catalyst_score=89, tx_density=540,
    ),
    "Electronic City": LocalityProfile(
        name="Electronic City", zone="South", lat=12.8452, lon=77.6602,
        circle_rate_psf=4200, market_base_psf=6400,
        metro_dist_km=1.4, it_hub_dist_km=1.1, social_poi_score=74,
        ndvi_green_index=0.33, built_up_density=0.61, trend_12m_pct=10.5,
        infra_catalyst_score=86, tx_density=490,
    ),
    "Hebbal": LocalityProfile(
        name="Hebbal", zone="North", lat=13.0358, lon=77.5970,
        circle_rate_psf=6400, market_base_psf=10400,
        metro_dist_km=2.1, it_hub_dist_km=3.2, social_poi_score=82,
        ndvi_green_index=0.40, built_up_density=0.68, trend_12m_pct=12.6,
        infra_catalyst_score=93, tx_density=330,
    ),
    "Yelahanka": LocalityProfile(
        name="Yelahanka", zone="North", lat=13.1007, lon=77.5963,
        circle_rate_psf=4600, market_base_psf=7300,
        metro_dist_km=3.8, it_hub_dist_km=6.2, social_poi_score=76,
        ndvi_green_index=0.48, built_up_density=0.52, trend_12m_pct=11.8,
        infra_catalyst_score=88, tx_density=290,
    ),
    "Bellandur": LocalityProfile(
        name="Bellandur", zone="South-East", lat=12.9260, lon=77.6762,
        circle_rate_psf=6200, market_base_psf=10200,
        metro_dist_km=2.0, it_hub_dist_km=1.4, social_poi_score=83,
        ndvi_green_index=0.25, built_up_density=0.77, trend_12m_pct=11.4,
        infra_catalyst_score=87, tx_density=460,
    ),
    "JP Nagar": LocalityProfile(
        name="JP Nagar", zone="South", lat=12.9063, lon=77.5857,
        circle_rate_psf=6500, market_base_psf=9800,
        metro_dist_km=1.0, it_hub_dist_km=5.8, social_poi_score=86,
        ndvi_green_index=0.37, built_up_density=0.76, trend_12m_pct=8.8,
        infra_catalyst_score=79, tx_density=360,
    ),
    "Marathahalli": LocalityProfile(
        name="Marathahalli", zone="East", lat=12.9591, lon=77.6974,
        circle_rate_psf=5600, market_base_psf=8800,
        metro_dist_km=1.5, it_hub_dist_km=1.8, social_poi_score=81,
        ndvi_green_index=0.24, built_up_density=0.81, trend_12m_pct=10.2,
        infra_catalyst_score=85, tx_density=430,
    ),
    "Banashankari": LocalityProfile(
        name="Banashankari", zone="South-West", lat=12.9255, lon=77.5468,
        circle_rate_psf=5900, market_base_psf=8600,
        metro_dist_km=1.2, it_hub_dist_km=7.9, social_poi_score=83,
        ndvi_green_index=0.35, built_up_density=0.75, trend_12m_pct=7.9,
        infra_catalyst_score=74, tx_density=270,
    ),
    "Thanisandra": LocalityProfile(
        name="Thanisandra", zone="North", lat=13.0585, lon=77.6305,
        circle_rate_psf=4900, market_base_psf=7900,
        metro_dist_km=2.7, it_hub_dist_km=2.6, social_poi_score=75,
        ndvi_green_index=0.36, built_up_density=0.58, trend_12m_pct=13.5,
        infra_catalyst_score=90, tx_density=310,
    ),
    "Kanakapura Road": LocalityProfile(
        name="Kanakapura Road", zone="South", lat=12.8794, lon=77.5453,
        circle_rate_psf=4800, market_base_psf=7600,
        metro_dist_km=1.3, it_hub_dist_km=8.5, social_poi_score=77,
        ndvi_green_index=0.46, built_up_density=0.55, trend_12m_pct=10.9,
        infra_catalyst_score=82, tx_density=300,
    ),
}

BUILDER_TIER_MAP = {
    "Tier 1 (Grade A)": 3,
    "Tier 2 (Mid-Market)": 2,
    "Tier 3 (Standalone)": 1,
}

FACING_MAP = {
    "East": 4,
    "North": 4,
    "North-East": 5,
    "West": 2,
    "South": 2,
    "South-West": 1,
}

PROPERTY_TYPE_MAP = {
    "Apartment": 1,
    "Gated Villa Apartment": 2,
    "Penthouse": 3,
}


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Compute great-circle distance between two lat/lon points in km."""
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.atan2(math.sqrt(a), math.sqrt(1 - a))


# Bengaluru CBD (MG Road / Cubbon Park)
CBD_LAT, CBD_LON = 12.9756, 77.6066


def build_feature_row(
    locality_name: str,
    area_sqft: float,
    bhk: int,
    floor: int,
    total_floors: int,
    age_years: float,
    builder_tier: str,
    facing: str,
    parking_count: int,
    rera_registered: bool,
    property_type: str = "Apartment",
    metro_dist_override_km: float | None = None,
    lat_override: float | None = None,
    lon_override: float | None = None,
) -> Dict[str, float]:
    """
    Merge property attributes with structured (circle rate) and unstructured/alt
    (OSM geospatial, satellite NDVI/built-up, market trend, infra catalyst) signals.
    """
    prof = BENGALURU_LOCALITIES.get(locality_name)
    if prof is None:
        raise ValueError(f"Unknown locality: {locality_name}")

    lat = lat_override if lat_override is not None else prof.lat
    lon = lon_override if lon_override is not None else prof.lon
    metro_dist = metro_dist_override_km if metro_dist_override_km is not None else prof.metro_dist_km
    cbd_dist = haversine_km(lat, lon, CBD_LAT, CBD_LON)
    floor_ratio = min(max(floor / max(total_floors, 1), 0.0), 1.0)
    sqft_per_bhk = area_sqft / max(bhk, 1)

    # Satellite + OSM composite livability index (0-100)
    livability_index = (
        0.35 * prof.social_poi_score
        + 0.30 * (prof.ndvi_green_index * 100.0)
        + 0.35 * max(0.0, 100.0 - metro_dist * 14.0)
    )

    return {
        "area_sqft": float(area_sqft),
        "bhk": float(bhk),
        "floor": float(floor),
        "total_floors": float(total_floors),
        "floor_ratio": float(floor_ratio),
        "sqft_per_bhk": float(sqft_per_bhk),
        "age_years": float(age_years),
        "builder_tier_code": float(BUILDER_TIER_MAP.get(builder_tier, 2)),
        "facing_score": float(FACING_MAP.get(facing, 3)),
        "parking_count": float(parking_count),
        "rera_registered": 1.0 if rera_registered else 0.0,
        "property_type_code": float(PROPERTY_TYPE_MAP.get(property_type, 1)),
        "circle_rate_psf": float(prof.circle_rate_psf),
        "market_base_psf": float(prof.market_base_psf),
        "metro_dist_km": float(metro_dist),
        "it_hub_dist_km": float(prof.it_hub_dist_km),
        "cbd_dist_km": float(cbd_dist),
        "social_poi_score": float(prof.social_poi_score),
        "ndvi_green_index": float(prof.ndvi_green_index),
        "built_up_density": float(prof.built_up_density),
        "trend_12m_pct": float(prof.trend_12m_pct),
        "infra_catalyst_score": float(prof.infra_catalyst_score),
        "livability_index": float(livability_index),
        "tx_density": float(prof.tx_density),
    }


def generate_and_clean_dataset(n_samples: int = 4800, seed: int = 42) -> Tuple[pd.DataFrame, Dict[str, int]]:
    """
    Simulate raw multi-source property transaction data (including realistic
    noise, duplicate listings, and extreme outliers), then run the cleaning
    pipeline (deduplication, domain sanity bounds, IQR outlier removal).
    """
    rng = np.random.default_rng(seed)
    locality_names = list(BENGALURU_LOCALITIES.keys())
    weights = np.array([BENGALURU_LOCALITIES[n].tx_density for n in locality_names], dtype=float)
    weights /= weights.sum()

    builder_choices = list(BUILDER_TIER_MAP.keys())
    facing_choices = list(FACING_MAP.keys())
    prop_type_choices = list(PROPERTY_TYPE_MAP.keys())

    rows: List[Dict[str, float | str | bool]] = []
    for i in range(n_samples):
        loc_name = str(rng.choice(locality_names, p=weights))
        prof = BENGALURU_LOCALITIES[loc_name]

        bhk = int(rng.choice([1, 2, 3, 4], p=[0.10, 0.44, 0.36, 0.10]))
        base_sqft = {1: 660, 2: 1180, 3: 1680, 4: 2480}[bhk]
        area_sqft = float(np.clip(rng.normal(base_sqft, base_sqft * 0.14), 450, 4600))

        total_floors = int(rng.choice([4, 5, 8, 12, 18, 24, 32], p=[0.14, 0.12, 0.18, 0.22, 0.16, 0.12, 0.06]))
        floor = int(rng.integers(0, total_floors + 1))
        age_years = float(np.clip(rng.exponential(5.2), 0.0, 28.0))

        builder_tier = str(rng.choice(builder_choices, p=[0.32, 0.46, 0.22]))
        facing = str(rng.choice(facing_choices, p=[0.28, 0.24, 0.14, 0.14, 0.12, 0.08]))
        parking_count = int(np.clip(bhk - 1 + rng.integers(0, 2), 0, 3))
        rera_registered = bool(age_years < 8.0 or rng.random() < 0.65)
        prop_type = str(rng.choice(prop_type_choices, p=[0.82, 0.13, 0.05]))

        # Slight spatial jitter within micro-market
        lat = prof.lat + float(rng.normal(0.0, 0.011))
        lon = prof.lon + float(rng.normal(0.0, 0.011))
        metro_dist = float(np.clip(prof.metro_dist_km + rng.normal(0.0, 0.45), 0.15, 7.5))

        feats = build_feature_row(
            locality_name=loc_name,
            area_sqft=area_sqft,
            bhk=bhk,
            floor=floor,
            total_floors=total_floors,
            age_years=age_years,
            builder_tier=builder_tier,
            facing=facing,
            parking_count=parking_count,
            rera_registered=rera_registered,
            property_type=prop_type,
            metro_dist_override_km=metro_dist,
            lat_override=lat,
            lon_override=lon,
        )

        # Ground-truth price-per-sqft structural formula + realistic market variance
        tier_mult = {"Tier 1 (Grade A)": 1.15, "Tier 2 (Mid-Market)": 1.00, "Tier 3 (Standalone)": 0.87}[builder_tier]
        ptype_mult = {"Apartment": 1.00, "Gated Villa Apartment": 1.09, "Penthouse": 1.18}[prop_type]
        age_factor = max(0.72, 1.0 - 0.0115 * age_years + (0.025 if age_years < 1.5 else 0.0))
        metro_factor = 1.0 + 0.085 * math.exp(-0.55 * metro_dist)
        floor_factor = 1.0 + 0.045 * feats["floor_ratio"] if total_floors >= 8 else 1.0
        vastu_factor = 1.0 + 0.008 * (feats["facing_score"] - 3.0)
        rera_factor = 1.03 if rera_registered else 0.96
        green_factor = 1.0 + 0.09 * (prof.ndvi_green_index - 0.33)
        trend_factor = 1.0 + 0.004 * (prof.trend_12m_pct - 10.0)
        parking_premium = parking_count * 165.0

        # Non-linear interaction: Grade-A + near metro + high infra catalyst
        synergy = 1.0 + (0.035 if (builder_tier == "Tier 1 (Grade A)" and metro_dist < 1.5) else 0.0)

        true_psf = (
            prof.market_base_psf
            * tier_mult
            * ptype_mult
            * age_factor
            * metro_factor
            * floor_factor
            * vastu_factor
            * rera_factor
            * green_factor
            * trend_factor
            * synergy
            + parking_premium
        )

        # Heteroscedastic market noise (~3.8% std dev)
        noisy_psf = true_psf * float(rng.normal(1.0, 0.038))
        total_price_inr = noisy_psf * area_sqft

        row: Dict[str, float | str | bool] = {
            **feats,
            "locality": loc_name,
            "price_psf": noisy_psf,
            "price_inr": total_price_inr,
        }
        rows.append(row)

    raw_df = pd.DataFrame(rows)

    # Inject realistic raw data anomalies: duplicates + bad/outlier listings
    n_dups = 60
    n_outliers = 45
    dup_df = raw_df.sample(n=n_dups, random_state=seed)
    outlier_df = raw_df.sample(n=n_outliers, random_state=seed + 1).copy()
    outlier_df["price_psf"] *= rng.choice([0.28, 2.95], size=n_outliers)
    outlier_df["price_inr"] = outlier_df["price_psf"] * outlier_df["area_sqft"]

    dirty_df = pd.concat([raw_df, dup_df, outlier_df], ignore_index=True)
    raw_count = len(dirty_df)

    # --- Cleaning Pipeline ---
    # 1. Deduplicate near-identical records
    dedup_cols = ["locality", "area_sqft", "bhk", "floor", "total_floors", "age_years", "price_inr"]
    cleaned_df = dirty_df.drop_duplicates(subset=dedup_cols).copy()
    dups_removed = raw_count - len(cleaned_df)

    # 2. Domain sanity bounds (must be >= 65% of govt circle rate and <= 3.2x)
    sane_mask = (
        (cleaned_df["area_sqft"] >= 350)
        & (cleaned_df["price_psf"] >= cleaned_df["circle_rate_psf"] * 0.65)
        & (cleaned_df["price_psf"] <= cleaned_df["circle_rate_psf"] * 3.2)
    )
    cleaned_df = cleaned_df[sane_mask].copy()

    # 3. Per-locality IQR outlier removal on price_psf
    before_iqr = len(cleaned_df)
    q1 = cleaned_df.groupby("locality")["price_psf"].transform(lambda s: s.quantile(0.25))
    q3 = cleaned_df.groupby("locality")["price_psf"].transform(lambda s: s.quantile(0.75))
    iqr = q3 - q1
    cleaned_df = cleaned_df[
        (cleaned_df["price_psf"] >= q1 - 1.5 * iqr) & (cleaned_df["price_psf"] <= q3 + 1.5 * iqr)
    ].reset_index(drop=True)
    outliers_removed = raw_count - dups_removed - len(cleaned_df)

    stats = {
        "raw_records": raw_count,
        "duplicates_removed": dups_removed,
        "outliers_removed": outliers_removed,
        "clean_records": len(cleaned_df),
        "iqr_filtered": before_iqr - len(cleaned_df),
    }
    return cleaned_df, stats
