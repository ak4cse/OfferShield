"""OfferShield FastAPI application — stateless fake job/internship scam triage engine."""

import os
import time
from typing import List, Optional

from fastapi import FastAPI, File, Form, HTTPException, Response, UploadFile
from fastapi.middleware.cors import CORSMiddleware

from app.ai_explainer import generate_grounded_explanation
from app.checks import (
    check_domain_spoofing,
    compute_score_and_categories,
    extract_domains_and_urls,
    inspect_email_headers,
    run_regex_checks,
    trace_urls,
)
from app.extractor import extract_from_image, extract_from_pdf, normalize_url
from app.packager import (
    build_campus_advisory,
    build_evidence_zip,
    build_incident_summary,
)
from app.schemas import (
    AnalyzeResponse,
    BatchAnalyzeRequest,
    BatchAnalyzeResponse,
    BatchItemResult,
    ExportPackRequest,
    Finding,
    Verdict,
)

app = FastAPI(
    title="OfferShield API",
    description="Stateless automated fake job & internship scam triage and reporting engine.",
    version="1.0.0",
)

allowed_origins = os.getenv("ALLOWED_ORIGINS", "*").split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in allowed_origins],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["X-Bundle-Bytes", "Content-Disposition"],
)


async def _run_full_pipeline(
    extracted_text: str,
    input_type: str,
    ocr_warning: Optional[str],
    start_ts: float,
) -> AnalyzeResponse:
    domains, urls = extract_domains_and_urls(extracted_text)
    header_check, header_findings = inspect_email_headers(extracted_text)
    domain_findings = check_domain_spoofing(domains, extracted_text)
    regex_findings = run_regex_checks(extracted_text)
    url_traces, url_findings = await trace_urls(urls)

    # Combine & deduplicate by rule_id
    all_findings: List[Finding] = []
    seen_rules = set()
    for f in domain_findings + regex_findings + header_findings + url_findings:
        if f.rule_id not in seen_rules:
            seen_rules.add(f.rule_id)
            all_findings.append(f)

    risk_score, verdict, categories = compute_score_and_categories(all_findings)
    ai_explanation = await generate_grounded_explanation(
        verdict, risk_score, all_findings, extracted_text
    )
    incident_summary = build_incident_summary(
        verdict, risk_score, all_findings, domains, url_traces
    )
    campus_advisory = build_campus_advisory(verdict, risk_score, all_findings, domains)
    elapsed_ms = max(1, int((time.perf_counter() - start_ts) * 1000))

    return AnalyzeResponse(
        risk_score=risk_score,
        verdict=verdict,
        input_type=input_type,
        extracted_chars=len(extracted_text),
        processing_ms=elapsed_ms,
        ocr_warning=ocr_warning,
        detected_domains=domains,
        url_traces=url_traces,
        header_check=header_check,
        categories=categories,
        findings=all_findings,
        ai_explanation=ai_explanation,
        incident_summary=incident_summary,
        summary_char_count=len(incident_summary),
        campus_advisory=campus_advisory,
        extracted_preview=extracted_text[:2500],
    )


@app.get("/health")
async def health():
    return {"status": "ok", "service": "offershield", "stateless": True}


@app.post("/api/analyze", response_model=AnalyzeResponse)
async def analyze_offer(
    file: Optional[UploadFile] = File(default=None),
    text: Optional[str] = Form(default=None),
    url: Optional[str] = Form(default=None),
):
    """Statelessly analyze an uploaded PDF/image, pasted text/email headers, or URL."""
    start_ts = time.perf_counter()
    extracted_text = ""
    input_type = "text"
    ocr_warning: Optional[str] = None

    if file is not None and file.filename:
        raw_bytes = await file.read()
        if len(raw_bytes) > 10 * 1024 * 1024:
            raise HTTPException(status_code=413, detail="Uploaded file exceeds 10 MB limit.")
        fname = file.filename.lower()
        if fname.endswith(".pdf"):
            input_type = "pdf"
            extracted_text, ocr_warning = extract_from_pdf(raw_bytes)
        elif fname.endswith((".png", ".jpg", ".jpeg", ".webp")):
            input_type = "image_ocr"
            extracted_text, ocr_warning = extract_from_image(raw_bytes)
        else:
            input_type = "text_file"
            extracted_text = raw_bytes.decode("utf-8", errors="replace")
        # Explicitly drop reference to raw_bytes
        del raw_bytes
    elif url and url.strip():
        input_type = "url"
        extracted_text = normalize_url(url)
    elif text and text.strip():
        input_type = "email_or_text"
        extracted_text = text.strip()
    else:
        raise HTTPException(
            status_code=400,
            detail="Provide a PDF/image file, pasted text/email headers, or a URL to analyze.",
        )

    if not extracted_text and ocr_warning:
        # Return a clean response with the OCR warning so the UI can guide the user
        return await _run_full_pipeline("", input_type, ocr_warning, start_ts)

    return await _run_full_pipeline(extracted_text, input_type, ocr_warning, start_ts)


@app.post("/api/analyze-batch", response_model=BatchAnalyzeResponse)
async def analyze_batch(payload: BatchAnalyzeRequest):
    """Placement-Cell Mode: screen up to 25 forwarded offers in one stateless pass."""
    results: List[BatchItemResult] = []
    high_risk = 0
    suspicious = 0
    safe = 0

    for item in payload.items:
        t0 = time.perf_counter()
        content = normalize_url(item.url) if item.url else (item.text or "").strip()
        res = await _run_full_pipeline(content, "batch_item", None, t0)
        if res.verdict == Verdict.HIGH_RISK:
            high_risk += 1
        elif res.verdict == Verdict.SUSPICIOUS:
            suspicious += 1
        else:
            safe += 1
        results.append(
            BatchItemResult(
                label=item.label,
                risk_score=res.risk_score,
                verdict=res.verdict,
                top_flags=[f.rule_id for f in res.findings[:3]],
                processing_ms=res.processing_ms,
            )
        )

    return BatchAnalyzeResponse(
        total=len(results),
        high_risk_count=high_risk,
        suspicious_count=suspicious,
        safe_count=safe,
        results=results,
    )


@app.post("/api/export-pack")
async def export_pack(payload: ExportPackRequest):
    """Generate and stream a <=5 MB ZIP complaint evidence pack."""
    zip_bytes = build_evidence_zip(payload)
    return Response(
        content=zip_bytes,
        media_type="application/zip",
        headers={
            "Content-Disposition": 'attachment; filename="offershield_evidence_pack.zip"',
            "X-Bundle-Bytes": str(len(zip_bytes)),
        },
    )
