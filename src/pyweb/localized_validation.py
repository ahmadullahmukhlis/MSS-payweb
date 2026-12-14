"""Composable validation with localized error messages."""
from collections.abc import Callable, Mapping
from dataclasses import dataclass
import re

@dataclass(frozen=True)
class Rule:
    name: str
    check: Callable[[object], bool]

def required():
    return Rule("required", lambda v: v is not None and v != "")

def string():
    return Rule("string", lambda v: isinstance(v, str))

def integer():
    return Rule("integer", lambda v: type(v) is int)

def boolean():
    return Rule("boolean", lambda v: type(v) is bool)

def min_length(n):
    return Rule("min_length", lambda v: isinstance(v, str) and len(v) >= n)

def max_length(n):
    return Rule("max_length", lambda v: isinstance(v, str) and len(v) <= n)

def minimum(n):
    return Rule("minimum", lambda v: type(v) in (int, float) and v >= n)

def maximum(n):
    return Rule("maximum", lambda v: type(v) in (int, float) and v <= n)

def one_of(values):
    allowed = tuple(values)
    return Rule("one_of", lambda v: v in allowed)

def pattern(expression):
    compiled = re.compile(expression)
    return Rule("pattern", lambda v: isinstance(v, str) and compiled.fullmatch(v) is not None)

def nullable(rule):
    return Rule(rule.name, lambda v: v is None or rule.check(v))

def validate(data: Mapping, schema: Mapping, messages: Mapping | None = None):
    """Return field errors; callers decide how to expose them."""
    messages = messages or {}
    errors = {}
    for field, rules in schema.items():
        for rule in rules:
            if not rule.check(data.get(field)):
                errors.setdefault(field, []).append(messages.get(rule.name, rule.name))
    return errors
