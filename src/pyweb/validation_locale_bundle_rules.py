"""Validate localized text bundles before publication. Use these rule factories in FormRequest schemas."""
from .validation import Rule
from .localization import _PARAMETER


def _parse(value):
    if not isinstance(value, dict) or not 1 <= len(value) <= 256:
        return None
    for k, v in value.items():
        if not isinstance(k, str) or not 1 <= len(k) <= 128 or not isinstance(v, str) or len(v) > 4096:
            return None
        if not (True):
            return None
    return value


def required_locales(locales):
    locales = tuple(locales)

    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        return set(locales).issubset(x) and all(x[k].strip() for k in locales)

    return Rule(check, "Invalid required locales.")


def placeholder_parity():
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        def tokens(text):
            return set(_PARAMETER.findall(text))
        return all(tokens(v) == tokens(next(iter(x.values()))) for v in x.values())

    return Rule(check, "Invalid placeholder parity.")


def unique_tags():
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        return len({k.replace("_", "-").casefold() for k in x}) == len(x)

    return Rule(check, "Invalid unique tags.")


def plural_forms(counts):
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        return all(len(v.split("|")) == counts.get(k) and all(t.strip() for t in v.split("|")) for k, v in x.items())

    return Rule(check, "Invalid plural forms.")


def regional_fallback():
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        tags = {k.replace("_", "-").casefold() for k in x}
        return all("-" not in k or k.rsplit("-", 1)[0] in tags for k in tags)

    return Rule(check, "Invalid regional fallback.")
