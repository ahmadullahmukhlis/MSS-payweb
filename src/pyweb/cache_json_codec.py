import json
class JsonCacheCodec:
    def __init__(self,maximum=65536):
        if type(maximum) is not int or maximum<1: raise ValueError("Invalid limit")
        self.maximum=maximum
    def encode(self,value):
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
    if type(version) is not int or version<1: raise ValueError('Invalid version')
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
