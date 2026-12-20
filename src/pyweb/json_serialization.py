from datetime import date,datetime,timezone
from decimal import Decimal
from enum import Enum
from uuid import UUID
import json,base64,hashlib
def json_default(value):
    if isinstance(value,Decimal):
        if not value.is_finite():raise ValueError("Nonfinite decimal")
        return str(value)
    if isinstance(value,(date,datetime)):return value.isoformat()
    if isinstance(value,UUID):return str(value)
    if isinstance(value,Enum):return value.value
    raise TypeError("Unsupported JSON type")
def dumps(value):return json.dumps(value,default=json_default,allow_nan=False,ensure_ascii=False,separators=(",",":"))
def _reject(value):raise ValueError("Invalid JSON constant")
def loads(value):return json.loads(value,parse_constant=_reject)
def canonical_json(value):return json.dumps(value,default=json_default,allow_nan=False,ensure_ascii=False,sort_keys=True,separators=(",",":"))
def json_digest(value):return hashlib.sha256(canonical_json(value).encode("utf-8")).hexdigest()
def pretty_json(value):return json.dumps(value,default=json_default,allow_nan=False,ensure_ascii=False,indent=2)
def json_clone(value):return loads(dumps(value))
def json_equal(a,b):return canonical_json(a)==canonical_json(b)
def json_lines(values):return "".join(dumps(v)+"\n" for v in values)
def parse_lines(text):return [loads(line) for line in text.splitlines() if line.strip()]
def encode_binary(value):return base64.b64encode(value).decode("ascii")
def decode_binary(value):return base64.b64decode(value,validate=True)


def _unique_pairs(pairs):
    result={}
    for key,value in pairs:
        if key in result:raise ValueError("Duplicate JSON key")
        result[key]=value
    return result

def strict_loads(value,*,max_bytes=1048576,max_depth=64):
    import math
    if type(max_bytes) is not int or max_bytes<1 or type(max_depth) is not int or not 1<=max_depth<=128:
        raise ValueError("Invalid JSON budget")
    if isinstance(value,bytes):value=value.decode("utf-8")
    if not isinstance(value,str) or len(value.encode("utf-8"))>max_bytes:raise ValueError("JSON exceeds byte budget")
    result=json.loads(value,object_pairs_hook=_unique_pairs,parse_constant=_reject)
    stack=[(result,0)]
    while stack:
        item,depth=stack.pop()
        if depth>max_depth:raise ValueError("JSON exceeds depth budget")
        if isinstance(item,float) and not math.isfinite(item):raise ValueError("Nonfinite JSON number")
        if isinstance(item,str):item.encode("utf-8")
        if isinstance(item,dict):
            for key,child in item.items():
                key.encode("utf-8")
                stack.append((child,depth+1))
        elif isinstance(item,list):stack.extend((child,depth+1) for child in item)
    return result

def load_object(value,**options):
    result=strict_loads(value,**options)
    if not isinstance(result,dict):raise ValueError("Expected JSON object")
    return result

def load_array(value,**options):
    result=strict_loads(value,**options)
    if not isinstance(result,list):raise ValueError("Expected JSON array")
    return result

def pointer_escape(token):
    return token.replace("~","~0").replace("/","~1")

def pointer_tokens(pointer):
    import re
    if pointer=="":return ()
    if not isinstance(pointer,str) or not pointer.startswith("/"):raise ValueError("Invalid JSON pointer")
    tokens=pointer[1:].split("/")
    if any(re.search(r"~(?![01])",t) for t in tokens):raise ValueError("Invalid pointer escape")
    return tuple(t.replace("~1","/").replace("~0","~") for t in tokens)

def pointer_get(document,pointer):
    for token in pointer_tokens(pointer):
        if isinstance(document,dict):document=document[token]
        elif isinstance(document,list):
            if not token.isascii() or not token.isdigit() or len(token)>12 or (len(token)>1 and token[0]=="0"):raise KeyError(token)
            index=int(token)
            if index>=len(document):raise KeyError(token)
            document=document[index]
        else:raise KeyError(token)
    return document

def pointer_exists(document,pointer):
    try:pointer_get(document,pointer)
    except KeyError:return False
    return True

def merge_patch(document,patch):
    if not isinstance(patch,dict):return json_clone(patch)
    result=json_clone(document) if isinstance(document,dict) else {}
    for key,value in patch.items():
        if value is None:result.pop(key,None)
        else:result[key]=merge_patch(result.get(key),value)
    return result

def strict_lines(text,*,max_records=1000,max_bytes=1048576):
    if type(max_records) is not int or max_records<1 or type(max_bytes) is not int or max_bytes<1 or len(text.encode("utf-8"))>max_bytes:
        raise ValueError("Invalid JSON lines budget")
    result=[]
    for line in text.splitlines():
        if not line.strip():continue
        if len(result)>=max_records:raise ValueError("Too many JSON records")
        result.append(strict_loads(line,max_bytes=max_bytes))
    return result

def encoded_json_size(value):
    return len(dumps(value).encode("utf-8"))
