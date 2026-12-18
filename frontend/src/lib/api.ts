export type Verdict = "SAFE" | "SUSPICIOUS" | "HIGH RISK";
export type Severity = "CRITICAL" | "HIGH" | "MEDIUM" | "LOW" | "INFO";

export interface Finding {
  rule_id: string;
  category: string;
  title: string;
  severity: Severity;
  points: number;
  quoted_line: string;
  explanation: string;
}

export interface CategoryScore {
  category: string;
  score: number;
  max_score: number;
  status: string;
}

export interface UrlTrace {
  original_url: string;
  final_url: string;
  hops: string[];
  is_shortener: boolean;
  error?: string | null;
}

export interface HeaderCheckResult {
  has_headers: boolean;
  from_domain?: string | null;
  return_path_domain?: string | null;
  spf_status?: string | null;
  dkim_status?: string | null;
  dmarc_status?: string | null;
  mismatch: boolean;
}

export interface AIExplanation {
  mode: string;
  headline: string;
  summary: string;
  grounded_quotes: string[];
  recommended_action: string;
}

export interface AnalyzeResponse {
  risk_score: number;
  verdict: Verdict;
  input_type: string;
  extracted_chars: number;
  processing_ms: number;
  ocr_warning?: string | null;
  detected_domains: string[];
  url_traces: UrlTrace[];
  header_check: HeaderCheckResult;
  categories: CategoryScore[];
  findings: Finding[];
  ai_explanation: AIExplanation;
  incident_summary: string;
  summary_char_count: number;
  campus_advisory: string;
  extracted_preview: string;
}

export interface BatchItemResult {
  label: string;
  risk_score: number;
  verdict: Verdict;
  top_flags: string[];
  processing_ms: number;
}

export interface BatchAnalyzeResponse {
  total: number;
  high_risk_count: number;
  suspicious_count: number;
  safe_count: number;
  results: BatchItemResult[];
}

const API_BASE =
  process.env.NEXT_PUBLIC_API_URL?.replace(/\/$/, "") || "http://localhost:8000";

export async function analyzeOffer(params: {
  file?: File | null;
  text?: string;
  url?: string;
}): Promise<AnalyzeResponse> {
  const formData = new FormData();
  if (params.file) formData.append("file", params.file);
  if (params.text) formData.append("text", params.text);
  if (params.url) formData.append("url", params.url);

  const res = await fetch(`${API_BASE}/api/analyze`, {
    method: "POST",
    body: formData,
  });

  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: "Analysis failed" }));
    throw new Error(err.detail || `Server error (${res.status})`);
  }
  return res.json();
}

export async function analyzeBatch(
  items: { label: string; text?: string; url?: string }[]
): Promise<BatchAnalyzeResponse> {
  const res = await fetch(`${API_BASE}/api/analyze-batch`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ items }),
  });

  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: "Batch triage failed" }));
    throw new Error(err.detail || `Server error (${res.status})`);
  }
  return res.json();
}

export async function exportEvidencePack(params: {
  result: AnalyzeResponse;
  editedSummary: string;
  rawFile?: File | null;
}): Promise<{ blob: Blob; byteSize: number }> {
  let rawBase64: string | undefined;
  let rawFilename: string | undefined;

  if (params.rawFile) {
    rawFilename = params.rawFile.name;
    const buf = await params.rawFile.arrayBuffer();
    const bytes = new Uint8Array(buf);
    let binary = "";
    for (let i = 0; i < bytes.length; i++) {
      binary += String.fromCharCode(bytes[i]);
    }
    rawBase64 = btoa(binary);
  }

  const res = await fetch(`${API_BASE}/api/export-pack`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      risk_score: params.result.risk_score,
      verdict: params.result.verdict,
      input_type: params.result.input_type,
      incident_summary: params.editedSummary,
      findings: params.result.findings,
      detected_domains: params.result.detected_domains,
      url_traces: params.result.url_traces,
      extracted_preview: params.result.extracted_preview,
      raw_evidence_base64: rawBase64,
      raw_evidence_filename: rawFilename,
    }),
  });

  if (!res.ok) {
    throw new Error(`Export failed (${res.status})`);
  }

  const blob = await res.blob();
  const headerBytes = res.headers.get("X-Bundle-Bytes");
  return {
    blob,
    byteSize: headerBytes ? parseInt(headerBytes, 10) : blob.size,
  };
}
