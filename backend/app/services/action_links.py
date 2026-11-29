"""Builders for RFC-5545 .ics calendar reminders and zero-OAuth action URLs."""

from datetime import date, datetime, timedelta, timezone
import re
from urllib.parse import quote
import uuid


_MONTHS = {
    "jan": 1, "january": 1, "feb": 2, "february": 2, "mar": 3, "march": 3,
    "apr": 4, "april": 4, "may": 5, "jun": 6, "june": 6,
    "jul": 7, "july": 7, "aug": 8, "august": 8, "sep": 9, "sept": 9, "september": 9,
    "oct": 10, "october": 10, "nov": 11, "november": 11, "dec": 12, "december": 12,
}


def parse_deadline_date(deadline_text: str) -> date:
    """Parse common deadline formats into a date, falling back to 14 days ahead."""
    text = (deadline_text or "").strip()

    iso_match = re.search(r"(\d{4})-(\d{1,2})-(\d{1,2})", text)
    if iso_match:
        try:
            return date(int(iso_match.group(1)), int(iso_match.group(2)), int(iso_match.group(3)))
        except ValueError:
            pass

    dmy_match = re.search(r"(\d{1,2})\s+([A-Za-z]+),?\s+(\d{4})", text)
    if dmy_match:
        month = _MONTHS.get(dmy_match.group(2).lower())
        if month:
            try:
                return date(int(dmy_match.group(3)), month, int(dmy_match.group(1)))
            except ValueError:
                pass

    mdy_match = re.search(r"([A-Za-z]+)\s+(\d{1,2}),?\s+(\d{4})", text)
    if mdy_match:
        month = _MONTHS.get(mdy_match.group(1).lower())
        if month:
            try:
                return date(int(mdy_match.group(3)), month, int(mdy_match.group(2)))
            except ValueError:
                pass

    return datetime.now(timezone.utc).date() + timedelta(days=14)


def _escape_ics(value: str) -> str:
    return (
        value.replace("\\", "\\\\")
        .replace(";", "\\;")
        .replace(",", "\\,")
        .replace("\r\n", "\\n")
        .replace("\n", "\\n")
    )


def build_ics_content(title: str, deadline_text: str, source_url: str, notes: str = "") -> str:
    """Create an RFC-5545 .ics calendar event with 7-day and 2-day reminders."""
    due = parse_deadline_date(deadline_text)
    next_day = due + timedelta(days=1)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    uid = f"{uuid.uuid4()}@opportunityops.app"
    description = f"Official link: {source_url}\nDeadline label: {deadline_text}\n{notes}".strip()

    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//OpportunityOps//Buildathon 2026//EN",
        "CALSCALE:GREGORIAN",
        "BEGIN:VEVENT",
        f"UID:{uid}",
        f"DTSTAMP:{stamp}",
        f"DTSTART;VALUE=DATE:{due.strftime('%Y%m%d')}",
        f"DTEND;VALUE=DATE:{next_day.strftime('%Y%m%d')}",
        f"SUMMARY:{_escape_ics(title)}",
        f"DESCRIPTION:{_escape_ics(description)}",
        f"URL:{source_url}",
        "BEGIN:VALARM",
        "ACTION:DISPLAY",
        "DESCRIPTION:Application deadline in 7 days",
        "TRIGGER:-P7D",
        "END:VALARM",
        "BEGIN:VALARM",
        "ACTION:DISPLAY",
        "DESCRIPTION:Application deadline in 2 days",
        "TRIGGER:-P2D",
        "END:VALARM",
        "END:VEVENT",
        "END:VCALENDAR",
    ]
    return "\r\n".join(lines)


def build_google_calendar_url(title: str, deadline_text: str, source_url: str, details: str = "") -> str:
    """Build a zero-OAuth Google Calendar event creation deep link."""
    due = parse_deadline_date(deadline_text)
    next_day = due + timedelta(days=1)
    dates_param = f"{due.strftime('%Y%m%d')}/{next_day.strftime('%Y%m%d')}"
    body = f"Official Link: {source_url}\nDeadline: {deadline_text}\n\n{details}".strip()
    return (
        "https://calendar.google.com/calendar/render?action=TEMPLATE"
        f"&text={quote(title)}"
        f"&dates={dates_param}"
        f"&details={quote(body)}"
    )


def build_email_urls(recipient: str, subject: str, body: str) -> tuple[str, str]:
    """Return (gmail_compose_url, mailto_url) for human-approved email sending."""
    to_addr = recipient.strip()
    gmail_url = (
        "https://mail.google.com/mail/?view=cm&fs=1"
        f"&to={quote(to_addr)}"
        f"&su={quote(subject)}"
        f"&body={quote(body)}"
    )
    mailto_url = f"mailto:{quote(to_addr)}?subject={quote(subject)}&body={quote(body)}"
    return gmail_url, mailto_url
