"use client";

import { AnalyzeResponse } from "@/lib/api";
import { Globe, MailCheck, Clock, ShieldAlert, ShieldCheck, AlertTriangle } from "lucide-react";

interface RiskScorecardProps {
  result: AnalyzeResponse;
}

const INPUT_TYPE_LABELS: Record<string, string> = {
  email_or_text: "Text / Email",
  pdf: "PDF Document",
  image_ocr: "Screenshot OCR",
  url: "URL Check",
  text_file: "Text File",
};

export default function RiskScorecard({ result }: RiskScorecardProps) {
  const theme =
    result.verdict === "HIGH RISK"
      ? {
          bg: "bg-red-50/70",
          border: "border-red-200",
          pill: "bg-red-100 text-red-900 border-red-200",
          scoreText: "text-red-900",
          bar: "bg-red-500",
          Icon: ShieldAlert,
        }
      : result.verdict === "SUSPICIOUS"
      ? {
          bg: "bg-amber-50/70",
          border: "border-amber-200",
          pill: "bg-amber-100 text-amber-900 border-amber-200",
          scoreText: "text-amber-900",
          bar: "bg-amber-500",
          Icon: AlertTriangle,
        }
      : {
          bg: "bg-emerald-50/70",
          border: "border-emerald-200",
          pill: "bg-emerald-100 text-emerald-900 border-emerald-200",
          scoreText: "text-emerald-900",
          bar: "bg-emerald-500",
          Icon: ShieldCheck,
        };

  const VerdictIcon = theme.Icon;

  return (
    <section className="paper-card p-6 md:p-8 space-y-6">
      {/* Section Header */}
      <div className="flex flex-wrap items-center justify-between gap-2 pb-4 border-b border-hairline">
        <div>
          <span className="font-mono text-[11px] uppercase tracking-widest text-ink-subtle">
            Step 02 · Triage Scorecard
          </span>
          <h2 className="font-serif text-2xl text-ink mt-0.5">
            Deterministic Risk Assessment
          </h2>
        </div>

        <div className="flex items-center gap-2 font-mono text-xs text-ink-subtle">
          <span className="px-2.5 py-1 rounded-full bg-paper-alt border border-hairline inline-flex items-center gap-1.5 text-ink-muted">
            <Clock className="w-3 h-3" />
            {result.processing_ms} ms
          </span>
          <span className="px-2.5 py-1 rounded-full bg-paper-alt border border-hairline">
            {INPUT_TYPE_LABELS[result.input_type] || result.input_type} · {result.extracted_chars} chars
          </span>
        </div>
      </div>

      {result.ocr_warning && (
        <div className="rounded-xl bg-amber-50 border border-amber-200 px-4 py-3 text-xs text-amber-900">
          <strong>OCR Notice:</strong> {result.ocr_warning}
        </div>
      )}

      {/* Hero Score + Grounded Summary */}
      <div className="grid grid-cols-1 md:grid-cols-12 gap-5 items-stretch">
        <div
          className={`md:col-span-4 rounded-2xl border p-6 flex flex-col justify-between ${theme.bg} ${theme.border}`}
        >
          <div className="flex items-center justify-between">
            <span className="font-mono text-[11px] uppercase tracking-wider text-ink-muted">
              Risk Index
            </span>
            <VerdictIcon className={`w-5 h-5 ${theme.scoreText}`} />
          </div>

          <div className="my-4">
            <div className={`font-serif text-6xl leading-none tabular-nums ${theme.scoreText}`}>
              {result.risk_score}
              <span className="text-2xl font-sans font-normal text-ink-subtle"> / 100</span>
            </div>
            <div className="w-full h-2 rounded-full bg-white/80 border border-black/5 mt-4 overflow-hidden">
              <div
                className={`h-full rounded-full ${theme.bar} transition-all duration-500`}
                style={{ width: `${result.risk_score}%` }}
              />
            </div>
          </div>

          <span
            className={`inline-flex items-center w-fit px-3 py-1 rounded-full text-xs font-semibold border ${theme.pill}`}
          >
            {result.verdict}
          </span>
        </div>

        <div className="md:col-span-8 paper-subcard p-6 flex flex-col justify-between space-y-4">
          <div className="space-y-2">
            <span className="font-mono text-[11px] uppercase tracking-wider text-ink-subtle">
              Grounded Summary · {result.ai_explanation.mode}
            </span>
            <h3 className="text-lg font-semibold text-ink leading-snug">
              {result.ai_explanation.headline}
            </h3>
            <p className="text-sm text-ink-muted leading-relaxed">
              {result.ai_explanation.summary}
            </p>
          </div>

          <div className="rounded-xl bg-white border border-hairline px-4 py-3 text-xs text-ink leading-relaxed">
            <span className="font-semibold text-ink-muted uppercase tracking-wider text-[10px] block mb-0.5">
              Recommended Next Step
            </span>
            {result.ai_explanation.recommended_action}
          </div>
        </div>
      </div>

      {/* Category Breakdown */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3.5">
        {result.categories.map((cat) => {
          const pct = Math.min(100, Math.round((cat.score / cat.max_score) * 100));
          const barColor =
            cat.status === "CRITICAL"
              ? "bg-red-500"
              : cat.status === "WARNING"
              ? "bg-amber-500"
              : "bg-emerald-500";
          return (
            <div key={cat.category} className="paper-subcard p-4 space-y-2.5">
              <div className="flex items-center justify-between text-xs">
                <span className="font-medium text-ink">{cat.category}</span>
                <span className="font-mono text-ink-subtle tabular-nums">
                  {cat.score}/{cat.max_score}
                </span>
              </div>
              <div className="w-full h-1.5 rounded-full bg-paper-alt overflow-hidden">
                <div
                  className={`h-full rounded-full ${barColor}`}
                  style={{ width: `${pct}%` }}
                />
              </div>
            </div>
          );
        })}
      </div>

      {/* Domains & Email Header Telemetry */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
        <div className="paper-subcard p-4 space-y-2">
          <div className="font-medium text-ink-muted flex items-center gap-1.5">
            <Globe className="w-3.5 h-3.5" />
            <span>Extracted Domains ({result.detected_domains.length})</span>
          </div>
          {result.detected_domains.length > 0 ? (
            <div className="flex flex-wrap gap-1.5">
              {result.detected_domains.map((d) => (
                <span
                  key={d}
                  className="font-mono text-[11px] px-2.5 py-1 rounded-md bg-white border border-hairline text-ink"
                >
                  {d}
                </span>
              ))}
            </div>
          ) : (
            <p className="text-ink-subtle">No domains found in the submitted text.</p>
          )}
        </div>

        <div className="paper-subcard p-4 space-y-2">
          <div className="font-medium text-ink-muted flex items-center gap-1.5">
            <MailCheck className="w-3.5 h-3.5" />
            <span>Email Header Authentication</span>
          </div>
          {result.header_check.has_headers ? (
            <div className="flex flex-wrap gap-2 font-mono text-[11px]">
              <span className="px-2.5 py-1 rounded-md bg-white border border-hairline">
                SPF: <strong>{result.header_check.spf_status || "n/a"}</strong>
              </span>
              <span className="px-2.5 py-1 rounded-md bg-white border border-hairline">
                DKIM: <strong>{result.header_check.dkim_status || "n/a"}</strong>
              </span>
              <span className="px-2.5 py-1 rounded-md bg-white border border-hairline">
                DMARC: <strong>{result.header_check.dmarc_status || "n/a"}</strong>
              </span>
            </div>
          ) : (
            <p className="text-ink-subtle">
              No raw email headers detected (paste full headers to inspect SPF/DKIM).
            </p>
          )}
        </div>
      </div>
    </section>
  );
}
