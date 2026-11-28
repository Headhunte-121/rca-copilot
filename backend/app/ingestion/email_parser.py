"""Email and pasted-text cleaner. Boilerplate goes; forwarded incident content stays, labelled."""
from __future__ import annotations

import email
import re
from dataclasses import dataclass, field
from datetime import date
from email import policy
from email.utils import parsedate_to_datetime
from html.parser import HTMLParser
from typing import List, Optional

from app.ingestion.text_normalizer import clean_text

_DISCLAIMER = re.compile(r"(?is)\b(?:this e-?mail (?:and any|is confidential|message)|confidentiality notice|disclaimer:"
                         r"|the information (?:contained )?in this (?:e-?mail|message)|if you are not the intended recipient)"
                         r".*?(?=\n\s*\n|\Z)")
_SIGNOFF = re.compile(r"(?im)^\s*(?:regards|best regards|kind regards|thanks(?: and regards| & regards)?|thank you|sincerely|cheers),?\s*$")
_REPLY_HEADER = re.compile(r"(?m)^\s*On .{5,200}\bwrote:\s*$")
_FORWARD = re.compile(r"(?im)^\s*(?:-{2,}\s*(?:forwarded message|original message)\s*-{2,}|begin forwarded message:)\s*$")
INCIDENT_SHAPE = re.compile(r"(?i)\b(?:batch|lot|deviation|OOS|OOT|excursion|reactor|impurity|out[- ]of[- ]spec\w*|GLR-|SSR-|CV-\d)")


class _TextExtractor(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts: List[str] = []
        self._skip = 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"):
            self._skip += 1
        if tag in ("br", "p", "div", "tr", "li", "h1", "h2", "h3"):
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if tag in ("script", "style") and self._skip:
            self._skip -= 1

    def handle_data(self, data):
        if not self._skip:
            self.parts.append(data)


def html_to_text(html: str) -> str:
    p = _TextExtractor()
    p.feed(html)
    return "".join(p.parts)


def strip_boilerplate(body: str) -> str:
    """Remove disclaimers, signatures and quoted replies. Forwarded blocks with incident content are kept and labelled."""
    forward = _FORWARD.search(body)
    forwarded = ""
    if forward:
        tail = body[forward.end():]
        body = body[:forward.start()]
        if INCIDENT_SHAPE.search(tail):
            forwarded = "[Forwarded content]\n" + _strip_tail(tail)
    return clean_text(_strip_tail(body) + ("\n\n" + forwarded if forwarded else ""))


def _strip_tail(text: str) -> str:
    reply = _REPLY_HEADER.search(text)
    if reply:
        text = text[:reply.start()]
    text = "\n".join(l for l in text.split("\n") if not l.lstrip().startswith(">"))
    text = _DISCLAIMER.sub("", text)
    sig = re.search(r"(?m)^-- ?$", text)
    if sig:
        text = text[:sig.start()]
    signoff = _SIGNOFF.search(text)
    if signoff:
        text = text[:signoff.start()]
    return text


@dataclass
class ParsedEmail:
    from_: Optional[str]
    subject: Optional[str]
    date_header: Optional[str]
    importance: Optional[str]
    sent_date: Optional[date]
    body: str
    attachments: List[str] = field(default_factory=list)

    @property
    def header_text(self) -> str:
        rows = [("From", self.from_), ("Date", self.date_header), ("Subject", self.subject), ("Importance", self.importance)]
        return "\n".join(f"{k}: {v}" for k, v in rows if v)


def parse_eml(raw: bytes) -> ParsedEmail:
    msg = email.message_from_bytes(raw, policy=policy.default)
    plain = msg.get_body(preferencelist=("plain",))
    html = msg.get_body(preferencelist=("html",))
    if plain is not None:
        body = plain.get_content()
    elif html is not None:
        body = html_to_text(html.get_content())
    else:
        body = ""
    attachments = [a.get_filename() or "unnamed" for a in msg.iter_attachments()]
    sent = None
    if msg.get("Date"):
        try:
            sent = parsedate_to_datetime(str(msg["Date"])).date()
        except (TypeError, ValueError):
            sent = None
    return ParsedEmail(from_=str(msg.get("From") or "") or None, subject=str(msg.get("Subject") or "") or None,
                       date_header=str(msg.get("Date") or "") or None,
                       importance=str(msg.get("Importance") or msg.get("X-Priority") or "") or None,
                       sent_date=sent, body=strip_boilerplate(clean_text(body)), attachments=attachments)
