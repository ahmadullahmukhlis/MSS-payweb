"""Explicit rule combinators for the existing Validator."""
from enum import Enum
from collections.abc import Mapping
from copy import deepcopy
import re
from .validation import Rule
from .orm_tools import sync_call

def _rule(rule):
    if not isinstance(rule,Rule) or not callable(rule.check): raise TypeError('Expected Rule')
    return rule

def _rules(rules):
    if not 1<=len(rules)<=32: raise ValueError('Expected 1 to 32 rules')
    return tuple(map(_rule,rules))

def _check(rule,value,data):
    result=sync_call(rule.check,value,data)
    if type(result) is not bool: raise TypeError('Expected boolean rule result')
    return result

def _equal(a,b):
    return type(a) is type(b) and a==b

class Rules:
    @staticmethod
    def predicate(callback,message='Invalid value.'):
        if not callable(callback) or not isinstance(message,str) or not 1<=len(message)<=512: raise ValueError('Invalid rule')
        return Rule(callback,message)

    @staticmethod
    def one_of(*values):
        if not 1<=len(values)<=100: raise ValueError('Invalid choices')
        choices=deepcopy(values)
        return Rule(lambda v,d:any(_equal(v,c) for c in choices),'Invalid selection.')

    @staticmethod
    def not_one_of(*values):
        included=Rules.one_of(*values)
        return Rule(lambda v,d:not _check(included,v,d),'Selection is prohibited.')

    @staticmethod
    def enum(enum_type):
        if not isinstance(enum_type,type) or not issubclass(enum_type,Enum): raise TypeError('Expected enum')
        return Rules.one_of(*(member.value for member in enum_type))

    @staticmethod
    def matches(pattern,*,max_length=4096):
        if not isinstance(pattern,str) or not 1<=len(pattern)<=256 or type(max_length) is not int or not 1<=max_length<=65536: raise ValueError('Invalid pattern')
        compiled=re.compile(pattern)
        return Rule(lambda v,d:isinstance(v,str) and len(v)<=max_length and compiled.fullmatch(v) is not None,'Invalid format.')

    @staticmethod
    def all_of(*rules):
        selected=_rules(rules)
        return Rule(lambda v,d:all(_check(r,v,d) for r in selected),'All conditions must pass.')

    @staticmethod
    def any_of(*rules):
        selected=_rules(rules)
        return Rule(lambda v,d:any(_check(r,v,d) for r in selected),'At least one condition must pass.')

    @staticmethod
    def when(condition,rule,otherwise=None):
        if not callable(condition): raise TypeError('Expected condition')
        rule=_rule(rule)
        if otherwise is not None: otherwise=_rule(otherwise)
        def check(value,data):
            result=sync_call(condition,data)
            if type(result) is not bool: raise TypeError('Expected boolean condition')
            return _check(rule,value,data) if result else otherwise is None or _check(otherwise,value,data)
        return Rule(check,'Conditional validation failed.')

    @staticmethod
    def each(rule,*,maximum=100):
        rule=_rule(rule)
        if type(maximum) is not int or not 1<=maximum<=1000: raise ValueError('Invalid array budget')
        return Rule(lambda v,d:isinstance(v,list) and len(v)<=maximum and all(_check(rule,item,d) for item in v),'Invalid array item.')

    @staticmethod
    def mapping_values(rule,*,maximum=100):
        rule=_rule(rule)
        if type(maximum) is not int or not 1<=maximum<=1000: raise ValueError('Invalid object budget')
        return Rule(lambda v,d:isinstance(v,Mapping) and len(v)<=maximum and all(_check(rule,item,d) for item in v.values()),'Invalid object value.')

    @staticmethod
    def negate(rule):
        rule = _rule(rule)
        return Rule(lambda v, d: not _check(rule, v, d), "Condition must not pass.")

    @staticmethod
    def exactly_one(*rules):
        selected = _rules(rules)
        return Rule(lambda v, d: sum(_check(r, v, d) for r in selected) == 1, "Exactly one condition must pass.")

    @staticmethod
    def nullable(rule):
        rule = _rule(rule)
        return Rule(lambda v, d: v is None or _check(rule, v, d), "Invalid non-null value.")

    @staticmethod
    def same_as(field):
        if not isinstance(field, str) or not field:
            raise ValueError("Expected field name")
        return Rule(lambda v, d: field in d and _equal(v, d[field]), "Values must match.")

    @staticmethod
    def different_from(field):
        if not isinstance(field, str) or not field:
            raise ValueError("Expected field name")
        return Rule(lambda v, d: field in d and not _equal(v, d[field]), "Values must differ.")

    @staticmethod
    def text_length(minimum, maximum):
        if type(minimum) is not int or type(maximum) is not int or not 0 <= minimum <= maximum <= 65536:
            raise ValueError("Invalid text bounds")
        return Rule(lambda v, d: isinstance(v, str) and minimum <= len(v) <= maximum, "Invalid text length.")

    @staticmethod
    def array_length(minimum, maximum):
        if type(minimum) is not int or type(maximum) is not int or not 0 <= minimum <= maximum <= 10000:
            raise ValueError("Invalid array bounds")
        return Rule(lambda v, d: isinstance(v, list) and minimum <= len(v) <= maximum, "Invalid array length.")

    @staticmethod
    def object_shape(fields, *, allow_extra=False):
        if not isinstance(fields, Mapping) or len(fields) > 100 or any(not isinstance(k, str) or not k for k in fields) or type(allow_extra) is not bool:
            raise ValueError("Invalid object shape")
        selected = {k: _rule(r) for k, r in fields.items()}
        return Rule(lambda v, d: isinstance(v, Mapping) and set(selected) <= set(v) and (allow_extra or set(v) == set(selected)) and all(_check(r, v[k], d) for k, r in selected.items()), "Invalid object shape.")

    @staticmethod
    def finite_between(minimum, maximum):
        import math
        def finite(x):
            return type(x) is int or (type(x) is float and math.isfinite(x))
        if not finite(minimum) or not finite(maximum) or minimum > maximum:
            raise ValueError("Invalid numeric bounds")
        return Rule(lambda v, d: finite(v) and minimum <= v <= maximum, "Number outside bounds.")

    @staticmethod
    def each_key(rule, *, maximum=100):
        rule = _rule(rule)
        if type(maximum) is not int or not 1 <= maximum <= 1000:
            raise ValueError("Invalid object budget")
        return Rule(lambda v, d: isinstance(v, Mapping) and len(v) <= maximum and all(_check(rule, k, d) for k in v), "Invalid object key.")
