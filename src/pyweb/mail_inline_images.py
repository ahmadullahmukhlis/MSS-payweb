"""Add related images to the HTML part of an application-owned mail."""
from copy import deepcopy
from dataclasses import dataclass
from email.message import EmailMessage
from hashlib import sha256
from itertools import islice
import re

from .filesystem_content_signatures import detect_content
from .mail_multipart_composer import mail_attachment_name, mail_message_bytes

_CID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,63}@[A-Za-z0-9][A-Za-z0-9.-]{0,127}")
_MEDIA = {"image/png", "image/jpeg", "image/gif"}


@dataclass(frozen=True)
class InlineImage:
    cid: str
    filename: str
    content: bytes
    media_type: str

    def __post_init__(self):
        if not isinstance(self.cid, str) or not _CID.fullmatch(self.cid):
            raise ValueError("Invalid content ID")
        mail_attachment_name(self.filename)
        if (type(self.content) is not bytes or not self.content
                or self.media_type not in _MEDIA
                or detect_content(self.content[:16]) != self.media_type):
            raise ValueError("Unsupported inline image")

    @property
    def url(self):
        return "cid:" + self.cid


def _html(message):
    parts = [part for part in message.walk() if part.get_content_type() == "text/html"
             and part.get_content_disposition() != "attachment"]
    if len(parts) != 1:
        raise ValueError("Expected one HTML body")
    part = parts[0]
    for parent in message.walk():
        if parent.get_content_type() == "multipart/related" and any(child is part for child in parent.iter_parts()):
            return parent
    return part


def inline_inventory(message):
    if not isinstance(message, EmailMessage):
        raise TypeError("Expected email message")
    rows = []
    for part in message.walk():
        if part.get_content_disposition() != "inline" or part.get("Content-ID") is None:
            continue
        data = part.get_payload(decode=True)
        if not isinstance(data, bytes):
            raise ValueError("Invalid inline payload")
        rows.append({"cid": str(part["Content-ID"]), "filename": part.get_filename(),
                     "media_type": part.get_content_type(), "bytes": len(data),
                     "sha256": sha256(data).hexdigest()})
    return tuple(rows)


def with_inline_images(message, images, *, max_count=20, max_bytes=10485760,
                       max_message_bytes=25000000):
    """Return a new message, leaving the original unchanged on every failure.

    Image signatures are a basic admission check, not full image validation.
    HTML is trusted application content and is not sanitized by this helper.
    """
    if not isinstance(message, EmailMessage):
        raise TypeError("Expected email message")
    if (type(max_count) is not int or not 1 <= max_count <= 100
            or type(max_bytes) is not int or not 1 <= max_bytes <= 52428800
            or type(max_message_bytes) is not int or not 1 <= max_message_bytes <= 104857600):
        raise ValueError("Invalid inline budget")
    rows = tuple(islice(images, max_count + 1))
    if not rows or len(rows) > max_count or any(not isinstance(r, InlineImage) for r in rows):
        raise ValueError("Invalid inline images")
    existing = inline_inventory(message)
    occupied = {str(part["Content-ID"]) for part in message.walk() if part.get("Content-ID") is not None}
    ids = ["<" + row.cid + ">" for row in rows]
    if len(set(ids)) != len(ids) or occupied.intersection(ids):
        raise ValueError("Duplicate content ID")
    if len(existing) + len(rows) > max_count or sum(r["bytes"] for r in existing) + sum(len(r.content) for r in rows) > max_bytes:
        raise ValueError("Inline attachment budget exceeded")
    cloned = deepcopy(message)
    html = _html(cloned)
    for row in rows:
        major, minor = row.media_type.split("/")
        html.add_related(row.content, maintype=major, subtype=minor,
                         cid="<" + row.cid + ">", filename=row.filename,
                         disposition="inline")
    mail_message_bytes(cloned, maximum=max_message_bytes)
    return cloned
