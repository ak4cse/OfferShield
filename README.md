<div align="center">

# OfferShield

**Automated Fake Job & Internship Scam Triage and India Cybercrime Evidence Packager**

*Built by **Team UnderDevelopers** for **DevSprint 2027 (Cybersecurity Track)***

[![Track](https://img.shields.io/badge/DevSprint_2027-Cybersecurity_Track-1C1917?style=for-the-badge)](.)
[![Privacy](https://img.shields.io/badge/Privacy-Stateless_·_Zero_ID_Storage-065F46?style=for-the-badge)](.)
[![Backend](https://img.shields.io/badge/FastAPI-Python_3.11+-0F766E?style=for-the-badge&logo=fastapi&logoColor=white)](./backend)
[![Frontend](https://img.shields.io/badge/Next.js_15-Tailwind_CSS-1C1917?style=for-the-badge&logo=nextdotjs&logoColor=white)](./frontend)
[![Tests](https://img.shields.io/badge/Pytest-6%2F6_Passing-15803D?style=for-the-badge)](./backend/tests/test_checks.py)

**[Live App (`ak4cse.me/builds/offershield`)](https://ak4cse.me/builds/offershield)** · **[Vercel Mirror](https://offer-shield.vercel.app/)** · **[YouTube Demo](https://youtu.be/cqEIXMHyyj4)** · **[Backend Health](https://offershield-api-nk6c.onrender.com/health)**

</div>

---

## Why OfferShield?

Students and freshers across India receive fake job and internship offers via WhatsApp, Telegram, SMS, and spoofed emails demanding upfront *"registration"*, *"laptop"*, or *"training"* fees or harvesting Aadhaar/PAN details under artificial 2–4 hour deadlines.

| Existing Reality | OfferShield Solution |
| :--- | :--- |
| Manual inspection of domains, shortened links, email headers, and PDFs | **Instant deterministic triage** in milliseconds (`0–100` risk index) |
| Generic AI wrappers that hallucinate security verdicts | **Deterministic security first, grounded AI second** (works 100% without an API key) |
| `cybercrime.gov.in` enforces strict **≤500-char** summaries & **≤5 MB** uploads | **One-click official evidence packager** with automatic **Aadhaar / PAN / phone redaction** |
| College placement cells manually verify forwarded messages one by one | **Placement-Cell Mode** with batch screening & copyable WhatsApp/Telegram advisories |
| Uploading offer letters risks leaking personal student IDs | **Zero login, zero database, in-memory processing** — nothing is stored |

---

## System Architecture

```mermaid
flowchart LR
    A["Student / Placement Cell<br/>(PDF · Screenshot · Email · URL)"] --> B["Next.js 15 UI<br/>(Editorial Paper Dashboard)"]
    B -->|"POST /api/analyze<br/>POST /api/analyze-batch"| C["FastAPI Stateless API"]

    subgraph Engine["Deterministic Security Pipeline"]
        direction TB
        D["extractor.py<br/>PyMuPDF + Tesseract OCR"] --> E["checks.py<br/>Domain Spoof · SPF/DKIM · URL Trace · Regex"]
        E --> F["ai_explainer.py<br/>Optional Gemini JSON / Rule Fallback"]
    end

    C --> Engine
    Engine --> G["packager.py<br/>PII Redactor · ≤500-char · ≤5 MB ZIP"]
    G --> H["cybercrime.gov.in · Helpline 1930 · Chakshu"]
```

---

## Deterministic Security Engine

OfferShield never relies on an LLM to decide whether an offer is fraudulent. Every score is backed by auditable rules and exact quoted lines from the input:

| Category | Rule / Check | What It Catches | Weight |
| :--- | :--- | :--- | :---: |
| **Domain & Identity** | `DOMAIN_SPOOF` | Levenshtein & homoglyph typosquatting (`tcs-careers-india.com`, `amaz0n-hiring.com`) against 40+ official recruiter domains | `+35` |
| **Domain & Identity** | `FREE_WEBMAIL_HR` | Official-sounding HR offers sent from `@gmail.com`, `@rediffmail.com`, `@outlook.com` | `+25` |
| **Domain & Identity** | `COMPANY_MISMATCH` | Claims to represent an MNC (TCS, Infosys, IBM, Google, etc.) from an unverified/non-official domain | `+25` |
| **Payment & Fee Traps** | `UPFRONT_FEE` | Registration, laptop, training, kit, or security deposit demands (`₹` / `Rs.`) | `+35` |
| **Payment & Fee Traps** | `UPI_PAYMENT_DEMAND` | Personal UPI IDs (`@okicici`, `@ybl`, `@oksbi`), GPay, PhonePe, Paytm QR requests | `+30` |
| **Payment & Fee Traps** | `EARLY_PII_HARVEST` | Pre-onboarding requests for Aadhaar, PAN, bank account, or IFSC details | `+25` |
| **Process & Urgency** | `ZERO_INTERVIEW` | *"Selected without interview"*, *"direct selection"*, *"100% guaranteed job"* | `+20` |
| **Process & Urgency** | `INCENTIVE_PLACEMENT_BAIT` | Unverified *"Govt. Incentive"*, *"100% Placement Assistance"*, or *"Official WhatsApp Community"* bait | `+30` |
| **Process & Urgency** | `MESSAGING_ONLY_HR` | WhatsApp-only or Telegram-only recruitment isolation (`wa.me/`, `t.me/`) | `+15` |
| **Process & Urgency** | `URGENCY_PRESSURE` | High-pressure deadlines & artificial scarcity (*"within 2 hours"*, *"only 20 slots"*, *"batch closes today"*) | `+15` |
| **Links & Headers** | `SPF_FAIL` / `DKIM_DMARC_FAIL` / `HEADER_MISMATCH` | Failed `Authentication-Results` / `Received-SPF` and `From` vs `Return-Path` mismatch | `+15–25` |
| **Links & Headers** | `URL_SHORTENER` | Obfuscated shortlinks (`bit.ly`, `tinyurl.com`, `rb.gy`) traced safely with SSRF private-IP blocking | `+15` |

> **Verdict Thresholds:** `0–29` **SAFE** · `30–64` **SUSPICIOUS** · `65–100` **HIGH RISK**

---

## Validation, Security & API Reference

### Benchmark & Live Verification
- **Automated Test Suite (`pytest -v`):** **6 / 6 passing** (`test_domain_spoofing_detection`, `test_header_spf_dkim_failure`, `test_packager_500_char_and_5mb_limits`, `test_20_sample_benchmark_accuracy`, `test_pii_redaction`, `test_real_world_ibm_incentive_campus_scam`).
- **20-Sample Benchmark (`backend/tests/fixtures/samples.json`):** `≥90%` classification accuracy across anonymized Indian fake, suspicious, and legitimate offers.
- **Live Production Latency:** `<500 ms` for text/URL/PDF triage; `~3.96s` for mobile screenshot Tesseract OCR on Render's free tier (`OMP_THREAD_LIMIT=1` + `25s` timeout guard).
- **Privacy & Redaction Guarantees:** Stateless in-memory processing, SSRF private/loopback IP blocking in `trace_urls`, and automatic masking of 12-digit Aadhaar, PAN, and Indian mobile numbers inside `report.txt` and `analysis.json`.

### Stateless API Endpoints
| Method & Path | Purpose |
| :--- | :--- |
| `GET /health` | Service health & stateless status check |
| `POST /api/analyze` | Multipart PDF / screenshot OCR / raw text / email headers / URL triage |
| `POST /api/analyze-batch` | Placement-Cell Mode batch triage (up to 25 forwarded offers) |
| `POST /api/export-pack` | Streams PII-redacted `≤5 MB` ZIP (`report.txt`, `analysis.json`, evidence) |

---

## Repository Structure

```text
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI endpoints: /health, /api/analyze, /api/analyze-batch, /api/export-pack
│   │   ├── schemas.py           # Pydantic v2 request/response models
│   │   ├── extractor.py         # In-memory PyMuPDF PDF parser + Tesseract OCR (graceful fallback)
│   │   ├── checks.py            # Domain spoof, SPF/DKIM/DMARC, SSRF-safe URL tracer, scam regexes
│   │   ├── ai_explainer.py      # Optional Gemini JSON explainer + deterministic rule fallback
│   │   ├── packager.py          # PII redactor + ≤500-char summary + ≤5 MB compressed ZIP builder
│   │   └── known_domains.py     # Official domains for Indian/global recruiters, webmail & shorteners
│   ├── tests/
│   │   ├── fixtures/samples.json# 20-sample anonymized benchmark dataset (scam / suspicious / safe)
│   │   └── test_checks.py       # Pytest unit, packager-limit, PII-redaction & benchmark tests
│   ├── Dockerfile               # Production container with tesseract-ocr
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── app/                 # Next.js App Router layout, editorial paper CSS & dashboard page
│   │   ├── components/          # Header, UploadPanel, RiskScorecard, FindingsList, ReportPack
│   │   └── lib/api.ts           # Typed API client
│   └── package.json
├── .env.example
└── README.md
```

---

## Quick Start (Local)

### 1. Backend (FastAPI)

```bash
cd backend
python -m venv .venv

# Windows:
.\.venv\Scripts\activate
# macOS / Linux:
# source .venv/bin/activate

pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

Run the test suite & 20-sample benchmark:

```bash
cd backend
pytest -v
```

### 2. Frontend (Next.js)

```bash
cd frontend
npm install
npm run dev
```

Open **[http://localhost:3000](http://localhost:3000)** and try the 1-click **Fake TCS Scam**, **Spoofed Email Header**, or **Legit Infosys Offer** presets.

---

## Deployment

- **Frontend (Vercel):** Set root directory to `frontend/` and configure `NEXT_PUBLIC_API_URL` to your deployed backend URL.
- **Backend (Render / Railway):** Deploy `backend/` using `backend/Dockerfile` (includes `tesseract-ocr` for screenshot OCR). Optionally set `GEMINI_API_KEY` for AI-polished summaries (not required).

---

## Team UnderDevelopers

| Member | Ownership |
| :--- | :--- |
| **Ankush** | Backend API, deterministic security rules & evidence packager |
| **Raj** | PDF/OCR extraction & URL/header parser |
| **JaiVardhan** | Frontend UI & interactive risk scorecard |
| **Abhishek** | 20-sample benchmark dataset, QA, documentation & demo video |

---

## Roadmap

1. **Web MVP (Live):** Stateless PDF/OCR/Email/URL triage + `≤500`-char / `≤5 MB` cybercrime packager.
2. **Campus Placement-Cell Suite:** CSV/Excel batch uploads & institute-wide scam-domain blocklist sharing.
3. **Browser Extension & WhatsApp Bot:** One-click inline verification directly inside Gmail, LinkedIn, and WhatsApp.
