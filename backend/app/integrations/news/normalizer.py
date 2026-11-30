"""URL canonicalization, HTML sanitization, and deduplication hashing."""

import hashlib
import html
import re
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

TRACKING_QUERY_PREFIXES = ("utm_", "fbclid", "gclid", "mc_cid", "mc_eid", "ref_src")
_INLINE_TAG_RE = re.compile(r"</?(?:b|strong|i|em|u|a|span|code|small|mark)\b[^>]*>", re.I)
_TAG_RE = re.compile(r"<[^>]+>")
_PUNCT_SPACE_RE = re.compile(r"\s+([.,!?;:])")
_WHITESPACE_RE = re.compile(r"\s+")


def canonicalize_url(raw_url: str) -> str:
    """Normalize scheme, host, query parameters, and fragments for deduplication."""
    parsed = urlparse(raw_url.strip())
    scheme = parsed.scheme.lower()
    netloc = parsed.netloc.lower()
    path = parsed.path.rstrip("/") or "/"

    filtered_params = [
        (key, value)
        for key, value in parse_qsl(parsed.query, keep_blank_values=False)
        if not key.lower().startswith(TRACKING_QUERY_PREFIXES)
    ]
    filtered_params.sort(key=lambda item: item[0])
    query = urlencode(filtered_params)

    return urlunparse((scheme, netloc, path, "", query, ""))


def strip_html_tags(raw_text: str) -> str:
    """Remove HTML markup and collapse whitespace into clean plain text."""
    unescaped = html.unescape(raw_text or "")
    no_inline = _INLINE_TAG_RE.sub("", unescaped)
    stripped = _TAG_RE.sub(" ", no_inline)
    collapsed = _WHITESPACE_RE.sub(" ", stripped).strip()
    return _PUNCT_SPACE_RE.sub(r"\1", collapsed)


def compute_content_hash(title: str, summary: str) -> str:
    """Compute SHA-256 fingerprint of normalized title and summary for deduplication."""
    norm_title = _WHITESPACE_RE.sub(" ", title.strip().lower())
    norm_summary = _WHITESPACE_RE.sub(" ", summary.strip().lower())
    normalized = f"{norm_title}|{norm_summary}"
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def heuristic_cefr_estimate(text: str) -> str:
    """Provide an initial rough CEFR estimate from average sentence/word length."""
    words = [w for w in re.findall(r"[A-Za-z]+", text)]
    if not words:
        return "B1"
    avg_len = sum(len(w) for w in words) / len(words)
    if avg_len < 4.3:
        return "A2"
    if avg_len < 5.0:
        return "B1"
    if avg_len < 5.7:
        return "B2"
    return "C1"
