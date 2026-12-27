import json
class JsonCacheCodec:
    def __init__(self,maximum=65536):
        if type(maximum) is not int or maximum<1: raise ValueError("Invalid limit")
        self.maximum=maximum
    def encode(self,value):
        from .http_json_body_strict import validate_decoded_json
        validate_decoded_json(value)
        data=json.dumps(value,allow_nan=False,ensure_ascii=False,separators=(",",":")).encode()
        if len(data)>self.maximum: raise ValueError("Cache value too large")
        return data
    def decode(self,data):
        if not isinstance(data,bytes) or len(data)>self.maximum: raise ValueError("Invalid cache value")
        def reject(value): raise ValueError("Nonfinite number")
        import math
        def pairs(items):
            result={}
            for key,value in items:
                if key in result:raise ValueError("Duplicate cache key")
                result[key]=value
            return result
        def number(value):
            parsed=float(value)
            if not math.isfinite(parsed):raise ValueError("Nonfinite number")
            return parsed
        result=json.loads(data.decode("utf-8"),parse_constant=reject,parse_float=number,object_pairs_hook=pairs)
        json.dumps(result,ensure_ascii=False,allow_nan=False).encode("utf-8")
        return result


def canonical_cache_bytes(value,*,maximum=65536):
    codec=JsonCacheCodec(maximum);raw=codec.encode(value);checked=codec.decode(raw)
    if checked!=value: raise ValueError('Lossy JSON conversion')
    result=json.dumps(checked,allow_nan=False,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()
    if len(result)>maximum: raise ValueError('Cache budget exceeded')
    return result


def cache_document_digest(value,**limits):
    import hashlib
    return hashlib.sha256(canonical_cache_bytes(value,**limits)).hexdigest()


def cache_document_size(value,**limits):
    return len(canonical_cache_bytes(value,**limits))


def encode_versioned_document(value,version,**limits):
    if type(version) is not int or not 1<=version<=2**31-1: raise ValueError('Invalid document version')
    return canonical_cache_bytes({'version':version,'value':value},**limits)


def decode_versioned_document(data,version,*,maximum=65536):
    if type(version) is not int or not 1<=version<=2**31-1: raise ValueError('Invalid version')
    row=JsonCacheCodec(maximum).decode(data)
    if not isinstance(row,dict) or set(row)!={'version','value'} or type(row['version']) is not int or row['version']!=version: raise ValueError('Document version mismatch')
    return row['value']


def cache_document_fields(data,fields,*,maximum=65536):
    if not isinstance(fields,(tuple,list)) or len(fields)>1000 or any(not isinstance(k,str) for k in fields): raise ValueError('Invalid fields')
    row=JsonCacheCodec(maximum).decode(data)
    if not isinstance(row,dict): raise ValueError('Expected object')
    return {k:row[k] for k in fields}


def cache_document_merge(data,changes,*,maximum=65536):
    row=JsonCacheCodec(maximum).decode(data)
    if not isinstance(row,dict) or not isinstance(changes,dict): raise ValueError('Expected mappings')
    return canonical_cache_bytes({**row,**changes},maximum=maximum)


def cache_document_remove(data,fields,*,maximum=65536):
    if not isinstance(fields,(tuple,list)) or any(not isinstance(k,str) for k in fields) or len(fields)>1000: raise ValueError('Invalid fields')
    row=JsonCacheCodec(maximum).decode(data)
    if not isinstance(row,dict): raise ValueError('Expected object')
    return canonical_cache_bytes({k:v for k,v in row.items() if k not in fields},maximum=maximum)


def cache_document_matches(data,expected,*,maximum=65536):
    return canonical_cache_bytes(JsonCacheCodec(maximum).decode(data),maximum=maximum)==canonical_cache_bytes(expected,maximum=maximum)


def migrate_cache_document(data,*,source,target,migrate,maximum=65536):
    from .orm_tools import sync_call
    if type(source) is not int or type(target) is not int or not 1<=source<target or not callable(migrate): raise ValueError('Invalid migration')
    value=decode_versioned_document(data,source,maximum=maximum)
    return encode_versioned_document(sync_call(migrate,value),target,maximum=maximum)

def cache_document_keys(data,*,maximum=65536):
    row=JsonCacheCodec(maximum).decode(data)
    if not isinstance(row,dict): raise ValueError('Expected object')
    return tuple(row)

def cache_document_has(data,key,*,maximum=65536):
    if not isinstance(key,str): raise TypeError('Expected key')
    return key in cache_document_keys(data,maximum=maximum)

def cache_document_missing(data,fields,*,maximum=65536):
    if not isinstance(fields,(tuple,list)) or len(fields)>1000 or any(not isinstance(k,str) for k in fields): raise ValueError('Invalid fields')
    keys=set(cache_document_keys(data,maximum=maximum))
    return tuple(k for k in dict.fromkeys(fields) if k not in keys)

def cache_document_require(data,fields,*,maximum=65536):
    if cache_document_missing(data,fields,maximum=maximum): raise ValueError('Missing document field')
    return cache_document_fields(data,fields,maximum=maximum)

def cache_document_defaults(data,defaults,*,maximum=65536):
    row=JsonCacheCodec(maximum).decode(data)
    if not isinstance(row,dict) or not isinstance(defaults,dict): raise ValueError('Expected objects')
    return canonical_cache_bytes({**defaults,**row},maximum=maximum)

def cache_document_select(data,fields,*,maximum=65536):
    missing=set(cache_document_missing(data,fields,maximum=maximum))
    return canonical_cache_bytes(cache_document_fields(data,[k for k in fields if k not in missing],maximum=maximum),maximum=maximum)

def cache_document_compare(left,right,*,maximum=65536):
    a,b=(JsonCacheCodec(maximum).decode(v) for v in (left,right))
    if not isinstance(a,dict) or not isinstance(b,dict): raise ValueError('Expected objects')
    return {'added':tuple(sorted(b.keys()-a.keys())),'removed':tuple(sorted(a.keys()-b.keys())),'changed':tuple(sorted(k for k in a.keys()&b.keys() if canonical_cache_bytes(a[k],maximum=maximum)!=canonical_cache_bytes(b[k],maximum=maximum)))}

def cache_document_transform(data,callback,*,maximum=65536):
    from .orm_tools import sync_call
    if not callable(callback): raise TypeError('Expected callback')
    return canonical_cache_bytes(sync_call(callback,JsonCacheCodec(maximum).decode(data)),maximum=maximum)

def cache_document_validate(data,predicate,*,maximum=65536):
    from .orm_tools import sync_call
    if not callable(predicate): raise TypeError('Expected predicate')
    row=JsonCacheCodec(maximum).decode(data)
    if sync_call(predicate,row) is not True: raise ValueError('Document rejected')
    return row

def cache_document_report(data,*,maximum=65536):
    row=JsonCacheCodec(maximum).decode(data)
    return {'encoded_bytes':len(data),'canonical_bytes':cache_document_size(row,maximum=maximum),'digest':cache_document_digest(row,maximum=maximum),'type':type(row).__name__}

def cache_object(data,*,maximum=65536):
    row=JsonCacheCodec(maximum).decode(data)
    if not isinstance(row,dict): raise ValueError("Expected cache object")
    return row

def cache_array(data,*,maximum=65536):
    row=JsonCacheCodec(maximum).decode(data)
    if not isinstance(row,list): raise ValueError("Expected cache array")
    return row

def cache_document_update_existing(data,changes,*,maximum=65536):
    row=cache_object(data,maximum=maximum)
    if not isinstance(changes,dict) or not changes.keys()<=row.keys(): raise ValueError("Unknown update field")
    return canonical_cache_bytes({**row,**changes},maximum=maximum)

def cache_document_version(data,*,maximum=65536):
    row=cache_object(data,maximum=maximum)
    if set(row)!={"version","value"} or type(row["version"]) is not int or not 1<=row["version"]<=2**31-1: raise ValueError("Invalid versioned document")
    return row["version"]

def cache_document_upgrade(data,target,migrations,*,maximum=65536):
    from .orm_tools import sync_call
    source=cache_document_version(data,maximum=maximum)
    if type(target) is not int or not source<=target<=min(source+100,2**31-1) or not isinstance(migrations,dict): raise ValueError("Invalid migration target")
    if any(not callable(migrations.get(v)) for v in range(source,target)): raise ValueError("Missing migration")
    steps=tuple(migrations[v] for v in range(source,target))
    value=decode_versioned_document(data,source,maximum=maximum)
    for v,step in zip(range(source,target),steps):
        value=sync_call(step,value)
        encoded=encode_versioned_document(value,v+1,maximum=maximum)
        value=decode_versioned_document(encoded,v+1,maximum=maximum)
    return encode_versioned_document(value,target,maximum=maximum)

def cache_array_append(data,values,*,maximum=65536):
    from collections.abc import Mapping
    from itertools import islice
    if isinstance(values,(str,bytes,Mapping)): raise ValueError("Expected array values")
    try: values=tuple(islice(iter(values),1001))
    except TypeError: raise ValueError("Expected array values") from None
    if len(values)>1000: raise ValueError("Array append exceeds budget")
    return canonical_cache_bytes([*cache_array(data,maximum=maximum),*values],maximum=maximum)

def cache_array_slice(data,start,stop,*,maximum=65536):
    if type(start) is not int or type(stop) is not int or not 0<=start<=stop: raise ValueError("Invalid array range")
    return canonical_cache_bytes(cache_array(data,maximum=maximum)[start:stop],maximum=maximum)
