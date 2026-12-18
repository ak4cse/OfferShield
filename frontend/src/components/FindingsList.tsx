"use client";

import { Finding, UrlTrace } from "@/lib/api";
import { ShieldCheck, ExternalLink, Quote } from "lucide-react";

interface FindingsListProps {
  findings: Finding[];
  urlTraces: UrlTrace[];
}

export default function FindingsList({ findings, urlTraces }: FindingsListProps) {
  return (
    <section className="paper-card p-6 md:p-8 space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-2 pb-4 border-b border-hairline">
        <div>
          <span className="font-mono text-[11px] uppercase tracking-widest text-ink-subtle">
            Step 03 · Evidence Breakdown
          </span>
          <h2 className="font-serif text-2xl text-ink mt-0.5">
            Triggered Signals ({findings.length})
          </h2>
        </div>
        <span className="font-mono text-xs text-ink-subtle">
          Auditable Rule Engine
        </span>
      </div>

      {findings.length === 0 ? (
        <div className="rounded-xl bg-emerald-50/70 border border-emerald-200 p-5 flex items-center gap-3.5">
          <ShieldCheck className="w-6 h-6 text-emerald-700 shrink-0" />
          <div>
            <p className="font-semibold text-sm text-emerald-950">
              All deterministic scam checks passed
            </p>
            <p className="text-xs text-emerald-800/90 mt-0.5">
              No lookalike domains, upfront fee demands, UPI traps, or artificial urgency phrases were found.
            </p>
          </div>
        </div>
      ) : (
        <div className="space-y-3.5">
          {findings.map((f) => {
            const accent =
              f.severity === "CRITICAL"
                ? "border-l-red-500"
                : f.severity === "HIGH"
                ? "border-l-amber-500"
                : "border-l-stone-400";
            const pill =
              f.severity === "CRITICAL"
                ? "bg-red-50 text-red-800 border-red-200"
                : f.severity === "HIGH"
                ? "bg-amber-50 text-amber-800 border-amber-200"
                : "bg-stone-100 text-stone-700 border-stone-200";

            return (
              <div
                key={f.rule_id}
                className={`paper-subcard border-l-[3px] ${accent} p-4 md:p-5 space-y-2.5`}
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex flex-wrap items-center gap-2.5">
                    <span
                      className={`font-mono text-[10px] font-semibold uppercase px-2 py-0.5 rounded-full border ${pill}`}
                    >
                      {f.severity}
                    </span>
                    <h3 className="font-semibold text-sm md:text-base text-ink">
                      {f.title}
                    </h3>
                  </div>
                  <span className="font-mono text-xs text-ink-subtle">
                    +{f.points} pts · {f.rule_id}
                  </span>
                </div>

                {f.quoted_line && (
                  <div className="rounded-lg bg-paper-alt/80 border border-hairline px-3.5 py-2.5 font-mono text-xs text-ink break-all flex items-start gap-2">
                    <Quote className="w-3.5 h-3.5 text-ink-subtle shrink-0 mt-0.5" />
                    <span>{f.quoted_line}</span>
                  </div>
                )}

                <p className="text-xs md:text-sm text-ink-muted leading-relaxed">
                  {f.explanation}
                </p>
              </div>
            );
          })}
        </div>
      )}

      {urlTraces.length > 0 && (
        <div className="pt-2 space-y-2.5">
          <h4 className="font-mono text-[11px] uppercase tracking-wider text-ink-subtle">
            URL Redirect Trace ({urlTraces.length})
          </h4>
          <div className="space-y-2">
            {urlTraces.map((trace) => (
              <div
                key={trace.original_url}
                className="paper-subcard p-3.5 font-mono text-xs space-y-1"
              >
                <div className="flex flex-wrap items-center gap-2">
                  <ExternalLink className="w-3.5 h-3.5 text-ink-subtle shrink-0" />
                  <span className="text-ink break-all">{trace.original_url}</span>
                  {trace.final_url !== trace.original_url ? (
                    <>
                      <span className="text-ink-subtle">→</span>
                      <span className="bg-white border border-hairline rounded px-2 py-0.5 text-ink break-all">
                        {trace.final_url}
                      </span>
                    </>
                  ) : (
                    <span className="text-ink-subtle">(Final URL unchanged)</span>
                  )}
                  {trace.is_shortener && (
                    <span className="bg-amber-50 text-amber-800 border border-amber-200 rounded-full px-2 py-0.5 text-[10px]">
                      Shortener
                    </span>
                  )}
                </div>
                {trace.error && (
                  <p className="text-ink-subtle text-[11px]">Note: {trace.error}</p>
                )}
              </div>
            ))}
          </div>
        </div>
      )}
    </section>
  );
}
