import unicodedata
from pathlib import PurePosixPath
def upload_name(value,*,extensions=None):
    if not isinstance(value,str): raise ValueError("Invalid name")
    value=unicodedata.normalize("NFC",value)
    if not value or len(value.encode("utf-8"))>255 or value.strip()!=value or value.startswith(".") or any(c in "/\\:" or unicodedata.category(c).startswith("C") for c in value):
        raise ValueError("Invalid name")
    if extensions is not None:
        if isinstance(extensions,(str,bytes)): raise TypeError("Expected extension collection")
        from itertools import islice
        import re
        allowed=tuple(islice(extensions,101))
        if not allowed or len(allowed)>100 or any(not isinstance(e,str) or not re.fullmatch(r"\.[A-Za-z0-9]{1,20}",e) for e in allowed):
            raise ValueError("Invalid extension policy")
        if PurePosixPath(value).suffix.lower() not in {e.lower() for e in allowed}: raise ValueError("Extension not allowed")
    return value

def upload_extension(value,**options):
    return PurePosixPath(upload_name(value,**options)).suffix.lower()

def upload_stem(value,**options):
    return PurePosixPath(upload_name(value,**options)).stem

def upload_inventory(values,*,maximum=100,extensions=None,case_sensitive=False):
    from itertools import islice
    if isinstance(values,(str,bytes)) or type(maximum) is not int or not 1<=maximum<=10000 or type(case_sensitive) is not bool: raise ValueError("Invalid inventory")
    rows=tuple(islice(values,maximum+1))
    if len(rows)>maximum: raise ValueError("Too many uploads")
    if extensions is not None:
        if isinstance(extensions,(str,bytes)): raise TypeError("Expected extensions")
        extensions=tuple(islice(extensions,101))
    names=tuple(upload_name(v,extensions=extensions) for v in rows)
    keys=names if case_sensitive else tuple(v.casefold() for v in names)
    if len(set(keys))!=len(keys): raise ValueError("Duplicate upload name")
    return names

def upload_name_bytes(value,**options):
    return len(upload_name(value,**options).encode("utf-8"))

def upload_rename(value,stem,**options):
    name=upload_name(value,**options)
    if not isinstance(stem,str) or not stem or "." in stem: raise ValueError("Invalid replacement stem")
    return upload_name(stem+PurePosixPath(name).suffix,**options)

def upload_generated_name(value,**options):
    from uuid import uuid4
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
    return {v:join_relative(directory,upload_generated_name(v)) for v in upload_inventory(values,**options)}

def upload_require_available(root,directory,values,**options):
    from .filesystem_paths import resolve_under
    plan=upload_path_plan(directory,values,**options)
    if any(resolve_under(root,p).exists() for p in plan.values()): raise FileExistsError("Upload destination already exists")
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
