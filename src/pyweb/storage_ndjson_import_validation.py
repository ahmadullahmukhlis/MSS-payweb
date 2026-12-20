import json
import math
from itertools import islice

def read_records(storage,name,*,max_rows=10000,max_bytes=10485760,max_line=65536,required=(),require_newline=False):
    if any(type(v) is not int or not 1<=v<=2**31-1 for v in (max_rows,max_bytes,max_line)) or type(require_newline) is not bool or isinstance(required,(str,bytes)):raise ValueError("Invalid import limits")
    names=tuple(islice(required,101))
    if len(names)>100 or any(not isinstance(n,str) or not n for n in names):raise ValueError("Invalid required fields")
    def pairs(items):
        result={}
        for key,value in items:
            if key in result:raise ValueError("Duplicate JSON field")
            result[key]=value
        return result
    def constant(value):raise ValueError("Non-finite JSON value")
    def number(value):
        result=float(value)
        if not math.isfinite(result):raise ValueError("Non-finite JSON value")
        return result
    total=0
    with storage.open_read(name) as stream:
        for index in range(max_rows+1):
            raw=stream.readline(min(max_line,max_bytes-total)+1)
            if not raw:return
            total+=len(raw)
            if index>=max_rows or total>max_bytes or len(raw)>max_line:raise ValueError("Import budget exceeded")
            if require_newline and not raw.endswith(bytes([10])):raise ValueError("Unterminated record")
            record=json.loads(raw.decode("utf-8"),object_pairs_hook=pairs,parse_constant=constant,parse_float=number)
            if not isinstance(record,dict) or not set(names)<=record.keys():raise ValueError("Expected object record with required fields")
            yield record
