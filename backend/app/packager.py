"""Official complaint evidence packager: <=500-char summary & <=5 MB ZIP bundle."""

import base64
import io
import json
import re
import zipfile
from datetime import datetime, timezone
from typing import List

from app.schemas import ExportPackRequest, Finding, UrlTrace, Verdict

MAX_SUMMARY_CHARS = 500
MAX_ZIP_BYTES = 5 * 1024 * 1024  # 5 MB strict limit for cybercrime.gov.in

AADHAAR_REGEX = re.compile(r"\b\d{4}[\s-]?\d{4}[\s-]?\d{4}\b")
PAN_REGEX = re.compile(r"\b[A-Z]{5}\d{4}[A-Z]\b")
PHONE_REGEX = re.compile(r"(?:\+91[\s-]?)?\b[6-9]\d{9}\b")


def redact_pii(text: str) -> str:
    """Mask sensitive Indian PII (Aadhaar, PAN, personal mobile numbers) before exporting."""
    if not text:
        return text
    masked = AADHAAR_REGEX.sub("[REDACTED-AADHAAR]", text)
    masked = PAN_REGEX.sub("[REDACTED-PAN]", masked)
    masked = PHONE_REGEX.sub("[REDACTED-PHONE]", masked)
    return masked


def trim_to_limit(text: str, limit: int = MAX_SUMMARY_CHARS) -> str:
    """Trim text cleanly at word boundary to stay strictly within character limit."""
    cleaned = " ".join(text.split())
    if len(cleaned) <= limit:
        return cleaned
    cutoff = cleaned[: limit - 3].rsplit(" ", 1)[0]
    return (cutoff + "...")[:limit]


def build_incident_summary(
    verdict: Verdict,
    risk_score: int,
    findings: List[Finding],
    detected_domains: List[str],
    url_traces: List[UrlTrace],
) -> str:
    """Build a <=500-character incident summary formatted for cybercrime.gov.in."""
    domain_str = ", ".join(detected_domains[:3]) if detected_domains else "unknown sender"
    flag_names = ", ".join(f.rule_id for f in findings[:4]) if findings else "NONE"
    first_quote = ""
    for f in findings:
        if f.quoted_line:
            first_quote = f.quoted_line[:110]
            break

    short_dest = ""
    for t in url_traces:
        if t.final_url != t.original_url:
            short_dest = f" Link {t.original_url} -> {t.final_url}."
            break

    draft = (
        f"Suspected fake job/internship scam offer (OfferShield {verdict.value} {risk_score}/100). "
        f"Domains: {domain_str}. Flags: {flag_names}.{short_dest} "
    )
    if first_quote:
        draft += f'Evidence: "{first_quote}". '
    draft += "No payment/IDs shared; reporting to prevent student fraud."

    return trim_to_limit(draft, MAX_SUMMARY_CHARS)


def build_campus_advisory(
    verdict: Verdict,
    risk_score: int,
    findings: List[Finding],
    detected_domains: List[str],
) -> str:
    """Build a Placement-Cell advisory message ready to forward to student WhatsApp/Telegram groups."""
    domains = ", ".join(detected_domains[:3]) if detected_domains else "Unverified sender"
    flags = "\n".join(f"- {f.title}" for f in findings[:4]) if findings else "- No major red flags found"
    return (
        f"[PLACEMENT CELL ADVISORY - OFFERSHIELD]\n"
        f"Verdict: {verdict.value} ({risk_score}/100)\n"
        f"Sender/Domains: {domains}\n"
        f"Key Signals:\n{flags}\n"
        f"Action: Do NOT pay registration/laptop fees or share Aadhaar/PAN until verified with Placement Cell."
    )


def build_evidence_zip(payload: ExportPackRequest) -> bytes:
    """Generate a <=5 MB compressed ZIP evidence bundle for cybercrime reporting."""
    summary_500 = trim_to_limit(redact_pii(payload.incident_summary), MAX_SUMMARY_CHARS)
    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")

    report_lines = [
        "================================================================",
        "OFFERSHIELD — CYBERCRIME COMPLAINT EVIDENCE REPORT",
        "================================================================",
        f"Generated At   : {timestamp}",
        f"Verdict        : {payload.verdict.value} ({payload.risk_score}/100)",
        f"Input Type     : {payload.input_type}",
        f"Domains Found  : {', '.join(payload.detected_domains) or 'None'}",
        "",
        "--- 500-CHAR INCIDENT SUMMARY (READY FOR CYBERCRIME.GOV.IN) ---",
        summary_500,
        f"(Length: {len(summary_500)} / {MAX_SUMMARY_CHARS} chars)",
        "",
        "--- DETERMINISTIC SECURITY FINDINGS ---",
    ]
    if payload.findings:
        for idx, f in enumerate(payload.findings, start=1):
            report_lines.append(
                f"{idx}. [{f.severity.value}] {f.title} (+{f.points} pts | {f.rule_id})"
            )
            if f.quoted_line:
                report_lines.append(f'   Quote: "{redact_pii(f.quoted_line)}"')
            report_lines.append(f"   Why  : {f.explanation}")
    else:
        report_lines.append("No deterministic scam flags triggered.")

    if payload.url_traces:
        report_lines.append("")
        report_lines.append("--- URL REDIRECT TRACES ---")
        for t in payload.url_traces:
            report_lines.append(f"- {t.original_url} -> {t.final_url} (shortener={t.is_shortener})")

    if payload.extracted_preview:
        report_lines.append("")
        report_lines.append("--- REDACTED EXTRACTED TEXT EXCERPT ---")
        report_lines.append(redact_pii(payload.extracted_preview[:4000]))

    report_text = "\n".join(report_lines)

    analysis_json = json.dumps(
        {
            "generated_at": timestamp,
            "verdict": payload.verdict.value,
            "risk_score": payload.risk_score,
            "incident_summary_500": summary_500,
            "detected_domains": payload.detected_domains,
            "findings": [
                {**f.model_dump(), "quoted_line": redact_pii(f.quoted_line)}
                for f in payload.findings
            ],
            "url_traces": [t.model_dump() for t in payload.url_traces],
        },
        indent=2,
    )

    def _create_zip(include_raw: bool, raw_bytes: bytes = b"", raw_name: str = "") -> bytes:
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, mode="w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
            zf.writestr("report.txt", report_text.encode("utf-8"))
            zf.writestr("analysis.json", analysis_json.encode("utf-8"))
            if include_raw and raw_bytes and raw_name:
                safe_name = raw_name.replace("/", "_").replace("\\", "_")
                zf.writestr(f"evidence/{safe_name}", raw_bytes)
        return buf.getvalue()

    raw_bytes = b""
    raw_name = payload.raw_evidence_filename or "uploaded_evidence.bin"
    if payload.raw_evidence_base64:
        try:
            raw_bytes = base64.b64decode(payload.raw_evidence_base64)
        except Exception:
            raw_bytes = b""

    zip_bytes = _create_zip(include_raw=bool(raw_bytes), raw_bytes=raw_bytes, raw_name=raw_name)
    if len(zip_bytes) > MAX_ZIP_BYTES:
        # Drop oversized binary attachment so the bundle stays strictly <= 5 MB
        zip_bytes = _create_zip(include_raw=False)

    return zip_bytes
