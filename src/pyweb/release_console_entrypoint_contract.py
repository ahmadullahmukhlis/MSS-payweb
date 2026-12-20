"""Verify installed console entrypoints against a bounded expected manifest."""
from collections.abc import Mapping
from importlib.metadata import distribution
from itertools import islice
def verify_entrypoints(name,expected,*,lookup=distribution,exact=False,maximum=1000):
    if not isinstance(name,str) or not name.strip() or not callable(lookup):
        raise ValueError("Invalid distribution lookup")
    if type(exact) is not bool or type(maximum) is not int or not 1<=maximum<=10000:
        raise ValueError("Invalid entrypoint policy")
    if not isinstance(expected,Mapping) or len(expected)>maximum or any(
        not isinstance(key,str) or not key.strip() or not isinstance(value,str) or not value.strip()
        for key,value in expected.items()
    ): raise ValueError("Invalid expected entrypoint manifest")
    dist=lookup(name)
    entries=list(islice(dist.entry_points,maximum+1))
    if len(entries)>maximum: raise ValueError("Entrypoint inventory exceeded")
    found={}
    for entry in entries:
        if entry.group!="console_scripts": continue
        if not isinstance(entry.name,str) or not entry.name.strip() or not isinstance(entry.value,str) or not entry.value.strip():
            raise ValueError("Invalid console entry point")
        if entry.name in found: raise ValueError("Duplicate console entry point")
        found[entry.name]=entry.value
    if any(found.get(key)!=value for key,value in expected.items()) or (exact and set(found)!=set(expected)):
        raise ValueError("Console entry point mismatch")
    return dict(sorted(found.items()))

def entrypoint_inventory(name,*,lookup=distribution):
    return verify_entrypoints(name,{},lookup=lookup)

def validate_expected(expected):
    import re
    if not isinstance(expected,dict) or len(expected)>100:
        raise ValueError("Invalid entrypoint policy")
    if any(not isinstance(k,str) or not re.fullmatch(r"[A-Za-z0-9_.-]+",k) or not isinstance(v,str) or not re.fullmatch(r"[A-Za-z_]\w*(?:\.[A-Za-z_]\w*)*:[A-Za-z_]\w*(?:\.[A-Za-z_]\w*)*",v) for k,v in expected.items()):
        raise ValueError("Invalid entrypoint")
    return dict(expected)

def entrypoint_names(name,*,lookup=distribution):
    return tuple(entrypoint_inventory(name,lookup=lookup))

def entrypoint_target(name,command,*,lookup=distribution):
    entries=entrypoint_inventory(name,lookup=lookup)
    if command not in entries:
        raise LookupError("Missing command")
    return entries[command]

def entrypoint_diff(previous,current):
    return {"added":tuple(sorted(current.keys()-previous.keys())),"removed":tuple(sorted(previous.keys()-current.keys())),"changed":tuple(sorted(k for k in previous.keys()&current.keys() if previous[k]!=current[k]))}

def missing_entrypoints(name,expected,*,lookup=distribution):
    return tuple(sorted(validate_expected(expected).keys()-entrypoint_inventory(name,lookup=lookup).keys()))

def entrypoint_report(name,expected,*,lookup=distribution):
    expected=validate_expected(expected);actual=entrypoint_inventory(name,lookup=lookup)
    return {"count":len(actual),**entrypoint_diff(expected,actual)}

def require_exact_entrypoints(name,expected,*,lookup=distribution):
    expected=validate_expected(expected);actual=entrypoint_inventory(name,lookup=lookup)
    if actual!=expected:
        raise ValueError("Entrypoint inventory mismatch")
    return actual

def entrypoint_digest(name,*,lookup=distribution):
    import hashlib,json
    return hashlib.sha256(json.dumps(entrypoint_inventory(name,lookup=lookup),sort_keys=True,separators=(",",":")).encode()).hexdigest()

def require_entrypoint_digest(name,expected,*,lookup=distribution):
    actual=entrypoint_digest(name,lookup=lookup)
    if actual!=expected:
        raise ValueError("Entrypoint digest mismatch")
    return actual
