"""Bounded Content-Language field handling.

Checks the basic language-tag shape, not the IANA subtag registry.
"""
import re
from itertools import islice
_TAG=re.compile(r"[A-Za-z]{1,8}(?:-[A-Za-z0-9]{1,8}){0,15}",re.ASCII)

def language_tag(value):
    if not isinstance(value,str) or len(value)>143 or not _TAG.fullmatch(value):
        raise ValueError("Invalid language tag")
    return value.lower()

def normalize_languages(values):
    if isinstance(values,(str,bytes)): raise ValueError("Expected language iterable")
    rows=list(islice(values,33))
    if len(rows)>32: raise ValueError("Too many languages")
    return tuple(dict.fromkeys(map(language_tag,rows)))

def parse_content_language(value):
    if not isinstance(value,str) or not 1<=len(value)<=4096: raise ValueError("Invalid header")
    return normalize_languages(part.strip(" \t") for part in value.split(","))

def format_content_language(values):
    rows=normalize_languages(values)
    if not rows: raise ValueError("Empty language header")
    result=", ".join(rows)
    if len(result)>4096: raise ValueError("Header too large")
    return result

def primary_language(value): return language_tag(value).split("-")[0]

def language_matches(value,requested):
    value,requested=language_tag(value),language_tag(requested)
    return value==requested or value.startswith(requested+"-")

def has_language(values,requested):
    requested=language_tag(requested)
    return any(language_matches(value,requested) for value in normalize_languages(values))

def language_union(left,right):
    return normalize_languages((*normalize_languages(left),*normalize_languages(right)))

def language_intersection(left,right):
    right=set(normalize_languages(right))
    return tuple(value for value in normalize_languages(left) if value in right)

def select_language(values,preferences):
    available=normalize_languages(values)
    for preferred in normalize_languages(preferences):
        if preferred in available: return preferred
        match=next((value for value in available if language_matches(value,preferred)),None)
        if match is not None: return match
    return None
