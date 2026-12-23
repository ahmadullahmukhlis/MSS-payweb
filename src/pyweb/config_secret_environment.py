"""Explicit application-owned environment-to-secret-file resolution.

No process environment mutations or implicit reads of arbitrary file paths.
Only configured keys may resolve a file in the configured private directory.
"""
import re
from collections.abc import Mapping
from types import MappingProxyType
from .config_secret_file import read_secret_at,secret_path_under_root,secret_size_limit

def environment_secret_keys(keys):
    if not isinstance(keys,(tuple,list)) or not 1<=len(keys)<=100 or any(not isinstance(k,str) or not re.fullmatch(r"[A-Z][A-Z0-9_]{0,127}",k) or k.endswith("_FILE") for k in keys) or len(set(keys))!=len(keys):
        raise ValueError("Invalid secret keys")
    return tuple(keys)

def environment_secret_plan(environment,keys,*,required=(),allow_inline=False):
    keys=environment_secret_keys(keys)
    if not isinstance(environment,Mapping) or not isinstance(required,(tuple,list)) or not set(required)<=set(keys) or type(allow_inline) is not bool:
        raise ValueError("Invalid secret policy")
    result={}
    for key in keys:
        inline=key in environment;file=key+"_FILE" in environment
        if inline and file: raise ValueError("Conflicting secret sources")
        if inline:
            if not allow_inline: raise PermissionError("Inline secret denied")
            result[key]="inline"
        elif file: result[key]="file"
        elif key in required: raise ValueError("Required secret missing")
        else: result[key]="missing"
    return result

def environment_secret_filename(value):
    secret_path_under_root(".",value)
    return value

def environment_secret_inline(value,*,maximum=65536):
    secret_size_limit(maximum)
    if not isinstance(value,str) or not 1<=len(value.encode("utf-8"))<=maximum or "\x00" in value:
        raise ValueError("Invalid inline secret")
    return value

def resolve_environment_secrets(environment,root,keys,*,required=(),allow_inline=False,maximum=65536,max_total=1048576,owner=None):
    secret_size_limit(maximum);secret_size_limit(max_total)
    environment=dict(environment)
    plan=environment_secret_plan(environment,keys,required=required,allow_inline=allow_inline)
    filenames={k:environment_secret_filename(environment[k+"_FILE"]) for k,v in plan.items() if v=="file"}
    result={};remaining=max_total
    for key,source in plan.items():
        if source=="missing": continue
        if remaining<=0: raise ValueError("Secret byte budget exceeded")
        limit=min(maximum,remaining)
        value=environment_secret_inline(environment[key],maximum=limit) if source=="inline" else read_secret_at(root,filenames[key],maximum=limit,owner=owner)
        remaining-=len(value.encode("utf-8"))
        result[key]=value
    return MappingProxyType(result)

def apply_environment_secrets(environment,root,keys,**policy):
    keys=environment_secret_keys(keys)
    snapshot=dict(environment)
    resolved=resolve_environment_secrets(snapshot,root,keys,**policy)
    for key in keys:
        snapshot.pop(key+"_FILE",None)
        snapshot.pop(key,None)
    snapshot.update(resolved)
    return snapshot

def environment_secret_report(environment,keys,**policy):
    plan=environment_secret_plan(environment,keys,**policy)
    return {"sources":plan,"configured":sum(v!="missing" for v in plan.values())}

def environment_secret_redaction(environment,keys):
    sensitive=set(environment_secret_keys(keys))
    sensitive|={k+"_FILE" for k in sensitive}
    return {k:"[REDACTED]" if k in sensitive else v for k,v in environment.items()}

def environment_secret_required(environment,root,keys,**policy):
    keys=environment_secret_keys(keys)
    return resolve_environment_secrets(environment,root,keys,required=keys,**policy)

def environment_secret_source_changes(before,after,keys,**policy):
    keys=environment_secret_keys(keys)
    a=environment_secret_plan(before,keys,**policy);b=environment_secret_plan(after,keys,**policy)
    return {k:{"before":a[k],"after":b[k]} for k in keys if a[k]!=b[k]}
