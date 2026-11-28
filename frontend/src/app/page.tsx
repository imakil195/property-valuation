"use client";

import React, { useEffect, useState } from "react";
import {
  AlertTriangle,
  ArrowDownRight,
  ArrowUpRight,
  Building2,
  CheckCircle2,
  Clock,
  FileSpreadsheet,
  Layers,
  MapPin,
  ShieldCheck,
  Sparkles,
} from "lucide-react";
import {
  BatchValuationResponse,
  LocalityMeta,
  ModelMetrics,
  ValuationResponse,
  formatINR,
} from "@/lib/types";

type Tab = "valuate" | "batch" | "architecture";

interface FormState {
  locality: string;
  property_type: string;
  area_sqft: number;
  bhk: number;
  floor: number;
  total_floors: number;
  age_years: number;
  builder_tier: string;
  facing: string;
  parking_count: number;
  rera_registered: boolean;
  metro_dist_km: string;
  requested_loan_inr: string;
}

const PRESETS: Array<{ label: string; data: FormState }> = [
  {
    label: "Indiranagar 3BHK",
    data: {
      locality: "Indiranagar",
      property_type: "Apartment",
      area_sqft: 1850,
      bhk: 3,
      floor: 5,
      total_floors: 12,
      age_years: 4,
      builder_tier: "Tier 1 (Grade A)",
      facing: "East",
      parking_count: 2,
      rera_registered: true,
      metro_dist_km: "0.6",
      requested_loan_inr: "21000000",
    },
  },
  {
    label: "Whitefield 2BHK",
    data: {
      locality: "Whitefield",
      property_type: "Apartment",
      area_sqft: 1220,
      bhk: 2,
      floor: 9,
      total_floors: 18,
      age_years: 2,
      builder_tier: "Tier 1 (Grade A)",
      facing: "North",
      parking_count: 1,
      rera_registered: true,
      metro_dist_km: "0.9",
      requested_loan_inr: "9500000",
    },
  },
  {
    label: "Electronic City 2BHK",
    data: {
      locality: "Electronic City",
      property_type: "Apartment",
      area_sqft: 1080,
      bhk: 2,
      floor: 3,
      total_floors: 8,
      age_years: 7,
      builder_tier: "Tier 2 (Mid-Market)",
      facing: "West",
      parking_count: 1,
      rera_registered: true,
      metro_dist_km: "1.4",
      requested_loan_inr: "5400000",
    },
  },
  {
    label: "Older Non-RERA",
    data: {
      locality: "Jayanagar",
      property_type: "Apartment",
      area_sqft: 1540,
      bhk: 3,
      floor: 2,
      total_floors: 4,
      age_years: 23,
      builder_tier: "Tier 3 (Standalone)",
      facing: "South",
      parking_count: 1,
      rera_registered: false,
      metro_dist_km: "0.7",
      requested_loan_inr: "13000000",
    },
  },
];

const SAMPLE_BATCH = [
  {
    locality: "Whitefield",
    property_type: "Apartment",
    area_sqft: 1250,
    bhk: 2,
    floor: 7,
    total_floors: 16,
    age_years: 2,
    builder_tier: "Tier 1 (Grade A)",
    facing: "East",
    parking_count: 1,
    rera_registered: true,
    requested_loan_inr: 9200000,
  },
  {
    locality: "Sarjapur Road",
    property_type: "Gated Villa Apartment",
    area_sqft: 2100,
    bhk: 3,
    floor: 4,
    total_floors: 14,
    age_years: 3,
    builder_tier: "Tier 1 (Grade A)",
    facing: "North-East",
    parking_count: 2,
    rera_registered: true,
    requested_loan_inr: 15500000,
  },
  {
    locality: "Electronic City",
    property_type: "Apartment",
    area_sqft: 980,
    bhk: 2,
    floor: 2,
    total_floors: 5,
    age_years: 9,
    builder_tier: "Tier 2 (Mid-Market)",
    facing: "West",
    parking_count: 1,
    rera_registered: true,
    requested_loan_inr: 4800000,
  },
  {
    locality: "Koramangala",
    property_type: "Penthouse",
    area_sqft: 3100,
    bhk: 4,
    floor: 12,
    total_floors: 12,
    age_years: 5,
    builder_tier: "Tier 1 (Grade A)",
    facing: "North",
    parking_count: 3,
    rera_registered: true,
    requested_loan_inr: 34000000,
  },
  {
    locality: "Banashankari",
    property_type: "Apartment",
    area_sqft: 1320,
    bhk: 2,
    floor: 1,
    total_floors: 4,
    age_years: 24,
    builder_tier: "Tier 3 (Standalone)",
    facing: "South",
    parking_count: 1,
    rera_registered: false,
    requested_loan_inr: 6500000,
  },
];

export default function HomePage() {
  const [tab, setTab] = useState<Tab>("valuate");
  const [localities, setLocalities] = useState<LocalityMeta[]>([]);
  const [metrics, setMetrics] = useState<ModelMetrics | null>(null);
  const [form, setForm] = useState<FormState>(PRESETS[0].data);
  const [valuation, setValuation] = useState<ValuationResponse | null>(null);
  const [batchResult, setBatchResult] = useState<BatchValuationResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [batchLoading, setBatchLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetch("/api/v1/localities")
      .then((r) => r.json())
      .then((d) => setLocalities(d.localities || []))
      .catch(() => {});

    fetch("/api/v1/model-metrics")
      .then((r) => r.json())
      .then((d) => setMetrics(d))
      .catch(() => {});

    runValuation(PRESETS[0].data);
  }, []);

  async function runValuation(input: FormState) {
    setLoading(true);
    setError(null);
    try {
      const payload = {
        ...input,
        metro_dist_km: input.metro_dist_km ? parseFloat(input.metro_dist_km) : null,
        requested_loan_inr: input.requested_loan_inr ? parseFloat(input.requested_loan_inr) : null,
      };
      const res = await fetch("/api/v1/valuate", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      if (!res.ok) {
        const err = await res.json();
        throw new Error(err.detail || "Valuation request failed");
      }
      const data: ValuationResponse = await res.json();
      setValuation(data);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Backend unavailable");
    } finally {
      setLoading(false);
    }
  }

  async function runSampleBatch() {
    setBatchLoading(true);
    setError(null);
    try {
      const res = await fetch("/api/v1/valuate/batch", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(SAMPLE_BATCH),
      });
      if (!res.ok) throw new Error("Batch valuation failed");
      const data: BatchValuationResponse = await res.json();
      setBatchResult(data);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Batch failed");
    } finally {
      setBatchLoading(false);
    }
  }

  async function handleCsvUpload(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (!file) return;
    setBatchLoading(true);
    setError(null);
    try {
      const fd = new FormData();
      fd.append("file", file);
      const res = await fetch("/api/v1/valuate/csv", { method: "POST", body: fd });
      if (!res.ok) throw new Error("CSV upload failed");
      const data: BatchValuationResponse = await res.json();
      setBatchResult(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "CSV upload failed");
    } finally {
      setBatchLoading(false);
    }
  }

  const physicalBadge = (status: string) => {
    if (status === "NOT_REQUIRED") {
      return (
        <span className="inline-flex items-center gap-1.5 rounded-full bg-emerald-50 px-2.5 py-1 text-xs font-medium text-emerald-700 ring-1 ring-emerald-600/20">
          <CheckCircle2 className="h-3.5 w-3.5" />
          Auto-Approve (No Physical Visit)
        </span>
      );
    }
    if (status === "HYBRID_REVIEW") {
      return (
        <span className="inline-flex items-center gap-1.5 rounded-full bg-amber-50 px-2.5 py-1 text-xs font-medium text-amber-700 ring-1 ring-amber-600/20">
          <Clock className="h-3.5 w-3.5" />
          Hybrid Video / Desktop Check
        </span>
      );
    }
    return (
      <span className="inline-flex items-center gap-1.5 rounded-full bg-rose-50 px-2.5 py-1 text-xs font-medium text-rose-700 ring-1 ring-rose-600/20">
        <AlertTriangle className="h-3.5 w-3.5" />
        Physical Inspection Required
      </span>
    );
  };

  return (
    <div className="min-h-screen bg-[#FAFAFA] text-slate-900">
      {/* Minimal Header */}
      <header className="sticky top-0 z-20 border-b border-slate-200 bg-white/90 backdrop-blur">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-4 py-3 sm:px-6">
          <div className="flex items-center gap-3">
            <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-slate-900 text-white">
              <Building2 className="h-4 w-4" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h1 className="text-sm font-semibold tracking-tight text-slate-900">
                  PropVal India
                </h1>
                <span className="rounded bg-slate-100 px-1.5 py-0.5 text-[11px] font-medium text-slate-600">
                  Phase 1 · Bengaluru
                </span>
              </div>
              <p className="text-xs text-slate-500">
                AI Property Valuation &amp; Lending Decision Engine
              </p>
            </div>
          </div>

          <nav className="flex items-center gap-1 rounded-lg bg-slate-100 p-1 text-xs font-medium">
            <button
              onClick={() => setTab("valuate")}
              className={`rounded-md px-3 py-1.5 transition ${
                tab === "valuate"
                  ? "bg-white text-slate-900 shadow-xs"
                  : "text-slate-600 hover:text-slate-900"
              }`}
            >
              Valuate
            </button>
            <button
              onClick={() => setTab("batch")}
              className={`rounded-md px-3 py-1.5 transition ${
                tab === "batch"
                  ? "bg-white text-slate-900 shadow-xs"
                  : "text-slate-600 hover:text-slate-900"
              }`}
            >
              Batch Portfolio
            </button>
            <button
              onClick={() => setTab("architecture")}
              className={`rounded-md px-3 py-1.5 transition ${
                tab === "architecture"
                  ? "bg-white text-slate-900 shadow-xs"
                  : "text-slate-600 hover:text-slate-900"
              }`}
            >
              Model &amp; Solution
            </button>
          </nav>
        </div>
      </header>

      <main className="mx-auto max-w-6xl px-4 py-6 sm:px-6">
        {error && (
          <div className="mb-4 rounded-lg border border-rose-200 bg-rose-50 px-4 py-2.5 text-xs text-rose-700">
            {error}
          </div>
        )}

        {/* TAB 1: SINGLE PROPERTY VALUATION */}
        {tab === "valuate" && (
          <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
            {/* Left: Compact Property Form */}
            <section className="lg:col-span-5">
              <div className="rounded-xl border border-slate-200 bg-white p-5">
                <div className="mb-4 flex items-center justify-between">
                  <h2 className="text-sm font-semibold text-slate-900">Property Details</h2>
                  <span className="text-[11px] text-slate-400">Residential · Bengaluru</span>
                </div>

                {/* Quick Presets */}
                <div className="mb-4 flex flex-wrap gap-1.5">
                  {PRESETS.map((p) => (
                    <button
                      key={p.label}
                      type="button"
                      onClick={() => {
                        setForm(p.data);
                        runValuation(p.data);
                      }}
                      className="rounded-md border border-slate-200 bg-slate-50 px-2.5 py-1 text-[11px] font-medium text-slate-700 hover:border-slate-300 hover:bg-slate-100"
                    >
                      {p.label}
                    </button>
                  ))}
                </div>

                <form
                  onSubmit={(e) => {
                    e.preventDefault();
                    runValuation(form);
                  }}
                  className="space-y-3.5 text-xs"
                >
                  <div className="grid grid-cols-2 gap-3">
                    <div>
                      <label className="mb-1 block font-medium text-slate-600">Micro-Market</label>
                      <select
                        value={form.locality}
                        onChange={(e) => setForm({ ...form, locality: e.target.value })}
                        className="w-full rounded-lg border border-slate-200 bg-white px-2.5 py-2 text-slate-900 focus:border-slate-900 focus:outline-none"
                      >
                        {(localities.length > 0
                          ? localities.map((l) => l.name)
                          : [form.locality]
                        ).map((name) => (
                          <option key={name} value={name}>
                            {name}
                          </option>
                        ))}
                      </select>
                    </div>
                    <div>
                      <label className="mb-1 block font-medium text-slate-600">Property Type</label>
                      <select
                        value={form.property_type}
                        onChange={(e) => setForm({ ...form, property_type: e.target.value })}
                        className="w-full rounded-lg border border-slate-200 bg-white px-2.5 py-2 text-slate-900 focus:border-slate-900 focus:outline-none"
                      >
                        <option>Apartment</option>
                        <option>Gated Villa Apartment</option>
                        <option>Penthouse</option>
                      </select>
                    </div>
                  </div>

                  <div className="grid grid-cols-3 gap-3">
                    <div>
                      <label className="mb-1 block font-medium text-slate-600">Area (sq.ft)</label>
                      <input
                        type="number"
                        min={350}
                        max={12000}
                        value={form.area_sqft}
                        onChange={(e) => setForm({ ...form, area_sqft: Number(e.target.value) })}
                        className="w-full rounded-lg border border-slate-200 px-2.5 py-2 font-mono text-slate-900 focus:border-slate-900 focus:outline-none"
                      />
                    </div>
                    <div>
                      <label className="mb-1 block font-medium text-slate-600">BHK</label>
                      <select
                        value={form.bhk}
                        onChange={(e) => setForm({ ...form, bhk: Number(e.target.value) })}
                        className="w-full rounded-lg border border-slate-200 bg-white px-2.5 py-2 text-slate-900 focus:border-slate-900 focus:outline-none"
                      >
                        {[1, 2, 3, 4, 5].map((b) => (
                          <option key={b} value={b}>
                            {b} BHK
                          </option>
                        ))}
                      </select>
                    </div>
                    <div>
                      <label className="mb-1 block font-medium text-slate-600">Age (Yrs)</label>
                      <input
                        type="number"
                        min={0}
                        max={40}
                        value={form.age_years}
                        onChange={(e) => setForm({ ...form, age_years: Number(e.target.value) })}
                        className="w-full rounded-lg border border-slate-200 px-2.5 py-2 font-mono text-slate-900 focus:border-slate-900 focus:outline-none"
                      />
                    </div>
                  </div>

                  <div className="grid grid-cols-3 gap-3">
                    <div>
                      <label className="mb-1 block font-medium text-slate-600">Floor</label>
                      <input
                        type="number"
                        min={0}
                        max={50}
                        value={form.floor}
                        onChange={(e) => setForm({ ...form, floor: Number(e.target.value) })}
                        className="w-full rounded-lg border border-slate-200 px-2.5 py-2 font-mono text-slate-900 focus:border-slate-900 focus:outline-none"
                      />
                    </div>
                    <div>
                      <label className="mb-1 block font-medium text-slate-600">Total Floors</label>
                      <input
                        type="number"
                        min={1}
                        max={50}
                        value={form.total_floors}
                        onChange={(e) => setForm({ ...form, total_floors: Number(e.target.value) })}
                        className="w-full rounded-lg border border-slate-200 px-2.5 py-2 font-mono text-slate-900 focus:border-slate-900 focus:outline-none"
                      />
                    </div>
                    <div>
                      <label className="mb-1 block font-medium text-slate-600">Parking</label>
                      <select
                        value={form.parking_count}
                        onChange={(e) => setForm({ ...form, parking_count: Number(e.target.value) })}
                        className="w-full rounded-lg border border-slate-200 bg-white px-2.5 py-2 text-slate-900 focus:border-slate-900 focus:outline-none"
                      >
                        {[0, 1, 2, 3].map((p) => (
                          <option key={p} value={p}>
                            {p} Covered
                          </option>
                        ))}
                      </select>
                    </div>
                  </div>

                  <div className="grid grid-cols-2 gap-3">
                    <div>
                      <label className="mb-1 block font-medium text-slate-600">Builder Tier</label>
                      <select
                        value={form.builder_tier}
                        onChange={(e) => setForm({ ...form, builder_tier: e.target.value })}
                        className="w-full rounded-lg border border-slate-200 bg-white px-2.5 py-2 text-slate-900 focus:border-slate-900 focus:outline-none"
                      >
                        <option>Tier 1 (Grade A)</option>
                        <option>Tier 2 (Mid-Market)</option>
                        <option>Tier 3 (Standalone)</option>
                      </select>
                    </div>
                    <div>
                      <label className="mb-1 block font-medium text-slate-600">Facing</label>
                      <select
                        value={form.facing}
                        onChange={(e) => setForm({ ...form, facing: e.target.value })}
                        className="w-full rounded-lg border border-slate-200 bg-white px-2.5 py-2 text-slate-900 focus:border-slate-900 focus:outline-none"
                      >
                        <option>East</option>
                        <option>North</option>
                        <option>North-East</option>
                        <option>West</option>
                        <option>South</option>
                        <option>South-West</option>
                      </select>
                    </div>
                  </div>

                  <div className="grid grid-cols-2 gap-3">
                    <div>
                      <label className="mb-1 block font-medium text-slate-600">
                        Metro Dist (km, opt.)
                      </label>
                      <input
                        type="number"
                        step="0.1"
                        placeholder="Auto (OSM)"
                        value={form.metro_dist_km}
                        onChange={(e) => setForm({ ...form, metro_dist_km: e.target.value })}
                        className="w-full rounded-lg border border-slate-200 px-2.5 py-2 font-mono text-slate-900 focus:border-slate-900 focus:outline-none"
                      />
                    </div>
                    <div>
                      <label className="mb-1 block font-medium text-slate-600">
                        Requested Loan (₹, opt.)
                      </label>
                      <input
                        type="number"
                        step="100000"
                        placeholder="e.g. 9500000"
                        value={form.requested_loan_inr}
                        onChange={(e) => setForm({ ...form, requested_loan_inr: e.target.value })}
                        className="w-full rounded-lg border border-slate-200 px-2.5 py-2 font-mono text-slate-900 focus:border-slate-900 focus:outline-none"
                      />
                    </div>
                  </div>

                  <label className="flex items-center gap-2 pt-1 text-slate-700">
                    <input
                      type="checkbox"
                      checked={form.rera_registered}
                      onChange={(e) => setForm({ ...form, rera_registered: e.target.checked })}
                      className="h-4 w-4 rounded border-slate-300 text-slate-900 focus:ring-slate-900"
                    />
                    <span>RERA Registered / Clear Occupancy Certificate</span>
                  </label>

                  <button
                    type="submit"
                    disabled={loading}
                    className="mt-2 flex w-full items-center justify-center gap-2 rounded-lg bg-slate-900 px-4 py-2.5 text-xs font-semibold text-white transition hover:bg-slate-800 disabled:opacity-50"
                  >
                    <Sparkles className="h-3.5 w-3.5" />
                    {loading ? "Computing Valuation..." : "Estimate Fair Market Value"}
                  </button>
                </form>
              </div>
            </section>

            {/* Right: Valuation Output & Lending Decision */}
            <section className="space-y-4 lg:col-span-7">
              {valuation ? (
                <>
                  {/* Headline Price & Range */}
                  <div className="rounded-xl border border-slate-200 bg-white p-5">
                    <div className="flex flex-wrap items-start justify-between gap-3">
                      <div>
                        <p className="text-xs font-medium text-slate-500">
                          Estimated Fair Market Value · {valuation.locality} ({valuation.benchmarks.zone})
                        </p>
                        <div className="mt-1 flex items-baseline gap-3">
                          <span className="font-mono text-3xl font-semibold tracking-tight text-slate-900">
                            {formatINR(valuation.estimated_price_inr)}
                          </span>
                          <span className="font-mono text-xs text-slate-500">
                            ₹{valuation.estimated_psf.toLocaleString("en-IN")} / sq.ft
                          </span>
                        </div>
                      </div>
                      <div className="text-right">
                        {physicalBadge(valuation.lending_decision.physical_valuation)}
                        <p className="mt-1.5 font-mono text-[11px] text-slate-400">
                          Inference: {valuation.inference_ms} ms
                        </p>
                      </div>
                    </div>

                    {/* P10 - P90 Range Bar */}
                    <div className="mt-4 rounded-lg bg-slate-50 p-3">
                      <div className="mb-1.5 flex items-center justify-between text-[11px] text-slate-600">
                        <span>
                          Low (P10):{" "}
                          <strong className="font-mono text-slate-900">
                            {formatINR(valuation.low_price_inr)}
                          </strong>
                        </span>
                        <span className="text-slate-400">80% Quantile Interval</span>
                        <span>
                          High (P90):{" "}
                          <strong className="font-mono text-slate-900">
                            {formatINR(valuation.high_price_inr)}
                          </strong>
                        </span>
                      </div>
                      <div className="relative h-2 w-full rounded-full bg-slate-200">
                        <div className="absolute inset-y-0 left-[12%] right-[12%] rounded-full bg-slate-900/80" />
                        <div className="absolute top-1/2 left-1/2 h-3.5 w-1 -translate-x-1/2 -translate-y-1/2 rounded-full bg-emerald-500" />
                      </div>
                    </div>
                  </div>

                  {/* Lending Decision Card */}
                  <div className="rounded-xl border border-slate-200 bg-white p-5">
                    <div className="mb-3 flex items-center justify-between">
                      <div className="flex items-center gap-2">
                        <ShieldCheck className="h-4 w-4 text-slate-700" />
                        <h3 className="text-sm font-semibold text-slate-900">
                          Lending &amp; Underwriting Decision
                        </h3>
                      </div>
                      <span className="rounded bg-slate-100 px-2 py-0.5 text-[11px] font-medium text-slate-700">
                        {valuation.lending_decision.risk_grade}
                      </span>
                    </div>

                    <div className="grid grid-cols-3 gap-3 rounded-lg border border-slate-100 bg-slate-50/70 p-3">
                      <div>
                        <p className="text-[11px] text-slate-500">Confidence Score</p>
                        <p className="mt-0.5 font-mono text-lg font-semibold text-slate-900">
                          {valuation.lending_decision.confidence_score}%{" "}
                          <span className="font-sans text-xs font-normal text-slate-500">
                            ({valuation.lending_decision.confidence_tier})
                          </span>
                        </p>
                      </div>
                      <div>
                        <p className="text-[11px] text-slate-500">Safe Loan Amount</p>
                        <p className="mt-0.5 font-mono text-lg font-semibold text-emerald-700">
                          {formatINR(valuation.lending_decision.safe_loan_amount_inr)}
                        </p>
                      </div>
                      <div>
                        <p className="text-[11px] text-slate-500">Recommended LTV</p>
                        <p className="mt-0.5 font-mono text-lg font-semibold text-slate-900">
                          {valuation.lending_decision.recommended_ltv_pct}%
                          {valuation.lending_decision.requested_ltv_pct !== null && (
                            <span className="ml-1 font-sans text-[11px] font-normal text-slate-500">
                              (Req: {valuation.lending_decision.requested_ltv_pct}%)
                            </span>
                          )}
                        </p>
                      </div>
                    </div>

                    <ul className="mt-3 space-y-1 text-xs text-slate-600">
                      {valuation.lending_decision.decision_reasons.map((r, i) => (
                        <li key={i} className="flex items-start gap-2">
                          <span className="mt-1.5 h-1 w-1 shrink-0 rounded-full bg-slate-400" />
                          <span>{r}</span>
                        </li>
                      ))}
                    </ul>
                  </div>

                  {/* SHAP Explainability + Geo Benchmarks */}
                  <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
                    {/* Top SHAP Drivers */}
                    <div className="rounded-xl border border-slate-200 bg-white p-5">
                      <h3 className="mb-3 text-sm font-semibold text-slate-900">
                        Top Price Drivers (SHAP)
                      </h3>
                      <div className="space-y-2.5">
                        {valuation.top_drivers.map((d) => (
                          <div key={d.feature} className="flex items-center justify-between text-xs">
                            <div className="flex items-center gap-2 truncate pr-2">
                              {d.direction === "positive" ? (
                                <ArrowUpRight className="h-3.5 w-3.5 shrink-0 text-emerald-600" />
                              ) : (
                                <ArrowDownRight className="h-3.5 w-3.5 shrink-0 text-rose-600" />
                              )}
                              <span className="truncate text-slate-700">{d.label}</span>
                            </div>
                            <span
                              className={`shrink-0 font-mono font-medium ${
                                d.direction === "positive" ? "text-emerald-700" : "text-rose-700"
                              }`}
                            >
                              {d.impact_inr >= 0 ? "+" : ""}
                              {formatINR(d.impact_inr)}
                            </span>
                          </div>
                        ))}
                      </div>
                    </div>

                    {/* Audit & Geo Benchmarks */}
                    <div className="rounded-xl border border-slate-200 bg-white p-5">
                      <div className="mb-3 flex items-center gap-2">
                        <MapPin className="h-4 w-4 text-slate-700" />
                        <h3 className="text-sm font-semibold text-slate-900">
                          Audit &amp; Geo-Spatial Signals
                        </h3>
                      </div>
                      <dl className="space-y-2 text-xs">
                        <div className="flex justify-between">
                          <dt className="text-slate-500">Govt Circle Rate (IGR)</dt>
                          <dd className="font-mono text-slate-900">
                            ₹{valuation.benchmarks.circle_rate_psf.toLocaleString("en-IN")}/sf (
                            {formatINR(valuation.benchmarks.circle_rate_total_inr)})
                          </dd>
                        </div>
                        <div className="flex justify-between">
                          <dt className="text-slate-500">Market / Circle Premium</dt>
                          <dd className="font-mono text-slate-900">
                            +{valuation.benchmarks.circle_rate_premium_pct}%
                          </dd>
                        </div>
                        <div className="flex justify-between">
                          <dt className="text-slate-500">OSM Metro / IT Hub</dt>
                          <dd className="font-mono text-slate-900">
                            {valuation.benchmarks.metro_dist_km} km / {valuation.benchmarks.it_hub_dist_km} km
                          </dd>
                        </div>
                        <div className="flex justify-between">
                          <dt className="text-slate-500">Satellite Green (NDVI)</dt>
                          <dd className="font-mono text-slate-900">
                            {valuation.benchmarks.ndvi_green_index.toFixed(2)} · POI {valuation.benchmarks.social_poi_score}/100
                          </dd>
                        </div>
                        <div className="flex justify-between">
                          <dt className="text-slate-500">12M Trend / Comps</dt>
                          <dd className="font-mono text-slate-900">
                            +{valuation.benchmarks.trend_12m_pct}% YoY · {valuation.benchmarks.tx_density} txns
                          </dd>
                        </div>
                      </dl>
                    </div>
                  </div>
                </>
              ) : (
                <div className="flex h-64 items-center justify-center rounded-xl border border-dashed border-slate-300 bg-white text-xs text-slate-500">
                  Running valuation model...
                </div>
              )}
            </section>
          </div>
        )}

        {/* TAB 2: BATCH PORTFOLIO */}
        {tab === "batch" && (
          <div className="space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-slate-200 bg-white p-5">
              <div>
                <h2 className="text-sm font-semibold text-slate-900">
                  Automated Batch Collateral Valuation
                </h2>
                <p className="text-xs text-slate-500">
                  Triage entire loan pipelines in milliseconds — route only low-confidence or high-ticket cases to physical valuers.
                </p>
              </div>
              <div className="flex items-center gap-2">
                <button
                  onClick={runSampleBatch}
                  disabled={batchLoading}
                  className="rounded-lg bg-slate-900 px-3.5 py-2 text-xs font-medium text-white hover:bg-slate-800 disabled:opacity-50"
                >
                  {batchLoading ? "Running..." : "Run Sample 5-Loan Portfolio"}
                </button>
                <label className="flex cursor-pointer items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 py-2 text-xs font-medium text-slate-700 hover:bg-slate-50">
                  <FileSpreadsheet className="h-3.5 w-3.5" />
                  Upload CSV
                  <input type="file" accept=".csv" onChange={handleCsvUpload} className="hidden" />
                </label>
              </div>
            </div>

            {batchResult && (
              <>
                <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
                  <div className="rounded-xl border border-slate-200 bg-white p-4">
                    <p className="text-xs text-slate-500">Portfolio Value</p>
                    <p className="mt-1 font-mono text-xl font-semibold text-slate-900">
                      {formatINR(batchResult.total_portfolio_value_inr)}
                    </p>
                  </div>
                  <div className="rounded-xl border border-slate-200 bg-white p-4">
                    <p className="text-xs text-slate-500">Auto-Approved (Desktop)</p>
                    <p className="mt-1 font-mono text-xl font-semibold text-emerald-700">
                      {batchResult.auto_approved_count} / {batchResult.count}
                    </p>
                  </div>
                  <div className="rounded-xl border border-slate-200 bg-white p-4">
                    <p className="text-xs text-slate-500">Hybrid Review</p>
                    <p className="mt-1 font-mono text-xl font-semibold text-amber-700">
                      {batchResult.hybrid_review_count}
                    </p>
                  </div>
                  <div className="rounded-xl border border-slate-200 bg-white p-4">
                    <p className="text-xs text-slate-500">Physical Required</p>
                    <p className="mt-1 font-mono text-xl font-semibold text-rose-700">
                      {batchResult.physical_required_count}
                    </p>
                  </div>
                </div>

                <div className="overflow-x-auto rounded-xl border border-slate-200 bg-white">
                  <table className="w-full text-left text-xs">
                    <thead className="border-b border-slate-200 bg-slate-50 text-slate-600">
                      <tr>
                        <th className="px-4 py-3 font-medium">Locality</th>
                        <th className="px-4 py-3 font-medium">Area</th>
                        <th className="px-4 py-3 font-medium">Fair Value</th>
                        <th className="px-4 py-3 font-medium">Safe Loan (LTV)</th>
                        <th className="px-4 py-3 font-medium">Confidence</th>
                        <th className="px-4 py-3 font-medium">Inspection Decision</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100">
                      {batchResult.results.map((r, idx) => (
                        <tr key={idx} className="hover:bg-slate-50/60">
                          <td className="px-4 py-3 font-medium text-slate-900">
                            {r.locality} <span className="text-slate-400">· {r.property_type}</span>
                          </td>
                          <td className="px-4 py-3 font-mono text-slate-700">{r.area_sqft} sf</td>
                          <td className="px-4 py-3 font-mono font-semibold text-slate-900">
                            {formatINR(r.estimated_price_inr)}
                          </td>
                          <td className="px-4 py-3 font-mono text-slate-700">
                            {formatINR(r.lending_decision.safe_loan_amount_inr)} (
                            {r.lending_decision.recommended_ltv_pct}%)
                          </td>
                          <td className="px-4 py-3 font-mono text-slate-700">
                            {r.lending_decision.confidence_score}%
                          </td>
                          <td className="px-4 py-3">
                            {physicalBadge(r.lending_decision.physical_valuation)}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </>
            )}
          </div>
        )}

        {/* TAB 3: MODEL ACCURACY & 6-PILLAR SOLUTION */}
        {tab === "architecture" && (
          <div className="space-y-5">
            {metrics && (
              <div className="rounded-xl border border-slate-200 bg-white p-5">
                <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <Layers className="h-4 w-4 text-slate-700" />
                    <h2 className="text-sm font-semibold text-slate-900">
                      Held-Out Test Benchmark: Multi-Source LightGBM vs. Baseline AVM
                    </h2>
                  </div>
                  <span className="rounded-full bg-emerald-50 px-2.5 py-1 text-xs font-medium text-emerald-700">
                    {metrics.mape_reduction_pct}% Lower Error (MAPE)
                  </span>
                </div>

                <div className="overflow-x-auto">
                  <table className="w-full text-left text-xs">
                    <thead className="border-b border-slate-200 bg-slate-50 text-slate-600">
                      <tr>
                        <th className="px-4 py-2.5 font-medium">Model</th>
                        <th className="px-4 py-2.5 font-medium">MAPE (Lower Better)</th>
                        <th className="px-4 py-2.5 font-medium">MdAPE</th>
                        <th className="px-4 py-2.5 font-medium">R²</th>
                        <th className="px-4 py-2.5 font-medium">Within ±10%</th>
                        <th className="px-4 py-2.5 font-medium">Within ±15%</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100 font-mono">
                      <tr>
                        <td className="px-4 py-3 font-sans font-medium text-slate-600">
                          Baseline AVM (Locality Median × Area)
                        </td>
                        <td className="px-4 py-3 text-slate-700">{metrics.baseline_avm.mape_pct}%</td>
                        <td className="px-4 py-3 text-slate-700">{metrics.baseline_avm.mdape_pct}%</td>
                        <td className="px-4 py-3 text-slate-700">{metrics.baseline_avm.r2}</td>
                        <td className="px-4 py-3 text-slate-700">{metrics.baseline_avm.within_10_pct}%</td>
                        <td className="px-4 py-3 text-slate-700">{metrics.baseline_avm.within_15_pct}%</td>
                      </tr>
                      <tr className="bg-emerald-50/40">
                        <td className="px-4 py-3 font-sans font-semibold text-slate-900">
                          PropVal LightGBM + Geo/Sat/Circle-Rate
                        </td>
                        <td className="px-4 py-3 font-semibold text-emerald-700">
                          {metrics.lightgbm_avm.mape_pct}%
                        </td>
                        <td className="px-4 py-3 font-semibold text-emerald-700">
                          {metrics.lightgbm_avm.mdape_pct}%
                        </td>
                        <td className="px-4 py-3 font-semibold text-emerald-700">
                          {metrics.lightgbm_avm.r2}
                        </td>
                        <td className="px-4 py-3 font-semibold text-emerald-700">
                          {metrics.lightgbm_avm.within_10_pct}%
                        </td>
                        <td className="px-4 py-3 font-semibold text-emerald-700">
                          {metrics.lightgbm_avm.within_15_pct}%
                        </td>
                      </tr>
                    </tbody>
                  </table>
                </div>

                <p className="mt-3 text-[11px] text-slate-500">
                  Pipeline cleaned {metrics.dataset.raw_records} raw records (removed{" "}
                  {metrics.dataset.duplicates_removed} duplicates &amp; {metrics.dataset.outliers_removed}{" "}
                  circle-rate/IQR outliers) → {metrics.dataset.clean_records} clean records (
                  {metrics.train_samples} train / {metrics.test_samples} test). P10–P90 empirical coverage:{" "}
                  {metrics.p10_p90_coverage_pct}%.
                </p>
              </div>
            )}

            {/* 6 Problem Statement Pillars */}
            <div className="grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-3">
              {[
                {
                  num: "01",
                  title: "Market Scope & Pan-India Rollout",
                  body: "Phase 1 covers residential apartments across 16 Bengaluru micro-markets. Phase 2 extends to Tier-1 metros (Mumbai, NCR, Hyderabad, Pune, Chennai) via regional circle-rate adapters. Phase 3 adds Tier-2/3 cities and commercial assets (office/retail) using rental-yield cap-rate models and transfer learning.",
                },
                {
                  num: "02",
                  title: "Multi-Source Data & Cleaning",
                  body: "Merges structured data (transactions, Kaveri/IGR circle rates, unit attributes) with unstructured/alt signals (OSM metro/IT/POI distances, Sentinel-2 NDVI green cover & built-up density, 12M micro-market trends, metro Phase 2/2A infra catalysts) via spatial joins, deduplication, and IQR outlier filtering.",
                },
                {
                  num: "03",
                  title: "AI/ML Model & Quantiles",
                  body: "LightGBM Regressor predicts price/sq.ft (P50) alongside P10 and P90 quantile models for calibrated uncertainty bands, outperforming traditional locality-median AVMs by capturing non-linear interactions (builder tier × metro proximity × age decay).",
                },
                {
                  num: "04",
                  title: "SHAP Explainability",
                  body: "Every valuation ships with a TreeExplainer SHAP breakdown in ₹ and %, a 0–100 confidence score decomposed into interval tightness, comparable density, circle-rate alignment, and RERA completeness so credit officers can audit every number.",
                },
                {
                  num: "05",
                  title: "Automation & Scale",
                  body: "Stateless FastAPI inference runs in <15ms per property and supports bulk CSV/JSON portfolio scoring, enabling straight-through processing with minimal manual intervention.",
                },
                {
                  num: "06",
                  title: "Lending Workflow Integration",
                  body: "Outputs RBI/NHB-aligned LTV caps, maximum safe loan amount, and a 3-tier inspection trigger (Auto-Approve Desktop vs. Hybrid Video vs. Full Physical) to cut turnaround time and valuation costs.",
                },
              ].map((item) => (
                <div key={item.num} className="rounded-xl border border-slate-200 bg-white p-5">
                  <span className="font-mono text-xs font-semibold text-slate-400">{item.num}</span>
                  <h3 className="mt-1 text-sm font-semibold text-slate-900">{item.title}</h3>
                  <p className="mt-2 text-xs leading-relaxed text-slate-600">{item.body}</p>
                </div>
              ))}
            </div>
          </div>
        )}
      </main>
    </div>
  );
}
