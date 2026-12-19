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

class JsonDocuments:
    def __init__(self,storage,*,max_bytes=1048576):
        if type(max_bytes) is not int or max_bytes<1:raise ValueError("Invalid size limit")
        self.storage,self.max_bytes=storage,max_bytes
    def put(self,name,value,*,overwrite=True):
        if type(overwrite) is not bool:raise ValueError("Invalid overwrite policy")
        _validate(value)
        raw=json.dumps(value,ensure_ascii=False,allow_nan=False,separators=(",",":")).encode("utf-8")
        if len(raw)>self.max_bytes:raise ValueError("Document exceeds limit")
        if overwrite:return self.storage.put_stream(name,[raw],max_bytes=self.max_bytes)
        return self.storage.put_stream(name,[raw],max_bytes=self.max_bytes,overwrite=False)
    def get(self,name):
        with self.storage.open_read(name) as stream:raw=stream.read(self.max_bytes+1)
        if len(raw)>self.max_bytes:raise ValueError("Document exceeds limit")
        result=json.loads(raw.decode("utf-8"),object_pairs_hook=_pairs,parse_constant=_constant,parse_float=_float)
        _validate(result)
        return result
