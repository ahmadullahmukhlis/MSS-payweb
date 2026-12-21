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
    def number(value):
        result=float(value)
        if not math.isfinite(result):raise ValueError("Nonfinite JSON")
        return result
    value=json.loads(raw.decode("utf-8"),object_pairs_hook=pairs,parse_constant=constant,parse_float=number)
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


def record_identity(record,key):
    if not isinstance(record,dict) or not isinstance(key,str) or key not in record:raise ValueError('Missing record identity')
    value=record[key]
    if type(value) not in (str,int) or value=='':raise ValueError('Invalid record identity')
    return value


def record_schema(record,fields,*,required=()):
    if not isinstance(record,dict) or not isinstance(fields,dict) or len(fields)>100 or any(not isinstance(v,type) for v in fields.values()):raise ValueError('Invalid schema')
    if not set(required)<=record.keys() or any(k not in fields or type(v) is not fields[k] for k,v in record.items()):raise ValueError('Record schema mismatch')
    return dict(record)


def typed_records(storage,name,fields,*,required=(),**limits):
    for record in strict_records(storage,name,**limits):yield record_schema(record,fields,required=required)


def project_records(storage,name,fields,**limits):
    if not isinstance(fields,(list,tuple)) or len(fields)>100 or any(not isinstance(k,str) for k in fields):raise ValueError('Invalid projection')
    for record in strict_records(storage,name,**limits):yield {k:record[k] for k in fields}


def record_batches(storage,name,*,batch_size=100,**limits):
    if type(batch_size) is not int or not 1<=batch_size<=1000:raise ValueError('Invalid batch size')
    rows=strict_records(storage,name,**limits)
    while batch:=tuple(islice(rows,batch_size)):yield batch


def record_import_plan(storage,name,*,identity,**limits):
    rows=tuple(strict_records(storage,name,**limits));keys=tuple(record_identity(v,identity) for v in rows)
    if len(keys)!=len(set(keys)):raise ValueError('Duplicate identity')
    return {'records':rows,'identities':keys,'count':len(rows)}


def record_import_checked(storage,name,consume,*,identity,**limits):
    from .orm_tools import sync_call
    if not callable(consume):raise TypeError('Expected consumer')
    plan=record_import_plan(storage,name,identity=identity,**limits)
    return tuple(sync_call(consume,v) for v in plan['records'])


def record_import_transaction(db,storage,name,consume,*,identity,**limits):
    from .orm_tools import sync_call
    if not callable(consume):raise TypeError('Expected consumer')
    plan=record_import_plan(storage,name,identity=identity,**limits)
    with db.transaction() as session:
        for row in plan['records']:sync_call(consume,session,row)
    return plan['count']


def record_import_report(storage,name,*,identity,**limits):
    plan=record_import_plan(storage,name,identity=identity,**limits)
    return {'count':plan['count'],'fields':record_field_counts(plan['records'])}


def record_import_authorized(storage,name,consume,*,identity,actor,authorize,**limits):
    from .orm_tools import sync_call
    if actor is None or not callable(authorize) or not callable(consume):raise PermissionError('Import denied')
    plan=record_import_plan(storage,name,identity=identity,**limits)
    if any(sync_call(authorize,actor,dict(v)) is not True for v in plan['records']):raise PermissionError('Import denied')
    return tuple(sync_call(consume,v) for v in plan['records'])
