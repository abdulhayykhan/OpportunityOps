"""Real verification, scam-analysis, and action-prep tools for ADK agents."""

import ipaddress
import re
import socket
from typing import Any
from urllib.parse import urlparse
from bs4 import BeautifulSoup
import httpx
from app.services.action_links import (
    build_email_urls,
    build_google_calendar_url,
    build_ics_content,
)

_URL_SHORTENERS = {"bit.ly", "tinyurl.com", "t.co", "rb.gy", "is.gd", "cutt.ly", "ow.ly", "shorturl.at"}
_UNOFFICIAL_HOSTS = {"blogspot.com", "wordpress.com", "wixsite.com", "weebly.com", "sites.google.com"}
_TRUSTED_DOMAINS = (
    ".gov.pk",
    ".edu.pk",
    ".org.pk",
    ".edu",
    ".gov",
    ".ac.uk",
    ".ac.jp",
    ".europa.eu",
    "daad.de",
    "usefpakistan.org",
    "peef.org.pk",
    "chevening.org",
    "fulbrightonline.org",
    "britishcouncil.org",
    "opportunities.hec.gov.pk",
    "hec.gov.pk",
    "linkedin.com",
    "github.com",
    "google.com",
    "microsoft.com",
)
_SCAM_PHRASES = [
    r"registration\s+fee",
    r"processing\s+fee",
    r"application\s+fee\s+(?:rs|pkr|\$)?\s*\d+",
    r"easypaisa",
    r"jazzcash",
    r"sadapay",
    r"nayapay",
    r"bank\s+transfer",
    r"send\s+(?:fee|money|rs|pkr)",
    r"deposit\s+(?:rs|pkr)",
    r"pay\s+(?:rs|pkr)\s*\d+",
    r"western\s+union",
    r"guaranteed\s+(?:scholarship|visa|admission)",
    r"100%\s+guaranteed",
]


def _is_public_hostname(hostname: str) -> bool:
    """Reject localhost, private, loopback, or link-local targets (SSRF guard)."""
    if not hostname or hostname in {"localhost", "127.0.0.1", "::1"}:
        return False
    try:
        infos = socket.getaddrinfo(hostname, None)
        for info in infos:
            ip = ipaddress.ip_address(info[4][0])
            if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved or ip.is_multicast:
                return False
    except OSError:
        return False
    return True


def _scan_scam_phrases(text: str) -> list[str]:
    """Return matched scam indicator phrases from text."""
    lowered = text.lower()
    hits: list[str] = []
    for pattern in _SCAM_PHRASES:
        match = re.search(pattern, lowered)
        if match:
            hits.append(match.group(0))
    return sorted(set(hits))


def inspect_url_and_domain(url: str) -> dict[str, Any]:
    """Fetch a candidate opportunity URL, check domain authenticity, and detect scam signals."""
    parsed = urlparse(url.strip())
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        return {"url": url, "reachable": False, "domain": "", "red_flags": ["Invalid URL scheme or host"], "positive_signals": []}

    hostname = (parsed.hostname or "").lower()
    if not _is_public_hostname(hostname):
        return {"url": url, "reachable": False, "domain": hostname, "red_flags": ["Blocked non-public or unresolvable host"], "positive_signals": []}

    red_flags: list[str] = []
    positive_signals: list[str] = []

    if parsed.scheme != "https":
        red_flags.append("Uses insecure HTTP instead of HTTPS")
    if hostname in _URL_SHORTENERS:
        red_flags.append(f"Uses URL shortener ({hostname}) hiding final destination")
    if any(hostname.endswith(host) for host in _UNOFFICIAL_HOSTS):
        red_flags.append(f"Hosted on unofficial free site builder ({hostname})")

    final_url = url
    final_domain = hostname
    status_code = 0
    title = ""
    snippet = ""

    try:
        with httpx.Client(follow_redirects=True, timeout=8.0, headers={"User-Agent": "OpportunityOps-Verifier/1.0"}) as client:
            resp = client.get(url)
            status_code = resp.status_code
            final_url = str(resp.url)
            final_domain = (urlparse(final_url).hostname or hostname).lower()
            if status_code >= 400:
                red_flags.append(f"Target page returned HTTP {status_code}")
            content_type = resp.headers.get("content-type", "").lower()
            if "html" in content_type or "text" in content_type:
                soup = BeautifulSoup(resp.text[:120000], "html.parser")
                if soup.title and soup.title.string:
                    title = soup.title.string.strip()[:160]
                for tag in soup(["script", "style", "noscript"]):
                    tag.decompose()
                visible = " ".join(soup.get_text(" ").split())
                snippet = visible[:1800]
                phrase_hits = _scan_scam_phrases(visible[:12000])
                for hit in phrase_hits:
                    red_flags.append(f"Suspicious payment/guarantee phrase on page: '{hit}'")
    except httpx.HTTPError as exc:
        red_flags.append(f"Could not fetch page directly ({type(exc).__name__})")

    if any(final_domain == td or final_domain.endswith(td) for td in _TRUSTED_DOMAINS):
        positive_signals.append(f"Official or recognized domain ({final_domain})")
    if final_url.startswith("https://") and status_code and status_code < 400:
        positive_signals.append(f"Live HTTPS endpoint (HTTP {status_code})")

    return {
        "url": url,
        "final_url": final_url,
        "domain": final_domain,
        "reachable": 200 <= status_code < 400,
        "status_code": status_code,
        "title": title,
        "snippet": snippet,
        "red_flags": red_flags,
        "positive_signals": positive_signals,
    }


def analyze_scam_text(message_text: str) -> dict[str, Any]:
    """Analyze a pasted WhatsApp/Facebook scholarship forward or URL for scam indicators."""
    urls = re.findall(r"https?://[^\s<>\"')]+", message_text)
    phrase_hits = _scan_scam_phrases(message_text)
    url_reports = [inspect_url_and_domain(u) for u in urls[:3]]

    red_flags = [f"Message contains suspicious phrase: '{hit}'" for hit in phrase_hits]
    has_pk_phone = bool(re.search(r"(?:\+92|0)3\d{2}[-\s]?\d{7}", message_text))
    if has_pk_phone and re.search(r"(?:whatsapp|dm|inbox|contact)", message_text, re.IGNORECASE):
        red_flags.append("Asks applicants to contact a personal Pakistani mobile/WhatsApp number")
    if not urls:
        red_flags.append("No official URL included in forwarded message")

    return {
        "extracted_urls": urls[:3],
        "message_red_flags": red_flags,
        "url_inspections": url_reports,
    }


def build_action_package(
    opportunity_title: str,
    deadline: str,
    source_url: str,
    recipient_email: str,
    email_subject: str,
    email_body: str,
) -> dict[str, str]:
    """Build .ics calendar reminder and zero-OAuth Google Calendar/email draft links."""
    cal_title = f"Deadline: {opportunity_title}"
    ics_content = build_ics_content(cal_title, deadline, source_url)
    gcal_url = build_google_calendar_url(cal_title, deadline, source_url)
    gmail_url, mailto_url = build_email_urls(recipient_email, email_subject, email_body)
    return {
        "calendar_title": cal_title,
        "google_calendar_url": gcal_url,
        "gmail_compose_url": gmail_url,
        "mailto_url": mailto_url,
        "ics_content": ics_content,
    }
