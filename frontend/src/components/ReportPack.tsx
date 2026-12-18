"use client";

import { useEffect, useState } from "react";
import { AnalyzeResponse, exportEvidencePack } from "@/lib/api";
import { Copy, Check, Download, ExternalLink, PhoneCall, MessageSquareWarning } from "lucide-react";

interface ReportPackProps {
  result: AnalyzeResponse;
  placementCellMode: boolean;
  rawFile?: File | null;
}

export default function ReportPack({
  result,
  placementCellMode,
  rawFile,
}: ReportPackProps) {
  const [summary, setSummary] = useState(result.incident_summary);
  const [copied, setCopied] = useState(false);
  const [copiedAdvisory, setCopiedAdvisory] = useState(false);
  const [downloading, setDownloading] = useState(false);
  const [bundleBytes, setBundleBytes] = useState<number | null>(null);
  const [exportError, setExportError] = useState<string | null>(null);

  useEffect(() => {
    setSummary(result.incident_summary);
    setBundleBytes(null);
    setExportError(null);
  }, [result]);

  const charCount = summary.length;
  const overLimit = charCount > 500;

  const handleCopy = async () => {
    await navigator.clipboard.writeText(summary);
    setCopied(true);
    setTimeout(() => setCopied(false), 1800);
  };

  const handleCopyAdvisory = async () => {
    await navigator.clipboard.writeText(result.campus_advisory);
    setCopiedAdvisory(true);
    setTimeout(() => setCopiedAdvisory(false), 1800);
  };

  const handleDownloadZip = async () => {
    setDownloading(true);
    setExportError(null);
    try {
      const { blob, byteSize } = await exportEvidencePack({
        result,
        editedSummary: summary,
        rawFile,
      });
      setBundleBytes(byteSize);
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = "offershield_evidence_pack.zip";
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
    } catch (err) {
      setExportError(err instanceof Error ? err.message : "Failed to export ZIP");
    } finally {
      setDownloading(false);
    }
  };

  return (
    <section className="paper-card p-6 md:p-8 space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-2 pb-4 border-b border-hairline">
        <div>
          <span className="font-mono text-[11px] uppercase tracking-widest text-ink-subtle">
            Step 04 · Official Complaint Pack
          </span>
          <h2 className="font-serif text-2xl text-ink mt-0.5">
            Ready-to-Submit Evidence Bundle
          </h2>
        </div>
        <span className="font-mono text-xs px-3 py-1 rounded-full bg-paper-alt border border-hairline text-ink-muted">
          Formatted for India limits · ≤500 chars &amp; ≤5 MB
        </span>
      </div>

      {/* <= 500-char Incident Summary */}
      <div className="space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <label className="text-sm font-medium text-ink">
            Incident Summary (for cybercrime.gov.in)
          </label>
          <span
            className={`font-mono text-xs px-2.5 py-0.5 rounded-full border ${
              overLimit
                ? "bg-red-50 text-red-800 border-red-200"
                : "bg-emerald-50 text-emerald-800 border-emerald-200"
            }`}
          >
            {charCount} / 500 chars
          </span>
        </div>

        <textarea
          rows={4}
          value={summary}
          onChange={(e) => setSummary(e.target.value)}
          className="paper-input w-full p-4 font-mono text-xs md:text-sm text-ink leading-relaxed"
        />

        <div className="flex flex-wrap items-center gap-3 pt-1">
          <button
            type="button"
            disabled={downloading}
            onClick={handleDownloadZip}
            className="btn-primary px-5 py-2.5 text-xs md:text-sm font-medium inline-flex items-center gap-2 disabled:opacity-40"
          >
            <Download className="w-4 h-4" />
            <span>{downloading ? "Packaging ZIP..." : "Download ≤5 MB Evidence ZIP"}</span>
          </button>

          <button
            type="button"
            onClick={handleCopy}
            className="btn-secondary px-4 py-2.5 text-xs md:text-sm font-medium inline-flex items-center gap-2"
          >
            {copied ? <Check className="w-4 h-4 text-emerald-700" /> : <Copy className="w-4 h-4" />}
            <span>{copied ? "Copied Summary" : "Copy ≤500-Char Summary"}</span>
          </button>

          {bundleBytes !== null && (
            <span className="font-mono text-xs px-3 py-1.5 rounded-full bg-paper-alt border border-hairline text-ink-muted">
              {(bundleBytes / 1024).toFixed(1)} KB / 5,120 KB
            </span>
          )}
        </div>
        {exportError && (
          <p className="text-xs text-red-700 font-medium">{exportError}</p>
        )}
      </div>

      {/* Placement-Cell Group Advisory */}
      {placementCellMode && (
        <div className="paper-subcard p-4 space-y-2.5">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <span className="text-xs font-medium text-ink flex items-center gap-1.5">
              <MessageSquareWarning className="w-4 h-4 text-ink-muted" />
              Campus Placement-Cell Advisory (WhatsApp / Telegram)
            </span>
            <button
              type="button"
              onClick={handleCopyAdvisory}
              className="btn-secondary px-3 py-1.5 text-xs font-medium inline-flex items-center gap-1.5"
            >
              {copiedAdvisory ? <Check className="w-3.5 h-3.5 text-emerald-700" /> : <Copy className="w-3.5 h-3.5" />}
              <span>{copiedAdvisory ? "Copied" : "Copy Advisory"}</span>
            </button>
          </div>
          <pre className="font-mono text-xs whitespace-pre-wrap bg-white border border-hairline rounded-lg p-3.5 text-ink-muted">
            {result.campus_advisory}
          </pre>
        </div>
      )}

      {/* Official Indian Reporting Channels */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-3.5 pt-2">
        <a
          href="https://cybercrime.gov.in"
          target="_blank"
          rel="noopener noreferrer"
          className="paper-subcard p-4 hover:bg-white hover:border-stone-400 transition-all flex flex-col justify-between gap-2"
        >
          <div className="flex items-center justify-between">
            <span className="font-semibold text-sm text-ink">cybercrime.gov.in</span>
            <ExternalLink className="w-4 h-4 text-ink-subtle" />
          </div>
          <p className="text-xs text-ink-muted leading-relaxed">
            National Cyber Crime Portal. Paste the ≤500-char summary &amp; attach the ≤5 MB ZIP.
          </p>
        </a>

        <a
          href="tel:1930"
          className="paper-subcard p-4 hover:bg-white hover:border-stone-400 transition-all flex flex-col justify-between gap-2"
        >
          <div className="flex items-center justify-between">
            <span className="font-semibold text-sm text-ink">Helpline 1930</span>
            <PhoneCall className="w-4 h-4 text-ink-subtle" />
          </div>
          <p className="text-xs text-ink-muted leading-relaxed">
            Immediate financial fraud helpline if any UPI or bank transfer was already made.
          </p>
        </a>

        <a
          href="https://sancharsaathi.gov.in/sfc/"
          target="_blank"
          rel="noopener noreferrer"
          className="paper-subcard p-4 hover:bg-white hover:border-stone-400 transition-all flex flex-col justify-between gap-2"
        >
          <div className="flex items-center justify-between">
            <span className="font-semibold text-sm text-ink">Sanchar Saathi Chakshu</span>
            <ExternalLink className="w-4 h-4 text-ink-subtle" />
          </div>
          <p className="text-xs text-ink-muted leading-relaxed">
            Report suspected fraud via <strong>Call, SMS, or WhatsApp</strong> (not email/Telegram).
          </p>
        </a>
      </div>
    </section>
  );
}
