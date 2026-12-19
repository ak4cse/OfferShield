"""Deterministic cybersecurity checks: domain spoofing, headers, URL tracing, and scam regexes."""

import ipaddress
import re
import socket
from email.parser import HeaderParser
from typing import Dict, List, Optional, Set, Tuple
from urllib.parse import urlparse

import httpx

from app.known_domains import (
    ALL_OFFICIAL_DOMAINS,
    FREE_WEBMAIL_DOMAINS,
    OFFICIAL_COMPANY_DOMAINS,
    URL_SHORTENER_DOMAINS,
)
from app.schemas import (
    CategoryScore,
    Finding,
    HeaderCheckResult,
    Severity,
    UrlTrace,
    Verdict,
)

EMAIL_REGEX = re.compile(r"\b[A-Za-z0-9._%+-]+@([A-Za-z0-9.-]+\.[A-Za-z]{2,})\b")
URL_REGEX = re.compile(r"\bhttps?://[^\s<>\"')\]]+", re.IGNORECASE)
BARE_URL_REGEX = re.compile(
    r"\b(?:bit\.ly|tinyurl\.com|rb\.gy|cutt\.ly|t\.co|shorturl\.at)/[A-Za-z0-9_-]+\b",
    re.IGNORECASE,
)


def _levenshtein(a: str, b: str) -> int:
    """Compute Levenshtein edit distance between two strings."""
    if a == b:
        return 0
    if not a:
        return len(b)
    if not b:
        return len(a)
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, start=1):
        curr = [i]
        for j, cb in enumerate(b, start=1):
            cost = 0 if ca == cb else 1
            curr.append(min(curr[j - 1] + 1, prev[j] + 1, prev[j - 1] + cost))
        prev = curr
    return prev[-1]


def _normalize_homoglyphs(domain: str) -> str:
    """Normalize common visual homoglyph substitutions (0->o, 1->l, rn->m)."""
    return (
        domain.lower()
        .replace("0", "o")
        .replace("1", "l")
        .replace("3", "e")
        .replace("5", "s")
        .replace("rn", "m")
    )


def _is_official_domain(domain: str) -> bool:
    """Check if domain is an exact official domain or valid subdomain of one."""
    d = domain.lower().strip(".")
    if d.startswith("www."):
        d = d[4:]
    if d in ALL_OFFICIAL_DOMAINS:
        return True
    return any(d.endswith("." + official) for official in ALL_OFFICIAL_DOMAINS)


def _find_matching_line(text: str, pattern: re.Pattern) -> str:
    """Return the first trimmed line matching the regex pattern (up to 180 chars)."""
    for line in text.splitlines():
        if pattern.search(line):
            cleaned = line.strip()
            return cleaned[:180] + ("..." if len(cleaned) > 180 else "")
    match = pattern.search(text)
    if match:
        start = max(0, match.start() - 30)
        end = min(len(text), match.end() + 50)
        return text[start:end].replace("\n", " ").strip()
    return ""


def extract_domains_and_urls(text: str) -> Tuple[List[str], List[str]]:
    """Extract unique domains (from emails & URLs) and full URLs from text."""
    domains: Set[str] = set()
    urls: List[str] = []
    seen_urls: Set[str] = set()

    for match in EMAIL_REGEX.finditer(text):
        domains.add(match.group(1).lower().lstrip("www."))

    for match in URL_REGEX.finditer(text):
        raw_url = match.group(0).rstrip(".,;:")
        if raw_url not in seen_urls:
            seen_urls.add(raw_url)
            urls.append(raw_url)
        parsed = urlparse(raw_url)
        if parsed.hostname:
            domains.add(parsed.hostname.lower().lstrip("www."))

    for match in BARE_URL_REGEX.finditer(text):
        raw_url = "https://" + match.group(0)
        if raw_url not in seen_urls:
            seen_urls.add(raw_url)
            urls.append(raw_url)
        parsed = urlparse(raw_url)
        if parsed.hostname:
            domains.add(parsed.hostname.lower().lstrip("www."))

    return sorted(domains), urls[:5]


def check_domain_spoofing(domains: List[str], text: str) -> List[Finding]:
    """Detect lookalike/typosquatted domains and free-webmail HR impersonation."""
    findings: List[Finding] = []
    seen_rules: Set[str] = set()
    text_lower = text.lower()

    for domain in domains:
        if _is_official_domain(domain) or domain in URL_SHORTENER_DOMAINS:
            continue

        if domain in FREE_WEBMAIL_DOMAINS:
            if "FREE_WEBMAIL_HR" not in seen_rules:
                seen_rules.add("FREE_WEBMAIL_HR")
                quote = _find_matching_line(text, re.compile(re.escape(domain), re.IGNORECASE))
                findings.append(
                    Finding(
                        rule_id="FREE_WEBMAIL_HR",
                        category="Domain & Identity",
                        title="Free Webmail Used for Official HR/Offer",
                        severity=Severity.HIGH,
                        points=25,
                        quoted_line=quote or f"Sender/contact uses @{domain}",
                        explanation=(
                            f"Legitimate corporate recruiters do not send official offer letters from "
                            f"free consumer email providers (@{domain})."
                        ),
                    )
                )
            continue

        # Check typosquatting / brand-keyword spoofing against official domains
        norm_domain = _normalize_homoglyphs(domain)
        domain_sld = domain.split(".")[0]
        norm_sld = norm_domain.split(".")[0]

        for company, official_set in OFFICIAL_COMPANY_DOMAINS.items():
            company_token = re.sub(r"[^a-z0-9]", "", company.lower().split("/")[0])
            for official in official_set:
                official_sld = official.split(".")[0]
                dist_full = _levenshtein(norm_domain, official)
                dist_sld = _levenshtein(norm_sld, official_sld)
                contains_brand = (
                    len(company_token) >= 3
                    and company_token in domain_sld
                    and not _is_official_domain(domain)
                )
                if (
                    (0 < dist_full <= 2)
                    or (len(official_sld) >= 4 and 0 < dist_sld <= 1)
                    or contains_brand
                ):
                    if "DOMAIN_SPOOF" not in seen_rules:
                        seen_rules.add("DOMAIN_SPOOF")
                        quote = _find_matching_line(
                            text, re.compile(re.escape(domain), re.IGNORECASE)
                        )
                        findings.append(
                            Finding(
                                rule_id="DOMAIN_SPOOF",
                                category="Domain & Identity",
                                title=f"Lookalike / Spoofed {company} Domain Detected",
                                severity=Severity.CRITICAL,
                                points=35,
                                quoted_line=quote or domain,
                                explanation=(
                                    f"Domain '{domain}' closely mimics official {company} domain "
                                    f"'{official}' (typosquatting or brand-impersonation pattern)."
                                ),
                            )
                        )
                    break

    # Also check if a major company is named in the offer text while no official domain is present
    has_non_official_domain = any(
        not _is_official_domain(d) and d not in URL_SHORTENER_DOMAINS for d in domains
    )
    if ("FREE_WEBMAIL_HR" in seen_rules or has_non_official_domain) and "COMPANY_MISMATCH" not in seen_rules:
        for company in OFFICIAL_COMPANY_DOMAINS:
            token = company.lower().split("/")[0].strip()
            if re.search(rf"\b{re.escape(token)}\b", text_lower):
                seen_rules.add("COMPANY_MISMATCH")
                findings.append(
                    Finding(
                        rule_id="COMPANY_MISMATCH",
                        category="Domain & Identity",
                        title=f"Claims to Represent {company} via Unverified Domain",
                        severity=Severity.CRITICAL,
                        points=25,
                        quoted_line=_find_matching_line(
                            text, re.compile(rf"\b{re.escape(token)}\b", re.IGNORECASE)
                        ),
                        explanation=(
                            f"The message references {company} but originates from an unverified "
                            f"or non-official domain instead of an official {company} domain."
                        ),
                    )
                )
                break

    return findings


def inspect_email_headers(text: str) -> Tuple[HeaderCheckResult, List[Finding]]:
    """Parse raw email headers for SPF/DKIM/DMARC failures and From/Return-Path mismatches."""
    header_markers = ("From:", "Received-SPF:", "Authentication-Results:", "Return-Path:", "DKIM-Signature:")
    if not any(marker.lower() in text.lower() for marker in header_markers):
        return HeaderCheckResult(has_headers=False), []

    parser = HeaderParser()
    msg = parser.parsestr(text)

    from_hdr = msg.get("From", "") or ""
    return_path = msg.get("Return-Path", "") or ""
    auth_results = (msg.get("Authentication-Results", "") or "").lower()
    received_spf = (msg.get("Received-SPF", "") or "").lower()

    from_match = EMAIL_REGEX.search(from_hdr)
    rp_match = EMAIL_REGEX.search(return_path)
    from_domain = from_match.group(1).lower() if from_match else None
    rp_domain = rp_match.group(1).lower() if rp_match else None

    spf_status = None
    if "spf=fail" in auth_results or "fail" in received_spf:
        spf_status = "fail"
    elif "spf=softfail" in auth_results or "softfail" in received_spf:
        spf_status = "softfail"
    elif "spf=pass" in auth_results or "pass" in received_spf:
        spf_status = "pass"

    dkim_status = None
    if "dkim=fail" in auth_results:
        dkim_status = "fail"
    elif "dkim=pass" in auth_results:
        dkim_status = "pass"

    dmarc_status = None
    if "dmarc=fail" in auth_results:
        dmarc_status = "fail"
    elif "dmarc=pass" in auth_results:
        dmarc_status = "pass"

    mismatch = bool(from_domain and rp_domain and from_domain != rp_domain)

    result = HeaderCheckResult(
        has_headers=True,
        from_domain=from_domain,
        return_path_domain=rp_domain,
        spf_status=spf_status,
        dkim_status=dkim_status,
        dmarc_status=dmarc_status,
        mismatch=mismatch,
    )

    findings: List[Finding] = []
    if spf_status in ("fail", "softfail"):
        findings.append(
            Finding(
                rule_id="SPF_FAIL",
                category="Links & Headers",
                title=f"Email SPF Verification Failed ({spf_status.upper()})",
                severity=Severity.CRITICAL,
                points=25,
                quoted_line=_find_matching_line(
                    text, re.compile(r"(Authentication-Results|Received-SPF):", re.IGNORECASE)
                ),
                explanation="The sending server is not authorized to send email for the claimed domain.",
            )
        )
    if dkim_status == "fail" or dmarc_status == "fail":
        findings.append(
            Finding(
                rule_id="DKIM_DMARC_FAIL",
                category="Links & Headers",
                title="DKIM / DMARC Authentication Failed",
                severity=Severity.HIGH,
                points=20,
                quoted_line=_find_matching_line(
                    text, re.compile(r"(dkim=fail|dmarc=fail)", re.IGNORECASE)
                ),
                explanation="Email cryptographic signature or DMARC alignment failed, indicating likely spoofing.",
            )
        )
    if mismatch:
        findings.append(
            Finding(
                rule_id="HEADER_MISMATCH",
                category="Links & Headers",
                title="From Domain Differs from Return-Path",
                severity=Severity.HIGH,
                points=15,
                quoted_line=f"From: @{from_domain} | Return-Path: @{rp_domain}",
                explanation="The visible sender domain does not match the actual bounce/return-path domain.",
            )
        )

    return result, findings


def _is_safe_public_host(hostname: Optional[str]) -> bool:
    """Prevent SSRF by blocking localhost and private/reserved IP ranges."""
    if not hostname:
        return False
    lower = hostname.lower()
    if lower in ("localhost", "127.0.0.1", "::1") or lower.endswith(".local"):
        return False
    try:
        ip_str = socket.gethostbyname(hostname)
        ip_obj = ipaddress.ip_address(ip_str)
        return not (
            ip_obj.is_private
            or ip_obj.is_loopback
            or ip_obj.is_link_local
            or ip_obj.is_reserved
            or ip_obj.is_multicast
        )
    except Exception:
        # If DNS resolution fails, don't crash; let httpx handle or report cleanly
        return True


async def trace_urls(urls: List[str]) -> Tuple[List[UrlTrace], List[Finding]]:
    """Safely expand shortened URLs without following unsafe/private redirects."""
    traces: List[UrlTrace] = []
    findings: List[Finding] = []
    seen_rules: Set[str] = set()

    async with httpx.AsyncClient(timeout=4.0, follow_redirects=False) as client:
        for url in urls[:3]:
            parsed = urlparse(url)
            host = (parsed.hostname or "").lower().lstrip("www.")
            is_short = host in URL_SHORTENER_DOMAINS
            hops = [url]
            current = url
            err: Optional[str] = None

            if is_short and "URL_SHORTENER" not in seen_rules:
                seen_rules.add("URL_SHORTENER")
                findings.append(
                    Finding(
                        rule_id="URL_SHORTENER",
                        category="Links & Headers",
                        title="Obfuscated / Shortened URL Detected",
                        severity=Severity.MEDIUM,
                        points=15,
                        quoted_line=url,
                        explanation=(
                            f"Shortened link ({host}) hides the true destination domain, a common "
                            f"technique in WhatsApp/SMS phishing offers."
                        ),
                    )
                )

            for _ in range(5):
                cur_host = urlparse(current).hostname
                if not _is_safe_public_host(cur_host):
                    err = "Blocked unsafe/private redirect target"
                    break
                try:
                    resp = await client.head(current)
                    if resp.status_code in (400, 403, 405, 501):
                        async with client.stream("GET", current) as get_resp:
                            status_code = get_resp.status_code
                            loc = get_resp.headers.get("location")
                    else:
                        status_code = resp.status_code
                        loc = resp.headers.get("location")

                    if status_code in (301, 302, 303, 307, 308) and loc:
                        if loc.startswith("/"):
                            p = urlparse(current)
                            loc = f"{p.scheme}://{p.netloc}{loc}"
                        hops.append(loc)
                        current = loc
                    else:
                        break
                except Exception as exc:
                    err = f"Could not resolve live host ({type(exc).__name__})"
                    break

            traces.append(
                UrlTrace(
                    original_url=url,
                    final_url=hops[-1],
                    hops=hops,
                    is_shortener=is_short,
                    error=err,
                )
            )

    return traces, findings


# Deterministic regex rules for Indian job/internship scam patterns
SCAM_REGEX_RULES = [
    {
        "rule_id": "UPFRONT_FEE",
        "category": "Payment & Fee Traps",
        "title": "Upfront Registration / Laptop / Training Fee Demand",
        "severity": Severity.CRITICAL,
        "points": 35,
        "pattern": re.compile(
            r"(registration\s*fee|security\s*deposit|laptop\s*(?:fee|deposit|charges?)|"
            r"training\s*(?:fee|charges?)|processing\s*fee|onboarding\s*fee|refundable\s*deposit|"
            r"kit\s*charges?|pay\s*(?:rs\.?|inr|₹)\s*\d+|₹\s*\d{3,5})",
            re.IGNORECASE,
        ),
        "explanation": "Legitimate employers never ask candidates to pay registration, laptop, or security deposits.",
    },
    {
        "rule_id": "UPI_PAYMENT_DEMAND",
        "category": "Payment & Fee Traps",
        "title": "UPI / Wallet / QR Payment Requested",
        "severity": Severity.CRITICAL,
        "points": 30,
        "pattern": re.compile(
            r"(\bupi\b|gpay|google\s*pay|phonepe|paytm\s*(?:number|id)|qr\s*code|"
            r"[a-z0-9._-]+@(?:okicici|okaxis|oksbi|okhdfcbank|ybl|ibl|axl|paytm))",
            re.IGNORECASE,
        ),
        "explanation": "Requesting fee transfers via personal UPI IDs or QR codes is a hallmark of Indian job scams.",
    },
    {
        "rule_id": "ZERO_INTERVIEW",
        "category": "Process & Urgency",
        "title": "Direct Selection Without Interview",
        "severity": Severity.HIGH,
        "points": 20,
        "pattern": re.compile(
            r"(selected\s*without\s*interview|no\s*interview\s*required|direct\s*selection|"
            r"100%\s*guaranteed\s*(?:job|internship|placement)|shortlisted\s*directly\s*from\s*resume)",
            re.IGNORECASE,
        ),
        "explanation": "Offers claiming guaranteed or direct selection with zero technical/HR evaluation are almost always fraudulent.",
    },
    {
        "rule_id": "MESSAGING_ONLY_HR",
        "category": "Process & Urgency",
        "title": "WhatsApp / Telegram-Only Recruitment Channel",
        "severity": Severity.MEDIUM,
        "points": 15,
        "pattern": re.compile(
            r"(whatsapp\s*(?:only|hr|interview|me|us|number)|telegram\s*(?:only|hr|channel|id|@)|"
            r"chat\s*on\s*(?:whatsapp|telegram)|wa\.me/|t\.me/)",
            re.IGNORECASE,
        ),
        "explanation": "Scammers isolate students on WhatsApp or Telegram to avoid corporate email audit trails.",
    },
    {
        "rule_id": "URGENCY_PRESSURE",
        "category": "Process & Urgency",
        "title": "High-Pressure / Artificial Scarcity Deadline",
        "severity": Severity.MEDIUM,
        "points": 15,
        "pattern": re.compile(
            r"(within\s*(?:1|2|3|4|6|12|24)\s*hours?|offer\s*expires?\s*(?:today|tonight|soon)|"
            r"last\s*chance|urgent\s*payment|pay\s*immediately|limited\s*(?:slots?|seats?)|"
            r"first[-\s]*come,?\s*first[-\s]*served|batch\s*closes?\s*today|secure\s*your\s*slot|"
            r"slots?\s*(?:are\s*)?allocated)",
            re.IGNORECASE,
        ),
        "explanation": "Artificial urgency and limited-slot pressure are used to rush students before verifying with their placement cell.",
    },
    {
        "rule_id": "INCENTIVE_PLACEMENT_BAIT",
        "category": "Process & Urgency",
        "title": "Unverified Govt Incentive / Guaranteed Placement Bait",
        "severity": Severity.HIGH,
        "points": 25,
        "pattern": re.compile(
            r"(govt\.?\s*incentive|government\s*(?:of\s*india\s*)?(?:skilling\s*)?incentive|"
            r"100%\s*placement\s*(?:assistance|guarantee)|official\s*whatsapp\s*community|"
            r"confirm\s*your\s*selection\s*here)",
            re.IGNORECASE,
        ),
        "explanation": "Combining MNC/government incentive claims with '100% placement' and WhatsApp community registration is a common campus training scam.",
    },
    {
        "rule_id": "EARLY_PII_HARVEST",
        "category": "Payment & Fee Traps",
        "title": "Early Sensitive ID / Bank Detail Harvesting",
        "severity": Severity.HIGH,
        "points": 25,
        "pattern": re.compile(
            r"(aadhaar|aadhar|pan\s*card|bank\s*account\s*(?:number|details)|"
            r"ifsc\s*code|passport\s*copy|send\s*kyc)",
            re.IGNORECASE,
        ),
        "explanation": "Collecting Aadhaar, PAN, or bank details before formal verified onboarding risks identity theft.",
    },
]


def run_regex_checks(text: str) -> List[Finding]:
    """Run all deterministic scam-signal regex rules against extracted text."""
    findings: List[Finding] = []
    for rule in SCAM_REGEX_RULES:
        match = rule["pattern"].search(text)
        if match:
            quote = _find_matching_line(text, rule["pattern"])
            findings.append(
                Finding(
                    rule_id=rule["rule_id"],
                    category=rule["category"],
                    title=rule["title"],
                    severity=rule["severity"],
                    points=rule["points"],
                    quoted_line=quote or match.group(0),
                    explanation=rule["explanation"],
                )
            )
    return findings


def compute_score_and_categories(findings: List[Finding]) -> Tuple[int, Verdict, List[CategoryScore]]:
    """Aggregate deterministic findings into a 0-100 risk score, verdict, and category breakdown."""
    cat_limits: Dict[str, int] = {
        "Domain & Identity": 40,
        "Payment & Fee Traps": 40,
        "Process & Urgency": 30,
        "Links & Headers": 30,
    }
    cat_totals: Dict[str, int] = {k: 0 for k in cat_limits}

    for f in findings:
        if f.category in cat_totals:
            cat_totals[f.category] = min(cat_limits[f.category], cat_totals[f.category] + f.points)

    total_score = min(100, sum(f.points for f in findings))

    if total_score >= 65:
        verdict = Verdict.HIGH_RISK
    elif total_score >= 30:
        verdict = Verdict.SUSPICIOUS
    else:
        verdict = Verdict.SAFE

    categories = []
    for cat, max_s in cat_limits.items():
        val = cat_totals[cat]
        ratio = val / max_s
        status = "CRITICAL" if ratio >= 0.6 else ("WARNING" if ratio > 0 else "CLEAR")
        categories.append(
            CategoryScore(category=cat, score=val, max_score=max_s, status=status)
        )

    return total_score, verdict, categories
