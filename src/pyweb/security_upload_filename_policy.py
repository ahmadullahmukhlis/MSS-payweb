import re
from pathlib import PurePosixPath

def attachment_name(name,*,extensions,max_length=128):
    if not isinstance(name,str) or not 1<=len(name)<=max_length:raise ValueError("Invalid filename")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*",name) or ".." in name or name.endswith("."):raise ValueError("Invalid filename")
    suffix=PurePosixPath(name).suffix.lower()
    if suffix not in frozenset(extensions):raise ValueError("Unsupported extension")
    return name

def upload_extensions(extensions):
    if not isinstance(extensions,(tuple,list,set,frozenset)) or not 1<=len(extensions)<=100 or any(not isinstance(v,str) or not re.fullmatch(r"\.[a-zA-Z0-9]{1,16}",v) for v in extensions): raise ValueError("Invalid extensions")
    return frozenset(v.lower() for v in extensions)

def upload_name(name,*,extensions,max_length=128):
    if type(max_length) is not int or not 1<=max_length<=255: raise ValueError("Invalid filename limit")
    name=attachment_name(name,extensions=upload_extensions(extensions),max_length=max_length)
    stem=PurePosixPath(name).stem.split(".")[0].upper()
    if stem in {"CON","PRN","AUX","NUL",*(f"COM{i}" for i in range(1,10)),*(f"LPT{i}" for i in range(1,10))}: raise ValueError("Reserved filename")
    return name

def upload_extension(name,**policy):
    return PurePosixPath(upload_name(name,**policy)).suffix.lower()

def upload_stem(name,**policy):
    return PurePosixPath(upload_name(name,**policy)).stem

def upload_names(names,*,extensions,max_length=128,maximum=100):
    from itertools import islice
    if isinstance(names,(str,bytes)) or type(maximum) is not int or not 1<=maximum<=1000: raise ValueError("Invalid inventory")
    rows=tuple(islice(names,maximum+1))
    if len(rows)>maximum: raise ValueError("Inventory exceeds budget")
    result=tuple(upload_name(v,extensions=extensions,max_length=max_length) for v in rows)
    if len({v.casefold() for v in result})!=len(result): raise ValueError("Filename collision")
    return result

def upload_name_available(name,existing,**policy):
    from itertools import islice
    name=upload_name(name,**policy)
    if isinstance(existing,(str,bytes)): raise ValueError("Invalid inventory")
    rows=tuple(islice(existing,10001))
    if len(rows)>10000 or any(not isinstance(v,str) for v in rows): raise ValueError("Invalid inventory")
    return name.casefold() not in {v.casefold() for v in rows}

def upload_generated_name(name,*,extensions,max_length=128):
    import secrets
    extension=upload_extension(name,extensions=extensions,max_length=max_length)
    return upload_name(secrets.token_hex(16)+extension,extensions=extensions,max_length=max_length)

def upload_name_mapping(names,*,extensions,max_length=128,maximum=100):
    rows=upload_names(names,extensions=extensions,max_length=max_length,maximum=maximum)
    result={name:upload_generated_name(name,extensions=extensions,max_length=max_length) for name in rows}
    if len(set(result.values()))!=len(result): raise RuntimeError("Generated name collision")
    return result

def upload_require_signature(name,prefix,*,extensions,max_length=128):
    from .filesystem_content_signatures import signature_upload,signature_expected_type
    name=upload_name(name,extensions=extensions,max_length=max_length)
    expected=signature_expected_type(name)
    if expected is None: raise ValueError("No signature policy for extension")
    return signature_upload(name,prefix,[expected])

def upload_filename_report(names,*,extensions,max_length=128,maximum=100):
    from collections import Counter
    rows=upload_names(names,extensions=extensions,max_length=max_length,maximum=maximum)
    return {"count":len(rows),"extensions":dict(Counter(PurePosixPath(n).suffix.lower() for n in rows)),"names":rows}
