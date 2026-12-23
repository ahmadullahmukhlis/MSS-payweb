"""Resolve an explicitly supplied inventory under a trusted root."""
from pathlib import Path
from itertools import islice
from .filesystem_paths import normalize_relative, resolve_under


def admit_relative_files(root, names, *, maximum=1000, case_sensitive=True,
                         extensions=None):
    if type(maximum) is not int or not 1 <= maximum <= 10000:
        raise ValueError("Invalid inventory limit")
    if type(case_sensitive) is not bool:
        raise TypeError("Expected boolean case policy")
    root = Path(root).resolve(strict=True)
    if not root.is_dir():
        raise ValueError("Expected directory root")
    allowed = None if extensions is None else frozenset(e.lower() for e in extensions)
    entries = list(islice(names, maximum + 1))
    if len(entries) > maximum:
        raise ValueError("File inventory exceeds limit")
    result, seen, targets = [], set(), set()
    for name in entries:
        if not isinstance(name, str) or len(name) > 4096 or any(ord(c) < 32 or ord(c) == 127 for c in name):
            raise ValueError("Invalid file name")
        normalized = normalize_relative(name)
        key = normalized if case_sensitive else normalized.casefold()
        if key in seen:
            raise ValueError("Duplicate relative file")
        target = resolve_under(root, normalized)
        if not target.is_file() or target in targets:
            raise ValueError("Expected distinct existing file")
        if allowed is not None and target.suffix.lower() not in allowed:
            raise ValueError("File extension not admitted")
        seen.add(key)
        targets.add(target)
        result.append((normalized, target))
    return result

def admitted_file_sizes(root,names,**policy):
    return {name:path.stat().st_size for name,path in admit_relative_files(root,names,**policy)}

def admitted_file_budget(root,names,*,maximum_bytes,**policy):
    if type(maximum_bytes) is not int or maximum_bytes<0: raise ValueError("Invalid byte budget")
    rows=admitted_file_sizes(root,names,**policy)
    if sum(rows.values())>maximum_bytes: raise ValueError("File inventory exceeds budget")
    return rows

def admitted_file_digest(root,name,*,maximum_bytes=10485760):
    import hashlib
    if type(maximum_bytes) is not int or not 1<=maximum_bytes<=1073741824: raise ValueError("Invalid budget")
    _,path=admit_relative_files(root,[name])[0];h=hashlib.sha256();total=0
    with path.open("rb") as stream:
        for chunk in iter(lambda:stream.read(65536),b""):
            total+=len(chunk)
            if total>maximum_bytes: raise ValueError("File exceeds budget")
            h.update(chunk)
    return {"bytes":total,"sha256":h.hexdigest()}

def admitted_manifest(root,names,*,maximum_bytes=10485760,maximum=1000):
    if type(maximum_bytes) is not int or not 1<=maximum_bytes<=1073741824: raise ValueError("Invalid budget")
    rows=admit_relative_files(root,names,maximum=maximum);result={};total=0
    for name,_ in rows:
        entry=admitted_file_digest(root,name,maximum_bytes=max(1,maximum_bytes-total));total+=entry["bytes"]
        if total>maximum_bytes: raise ValueError("Inventory exceeds budget")
        result[name]=entry
    return result

def admitted_manifest_verify(root,manifest,**policy):
    import hmac
    if not isinstance(manifest,dict) or any(not isinstance(v,dict) or set(v)!={"bytes","sha256"} or type(v["bytes"]) is not int or not isinstance(v["sha256"],str) for v in manifest.values()): raise ValueError("Invalid manifest")
    actual=admitted_manifest(root,manifest,**policy)
    return all(v["bytes"]==manifest[k]["bytes"] and hmac.compare_digest(v["sha256"],manifest[k]["sha256"]) for k,v in actual.items())

def admitted_read(root,name,*,maximum_bytes=1048576):
    if type(maximum_bytes) is not int or not 0<=maximum_bytes<=10485760: raise ValueError("Invalid budget")
    _,path=admit_relative_files(root,[name])[0]
    with path.open("rb") as stream: data=stream.read(maximum_bytes+1)
    if len(data)>maximum_bytes: raise ValueError("File exceeds budget")
    return data

def admitted_read_text(root,name,**policy):
    return admitted_read(root,name,**policy).decode("utf-8")

def admitted_authorized_read(root,name,*,actor,authorize,**policy):
    from .orm_tools import sync_call
    normalized,_=admit_relative_files(root,[name])[0]
    if actor is None or not callable(authorize) or sync_call(authorize,actor,normalized) is not True: raise PermissionError("Read denied")
    return admitted_read(root,normalized,**policy)

def admitted_extension_report(root,names,**policy):
    from collections import Counter
    return dict(Counter(path.suffix.lower() for _,path in admit_relative_files(root,names,**policy)))

def admitted_manifest_changes(before,after):
    return {"added":tuple(sorted(after.keys()-before.keys())),"removed":tuple(sorted(before.keys()-after.keys())),"changed":tuple(sorted(k for k in before.keys()&after.keys() if before[k]!=after[k]))}
