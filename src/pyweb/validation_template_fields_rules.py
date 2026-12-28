"""Check template placeholders before saving notification content. Use these rule factories in FormRequest schemas."""
from .validation import Rule
from string import Template
from .installer_template_variable_validation import template_variables


def _parse(value):
    try:
        return set(template_variables(value, max_bytes=16384))
    except ValueError:
        return None


def variable_contract(required, allowed):
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        return set(required) <= x <= set(allowed)

    return Rule(check, "Invalid variable contract.")


def variable_groups(groups):
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        return all(x.isdisjoint(g) or x.issuperset(g) for g in groups)

    return Rule(check, "Invalid variable groups.")


def prefix_policy(prefix):
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        return all(k.startswith(prefix) and len(k) > len(prefix) for k in x)

    return Rule(check, "Invalid prefix policy.")


def repeat_limit(maximum):
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        from collections import Counter
        counts = Counter(m.group("named") or m.group("braced") for m in Template.pattern.finditer(value))
        return all(counts[k] <= maximum for k in x)

    return Rule(check, "Invalid repeat limit.")


def render_budget(widths, maximum):
    def check(value, _data):
        x = _parse(value)
        if x is None:
            return False
        if not x.issubset(widths):
            return False
        total = len(value.encode("utf-8"))
        for match in Template.pattern.finditer(value):
            key = match.group("named") or match.group("braced")
            total += (widths[key] if key else 1) - len(match.group(0))
        return total <= maximum

    return Rule(check, "Invalid render budget.")
