"""Explicit text normalization policy for mapping-based form intake."""
from collections.abc import Mapping
from .text_normalization import nfc, normalize_newlines, utf8_length


def normalize_fields(data, *, fields, required=(), max_bytes=4096, max_fields=100,
                     strip=False, allow_blank=True):
    if not isinstance(data, Mapping):
        raise TypeError("Expected field mapping")
    if type(max_fields) is not int or not 1 <= max_fields <= 1000:
        raise ValueError("Invalid field limit")
    if type(max_bytes) is not int or not 1 <= max_bytes <= 1048576:
        raise ValueError("Invalid byte limit")
    if type(strip) is not bool or type(allow_blank) is not bool:
        raise TypeError("Expected boolean policy")
    allowed = frozenset(fields)
    mandatory = frozenset(required)
    if len(allowed) > max_fields or not mandatory <= allowed:
        raise ValueError("Invalid field policy")
    if len(data) > max_fields or not mandatory <= data.keys() or not data.keys() <= allowed:
        raise ValueError("Invalid field inventory")
    result = {}
    for key, value in data.items():
        if not isinstance(key, str) or not isinstance(value, str):
            raise TypeError("Expected text fields")
        if utf8_length(value) > max_bytes:
            raise ValueError("Text field exceeds byte limit")
        value = nfc(normalize_newlines(value))
        if any((ord(c) < 32 and c not in "\n\t") or 127 <= ord(c) <= 159 for c in value):
            raise ValueError("Disallowed text control")
        if strip:
            value = value.strip()
        if not allow_blank and not value.strip():
            raise ValueError("Blank text field")
        if utf8_length(value) > max_bytes:
            raise ValueError("Normalized text exceeds byte limit")
        result[key] = value
    return result

def text_field_policy(fields):
    if not isinstance(fields,Mapping) or not 1<=len(fields)<=100 or any(not isinstance(k,str) or not k or not isinstance(v,Mapping) or not v.keys()<={"required","max_bytes","strip","allow_blank"} for k,v in fields.items()): raise ValueError("Invalid field policy")
    result={}
    for key,policy in fields.items():
        row={"required":False,"max_bytes":4096,"strip":False,"allow_blank":True,**policy}
        if any(type(row[k]) is not bool for k in ("required","strip","allow_blank")) or type(row["max_bytes"]) is not int or not 1<=row["max_bytes"]<=1048576: raise ValueError("Invalid field settings")
        result[key]=row
    return result

def text_form_normalize(data,fields,*,maximum_bytes=1048576):
    policies=text_field_policy(fields)
    if not isinstance(data,Mapping) or not data.keys()<=policies.keys() or type(maximum_bytes) is not int or not 1<=maximum_bytes<=10485760: raise ValueError("Invalid form")
    result={}
    for key,policy in policies.items():
        if key not in data:
            if policy["required"]: raise ValueError("Required field absent")
            continue
        result.update(normalize_fields({key:data[key]},fields=[key],max_bytes=policy["max_bytes"],strip=policy["strip"],allow_blank=policy["allow_blank"]))
    if sum(utf8_length(v) for v in result.values())>maximum_bytes: raise ValueError("Form exceeds byte budget")
    return result

def text_form_errors(data,fields):
    policies=text_field_policy(fields)
    if not isinstance(data,Mapping): raise TypeError("Expected form")
    errors={key:"unknown" for key in data if key not in policies}
    for key,policy in policies.items():
        if key not in data:
            if policy["required"]: errors[key]="required"
            continue
        try: normalize_fields({key:data[key]},fields=[key],max_bytes=policy["max_bytes"],strip=policy["strip"],allow_blank=policy["allow_blank"])
        except (ValueError,TypeError): errors[key]="invalid"
    return errors

def text_form_defaults(data,fields,defaults,**options):
    policies=text_field_policy(fields)
    if not isinstance(data,Mapping) or not isinstance(defaults,Mapping) or not defaults.keys()<=policies.keys(): raise ValueError("Invalid defaults")
    return text_form_normalize({**defaults,**data},policies,**options)

def text_form_transform(data,fields,transforms,**options):
    from .orm_tools import sync_call
    policies=text_field_policy(fields)
    if not isinstance(transforms,Mapping) or not transforms.keys()<=policies.keys() or any(not callable(v) for v in transforms.values()): raise ValueError("Invalid transforms")
    rows=text_form_normalize(data,policies,**options)
    return text_form_normalize({k:sync_call(transforms[k],v) if k in transforms else v for k,v in rows.items()},policies,**options)

def text_form_require_patterns(data,fields,patterns,**options):
    import re
    rows=text_form_normalize(data,fields,**options)
    if not isinstance(patterns,Mapping) or not patterns.keys()<=rows.keys() or any(not isinstance(v,str) or len(v)>200 for v in patterns.values()): raise ValueError("Invalid patterns")
    if any(not re.fullmatch(pattern,rows[k]) for k,pattern in patterns.items()): raise ValueError("Field pattern mismatch")
    return rows

def text_form_select(data,fields,selection,**options):
    rows=text_form_normalize(data,fields,**options)
    if not isinstance(selection,(list,tuple)) or len(set(selection))!=len(selection) or not set(selection)<=rows.keys(): raise ValueError("Invalid selection")
    return {k:rows[k] for k in selection}

def text_form_report(data,fields,**options):
    rows=text_form_normalize(data,fields,**options)
    return {"fields":tuple(rows),"bytes":sum(utf8_length(v) for v in rows.values()),"blank":tuple(k for k,v in rows.items() if not v.strip())}

def text_form_rename(data,fields,aliases,**options):
    rows=text_form_normalize(data,fields,**options)
    if not isinstance(aliases,Mapping) or not aliases.keys()<=rows.keys() or any(not isinstance(v,str) or not v for v in aliases.values()): raise ValueError("Invalid aliases")
    keys=[aliases.get(k,k) for k in rows]
    if len(set(keys))!=len(keys): raise ValueError("Alias collision")
    return dict(zip(keys,rows.values()))

def text_form_batch(forms,fields,*,maximum=100,**options):
    from itertools import islice
    if type(maximum) is not int or not 1<=maximum<=1000: raise ValueError("Invalid budget")
    rows=tuple(islice(forms,maximum+1))
    if len(rows)>maximum: raise ValueError("Batch exceeds budget")
    return tuple(text_form_normalize(row,fields,**options) for row in rows)
