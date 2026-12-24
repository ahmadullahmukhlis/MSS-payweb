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


class LocalizedValidator:
    """Compiled localized field rules with explicit locale fallback.

    Catalogs contain trusted plain-text messages, not format expressions.
    Input values are never interpolated into returned errors.
    """
    def __init__(self,schema,catalogs,*,default_locale="en",reject_unknown=False,bail=False):
        from itertools import islice
        from types import MappingProxyType
        if (not isinstance(schema,Mapping) or not 1<=len(schema)<=200
                or type(reject_unknown) is not bool or type(bail) is not bool):
            raise ValueError("Invalid validation schema")
        fields={}
        for field,rules in schema.items():
            if not isinstance(field,str) or not 1<=len(field)<=128 or field=="_payload":
                raise ValueError("Invalid field")
            rows=tuple(islice(rules,33))
            if not 1<=len(rows)<=32 or any(not isinstance(r,Rule) or not callable(r.check)
                    or not isinstance(r.name,str) or not 1<=len(r.name)<=80 for r in rows):
                raise ValueError("Invalid field rules")
            fields[field]=rows
        if not isinstance(catalogs,Mapping) or not 1<=len(catalogs)<=32:
            raise ValueError("Invalid message catalogs")
        messages={}
        for locale,catalog in catalogs.items():
            key=self._locale(locale)
            if key in messages or not isinstance(catalog,Mapping) or len(catalog)>2000:
                raise ValueError("Invalid message catalog")
            rows={}
            for name,value in catalog.items():
                if (not isinstance(name,str) or not 1<=len(name)<=210
                        or not isinstance(value,str) or not 1<=len(value)<=500):
                    raise ValueError("Invalid message")
                value.encode("utf-8")
                rows[name]=value
            messages[key]=MappingProxyType(rows)
        self.default_locale=self._locale(default_locale)
        if self.default_locale not in messages:raise ValueError("Default catalog missing")
        self.fields=MappingProxyType(fields)
        self.catalogs=MappingProxyType(messages)
        self.reject_unknown=reject_unknown
        self.bail=bail

    @staticmethod
    def _locale(value):
        if not isinstance(value,str) or not re.fullmatch(r"[A-Za-z]{2,8}(?:-[A-Za-z0-9]{1,8}){0,3}",value):
            raise ValueError("Invalid locale")
        return value.lower()

    def fallback_chain(self,locale=None):
        locale=self.default_locale if locale is None else self._locale(locale)
        parts=locale.split("-")
        candidates=["-".join(parts[:i]) for i in range(len(parts),0,-1)]
        return tuple(dict.fromkeys([*candidates,self.default_locale]))

    def message(self,field,rule,*,locale=None):
        for name in self.fallback_chain(locale):
            catalog=self.catalogs.get(name,{})
            for key in (field+"."+rule,rule):
                if key in catalog:return catalog[key]
        return rule

    def errors(self,data,*,locale=None):
        from inspect import isawaitable,iscoroutine
        self.fallback_chain(locale)
        if not isinstance(data,Mapping) or len(data)>1000:
            raise ValueError("Invalid validation input")
        errors={}
        if self.reject_unknown and any(key not in self.fields for key in data):
            errors["_payload"]=[self.message("_payload","unknown",locale=locale)]
        for field,rules in self.fields.items():
            for rule in rules:
                outcome=rule.check(data.get(field))
                if isawaitable(outcome):
                    if iscoroutine(outcome):outcome.close()
                    raise TypeError("Synchronous validation rule required")
                if type(outcome) is not bool:raise TypeError("Expected boolean rule result")
                if not outcome:
                    errors.setdefault(field,[]).append(self.message(field,rule.name,locale=locale))
                    if self.bail:break
        return errors

    def validate(self,data,*,locale=None):
        from .validation import ValidationError
        errors=self.errors(data,locale=locale)
        if errors:raise ValidationError(errors)
        return {field:data[field] for field in self.fields if field in data}

    def passes(self,data,*,locale=None):
        return not self.errors(data,locale=locale)

    def batch_results(self,rows,*,locale=None,maximum=100):
        if type(maximum) is not int or not 1<=maximum<=1000 or not isinstance(rows,(tuple,list)) or len(rows)>maximum:
            raise ValueError("Invalid validation batch")
        return tuple(self.errors(row,locale=locale) for row in rows)

    def missing_messages(self,locale=None):
        chain=self.fallback_chain(locale)
        return tuple((field,rule.name) for field,rules in self.fields.items() for rule in rules
                     if not any(field+"."+rule.name in self.catalogs.get(loc,{}) or
                                rule.name in self.catalogs.get(loc,{}) for loc in chain))
