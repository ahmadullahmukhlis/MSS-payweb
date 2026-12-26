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


def slug_value(value):
    value=_text(value,128)
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*",value):
        raise ValueError("Invalid slug")
    return value


def currency_code(value):
    value=_text(value,3)
    if not re.fullmatch(r"[A-Z]{3}",value):
        raise ValueError("Invalid currency code syntax")
    return value


def country_code(value):
    value=_text(value,2)
    if not re.fullmatch(r"[A-Z]{2}",value):
        raise ValueError("Invalid country code syntax")
    return value


def telephone_e164(value):
    value=_text(value,16)
    if not re.fullmatch(r"\+[1-9][0-9]{1,14}",value):
        raise ValueError("Invalid E.164 number syntax")
    return value


def month_value(value):
    value=_text(value,7)
    if not re.fullmatch(r"[0-9]{4}-[0-9]{2}",value):
        raise ValueError("Invalid month")
    return date.fromisoformat(value+"-01")


def week_value(value):
    value=_text(value,8)
    if not re.fullmatch(r"[0-9]{4}-W[0-9]{2}",value):
        raise ValueError("Invalid week")
    return date.fromisocalendar(int(value[:4]),int(value[-2:]),1)


def color_value(value):
    value=_text(value,7)
    if not re.fullmatch(r"#[0-9A-Fa-f]{6}",value):
        raise ValueError("Invalid RGB color")
    return value.lower()


def timezone_value(value):
    from zoneinfo import ZoneInfo,ZoneInfoNotFoundError
    value=_text(value,128)
    if not re.fullmatch(r"[A-Za-z0-9_+.-]+(?:/[A-Za-z0-9_+.-]+)*",value) or any(p in (".","..") for p in value.split("/")):
        raise ValueError("Invalid timezone")
    try:return ZoneInfo(value)
    except ZoneInfoNotFoundError:raise ValueError("Unknown timezone") from None


def network_prefix(*,version=None):
    from ipaddress import ip_network
    if version is not None and (type(version) is not int or version not in (4,6)):
        raise ValueError("Invalid IP version")
    def parse(value):
        value=_text(value,64)
        if "%" in value or not re.search(r"/[0-9]{1,3}$",value):
            raise ValueError("Expected CIDR prefix")
        result=ip_network(value,strict=True)
        if version is not None and result.version!=version:
            raise ValueError("Invalid IP version")
        return result
    return parse


def unsigned_hex(*,length):
    if type(length) is not int or not 1<=length<=128:
        raise ValueError("Invalid hexadecimal length")
    def parse(value):
        value=_text(value,length)
        if len(value)!=length or not re.fullmatch(r"[0-9A-Fa-f]+",value):
            raise ValueError("Invalid hexadecimal value")
        return value.lower()
    return parse
