"use client";

import { useEffect, useRef, useState } from "react";
import Header from "@/components/Header";
import UploadPanel from "@/components/UploadPanel";
import RiskScorecard from "@/components/RiskScorecard";
import FindingsList from "@/components/FindingsList";
import ReportPack from "@/components/ReportPack";
import {
  AnalyzeResponse,
  BatchAnalyzeResponse,
  analyzeBatch,
  analyzeOffer,
} from "@/lib/api";

export default function HomePage() {
  const [placementCellMode, setPlacementCellMode] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<AnalyzeResponse | null>(null);
  const [batchResult, setBatchResult] = useState<BatchAnalyzeResponse | null>(null);
  const [lastRawFile, setLastRawFile] = useState<File | null>(null);
  const resultsRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (result || batchResult) {
      resultsRef.current?.scrollIntoView({ behavior: "smooth", block: "start" });
    }
  }, [result, batchResult]);

  const handleAnalyzeSingle = async (params: {
    file?: File | null;
    text?: string;
    url?: string;
  }) => {
    setLoading(true);
    setError(null);
    setBatchResult(null);
    setLastRawFile(params.file || null);
    try {
      const data = await analyzeOffer(params);
      setResult(data);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Could not reach OfferShield backend API."
      );
    } finally {
      setLoading(false);
    }
  };

  const handleAnalyzeBatch = async (
    items: { label: string; text?: string; url?: string }[]
  ) => {
    setLoading(true);
    setError(null);
    setResult(null);
    try {
      const data = await analyzeBatch(items);
      setBatchResult(data);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Batch triage failed. Check backend connection."
      );
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen flex flex-col">
      <Header
        placementCellMode={placementCellMode}
        onTogglePlacementCell={() => setPlacementCellMode((prev) => !prev)}
      />

      <main className="max-w-5xl w-full mx-auto px-5 py-8 md:py-10 space-y-7 flex-1">
        <UploadPanel
          placementCellMode={placementCellMode}
          loading={loading}
          onAnalyzeSingle={handleAnalyzeSingle}
          onAnalyzeBatch={handleAnalyzeBatch}
        />

        {error && (
          <div className="rounded-xl bg-red-50 border border-red-200 px-5 py-4 text-xs md:text-sm text-red-900">
            <strong>Unable to complete check:</strong> {error}
          </div>
        )}

        {batchResult && (
          <section ref={resultsRef} className="paper-card p-6 md:p-8 space-y-5 scroll-mt-24">
            <div className="flex flex-wrap items-center justify-between gap-2 pb-4 border-b border-hairline">
              <div>
                <span className="font-mono text-[11px] uppercase tracking-widest text-ink-subtle">
                  Placement-Cell Mode
                </span>
                <h2 className="font-serif text-2xl text-ink mt-0.5">
                  Batch Triage ({batchResult.total} Offers)
                </h2>
              </div>

              <div className="flex flex-wrap gap-2 font-mono text-xs">
                <span className="px-2.5 py-1 rounded-full bg-red-50 text-red-800 border border-red-200">
                  High Risk: {batchResult.high_risk_count}
                </span>
                <span className="px-2.5 py-1 rounded-full bg-amber-50 text-amber-800 border border-amber-200">
                  Suspicious: {batchResult.suspicious_count}
                </span>
                <span className="px-2.5 py-1 rounded-full bg-emerald-50 text-emerald-800 border border-emerald-200">
                  Safe: {batchResult.safe_count}
                </span>
              </div>
            </div>

            <div className="space-y-2.5">
              {batchResult.results.map((item, idx) => {
                const badge =
                  item.verdict === "HIGH RISK"
                    ? "bg-red-50 text-red-800 border-red-200"
                    : item.verdict === "SUSPICIOUS"
                    ? "bg-amber-50 text-amber-800 border-amber-200"
                    : "bg-emerald-50 text-emerald-800 border-emerald-200";
                return (
                  <div
                    key={`${item.label}-${idx}`}
                    className="paper-subcard p-4 flex flex-wrap items-center justify-between gap-3"
                  >
                    <div>
                      <p className="font-semibold text-sm text-ink">{item.label}</p>
                      <p className="font-mono text-xs text-ink-subtle mt-0.5">
                        Flags:{" "}
                        {item.top_flags.length > 0
                          ? item.top_flags
                              .map((f) =>
                                f
                                  .toLowerCase()
                                  .replace(/_/g, " ")
                                  .replace(/\b\w/g, (c) => c.toUpperCase())
                              )
                              .join(", ")
                          : "None"}{" "}
                        · {item.processing_ms} ms
                      </p>
                    </div>
                    <div className="flex items-center gap-2.5 font-mono text-xs">
                      <span className="px-2.5 py-1 rounded-md bg-white border border-hairline text-ink">
                        {item.risk_score}/100
                      </span>
                      <span className={`px-3 py-1 rounded-full border ${badge}`}>
                        {item.verdict}
                      </span>
                    </div>
                  </div>
                );
              })}
            </div>
          </section>
        )}

        {result && (
          <div ref={resultsRef} className="space-y-7 scroll-mt-24">
            <RiskScorecard result={result} />
            <FindingsList findings={result.findings} urlTraces={result.url_traces} />
            <ReportPack
              result={result}
              placementCellMode={placementCellMode}
              rawFile={lastRawFile}
            />
          </div>
        )}
      </main>

      <footer className="border-t border-hairline bg-paper/80 mt-12">
        <div className="max-w-5xl mx-auto px-5 py-5 flex flex-wrap items-center justify-between gap-2 text-xs text-ink-subtle">
          <span>
            <strong className="text-ink font-medium">OfferShield</strong> · Team UnderDevelopers (DevSprint 2027)
          </span>
          <span className="font-mono text-[11px]">
            Deterministic Security First · Zero Login · Stateless
          </span>
        </div>
      </footer>
    </div>
  );
}
