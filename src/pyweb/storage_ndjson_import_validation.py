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

def import_schema(fields,required=()):
    if not isinstance(fields,dict) or not fields or len(fields)>100 or any(not isinstance(k,str) or not k or not isinstance(v,type) for k,v in fields.items()): raise ValueError('Invalid schema')
    if isinstance(required,(str,bytes)): raise ValueError('Invalid required fields')
    keys=tuple(islice(required,101))
    if len(keys)>100 or any(not isinstance(k,str) for k in keys) or not set(keys)<=fields.keys(): raise ValueError('Invalid required fields')
    return dict(fields),keys

def typed_import_plan(storage,name,*,identity,fields,required=(),**limits):
    fields,required=import_schema(fields,required)
    if identity not in fields or identity not in required: raise ValueError('Identity must be required')
    rows=tuple(typed_records(storage,name,fields,required=required,**limits));keys=tuple(record_identity(v,identity) for v in rows)
    if len(set(keys))!=len(keys): raise ValueError('Duplicate identity')
    return {'records':rows,'identities':keys,'count':len(rows)}

def typed_import_report(storage,name,**options):
    plan=typed_import_plan(storage,name,**options)
    return {'count':plan['count'],'fields':record_field_counts(plan['records'])}

def typed_import_transaction(db,storage,name,consume,**options):
    from .orm_tools import sync_call
    if not callable(consume): raise TypeError('Expected consumer')
    plan=typed_import_plan(storage,name,**options)
    with db.transaction() as session:
        for row in plan['records']: sync_call(consume,session,row)
    return plan['count']

def import_identity_difference(before,after):
    a,b=map(set,(before,after))
    return {'added':b-a,'removed':a-b,'retained':a&b}

def require_import_count(plan,expected):
    if type(expected) is not int or expected<0 or plan['count']!=expected: raise ValueError('Unexpected record count')
    return plan

def require_import_identities(plan,expected):
    keys=tuple(islice(expected,plan['count']+1))
    if keys!=plan['identities']: raise ValueError('Unexpected identities')
    return plan

def import_field_projection(plan,fields):
    if isinstance(fields,(str,bytes)): raise ValueError('Invalid projection')
    fields=tuple(islice(fields,101))
    if len(fields)>100 or any(not isinstance(k,str) for k in fields): raise ValueError('Invalid projection')
    return tuple({k:v[k] for k in fields} for v in plan['records'])

def typed_import_checked(storage,name,consume,*,expected_count,**options):
    from .orm_tools import sync_call
    if not callable(consume): raise TypeError('Expected consumer')
    plan=require_import_count(typed_import_plan(storage,name,**options),expected_count)
    return tuple(sync_call(consume,row) for row in plan['records'])

def typed_import_authorized_transaction(db,storage,name,consume,*,actor,authorize,**options):
    from .orm_tools import sync_call
    from copy import deepcopy
    if actor is None or not callable(authorize) or not callable(consume): raise PermissionError('Import denied')
    plan=typed_import_plan(storage,name,**options)
    if any(sync_call(authorize,actor,deepcopy(row)) is not True for row in plan['records']): raise PermissionError('Import denied')
    with db.transaction() as session:
        for row in plan['records']: sync_call(consume,session,row)
    return plan['count']

def import_plan_validate(plan):
    if not isinstance(plan,dict) or set(plan)!={'records','identities','count'} or type(plan['count']) is not int or not isinstance(plan['records'],(list,tuple)) or not isinstance(plan['identities'],(list,tuple)) or len(plan['records'])!=plan['count'] or len(plan['identities'])!=plan['count'] or not 0<=plan['count']<=10000 or any(type(k) not in (int,str) or k=='' for k in plan['identities']) or len(set(plan['identities']))!=plan['count'] or any(not isinstance(v,dict) for v in plan['records']):raise ValueError('Invalid plan')
    return plan

def import_plan_digest(plan):
    import hashlib
    row=import_plan_validate(plan)
    return hashlib.sha256(json.dumps(row,sort_keys=True,allow_nan=False,separators=(',',':')).encode()).hexdigest()

def import_checkpoint(plan,offset=0):
    row=import_plan_validate(plan)
    if type(offset) is not int or not 0<=offset<=row['count']:raise ValueError('Invalid offset')
    return {'digest':import_plan_digest(row),'offset':offset}

def import_checkpoint_validate(plan,checkpoint):
    if not isinstance(checkpoint,dict) or set(checkpoint)!={'digest','offset'} or checkpoint!=import_checkpoint(plan,checkpoint['offset']):raise ValueError('Checkpoint mismatch')
    return dict(checkpoint)

def import_checkpoint_pending(plan,checkpoint,*,batch_size=100):
    row=import_checkpoint_validate(plan,checkpoint)
    if type(batch_size) is not int or not 1<=batch_size<=1000:raise ValueError('Invalid batch size')
    return tuple(plan['records'][row['offset']:row['offset']+batch_size])

def import_checkpoint_advance(plan,checkpoint,count):
    row=import_checkpoint_validate(plan,checkpoint)
    if type(count) is not int or count<0:raise ValueError('Invalid count')
    return import_checkpoint(plan,row['offset']+count)

def import_checkpoint_report(plan,checkpoint):
    row=import_checkpoint_validate(plan,checkpoint)
    return {'completed':row['offset'],'remaining':plan['count']-row['offset'],'complete':row['offset']==plan['count']}

def import_checkpoint_transaction(db,plan,checkpoint,consume,*,batch_size=100):
    from .orm_tools import sync_call
    if not callable(consume):raise TypeError('Expected consumer')
    rows=import_checkpoint_pending(plan,checkpoint,batch_size=batch_size)
    with db.transaction() as session:
        for v in rows:sync_call(consume,session,dict(v))
    return import_checkpoint_advance(plan,checkpoint,len(rows))

def import_checkpoint_authorized(db,plan,checkpoint,consume,*,actor,authorize,batch_size=100):
    from .orm_tools import sync_call
    from copy import deepcopy
    rows=import_checkpoint_pending(plan,checkpoint,batch_size=batch_size)
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,deepcopy(v)) is not True for v in rows):raise PermissionError('Import denied')
    return import_checkpoint_transaction(db,plan,checkpoint,consume,batch_size=batch_size)

def import_checkpoint_require_complete(plan,checkpoint):
    report=import_checkpoint_report(plan,checkpoint)
    if not report['complete']:raise RuntimeError('Import incomplete')
    return report
