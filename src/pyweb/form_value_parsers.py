"""Strict browser form parser factories for use with Field(parser=...)."""
from datetime import date, datetime, time, timezone
from decimal import Decimal
from ipaddress import ip_address
from uuid import UUID
import re


def _text(value, maximum=128):
    if not isinstance(value, str) or not 1 <= len(value) <= maximum:
        raise ValueError("Invalid field text")
    return value


def checkbox(value):
    """Parse an explicit boolean without Python's bool('false') trap."""
    value = _text(value, 5).lower()
    if value in ("true", "1", "on", "yes"):
        return True
    if value in ("false", "0", "off", "no"):
        return False
    raise ValueError("Invalid checkbox")


def integer(*, minimum=-(2**63), maximum=2**63-1):
    if type(minimum) is not int or type(maximum) is not int or minimum > maximum:
        raise ValueError("Invalid integer limits")
    def parse(value):
        if not re.fullmatch(r"[+-]?[0-9]{1,19}", _text(value, 20)):
            raise ValueError("Invalid integer")
        result = int(value)
        if not minimum <= result <= maximum:
            raise ValueError("Integer outside bounds")
        return result
    return parse


def decimal_number(*, precision=18, scale=2):
    if (type(precision) is not int or type(scale) is not int
            or not 1 <= precision <= 100 or not 0 <= scale <= precision):
        raise ValueError("Invalid decimal limits")
    def parse(value):
        if not re.fullmatch(r"[+-]?[0-9]+(?:\.[0-9]+)?", _text(value, 103)):
            raise ValueError("Invalid decimal")
        whole, _, fractional = value.lstrip("+-").partition(".")
        if len(whole.lstrip("0")) > precision-scale or len(fractional) > scale:
            raise ValueError("Decimal outside precision")
        return Decimal(value)
    return parse


def calendar_date(value):
    if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", _text(value, 10)):
        raise ValueError("Invalid calendar date")
    return date.fromisoformat(value)


def local_time(value):
    if not re.fullmatch(r"[0-9]{2}:[0-9]{2}(?::[0-9]{2}(?:\.[0-9]{1,6})?)?", _text(value, 15)):
        raise ValueError("Invalid local time")
    return time.fromisoformat(value)


def local_datetime(value):
    value = _text(value, 26)
    if value.count("T") != 1:
        raise ValueError("Invalid local datetime")
    day, clock = value.split("T")
    return datetime.combine(calendar_date(day), local_time(clock))


def utc_instant(value):
    value = _text(value, 32)
    if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]{1,6})?(?:Z|[+-](?:[01][0-9]|2[0-3]):[0-5][0-9])", value):
        raise ValueError("Invalid timestamp")
    try:
        return datetime.fromisoformat(value).astimezone(timezone.utc)
    except OverflowError:
        raise ValueError("Timestamp outside range") from None


def uuid_value(*, versions=(4,)):
    if not isinstance(versions, (tuple, list)) or not versions or any(
            type(v) is not int or not 1 <= v <= 8 for v in versions):
        raise ValueError("Invalid UUID policy")
    versions = frozenset(versions)
    def parse(value):
        result = UUID(_text(value, 36))
        if str(result) != value or result.version not in versions:
            raise ValueError("Invalid UUID")
        return result
    return parse


def choice(values):
    if (not isinstance(values, (list, tuple)) or not 1 <= len(values) <= 1000
            or any(not isinstance(v, str) or not 1 <= len(v) <= 256 for v in values)):
        raise ValueError("Invalid choices")
    allowed = frozenset(values)
    if len(allowed) != len(values):
        raise ValueError("Duplicate choices")
    def parse(value):
        if _text(value, 256) not in allowed:
            raise ValueError("Unknown choice")
        return value
    return parse


def network_address(*, version=None):
    if version is not None and (type(version) is not int or version not in (4, 6)):
        raise ValueError("Invalid IP version")
    def parse(value):
        value = _text(value, 45)
        if "%" in value:
            raise ValueError("Scoped addresses unsupported")
        result = ip_address(value)
        if version is not None and result.version != version:
            raise ValueError("Invalid IP version")
        return result
    return parse
