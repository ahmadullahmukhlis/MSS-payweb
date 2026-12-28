"""Validate localized amount lists with exact decimal arithmetic. Use these rule factories in FormRequest schemas."""
from .validation import Rule
from decimal import Decimal
from .locale_decimal_intake import parse_local_decimal


def _parse(value, system):
    if type(value) is not list or not 1 <= len(value) <= 500:
        return None
    try:
        return [parse_local_decimal(v, system=system, max_digits=18, max_places=4) for v in value]
    except ValueError:
        return None


def amount_total(total, system="latn"):
    expected = Decimal(str(total))

    def check(value, _data):
        x = _parse(value, system)
        if x is None:
            return False
        return sum(x) == expected

    return Rule(check, "Invalid amount total.")


def settlement_grid(increment, system="latn"):
    step = Decimal(str(increment))
    if not Decimal("0.0001") <= step <= 10**18:
        raise ValueError("Invalid increment")

    def check(value, _data):
        x = _parse(value, system)
        if x is None:
            return False
        return all(v % step == 0 for v in x)

    return Rule(check, "Invalid settlement grid.")


def minor_precision(places, system="latn"):
    def check(value, _data):
        x = _parse(value, system)
        if x is None:
            return False
        return all(v.as_tuple().exponent >= -places for v in x)

    return Rule(check, "Invalid minor precision.")


def signed_balance(system="latn"):
    def check(value, _data):
        x = _parse(value, system)
        if x is None:
            return False
        return sum(x) == 0 and any(n > 0 for n in x)

    return Rule(check, "Invalid signed balance.")


def gross_ceiling(maximum, system="latn"):
    limit = Decimal(str(maximum))

    def check(value, _data):
        x = _parse(value, system)
        if x is None:
            return False
        return sum(abs(n) for n in x) <= limit

    return Rule(check, "Invalid gross ceiling.")
