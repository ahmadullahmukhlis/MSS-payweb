import json

def read_records(storage,name,*,max_rows=10000,max_bytes=10485760,max_line=65536):
    if any(type(v) is not int or v<1 for v in (max_rows,max_bytes,max_line)):raise ValueError("Invalid import limits")
    total=0
    with storage.open_read(name) as stream:
        for index in range(max_rows+1):
            raw=stream.readline(max_line+1)
            if not raw:return
            total+=len(raw)
            if index>=max_rows or total>max_bytes or len(raw)>max_line:raise ValueError("Import budget exceeded")
            record=json.loads(raw.decode("utf-8"))
            if not isinstance(record,dict):raise ValueError("Expected object record")
            yield record

def validate_limits(max_rows,max_bytes,max_line):
    if any(type(v) is not int or v<1 for v in (max_rows,max_bytes,max_line)):raise ValueError("Invalid import limits")
    return max_rows,max_bytes,max_line

def decode_record(raw):
    def pairs(items):
        out={}
        for key,value in items:
            if key in out:raise ValueError("Duplicate field")
            out[key]=value
        return out
    def constant(value):raise ValueError("Nonfinite JSON")
    if not isinstance(raw,bytes):raise TypeError("Expected bytes")
    value=json.loads(raw.decode("utf-8"),object_pairs_hook=pairs,parse_constant=constant)
    if not isinstance(value,dict):raise ValueError("Expected object record")
    return value

def strict_records(storage,name,*,max_rows=10000,max_bytes=10485760,max_line=65536):
    validate_limits(max_rows,max_bytes,max_line)
    total=0
    with storage.open_read(name) as stream:
        for index in range(max_rows+1):
            raw=stream.readline(min(max_line,max_bytes-total)+1)
            if not raw:return
            total+=len(raw)
            if index>=max_rows or total>max_bytes or len(raw)>max_line:raise ValueError("Import budget exceeded")
            yield decode_record(raw)

def collect_records(storage,name,**limits):
    return list(strict_records(storage,name,**limits))

def require_fields(record,required):
    if not set(required)<=record.keys():raise ValueError("Missing record fields")
    return record

def allow_fields(record,allowed):
    if not record.keys()<=set(allowed):raise ValueError("Unexpected record fields")
    return record

def contract_records(storage,name,*,required=(),allowed=None,**limits):
    required=frozenset(required);allowed=None if allowed is None else frozenset(allowed)
    if allowed is not None and not required<=allowed:raise ValueError("Invalid field contract")
    for row in strict_records(storage,name,**limits):
        require_fields(row,required)
        if allowed is not None:allow_fields(row,allowed)
        yield row

def record_field_counts(records):
    from collections import Counter
    return dict(Counter(k for row in records for k in row))

def unique_records(storage,name,*,key,**limits):
    seen=set()
    for row in strict_records(storage,name,**limits):
        value=row.get(key)
        if not isinstance(value,str) or not value or value in seen:raise ValueError("Missing or duplicate record key")
        seen.add(value);yield row

def import_report(storage,name,**limits):
    from collections import Counter
    count=0;fields=Counter()
    for row in strict_records(storage,name,**limits):
        count+=1;fields.update(row.keys())
    return {"count":count,"fields":dict(fields)}

