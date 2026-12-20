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
