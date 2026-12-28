import unicodedata
from collections.abc import Mapping
from itertools import islice
import re
from pathlib import PurePosixPath
def _extension_policy(extensions):
    if extensions is None:
        return None
    if isinstance(extensions,(str,bytes,Mapping)):
        raise TypeError("Expected extension collection")
    allowed=tuple(islice(extensions,101))
    if not allowed or len(allowed)>100 or any(not isinstance(e,str) or not re.fullmatch(r"\.[A-Za-z0-9]{1,20}",e) for e in allowed):
        raise ValueError("Invalid extension policy")
    return tuple(e.lower() for e in allowed)


def upload_name(value,*,extensions=None):
    if not isinstance(value,str): raise ValueError("Invalid name")
    value=unicodedata.normalize("NFC",value)
    if not value or len(value.encode("utf-8"))>255 or value.strip()!=value or value.startswith(".") or any(c in "/\\:" or unicodedata.category(c).startswith("C") for c in value):
        raise ValueError("Invalid name")
    allowed=_extension_policy(extensions)
    if allowed is not None and PurePosixPath(value).suffix.lower() not in allowed:
        raise ValueError("Extension not allowed")
    return value

def upload_extension(value,**options):
    return PurePosixPath(upload_name(value,**options)).suffix.lower()

def upload_stem(value,**options):
    return PurePosixPath(upload_name(value,**options)).stem

def upload_inventory(values,*,maximum=100,extensions=None,case_sensitive=False):
    from itertools import islice
    if isinstance(values,(str,bytes,Mapping)) or type(maximum) is not int or not 1<=maximum<=10000 or type(case_sensitive) is not bool: raise ValueError("Invalid inventory")
    rows=tuple(islice(values,maximum+1))
    if len(rows)>maximum: raise ValueError("Too many uploads")
    extensions=_extension_policy(extensions)
    names=tuple(upload_name(v,extensions=extensions) for v in rows)
    keys=names if case_sensitive else tuple(v.casefold() for v in names)
    if len(set(keys))!=len(keys): raise ValueError("Duplicate upload name")
    return names

def upload_name_bytes(value,**options):
    return len(upload_name(value,**options).encode("utf-8"))

def upload_rename(value,stem,**options):
    options={**options,"extensions":_extension_policy(options.get("extensions"))}
    name=upload_name(value,**options)
    if not isinstance(stem,str) or not stem or "." in stem: raise ValueError("Invalid replacement stem")
    return upload_name(stem+PurePosixPath(name).suffix,**options)

def upload_generated_name(value,**options):
    from uuid import uuid4
    options={**options,"extensions":_extension_policy(options.get("extensions"))}
    return upload_name(uuid4().hex+upload_extension(value,**options),**options)

def upload_name_groups(values,**options):
    result={}
    for v in upload_inventory(values,**options): result.setdefault(upload_extension(v),[]).append(v)
    return {k:tuple(v) for k,v in result.items()}

def upload_path_plan(directory,values,**options):
    from .filesystem_paths import join_relative,normalize_relative
    directory=normalize_relative(directory)
    return {v:join_relative(directory,v) for v in upload_inventory(values,**options)}

def upload_generated_plan(directory,values,**options):
    from .filesystem_paths import join_relative,normalize_relative
    directory=normalize_relative(directory)
    plan={v:join_relative(directory,upload_generated_name(v)) for v in upload_inventory(values,**options)}
    if len(set(plan.values()))!=len(plan):
        raise ValueError("Generated upload name collision")
    return plan

def upload_require_available(root,directory,values,**options):
    from .filesystem_paths import resolve_under
    plan=upload_path_plan(directory,values,**options)
    from pathlib import Path
    base=Path(root).resolve()
    resolved=[]
    for relative in plan.values():
        lexical=base/relative
        target=resolve_under(base,relative)
        if lexical.is_symlink() or target.exists():
            raise FileExistsError("Upload destination already exists")
        resolved.append(target)
    if len(set(resolved))!=len(resolved):
        raise ValueError("Aliased upload destinations")
    return plan


def upload_portable_name(value,**options):
    """Reject names that cannot be stored safely on common Windows filesystems."""
    import re
    name=upload_name(value,**options)
    if name.endswith((".", " ")) or any(c in '<>"|?*' for c in name):
        raise ValueError("Nonportable filename")
    device=name.split(".",1)[0].rstrip(" ").upper()
    if re.fullmatch(r"(?:CON|PRN|AUX|NUL|COM[1-9¹²³]|LPT[1-9¹²³])",device):
        raise ValueError("Reserved device name")
    return name


def upload_portable_inventory(values,**options):
    """Validate portable names and case-insensitive collisions together."""
    names=upload_inventory(values,**options)
    seen=set()
    for value in names:
        name=upload_portable_name(value)
        key=name.casefold()
        if key in seen:raise ValueError("Portable filename collision")
        seen.add(key)
    return names
