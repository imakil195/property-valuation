# Property Valuation Engine (PropVal India) {Prototype}

An explainable AI/ML digital property valuation and risk-based lending decision engine for India (Hero Housing Fintech Challenge — Problem Statement 1).

For each property it returns:

- **Estimated fair market value** (₹), with a calibrated **P10–P90** price range
- **Confidence score (0–100)** & **confidence tier**
- **Top price drivers** via **SHAP TreeExplainer** (₹ & % impact)
- **Lending decision**: RBI/NHB-aligned LTV, safe loan amount, risk grade, and whether physical valuation is required (`NOT_REQUIRED`, `HYBRID_REVIEW`, or `REQUIRED`)

## Scope

- **Phase 1 (Implemented):** Residential apartments, gated villa apartments, and penthouses across 16 Bengaluru micro-markets.
- **Pan-India Rollout:** Extends to Tier-1 metros via regional circle-rate adapters (IGR/Kaveri equivalents) and to Tier-2/3 cities and commercial assets via transfer learning and rental-yield cap-rate models.

## Stack

- **ML & Explainability:** Python, LightGBM (P50 + P10/P90 quantile models), SHAP (`TreeExplainer`), scikit-learn
- **Data Pipeline:** Multi-source fusion of transaction records, Karnataka IGR/Kaveri circle rates, OpenStreetMap (OSM) geospatial POIs, satellite NDVI/built-up indices, 12M market trends, and upcoming metro/infra catalysts
- **Backend:** FastAPI (`/api/v1/valuate`, `/api/v1/valuate/batch`, `/api/v1/valuate/csv`, `/api/v1/model-metrics`, `/api/v1/localities`)
- **Frontend:** Next.js 15 (App Router), TypeScript, Tailwind CSS

## Running Locally

### 1. Backend (FastAPI + LightGBM)

```bash
cd backend
.venv\Scripts\python.exe -m app.train
.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

### 2. Frontend (Next.js)

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:3000`.
