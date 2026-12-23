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


def nonblank():
    return Rule("nonblank", lambda v: isinstance(v,str) and bool(v.strip()))

def finite_number():
    import math
    return Rule("finite_number",lambda v: type(v) is int or (type(v) is float and math.isfinite(v)))

def list_value():
    return Rule("list",lambda v:isinstance(v,list))

def object_value():
    return Rule("object",lambda v:isinstance(v,Mapping))

def length_between(low,high):
    if type(low) is not int or type(high) is not int or not 0<=low<=high:
        raise ValueError("Invalid length bounds")
    return Rule("length_between",lambda v:isinstance(v,str) and low<=len(v)<=high)

def integer_between(low,high):
    if type(low) is not int or type(high) is not int or low>high:
        raise ValueError("Invalid integer bounds")
    return Rule("integer_between",lambda v:type(v) is int and low<=v<=high)

def uuid_string():
    from uuid import UUID
    def check(value):
        if not isinstance(value,str):
            return False
        try:
            return str(UUID(value))==value.lower()
        except ValueError:
            return False
    return Rule("uuid",check)

def email_address():
    # Deliberately conservative ASCII mailbox syntax; no DNS lookup.
    regex=re.compile(r"[A-Za-z0-9!#$%&'*+/=?^_`{|}~-]+(?:\.[A-Za-z0-9!#$%&'*+/=?^_`{|}~-]+)*@(?:[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?\.)+[A-Za-z]{2,63}")
    return Rule("email",lambda v:isinstance(v,str) and len(v)<=254 and len(v.split("@")[0])<=64 and regex.fullmatch(v) is not None)

def all_of(*rules):
    if not rules or any(not isinstance(rule,Rule) for rule in rules):
        raise ValueError("Expected validation rules")
    return Rule("all_of",lambda v:all(rule.check(v) for rule in rules))

def any_of(*rules):
    if not rules or any(not isinstance(rule,Rule) for rule in rules):
        raise ValueError("Expected validation rules")
    return Rule("any_of",lambda v:any(rule.check(v) for rule in rules))
