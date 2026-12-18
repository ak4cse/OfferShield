"use client";

import { useRef, useState } from "react";
import {
  FileUp,
  FileText,
  Link2,
  Layers,
  ArrowRight,
  Sparkles,
} from "lucide-react";

export type InputTab = "file" | "text" | "url" | "batch";

interface UploadPanelProps {
  placementCellMode: boolean;
  loading: boolean;
  onAnalyzeSingle: (params: {
    file?: File | null;
    text?: string;
    url?: string;
  }) => void;
  onAnalyzeBatch: (items: { label: string; text?: string; url?: string }[]) => void;
}

const SAMPLE_FAKE_SCAM = `CONGRATULATIONS! TCS CAMPUS DRIVE 2027
You are SELECTED WITHOUT INTERVIEW for Software Engineer Trainee.
Contact HR on WhatsApp only: +91-9876500000 or hr@tcs-careers-india.com
To confirm your joining slot, pay refundable registration & laptop deposit of Rs. 1,500 via UPI to tcs.onboarding@okicici within 4 hours.
Send your Aadhaar card & PAN card copy immediately. Offer expires today!
Portal: https://bit.ly/tcs-offer-2027`;

const SAMPLE_SPOOF_HEADER = `From: "Amazon University Recruiting" <hr@amaz0n-hiring.com>
Return-Path: <bounce@mailer-xyz99.ru>
Authentication-Results: mx.google.com; spf=fail smtp.mailfrom=mailer-xyz99.ru; dkim=fail; dmarc=fail
Subject: Direct Internship Selection - Action Required

Dear Candidate, you are shortlisted directly from resume. Pay Rs. 1200 processing fee within 2 hours via PhonePe to receive your Amazon offer letter.`;

const SAMPLE_LEGIT_OFFER = `From: "Infosys Talent Acquisition" <talent.acquisition@infosys.com>
Return-Path: <talent.acquisition@infosys.com>
Authentication-Results: mx.google.com; spf=pass; dkim=pass; dmarc=pass
Subject: Infosys Systems Engineer Offer Letter

Dear Candidate,
Following your technical and HR interview rounds, we are pleased to extend an offer for Systems Engineer at Infosys.
Please log in to https://infytq.infosys.com to review and accept your offer.
Note: Infosys never charges any fee at any stage of recruitment.`;

const SAMPLE_BATCH_TEXT = `TCS WhatsApp Forward | Selected without interview! Pay Rs 1500 registration fee via UPI tcs.hr@okicici within 3 hours.
---
Infosys Official | Following your technical & HR interviews, view your offer at https://infytq.infosys.com (talent.acquisition@infosys.com).
---
Google STEP Telegram | 100% guaranteed internship! Chat on Telegram @google_hr_india and pay Rs 2500 laptop deposit.`;

export default function UploadPanel({
  placementCellMode,
  loading,
  onAnalyzeSingle,
  onAnalyzeBatch,
}: UploadPanelProps) {
  const [activeTab, setActiveTab] = useState<InputTab>("text");
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [pastedText, setPastedText] = useState<string>("");
  const [urlInput, setUrlInput] = useState<string>("");
  const [batchInput, setBatchInput] = useState<string>(SAMPLE_BATCH_TEXT);
  const fileRef = useRef<HTMLInputElement>(null);

  const handleSingleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (activeTab === "file" && selectedFile) {
      onAnalyzeSingle({ file: selectedFile });
    } else if (activeTab === "text" && pastedText.trim()) {
      onAnalyzeSingle({ text: pastedText.trim() });
    } else if (activeTab === "url" && urlInput.trim()) {
      onAnalyzeSingle({ url: urlInput.trim() });
    }
  };

  const handleBatchSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    const chunks = batchInput
      .split(/\n---\n/)
      .map((c) => c.trim())
      .filter(Boolean);
    const items = chunks.map((chunk, idx) => {
      const pipeIdx = chunk.indexOf("|");
      if (pipeIdx > 0 && pipeIdx < 45) {
        return {
          label: chunk.slice(0, pipeIdx).trim(),
          text: chunk.slice(pipeIdx + 1).trim(),
        };
      }
      return { label: `Forwarded Offer #${idx + 1}`, text: chunk };
    });
    if (items.length > 0) {
      onAnalyzeBatch(items);
    }
  };

  const loadPreset = (sample: string) => {
    setActiveTab("text");
    setPastedText(sample);
    onAnalyzeSingle({ text: sample });
  };

  return (
    <section className="paper-card p-6 md:p-8 space-y-6">
      {/* Editorial Intro + Segmented Tabs */}
      <div className="flex flex-col md:flex-row md:items-end justify-between gap-4">
        <div>
          <span className="font-mono text-[11px] uppercase tracking-widest text-ink-subtle">
            Step 01 · Evidence Intake
          </span>
          <h1 className="font-serif text-3xl md:text-4xl text-ink mt-1 leading-tight">
            Verify an offer before you pay or share IDs.
          </h1>
          <p className="text-sm text-ink-muted mt-1.5 max-w-2xl">
            Drop an offer PDF, WhatsApp screenshot, email header, or link. OfferShield runs
            deterministic domain, header, and fee-trap checks in milliseconds.
          </p>
        </div>
      </div>

      {/* Calm Segmented Pill Control */}
      <div className="inline-flex flex-wrap gap-1 p-1.5 rounded-xl bg-paper-alt border border-hairline">
        <button
          type="button"
          onClick={() => setActiveTab("text")}
          className={`px-3.5 py-2 rounded-lg text-xs font-medium inline-flex items-center gap-2 transition-all ${
            activeTab === "text"
              ? "bg-white text-ink shadow-sm border border-hairline"
              : "text-ink-muted hover:text-ink"
          }`}
        >
          <FileText className="w-3.5 h-3.5" />
          Paste Text / Email Header
        </button>
        <button
          type="button"
          onClick={() => setActiveTab("file")}
          className={`px-3.5 py-2 rounded-lg text-xs font-medium inline-flex items-center gap-2 transition-all ${
            activeTab === "file"
              ? "bg-white text-ink shadow-sm border border-hairline"
              : "text-ink-muted hover:text-ink"
          }`}
        >
          <FileUp className="w-3.5 h-3.5" />
          Upload PDF / Screenshot
        </button>
        <button
          type="button"
          onClick={() => setActiveTab("url")}
          className={`px-3.5 py-2 rounded-lg text-xs font-medium inline-flex items-center gap-2 transition-all ${
            activeTab === "url"
              ? "bg-white text-ink shadow-sm border border-hairline"
              : "text-ink-muted hover:text-ink"
          }`}
        >
          <Link2 className="w-3.5 h-3.5" />
          Check URL
        </button>
        {placementCellMode && (
          <button
            type="button"
            onClick={() => setActiveTab("batch")}
            className={`px-3.5 py-2 rounded-lg text-xs font-medium inline-flex items-center gap-2 transition-all ${
              activeTab === "batch"
                ? "bg-white text-ink shadow-sm border border-hairline"
                : "text-ink-muted hover:text-ink"
            }`}
          >
            <Layers className="w-3.5 h-3.5" />
            Batch Screen
          </button>
        )}
      </div>

      {/* Form Area */}
      {activeTab === "batch" && placementCellMode ? (
        <form onSubmit={handleBatchSubmit} className="space-y-4">
          <div className="paper-subcard px-4 py-3 text-xs text-ink-muted leading-relaxed">
            Separate forwarded campus offers with{" "}
            <code className="inline-block whitespace-nowrap font-mono text-ink bg-paper-alt px-1.5 py-0.5 rounded">
              ---
            </code>{" "}
            on its own line. Optional prefix:{" "}
            <code className="inline-block whitespace-nowrap font-mono text-ink bg-paper-alt px-1.5 py-0.5 rounded">
              Label | Offer text
            </code>.
          </div>
          <textarea
            rows={7}
            value={batchInput}
            onChange={(e) => setBatchInput(e.target.value)}
            placeholder="Paste multiple forwarded offers separated by ---"
            className="paper-input w-full p-4 font-mono text-xs md:text-sm text-ink leading-relaxed"
          />
          <div className="flex justify-end">
            <button
              type="submit"
              disabled={loading || !batchInput.trim()}
              className="btn-primary px-5 py-3 text-sm font-medium inline-flex items-center gap-2 disabled:opacity-40"
            >
              <span>{loading ? "Screening batch..." : "Run Batch Triage"}</span>
              <ArrowRight className="w-4 h-4" />
            </button>
          </div>
        </form>
      ) : (
        <form onSubmit={handleSingleSubmit} className="space-y-4">
          {activeTab === "file" && (
            <div
              onClick={() => fileRef.current?.click()}
              className="rounded-xl border border-dashed border-stone-400 bg-paper/70 hover:bg-paper-alt/80 transition-colors p-10 text-center cursor-pointer"
            >
              <input
                ref={fileRef}
                type="file"
                accept=".pdf,.png,.jpg,.jpeg,.webp,.txt"
                className="hidden"
                onChange={(e) => setSelectedFile(e.target.files?.[0] || null)}
              />
              <div className="w-11 h-11 rounded-full bg-white border border-hairline flex items-center justify-center mx-auto mb-3 shadow-sm">
                <FileUp className="w-5 h-5 text-ink-muted" />
              </div>
              {selectedFile ? (
                <div>
                  <p className="font-medium text-sm text-ink">{selectedFile.name}</p>
                  <p className="font-mono text-xs text-ink-subtle mt-1">
                    {(selectedFile.size / 1024).toFixed(1)} KB · Processed in memory only
                  </p>
                </div>
              ) : (
                <div>
                  <p className="font-medium text-sm text-ink">
                    Click to choose an Offer PDF or WhatsApp/Telegram screenshot
                  </p>
                  <p className="text-xs text-ink-subtle mt-1">
                    PDF, PNG, JPG, WEBP up to 10 MB · Deleted immediately after scan
                  </p>
                </div>
              )}
            </div>
          )}

          {activeTab === "text" && (
            <textarea
              rows={6}
              value={pastedText}
              onChange={(e) => setPastedText(e.target.value)}
              placeholder="Paste the WhatsApp/Telegram message, offer letter text, or raw email headers (From, Return-Path, Authentication-Results)..."
              className="paper-input w-full p-4 font-mono text-xs md:text-sm text-ink leading-relaxed"
            />
          )}

          {activeTab === "url" && (
            <div className="space-y-2">
              <input
                type="text"
                value={urlInput}
                onChange={(e) => setUrlInput(e.target.value)}
                placeholder="https://bit.ly/suspicious-offer or https://tcs-careers-india.com/apply"
                className="paper-input w-full px-4 py-3.5 font-mono text-sm text-ink"
              />
              <p className="text-xs text-ink-subtle">
                Safely traces shortened links (up to 5 hops) with private-IP SSRF protection.
              </p>
            </div>
          )}

          {/* Action Bar: Soft Sample Presets + Primary CTA */}
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pt-2 border-t border-hairline">
            <div className="flex flex-wrap items-center gap-2">
              <span className="text-xs text-ink-subtle inline-flex items-center gap-1 mr-1">
                <Sparkles className="w-3.5 h-3.5" />
                Try a sample:
              </span>
              <button
                type="button"
                disabled={loading}
                onClick={() => loadPreset(SAMPLE_FAKE_SCAM)}
                className="px-3 py-1.5 rounded-full text-xs font-medium bg-red-50/70 text-red-800 border border-red-200/80 hover:bg-red-100/70 transition-colors"
              >
                Fake TCS Scam
              </button>
              <button
                type="button"
                disabled={loading}
                onClick={() => loadPreset(SAMPLE_SPOOF_HEADER)}
                className="px-3 py-1.5 rounded-full text-xs font-medium bg-amber-50/80 text-amber-900 border border-amber-200/80 hover:bg-amber-100/70 transition-colors"
              >
                Spoofed Email Header
              </button>
              <button
                type="button"
                disabled={loading}
                onClick={() => loadPreset(SAMPLE_LEGIT_OFFER)}
                className="px-3 py-1.5 rounded-full text-xs font-medium bg-emerald-50/80 text-emerald-800 border border-emerald-200/80 hover:bg-emerald-100/70 transition-colors"
              >
                Legit Infosys Offer
              </button>
            </div>

            <button
              type="submit"
              disabled={
                loading ||
                (activeTab === "file" && !selectedFile) ||
                (activeTab === "text" && !pastedText.trim()) ||
                (activeTab === "url" && !urlInput.trim())
              }
              className="btn-primary px-6 py-3 text-sm font-medium inline-flex items-center justify-center gap-2 disabled:opacity-40 shrink-0"
            >
              <span>{loading ? "Analyzing offer..." : "Run Verification"}</span>
              <ArrowRight className="w-4 h-4" />
            </button>
          </div>
        </form>
      )}
    </section>
  );
}
