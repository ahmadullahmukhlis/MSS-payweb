"""Constrain language negotiation for localized forms. Use these rule factories in FormRequest schemas."""
from .validation import Rule
from .http_accept_language_parser import language_preferences


def _parse(value):
    try:
        return language_preferences(value) or None
    except ValueError:
        return None


def unique_languages():
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        tags = [part.partition(";")[0].strip().lower() for part in value.split(",") if part.strip()]
        return len(set(tags)) == len(tags)

    return Rule(check, "Invalid unique languages.")


def preferred_locale(supported):
    supported = frozenset(tag.replace("_", "-").lower() for tag in supported)

    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        return x[0][0] in supported

    return Rule(check, "Invalid preferred locale.")


def wildcard_fallback():
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        return all(tag != "*" or q < x[0][1] for tag, q in x)

    return Rule(check, "Invalid wildcard fallback.")


def base_language(language, quality):
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        return any(tag.split("-")[0] == language.lower() and q >= quality for tag, q in x)

    return Rule(check, "Invalid base language.")


def region_budget(limit):
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        return len({tag.split("-")[0] for tag, _ in x}) <= limit

    return Rule(check, "Invalid region budget.")
