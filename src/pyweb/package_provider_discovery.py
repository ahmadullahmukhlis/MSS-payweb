from importlib import metadata
import re
from types import MappingProxyType
from .core_provider_dependency_order import ordered_providers

def provider_alias(name):
    if not isinstance(name,str) or not re.fullmatch(r"[a-zA-Z][a-zA-Z0-9_.-]{0,127}",name):raise ValueError("Invalid provider alias")
    return name

def package_name(name):
    if not isinstance(name,str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,127}",name):raise ValueError("Invalid package")
    return re.sub(r"[-_.]+","-",name).lower()

def discover_entries(*,group="pyweb.providers"):
    provider_alias(group)
    return tuple(metadata.entry_points(group=group))

def entry_distribution(entry):
    dist=getattr(entry,"dist",None)
    if dist is None:raise ValueError("Entry has no distribution")
    return package_name(dist.metadata["Name"])

def approved_entries(entries,allowlist):
    approved={provider_alias(k):package_name(v) for k,v in allowlist.items()}
    result={}
    for entry in entries:
        if entry.name not in approved:continue
        if entry_distribution(entry)!=approved[entry.name]:raise PermissionError("Unexpected provider distribution")
        if entry.name in result:raise ValueError("Duplicate provider alias")
        result[entry.name]=entry
    if result.keys()!=approved.keys():raise LookupError("Approved provider missing")
    return MappingProxyType(result)

def provider_manifest(entries,allowlist):
    return tuple({"alias":k,"package":entry_distribution(v),"target":v.value} for k,v in sorted(approved_entries(entries,allowlist).items()))

def load_provider(entry,*,expected_type):
    if not isinstance(expected_type,type):raise TypeError("Expected provider base type")
    factory=entry.load()
    if not callable(factory):raise TypeError("Provider factory not callable")
    instance=factory()
    if not isinstance(instance,expected_type):raise TypeError("Unexpected provider type")
    return instance

def load_approved(entries,allowlist,*,expected_type):
    approved=approved_entries(entries,allowlist)
    return tuple(load_provider(approved[k],expected_type=expected_type) for k in sorted(approved))

def resolve_providers(entries,allowlist,*,expected_type,existing=()):
    return ordered_providers((*existing,*load_approved(entries,allowlist,expected_type=expected_type)))

def discover_providers(allowlist,*,expected_type,group="pyweb.providers",existing=()):
    return resolve_providers(discover_entries(group=group),allowlist,expected_type=expected_type,existing=existing)
