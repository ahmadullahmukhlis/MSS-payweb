"""Validate application-provided response header maps. Use these rule factories in FormRequest schemas."""
from .validation import Rule
import re


def _parse(value):
    if not isinstance(value, dict) or not 1 <= len(value) <= 256:
        return None
    for k, v in value.items():
        if not isinstance(k, str) or not 1 <= len(k) <= 128 or not isinstance(v, str) or len(v) > 4096:
            return None
        try:
            v.encode("utf-8")
        except UnicodeEncodeError:
            return None
        if not (re.fullmatch(r"[A-Za-z0-9_-]+", k) and not any(ord(c) < 32 or ord(c) == 127 for c in v)):
            return None
    return value


def unique_names():
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        return len({k.lower() for k in x}) == len(x)

    return Rule(check, "Invalid unique names.")


def byte_budget(maximum):
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        return sum(len(k) + len(v.encode("utf-8")) + 4 for k, v in x.items()) <= maximum

    return Rule(check, "Invalid byte budget.")


def allowed_prefixes(names):
    prefixes = tuple(s.lower() for s in names)

    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        return all(k.lower().startswith(prefixes) for k in x)

    return Rule(check, "Invalid allowed prefixes.")


def end_to_end():
    blocked = {"keep-alive", "connection", "te", "trailer", "upgrade", "transfer-encoding", "proxy-authorization", "proxy-authenticate", "proxy-connection"}

    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        return not any(k.lower() in blocked for k in x)

    return Rule(check, "Invalid end to end.")


def visible_ascii():
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        return all(v.isascii() and v.isprintable() and v == v.strip() for v in x.values())

    return Rule(check, "Invalid visible ascii.")
