import json
from math import isfinite

def _pairs(items):
    result={}
    for key,value in items:
        if key in result:raise ValueError("Duplicate JSON key")
        result[key]=value
    return result

def _constant(value):raise ValueError("Nonfinite JSON number")
def _float(value):
    result=float(value)
    if not isfinite(result):raise ValueError("Nonfinite JSON number")
    return result

def _validate(value,depth=0):
    if depth>64:raise ValueError("JSON nesting exceeded")
    if isinstance(value,dict):
        for k,v in value.items():
            if not isinstance(k,str):raise ValueError("JSON object keys must be strings")
            _validate(v,depth+1)
    elif isinstance(value,(list,tuple)):
        for item in value:_validate(item,depth+1)

def _bounded_encode(value,maximum,*,canonical=False):
    _validate(value)
    encoder=json.JSONEncoder(ensure_ascii=False,allow_nan=False,sort_keys=canonical,separators=(",",":"))
    result=bytearray()
    for part in encoder.iterencode(value):
        # Reject oversized fragments before allocating their UTF-8 representation.
        if len(part)>maximum-len(result):
            raise ValueError("Document exceeds limit")
        raw=part.encode("utf-8")
        if len(raw)>maximum-len(result):
            raise ValueError("Document exceeds limit")
        result.extend(raw)
    return bytes(result)


def _read_document(stream,maximum):
    result=bytearray()
    while True:
        size=min(65536,maximum+1-len(result))
        chunk=stream.read(size)
        if not isinstance(chunk,bytes) or len(chunk)>size:
            raise ValueError("Invalid document stream")
        if not chunk:
            return bytes(result)
        result.extend(chunk)
        if len(result)>maximum:
            raise ValueError("Document exceeds limit")


def _decode_document(raw):
    try:
        value=json.loads(raw.decode("utf-8"),object_pairs_hook=_pairs,parse_constant=_constant,parse_float=_float)
    except RecursionError as exc:
        raise ValueError("JSON nesting exceeded") from exc
    _validate(value)
    return value


class JsonDocuments:
    def __init__(self,storage,*,max_bytes=1048576):
        if type(max_bytes) is not int or max_bytes<1:raise ValueError("Invalid size limit")
        self.storage,self.max_bytes=storage,max_bytes
    def put(self,name,value,*,overwrite=True):
        if type(overwrite) is not bool:raise ValueError("Invalid overwrite policy")
        raw=_bounded_encode(value,self.max_bytes)
        if overwrite:return self.storage.put_stream(name,[raw],max_bytes=self.max_bytes)
        return self.storage.put_stream(name,[raw],max_bytes=self.max_bytes,overwrite=False)
    def get(self,name):
        with self.storage.open_read(name) as stream:
            raw=_read_document(stream,self.max_bytes)
        return _decode_document(raw)


    def get_strict(self,name):
        return self.get(name)

    def put_object(self,name,value):
        if not isinstance(value,dict):raise ValueError("Expected object")
        return self.put(name,value)

    def get_object(self,name):
        value=self.get_strict(name)
        if not isinstance(value,dict):raise ValueError("Expected object")
        return value

    def put_array(self,name,value):
        if not isinstance(value,list):raise ValueError("Expected array")
        return self.put(name,value)

    def get_array(self,name):
        value=self.get_strict(name)
        if not isinstance(value,list):raise ValueError("Expected array")
        return value

    def select_fields(self,name,fields):
        if not isinstance(fields,(list,tuple)) or len(fields)>1000 or any(not isinstance(k,str) for k in fields) or len(set(fields))!=len(fields):
            raise ValueError("Invalid field selection")
        value=self.get_object(name)
        return {key:value[key] for key in fields if key in value}

    def require_fields(self,name,fields):
        value=self.select_fields(name,fields)
        if len(value)!=len(fields):raise ValueError("Missing document fields")
        return value

    def copy_document(self,source,destination):
        return self.put(destination,self.get_strict(source))

    def document_digest(self,name):
        from .json_serialization import json_digest
        return json_digest(self.get_strict(name))

    def document_matches(self,name,value):
        import hmac
        from .json_serialization import json_digest
        return hmac.compare_digest(self.document_digest(name),json_digest(value))


def document_bytes(value,*,maximum=1048576):
    if type(maximum) is not int or not 1<=maximum<=16777216:raise ValueError('Invalid budget')
    return _bounded_encode(value,maximum,canonical=True)


def document_decode(raw,*,maximum=1048576):
    if not isinstance(raw,bytes) or type(maximum) is not int or not 1<=maximum<=16777216 or len(raw)>maximum:raise ValueError('Invalid document')
    return _decode_document(raw)


def document_canonical_digest(value,**limits):
    import hashlib
    return hashlib.sha256(document_bytes(value,**limits)).hexdigest()


def document_merge(value,patch,*,maximum=1048576):
    if not isinstance(value,dict) or not isinstance(patch,dict):raise ValueError('Expected objects')
    return document_decode(document_bytes({**value,**patch},maximum=maximum),maximum=maximum)


def document_remove(value,fields,*,maximum=1048576):
    if not isinstance(value,dict) or not isinstance(fields,(list,tuple)) or len(fields)>1000 or any(not isinstance(k,str) for k in fields):raise ValueError('Invalid selection')
    return document_decode(document_bytes({k:v for k,v in value.items() if k not in fields},maximum=maximum),maximum=maximum)


def document_compare_swap(documents,name,expected,transform,*,lock):
    from .orm_tools import sync_call
    import hmac,re
    if not isinstance(expected,str) or not re.fullmatch(r'[0-9a-f]{64}',expected) or not callable(transform):raise ValueError('Invalid document update')
    with lock:
        value=documents.get(name)
        if not hmac.compare_digest(document_canonical_digest(value,maximum=documents.max_bytes),expected):return None
        replacement=sync_call(transform,value);digest=document_canonical_digest(replacement,maximum=documents.max_bytes)
        documents.put(name,replacement);return digest


def document_patch_if_current(documents,name,expected,patch,*,lock):
    return document_compare_swap(documents,name,expected,lambda v:document_merge(v,patch,maximum=documents.max_bytes),lock=lock)


def document_snapshot(documents,name):
    value=documents.get(name)
    return {'value':value,'digest':document_canonical_digest(value,maximum=documents.max_bytes)}


def document_versioned(value,version,*,maximum=1048576):
    if type(version) is not int or not 1<=version<=2**31-1:raise ValueError('Invalid version')
    return document_decode(document_bytes({'version':version,'value':value},maximum=maximum),maximum=maximum)


def document_upgrade(documents,name,expected,*,source,target,migrate,lock):
    from .orm_tools import sync_call
    if type(source) is not int or type(target) is not int or not 1<=source<target or not callable(migrate):raise ValueError('Invalid migration')
    def upgrade(value):
        if not isinstance(value,dict) or set(value)!={'version','value'} or type(value['version']) is not int or value['version']!=source:raise ValueError('Version mismatch')
        return document_versioned(sync_call(migrate,value['value']),target,maximum=documents.max_bytes)
    return document_compare_swap(documents,name,expected,upgrade,lock=lock)

def merge_patch_value(value,patch,*,maximum=1048576):
    def apply(v,p,depth=0):
        if depth>64:raise ValueError('JSON nesting exceeded')
        if not isinstance(p,dict):return p
        result=dict(v) if isinstance(v,dict) else {}
        for k,item in p.items():
            if item is None:result.pop(k,None)
            else:result[k]=apply(result.get(k),item,depth+1)
        return result
    value=document_decode(document_bytes(value,maximum=maximum),maximum=maximum);patch=document_decode(document_bytes(patch,maximum=maximum),maximum=maximum)
    return document_decode(document_bytes(apply(value,patch),maximum=maximum),maximum=maximum)

def merge_patch_preview(value,patch,*,maximum=1048576):
    result=merge_patch_value(value,patch,maximum=maximum)
    return {'value':result,'before':document_canonical_digest(value,maximum=maximum),'after':document_canonical_digest(result,maximum=maximum)}

def merge_patch_changed(value,patch,*,maximum=1048576):
    row=merge_patch_preview(value,patch,maximum=maximum)
    return row['before']!=row['after']

def merge_patch_if_current(documents,name,expected,patch,*,lock):
    return document_compare_swap(documents,name,expected,lambda v:merge_patch_value(v,patch,maximum=documents.max_bytes),lock=lock)

def merge_patch_authorized(documents,name,expected,patch,*,actor,authorize,lock):
    from .orm_tools import sync_call
    if actor is None or not callable(authorize) or sync_call(authorize,actor,name) is not True:raise PermissionError('Patch denied')
    return merge_patch_if_current(documents,name,expected,patch,lock=lock)

def merge_patch_require_fields(value,patch,required,*,maximum=1048576):
    result=merge_patch_value(value,patch,maximum=maximum)
    if not isinstance(required,(tuple,list)) or len(required)>1000 or any(not isinstance(k,str) for k in required) or not isinstance(result,dict) or not set(required)<=result.keys():raise ValueError('Required document field missing')
    return result

def merge_patch_sequence(value,patches,*,maximum=1048576):
    from itertools import islice
    rows=tuple(islice(patches,101))
    if len(rows)>100:raise ValueError('Patch budget exceeded')
    result=document_decode(document_bytes(value,maximum=maximum),maximum=maximum)
    for patch in rows:result=merge_patch_value(result,patch,maximum=maximum)
    return result

def merge_patch_sequence_if_current(documents,name,expected,patches,*,lock):
    return document_compare_swap(documents,name,expected,lambda v:merge_patch_sequence(v,patches,maximum=documents.max_bytes),lock=lock)

def merge_patch_field_report(value,patch,*,maximum=1048576):
    if not isinstance(value,dict):raise ValueError('Expected object')
    result=merge_patch_value(value,patch,maximum=maximum)
    if not isinstance(result,dict):raise ValueError('Expected object')
    return {'added':tuple(sorted(result.keys()-value.keys())),'removed':tuple(sorted(value.keys()-result.keys())),'changed':tuple(sorted(k for k in value.keys()&result.keys() if document_canonical_digest(value[k])!=document_canonical_digest(result[k])))}

def merge_patch_validate(value,patch,validator,*,maximum=1048576):
    from .orm_tools import sync_call
    if not callable(validator):raise TypeError('Expected validator')
    result=merge_patch_value(value,patch,maximum=maximum)
    if sync_call(validator,result) is not True:raise ValueError('Patched document rejected')
    return result
