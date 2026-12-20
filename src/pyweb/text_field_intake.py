"""Explicit text normalization policy for mapping-based form intake."""
from collections.abc import Mapping
from .text_normalization import nfc, normalize_newlines, utf8_length


def normalize_fields(data, *, fields, required=(), max_bytes=4096, max_fields=100,
                     strip=False, allow_blank=True):
    if not isinstance(data, Mapping):
        raise TypeError("Expected field mapping")
    if type(max_fields) is not int or not 1 <= max_fields <= 1000:
        raise ValueError("Invalid field limit")
    if type(max_bytes) is not int or not 1 <= max_bytes <= 1048576:
        raise ValueError("Invalid byte limit")
    if type(strip) is not bool or type(allow_blank) is not bool:
        raise TypeError("Expected boolean policy")
    allowed = frozenset(fields)
    mandatory = frozenset(required)
    if len(allowed) > max_fields or not mandatory <= allowed:
        raise ValueError("Invalid field policy")
    if len(data) > max_fields or not mandatory <= data.keys() or not data.keys() <= allowed:
        raise ValueError("Invalid field inventory")
    result = {}
    for key, value in data.items():
        if not isinstance(key, str) or not isinstance(value, str):
            raise TypeError("Expected text fields")
        if utf8_length(value) > max_bytes:
            raise ValueError("Text field exceeds byte limit")
        value = nfc(normalize_newlines(value))
        if any((ord(c) < 32 and c not in "\n\t") or 127 <= ord(c) <= 159 for c in value):
            raise ValueError("Disallowed text control")
        if strip:
            value = value.strip()
        if not allow_blank and not value.strip():
            raise ValueError("Blank text field")
        if utf8_length(value) > max_bytes:
            raise ValueError("Normalized text exceeds byte limit")
        result[key] = value
    return result
