"""Stateless input extraction for PDFs, screenshots (OCR), raw text/headers, and URLs."""

import io
from typing import Optional, Tuple
import fitz  # PyMuPDF
from PIL import Image, ImageOps, UnidentifiedImageError
import pytesseract

from app.known_domains import URL_SHORTENER_DOMAINS


def extract_from_pdf(file_bytes: bytes) -> Tuple[str, Optional[str]]:
    """Extract text and embedded hyperlinks from a PDF in memory."""
    parts = []
    links = []
    try:
        with fitz.open(stream=file_bytes, filetype="pdf") as doc:
            for page in doc:
                text = page.get_text("text")
                if text:
                    parts.append(text.strip())
                for link in page.get_links():
                    uri = link.get("uri")
                    if uri:
                        links.append(uri)
    except Exception as exc:
        return "", f"Could not parse PDF: {exc}"

    combined = "\n".join(parts)
    if links:
        unique_links = sorted(set(links))
        combined += "\n\n[Embedded PDF Links]\n" + "\n".join(unique_links)
    return combined.strip(), None


def extract_from_image(file_bytes: bytes) -> Tuple[str, Optional[str]]:
    """Extract text from a screenshot using Tesseract OCR with upscaling & graceful fallback."""
    try:
        image = Image.open(io.BytesIO(file_bytes))
        image.load()
        # Mobile screenshots are often narrow; upscale + autocontrast for crisp Tesseract OCR
        image = ImageOps.grayscale(image)
        if image.width < 1200:
            scale = max(2, min(4, 1400 // max(1, image.width)))
            image = image.resize(
                (image.width * scale, image.height * scale),
                Image.Resampling.LANCZOS,
            )
        image = ImageOps.autocontrast(image)
    except (UnidentifiedImageError, Exception) as exc:
        return "", f"Invalid or unreadable image file: {exc}"

    try:
        text = pytesseract.image_to_string(image)
        cleaned = text.strip()
        if not cleaned:
            return "", "OCR completed but no readable text was detected in the screenshot."
        return cleaned, None
    except pytesseract.TesseractNotFoundError:
        return (
            "",
            "Tesseract OCR binary is not installed on this host. "
            "Paste the screenshot text in the 'Paste Text / Email' tab, or run via Docker.",
        )
    except Exception as exc:
        return "", f"OCR failed gracefully: {exc}"


def normalize_url(url: str) -> str:
    """Ensure a URL has an explicit http(s) scheme."""
    cleaned = url.strip()
    if not cleaned:
        return ""
    if not cleaned.startswith(("http://", "https://")):
        cleaned = "https://" + cleaned
    return cleaned


def is_shortener_domain(domain: str) -> bool:
    """Check whether a domain is a known URL shortener."""
    d = domain.lower().lstrip("www.")
    return d in URL_SHORTENER_DOMAINS
