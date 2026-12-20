"""Validate required variables by an explicitly selected deployment profile."""
import re
from .deployment_environment_variable_contract import verify_environment
def verify_profile(environ,profile,profiles,*,common=()):
    if not isinstance(profiles,dict) or not 1<=len(profiles)<=32 or not isinstance(profile,str) or profile not in profiles or not isinstance(common,(tuple,list)) or len(common)>100: raise ValueError("Invalid environment profile")
    for name,fields in profiles.items():
        if not isinstance(name,str) or not re.fullmatch(r"[a-z][a-z0-9_-]{0,63}",name) or not isinstance(fields,(tuple,list)) or len(fields)>100 or any(not isinstance(k,str) or not re.fullmatch(r"[A-Z_][A-Z0-9_]*",k) for k in fields) or len(set(fields))!=len(fields): raise ValueError("Invalid profile contract")
    if any(not isinstance(k,str) or not re.fullmatch(r"[A-Z_][A-Z0-9_]*",k) for k in common) or len(set(common))!=len(common): raise ValueError("Invalid common contract")
    fields=tuple(dict.fromkeys([*common,*profiles[profile]]))
    if fields: verify_environment(environ,fields)
    return fields
