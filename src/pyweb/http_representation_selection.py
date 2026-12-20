"""Select a registered response representation using Accept and Accept-Language."""
from dataclasses import dataclass
from decimal import Decimal
from itertools import islice
import re
from .http_negotiation import media_quality, language_quality

@dataclass(frozen=True)
class Representation:
    name: str
    media: str
    language: str

def select_representation(available, *, accept="", language="", maximum=64):
    if type(maximum) is not int or not 1 <= maximum <= 256:
        raise ValueError("Invalid representation limit")
    for header in (accept, language):
        if not isinstance(header, str) or len(header) > 4096 or any(ord(c) < 32 or ord(c) > 126 for c in header):
            raise ValueError("Invalid preference header")
        if len(header.split(",")) > 64:
            raise ValueError("Too many preferences")
    rows = list(islice(available, maximum + 1))
    if len(rows) > maximum:
        raise ValueError("Too many representations")
    seen = set()
    best, score = None, Decimal(0)
    for row in rows:
        if not isinstance(row, Representation) or not re.fullmatch(r"[A-Za-z0-9_.-]{1,64}", row.name):
            raise ValueError("Invalid representation")
        if row.name in seen:
            raise ValueError("Duplicate representation")
        seen.add(row.name)
        if not re.fullmatch(r"[A-Za-z0-9!#$&^_.+-]+/[A-Za-z0-9!#$&^_.+-]+", row.media):
            raise ValueError("Invalid media type")
        if not re.fullmatch(r"[A-Za-z]{1,8}(?:-[A-Za-z0-9]{1,8})*", row.language):
            raise ValueError("Invalid language tag")
        quality = media_quality(accept, row.media) * language_quality(language, row.language)
        if quality > score:
            best, score = row, quality
    return best

def representation_headers(row):
    if row is None:
        return {"Vary": "Accept, Accept-Language"}
    return {"Content-Type": row.media, "Content-Language": row.language,
            "Vary": "Accept, Accept-Language"}
