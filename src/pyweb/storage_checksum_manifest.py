import hashlib
import re
from itertools import islice
from collections.abc import Mapping

def manifest(storage,names,*,max_bytes=104857600):
    if isinstance(names,(str,bytes)) or type(max_bytes) is not int or max_bytes<1:raise ValueError("Invalid manifest bounds")
    raw=tuple(islice(names,1001))
    if len(raw)>1000 or any(not isinstance(n,str) or not n or len(n)>4096 for n in raw):raise ValueError("Invalid manifest names")
    names=tuple(dict.fromkeys(raw))
    results={};total=0
    for name in names:
        digest=hashlib.sha256();size=0
        with storage.open_read(name) as stream:
            for chunk in iter(lambda:stream.read(65536),b""):
                if not isinstance(chunk,bytes):raise TypeError("Expected byte stream")
                size+=len(chunk);total+=len(chunk)
                if total>max_bytes:raise ValueError("Manifest byte budget exceeded")
                digest.update(chunk)
        results[name]={"size":size,"sha256":digest.hexdigest()}
    return results

def verify(storage,expected,**options):
    if not isinstance(expected,Mapping) or len(expected)>1000:raise ValueError("Invalid manifest")
    for name,row in expected.items():
        if not isinstance(name,str) or not name or not isinstance(row,dict) or set(row)!={"size","sha256"} or type(row["size"]) is not int or row["size"]<0 or not isinstance(row["sha256"],str) or not re.fullmatch(r"[0-9a-f]{64}",row["sha256"]):raise ValueError("Invalid manifest entry")
    actual=manifest(storage,expected.keys(),**options)
    return sorted(name for name in expected if actual[name]!=expected[name])
