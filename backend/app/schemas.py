"""Pydantic schemas for OfferShield API requests and responses."""

from enum import Enum
from typing import Dict, List, Optional
from pydantic import BaseModel, Field


class Verdict(str, Enum):
    SAFE = "SAFE"
    SUSPICIOUS = "SUSPICIOUS"
    HIGH_RISK = "HIGH RISK"


class Severity(str, Enum):
    CRITICAL = "CRITICAL"
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"
    INFO = "INFO"


class Finding(BaseModel):
    rule_id: str
    category: str
    title: str
    severity: Severity
    points: int = Field(ge=0, le=100)
    quoted_line: str = ""
    explanation: str


class CategoryScore(BaseModel):
    category: str
    score: int = Field(ge=0, le=100)
    max_score: int = Field(ge=1, le=100)
    status: str


class UrlTrace(BaseModel):
    original_url: str
    final_url: str
    hops: List[str] = Field(default_factory=list)
    is_shortener: bool = False
    error: Optional[str] = None


class HeaderCheckResult(BaseModel):
    has_headers: bool = False
    from_domain: Optional[str] = None
    return_path_domain: Optional[str] = None
    spf_status: Optional[str] = None
    dkim_status: Optional[str] = None
    dmarc_status: Optional[str] = None
    mismatch: bool = False


class AIExplanation(BaseModel):
    mode: str = "deterministic"  # "gemini" | "deterministic"
    headline: str
    summary: str
    grounded_quotes: List[str] = Field(default_factory=list)
    recommended_action: str


class AnalyzeResponse(BaseModel):
    risk_score: int = Field(ge=0, le=100)
    verdict: Verdict
    input_type: str
    extracted_chars: int
    processing_ms: int
    ocr_warning: Optional[str] = None
    detected_domains: List[str] = Field(default_factory=list)
    url_traces: List[UrlTrace] = Field(default_factory=list)
    header_check: HeaderCheckResult = Field(default_factory=HeaderCheckResult)
    categories: List[CategoryScore] = Field(default_factory=list)
    findings: List[Finding] = Field(default_factory=list)
    ai_explanation: AIExplanation
    incident_summary: str
    summary_char_count: int
    campus_advisory: str
    extracted_preview: str


class TextAnalyzeRequest(BaseModel):
    text: Optional[str] = None
    url: Optional[str] = None
    placement_cell_mode: bool = False


class BatchItemRequest(BaseModel):
    label: str
    text: Optional[str] = None
    url: Optional[str] = None


class BatchAnalyzeRequest(BaseModel):
    items: List[BatchItemRequest] = Field(min_length=1, max_length=25)


class BatchItemResult(BaseModel):
    label: str
    risk_score: int
    verdict: Verdict
    top_flags: List[str]
    processing_ms: int


class BatchAnalyzeResponse(BaseModel):
    total: int
    high_risk_count: int
    suspicious_count: int
    safe_count: int
    results: List[BatchItemResult]


class ExportPackRequest(BaseModel):
    risk_score: int = Field(ge=0, le=100)
    verdict: Verdict
    input_type: str
    incident_summary: str
    findings: List[Finding] = Field(default_factory=list)
    detected_domains: List[str] = Field(default_factory=list)
    url_traces: List[UrlTrace] = Field(default_factory=list)
    extracted_preview: str = ""
    raw_evidence_base64: Optional[str] = None
    raw_evidence_filename: Optional[str] = None
