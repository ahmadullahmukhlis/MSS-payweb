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

def profile_fields(profile,profiles,*,common=()):
    from collections import defaultdict
    class Present(defaultdict):
        def __contains__(self,key): return True
        def get(self,key,default=None): return "present"
    return verify_profile(Present(lambda:"present"),profile,profiles,common=common)

def profile_missing(environ,profile,profiles,*,common=()):
    fields=profile_fields(profile,profiles,common=common)
    return tuple(k for k in fields if not isinstance(environ.get(k),str) or not environ[k].strip())

def profile_report(environ,profile,profiles,*,common=()):
    fields=profile_fields(profile,profiles,common=common);missing=profile_missing(environ,profile,profiles,common=common)
    return {"profile":profile,"required":fields,"missing":missing,"ready":not missing}

def profile_all_reports(environ,profiles,*,common=()):
    if not isinstance(profiles,dict) or not 1<=len(profiles)<=32: raise ValueError("Invalid profiles")
    return {name:profile_report(environ,name,profiles,common=common) for name in profiles}

def profile_difference(before,after,profiles,*,common=()):
    a,b=map(lambda p:profile_fields(p,profiles,common=common),(before,after))
    return {"added":tuple(k for k in b if k not in a),"removed":tuple(k for k in a if k not in b)}

def profile_shared_fields(profiles,*,common=()):
    if not isinstance(profiles,dict) or not profiles: raise ValueError("Invalid profiles")
    rows=[profile_fields(k,profiles,common=common) for k in profiles]
    return tuple(k for k in rows[0] if all(k in row for row in rows))

def profile_require_ready(environ,profile,profiles,*,common=()):
    report=profile_report(environ,profile,profiles,common=common)
    if not report["ready"]: raise ValueError("Deployment environment incomplete")
    return report

def profile_select(environ,profile,profiles,*,common=()):
    fields=verify_profile(environ,profile,profiles,common=common)
    return {k:environ[k] for k in fields}

def profile_unknown(environ,profile,profiles,*,prefix,common=()):
    if not isinstance(prefix,str) or not re.fullmatch(r"[A-Z_][A-Z0-9_]*",prefix): raise ValueError("Invalid prefix")
    fields=profile_fields(profile,profiles,common=common)
    return tuple(sorted(k for k in environ if k.startswith(prefix) and k not in fields))

def profile_extend(profiles,profile,fields):
    if not isinstance(profiles,dict) or profile not in profiles or not isinstance(fields,(list,tuple)): raise ValueError("Invalid profile")
    result={**profiles,profile:tuple(dict.fromkeys([*profiles[profile],*fields]))}
    profile_fields(profile,result)
    return result
