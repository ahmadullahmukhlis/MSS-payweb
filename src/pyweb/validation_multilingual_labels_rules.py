"""Check multilingual labels for normalization collisions and display constraints. Use these rule factories in FormRequest schemas."""
from .validation import Rule
from unicodedata import normalize, category, bidirectional
from .validation_unicode_text import require_clean_text


def _parse(value):
    if type(value) is not list or not 1 <= len(value) <= 256:
        return None
    try:
        return [require_clean_text(v, max_bytes=512) for v in value]
    except (ValueError, TypeError, UnicodeError):
        return None


def normalized_unique():
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        return len({normalize("NFKC", v).strip().casefold() for v in x}) == len(x)

    return Rule(check, "Invalid normalized unique.")


def display_budget(maximum):
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        return sum(len(normalize("NFC", v).encode("utf-8")) for v in x) <= maximum

    return Rule(check, "Invalid display budget.")


def single_direction():
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        for label in x:
            directions = {bidirectional(c) for c in label}
            if "L" in directions and directions.intersection({"R", "AL"}):
                return False
        return True

    return Rule(check, "Invalid single direction.")


def no_leading_marks():
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        return all(v.strip() and not category(v.strip()[0]).startswith("M") for v in x)

    return Rule(check, "Invalid no leading marks.")


def digit_consistency():
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        return all(len({ord(c) - int(c) for c in v if c.isdecimal()}) <= 1 for v in x)

    return Rule(check, "Invalid digit consistency.")
