"""Optional grounded LLM JSON explainer with 100% deterministic fallback."""

import json
import os
from typing import List

import httpx

from app.schemas import AIExplanation, Finding, Verdict


def _deterministic_explanation(
    verdict: Verdict, risk_score: int, findings: List[Finding]
) -> AIExplanation:
    """Build a deterministic, rule-grounded explanation without any external API key."""
    if not findings:
        return AIExplanation(
            mode="deterministic",
            headline="No obvious scam indicators detected in deterministic checks.",
            summary=(
                "OfferShield found no spoofed recruiter domains, upfront payment demands, "
                "or high-pressure urgency phrases. Still verify the offer via your college "
                "placement cell or official company career portal."
            ),
            grounded_quotes=[],
            recommended_action="Verify offer ID on the official company careers portal before signing.",
        )

    top_titles = [f.title for f in findings[:3]]
    quotes = [f.quoted_line for f in findings if f.quoted_line][:4]

    if verdict == Verdict.HIGH_RISK:
        headline = f"HIGH RISK ({risk_score}/100): Strong fake-offer indicators detected."
        action = (
            "DO NOT pay any fee or share Aadhaar/PAN/bank details. "
            "Download the ≤5 MB evidence pack below and report on cybercrime.gov.in or call 1930."
        )
    elif verdict == Verdict.SUSPICIOUS:
        headline = f"SUSPICIOUS ({risk_score}/100): Unverified channels or pressure tactics found."
        action = (
            "Pause before replying. Confirm directly with your placement cell or the company's "
            "official careers email."
        )
    else:
        headline = f"LOW RISK ({risk_score}/100): Minor informational signals only."
        action = "Proceed cautiously and double-check sender domain authenticity."

    summary = (
        f"Deterministic checks flagged {len(findings)} signal(s): "
        + "; ".join(top_titles)
        + "."
    )

    return AIExplanation(
        mode="deterministic",
        headline=headline,
        summary=summary,
        grounded_quotes=quotes,
        recommended_action=action,
    )


async def generate_grounded_explanation(
    verdict: Verdict,
    risk_score: int,
    findings: List[Finding],
    extracted_text: str,
) -> AIExplanation:
    """Use Gemini JSON mode if GEMINI_API_KEY is set; otherwise return deterministic fallback."""
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key or not findings:
        return _deterministic_explanation(verdict, risk_score, findings)

    quotes_payload = [
        {
            "rule": f.rule_id,
            "severity": f.severity.value,
            "quote": f.quoted_line,
            "reason": f.explanation,
        }
        for f in findings[:6]
    ]

    prompt = (
        "You are OfferShield's cybersecurity explainer. Summarize why this job/internship offer "
        "received its deterministic risk score. STRICT RULE: Only cite facts and exact quotes "
        "present in the findings below. Do not invent domains, fees, or facts.\n"
        f"Verdict: {verdict.value} | Score: {risk_score}/100\n"
        f"Findings JSON: {json.dumps(quotes_payload)}\n"
        f"Excerpt: {extracted_text[:1000]}\n\n"
        "Return strict JSON with keys: headline (string), summary (string, max 2 sentences), "
        "grounded_quotes (list of strings from findings), recommended_action (string, 1 sentence)."
    )

    url = (
        "https://generativelanguage.googleapis.com/v1beta/models/"
        f"gemini-2.0-flash:generateContent?key={api_key}"
    )

    try:
        async with httpx.AsyncClient(timeout=8.0) as client:
            resp = await client.post(
                url,
                json={
                    "contents": [{"parts": [{"text": prompt}]}],
                    "generationConfig": {
                        "response_mime_type": "application/json",
                        "temperature": 0.1,
                    },
                },
            )
            resp.raise_for_status()
            data = resp.json()
            raw_text = data["candidates"][0]["content"]["parts"][0]["text"]
            parsed = json.loads(raw_text)
            return AIExplanation(
                mode="gemini",
                headline=str(parsed.get("headline", ""))[:160]
                or f"{verdict.value} ({risk_score}/100)",
                summary=str(parsed.get("summary", ""))[:500],
                grounded_quotes=[str(q) for q in parsed.get("grounded_quotes", [])][:4],
                recommended_action=str(parsed.get("recommended_action", ""))[:240],
            )
    except Exception:
        return _deterministic_explanation(verdict, risk_score, findings)
