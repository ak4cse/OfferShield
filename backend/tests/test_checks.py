"""Pytest suite for OfferShield deterministic checks, packager limits, and 20-sample benchmark."""

import json
import zipfile
import io
from pathlib import Path

import pytest

from app.checks import (
    check_domain_spoofing,
    compute_score_and_categories,
    extract_domains_and_urls,
    inspect_email_headers,
    run_regex_checks,
)
from app.packager import (
    MAX_SUMMARY_CHARS,
    MAX_ZIP_BYTES,
    build_evidence_zip,
    build_incident_summary,
    redact_pii,
)
from app.schemas import ExportPackRequest, Verdict

FIXTURES_PATH = Path(__file__).parent / "fixtures" / "samples.json"


def _evaluate_text(text: str):
    domains, urls = extract_domains_and_urls(text)
    _, hdr_findings = inspect_email_headers(text)
    dom_findings = check_domain_spoofing(domains, text)
    reg_findings = run_regex_checks(text)
    all_findings = []
    seen = set()
    for f in dom_findings + reg_findings + hdr_findings:
        if f.rule_id not in seen:
            seen.add(f.rule_id)
            all_findings.append(f)
    score, verdict, categories = compute_score_and_categories(all_findings)
    return score, verdict, all_findings, domains


def test_domain_spoofing_detection():
    text = "Contact hr@tcs-careers-india.com or inf0sys@gmail.com"
    domains, _ = extract_domains_and_urls(text)
    findings = check_domain_spoofing(domains, text)
    rule_ids = {f.rule_id for f in findings}
    assert "DOMAIN_SPOOF" in rule_ids
    assert "FREE_WEBMAIL_HR" in rule_ids


def test_header_spf_dkim_failure():
    raw_email = (
        "From: hr@amaz0n-hiring.com\n"
        "Return-Path: bounce@evil.ru\n"
        "Authentication-Results: mx.google.com; spf=fail; dkim=fail; dmarc=fail\n\n"
        "Offer letter attached."
    )
    hdr, findings = inspect_email_headers(raw_email)
    assert hdr.has_headers is True
    assert hdr.spf_status == "fail"
    assert hdr.dkim_status == "fail"
    assert hdr.mismatch is True
    assert len(findings) == 3


def test_packager_500_char_and_5mb_limits():
    long_text = "Fake TCS offer " * 100
    score, verdict, findings, domains = _evaluate_text(
        "Pay Rs 1500 registration fee via UPI to tcs.hr@okicici. Contact hr@tcs-fake.com"
    )
    summary = build_incident_summary(verdict, score, findings, domains, [])
    assert len(summary) <= MAX_SUMMARY_CHARS
    assert len(summary) > 20

    # Simulate oversized attachment (>5 MB) to verify auto-trimming guarantee
    import base64

    oversized = base64.b64encode(b"A" * (6 * 1024 * 1024)).decode("ascii")
    zip_bytes = build_evidence_zip(
        ExportPackRequest(
            risk_score=score,
            verdict=verdict,
            input_type="pdf",
            incident_summary=summary + " " + long_text,
            findings=findings,
            detected_domains=domains,
            extracted_preview="Sample preview",
            raw_evidence_base64=oversized,
            raw_evidence_filename="huge.pdf",
        )
    )
    assert len(zip_bytes) <= MAX_ZIP_BYTES
    with zipfile.ZipFile(io.BytesIO(zip_bytes), "r") as zf:
        names = zf.namelist()
        assert "report.txt" in names
        assert "analysis.json" in names


def test_20_sample_benchmark_accuracy():
    samples = json.loads(FIXTURES_PATH.read_text(encoding="utf-8"))
    assert len(samples) >= 20
    correct = 0
    for sample in samples:
        _, verdict, _, _ = _evaluate_text(sample["text"])
        if verdict.value == sample["expected_verdict"]:
            correct += 1
    accuracy = correct / len(samples)
    assert accuracy >= 0.90, f"Expected >=90% accuracy on 20-sample benchmark, got {accuracy:.1%}"


def test_pii_redaction():
    raw = "Aadhaar: 1234 5678 9012, PAN: ABCDE1234F, Mobile: +91 9876543210"
    masked = redact_pii(raw)
    assert "1234 5678 9012" not in masked
    assert "ABCDE1234F" not in masked
    assert "9876543210" not in masked
    assert "[REDACTED-AADHAAR]" in masked
    assert "[REDACTED-PAN]" in masked
    assert "[REDACTED-PHONE]" in masked


def test_real_world_ibm_incentive_campus_scam():
    text = (
        "From: gauri.1251080076@vit.edu\n"
        "Exclusive Opportunity for CU Students | Rs 5,000 Govt. Incentive - IBM Career Program\n"
        "Limited Seats: Only 20 slots are allocated to your college. First-come, first-served.\n"
        "100% Placement Assistance. Official WhatsApp Community: JOIN THE OFFICIAL COMMUNITY\n"
        "Make sure you secure your slot before the scholarship batch closes today."
    )
    score, verdict, findings, _ = _evaluate_text(text)
    rule_ids = {f.rule_id for f in findings}
    assert "COMPANY_MISMATCH" in rule_ids
    assert "URGENCY_PRESSURE" in rule_ids
    assert "INCENTIVE_PLACEMENT_BAIT" in rule_ids
    assert verdict == Verdict.HIGH_RISK
    assert score >= 65
