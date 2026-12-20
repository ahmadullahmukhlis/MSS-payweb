"""Parse exact localized decimal text without locale-global state."""
import re
from decimal import Decimal
from .locale_formatting import local_digits


def parse_local_decimal(value, *, system="latn", separator=".", group=",",
                        max_digits=64, max_places=12):
    if type(max_digits) is not int or not 1 <= max_digits <= 256:
        raise ValueError("Invalid digit limit")
    if type(max_places) is not int or not 0 <= max_places <= max_digits:
        raise ValueError("Invalid scale limit")
    if (not isinstance(separator, str) or not isinstance(group, str)
            or len(separator) != 1 or len(group) != 1 or separator == group
            or any(c.isalnum() or c in "+-" or c.isspace() for c in (separator, group))):
        raise ValueError("Invalid separators")
    digits = local_digits("0123456789", system)
    if not isinstance(value, str) or len(value) > max_digits * 2 + 2:
        raise ValueError("Invalid decimal input")
    chars = re.escape(digits)
    decimal = re.escape(separator)
    grouping = re.escape(group)
    pattern = rf"[+-]?(?:[{chars}]+|[{chars}]{{1,3}}(?:{grouping}[{chars}]{{3}})+)(?:{decimal}[{chars}]+)?"
    if re.fullmatch(pattern, value) is None:
        raise ValueError("Invalid localized number")
    normalized = value.translate(str.maketrans(digits, "0123456789")).replace(group, "").replace(separator, ".")
    integer, _, fraction = normalized.lstrip("+-").partition(".")
    if len(integer) + len(fraction) > max_digits or len(fraction) > max_places:
        raise ValueError("Decimal precision exceeded")
    return Decimal(normalized)
