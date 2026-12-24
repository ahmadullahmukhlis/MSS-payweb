"""Convert nested application-owned translation JSON to Translator's flat format."""
import json
import re
from collections.abc import Mapping

from .localization import Translator
from .filesystem import Storage
from .orm_tools import sync_call

_SEGMENT = re.compile(r"[A-Za-z0-9_-]{1,80}")


def flatten_catalog(document, *, namespace=None, max_depth=12, max_entries=10000,
                    max_bytes=4194304):
    if (type(max_depth) is not int or not 1 <= max_depth <= 32
            or type(max_entries) is not int or not 1 <= max_entries <= 100000
            or type(max_bytes) is not int or not 2 <= max_bytes <= 4194304):
        raise ValueError("Invalid translation import budget")
    if namespace is not None and (not isinstance(namespace,str) or not _SEGMENT.fullmatch(namespace)):
        raise ValueError("Invalid translation namespace")
    if not isinstance(document, Mapping):
        raise ValueError("Expected translation object")
    result = {}
    pending = [(iter(document.items()), () if namespace is None else (namespace,))]
    visits = 0
    while pending:
        iterator, path = pending[-1]
        try:
            key, value = next(iterator)
        except StopIteration:
            pending.pop()
            continue
        visits += 1
        if visits > max_entries * (max_depth + 1):
            raise ValueError("Translation structure exceeds budget")
        if not isinstance(key,str) or not _SEGMENT.fullmatch(key):
            raise ValueError("Invalid translation segment")
        parts = (*path,key)
        if len(parts) > max_depth:
            raise ValueError("Translation depth exceeds budget")
        if isinstance(value, Mapping):
            pending.append((iter(value.items()),parts))
        elif isinstance(value,str):
            name = ".".join(parts)
            if name in result or len(result) >= max_entries:
                raise ValueError("Translation entry budget exceeded")
            if len(value) > max_bytes:
                raise ValueError("Translation value exceeds budget")
            result[name] = value
        else:
            raise ValueError("Expected translation string or object")
    encode_catalog(result,max_bytes=max_bytes)
    return result


def encode_catalog(entries, *, max_bytes=4194304):
    if type(max_bytes) is not int or not 2 <= max_bytes <= 4194304:
        raise ValueError("Invalid catalog budget")
    encoder = json.JSONEncoder(ensure_ascii=False,sort_keys=True,separators=(",",":"))
    output = bytearray()
    for part in encoder.iterencode(entries):
        if len(part)>max_bytes:
            raise ValueError("Catalog exceeds budget")
        raw=part.encode("utf-8")
        if len(output)+len(raw)>max_bytes:
            raise ValueError("Catalog exceeds budget")
        output.extend(raw)
    return bytes(output)


def decode_nested(raw, **options):
    limit=options.get("max_bytes",4194304)
    if type(limit) is not int or not 2<=limit<=4194304 or type(raw) is not bytes or len(raw)>limit:
        raise ValueError("Invalid source budget")
    def pairs(items):
        result={}
        for key,value in items:
            if key in result:
                raise ValueError("Duplicate translation key")
            result[key]=value
        return result
    try:
        document=json.loads(raw.decode("utf-8"),object_pairs_hook=pairs)
    except (UnicodeError,RecursionError):
        raise ValueError("Invalid translation document") from None
    return flatten_catalog(document,**options)


def import_catalog(translator, locale, raw, *, actor, authorize, overwrite=False, **options):
    """Publish a whole locale file, not a partial merge. No writes on invalid input."""
    if not isinstance(translator,Translator) or type(overwrite) is not bool:
        raise TypeError("Expected Translator and overwrite policy")
    locale=translator._locale(locale)
    if actor is None or not callable(authorize) or sync_call(authorize,actor,locale) is not True:
        raise PermissionError("Catalog import denied")
    entries=decode_nested(raw,**options)
    data=encode_catalog(entries,max_bytes=options.get("max_bytes",4194304))
    with translator._lock:
        Storage(translator.directory).put_stream(locale+".json",(data,),overwrite=overwrite)
        translator.forget(locale)
    return {"locale":locale,"entries":len(entries),"bytes":len(data)}


def expand_catalog(entries,*,max_depth=12,max_entries=10000,max_bytes=4194304):
    """Reverse flat translation keys, rejecting ambiguous leaf/branch collisions."""
    if (type(max_depth) is not int or not 1<=max_depth<=32
            or type(max_entries) is not int or not 1<=max_entries<=100000
            or not isinstance(entries,Mapping) or len(entries)>max_entries):
        raise ValueError("Invalid translation inventory")
    result={}
    for name,value in entries.items():
        if not isinstance(name,str) or not isinstance(value,str):raise ValueError("Invalid translation")
        parts=name.split(".")
        if len(parts)>max_depth or any(not _SEGMENT.fullmatch(p) for p in parts):
            raise ValueError("Invalid translation path")
        node=result
        for part in parts[:-1]:
            if part not in node:node[part]={}
            if not isinstance(node[part],dict):raise ValueError("Translation path collision")
            node=node[part]
        if parts[-1] in node:raise ValueError("Translation path collision")
        node[parts[-1]]=value
    encode_catalog(result,max_bytes=max_bytes)
    return result


def _import_plan(translator,locale,entries,data):
    import hashlib
    from .storage_atomic_json_document import document_decode
    storage=Storage(translator.directory)
    try:previous=storage.get_bounded(locale+".json",max_bytes=4194304)
    except FileNotFoundError:previous=None
    current={} if previous is None else document_decode(previous,maximum=4194304)
    if not isinstance(current,dict) or any(not isinstance(v,str) for v in current.values()):
        raise ValueError("Invalid existing catalog")
    plan={"locale":locale,"previous_digest":None if previous is None else hashlib.sha256(previous).hexdigest(),
          "replacement_digest":hashlib.sha256(data).hexdigest(),
          "added":tuple(sorted(entries.keys()-current.keys())),
          "removed":tuple(sorted(current.keys()-entries.keys())),
          "changed":tuple(sorted(k for k in entries.keys()&current.keys() if entries[k]!=current[k])),
          "entries":len(entries),"bytes":len(data)}
    # Bind the confirmation to both the previous bytes and replacement bytes.
    plan["digest"]=hashlib.sha256(json.dumps(plan,sort_keys=True,separators=(",",":")).encode()).hexdigest()
    return plan


def preview_catalog_import(translator,locale,raw,*,actor,authorize,**options):
    if not isinstance(translator,Translator):raise TypeError("Expected Translator")
    locale=translator._locale(locale)
    if actor is None or not callable(authorize) or sync_call(authorize,actor,locale,"preview") is not True:
        raise PermissionError("Catalog preview denied")
    entries=decode_nested(raw,**options)
    data=encode_catalog(entries,max_bytes=options.get("max_bytes",4194304))
    with translator._lock:return _import_plan(translator,locale,entries,data)


def confirm_catalog_import(translator,locale,raw,*,expected,actor,authorize,**options):
    """Compare and publish under the translator's process-local writer lock.

    Independent processes must coordinate through an external shared lock.
    """
    import hmac
    if not isinstance(translator,Translator):raise TypeError("Expected Translator")
    if not isinstance(expected,str) or not re.fullmatch(r"[a-f0-9]{64}",expected):
        raise ValueError("Invalid confirmation digest")
    locale=translator._locale(locale)
    if actor is None or not callable(authorize) or sync_call(authorize,actor,locale,"publish") is not True:
        raise PermissionError("Catalog publication denied")
    entries=decode_nested(raw,**options)
    data=encode_catalog(entries,max_bytes=options.get("max_bytes",4194304))
    with translator._lock:
        plan=_import_plan(translator,locale,entries,data)
        if not hmac.compare_digest(expected,plan["digest"]):
            raise RuntimeError("Catalog changed since preview")
        Storage(translator.directory).put_stream(locale+".json",(data,),overwrite=plan["previous_digest"] is not None)
        translator.forget(locale)
        return plan
