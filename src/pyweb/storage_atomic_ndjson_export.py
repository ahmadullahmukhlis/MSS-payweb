import json

def export_records(storage,name,records,*,max_rows=10000,max_bytes=10485760,max_line=None,overwrite=True):
    if type(max_rows) is not int or not 1<=max_rows<=1000000:raise ValueError("Invalid row budget")
    if type(max_bytes) is not int or not 1<=max_bytes<=2**31-1:raise ValueError("Invalid byte budget")
    if type(overwrite) is not bool or (max_line is not None and (type(max_line) is not int or not 1<=max_line<=max_bytes)):raise ValueError("Invalid export policy")
    encoder=json.JSONEncoder(ensure_ascii=False,allow_nan=False,separators=(",",":"))
    def chunks():
        for index,record in enumerate(records):
            if index>=max_rows:raise ValueError("Row budget exceeded")
            if not isinstance(record,dict):raise ValueError("Object record required")
            size=1
            for part in encoder.iterencode(record):
                raw=part.encode("utf-8")
                size+=len(raw)
                if size>(max_bytes if max_line is None else max_line):raise ValueError("Record budget exceeded")
                yield raw
            yield b"\n"
    return storage.put_stream(name,chunks(),max_bytes=max_bytes,overwrite=overwrite)

def encode_record(record):
    if not isinstance(record,dict) or any(not isinstance(k,str) for k in record):raise ValueError("Object record required")
    return (json.dumps(record,ensure_ascii=False,allow_nan=False,separators=(",",":"))+"\n").encode("utf-8")

def bounded_records(records,*,max_rows=10000,max_bytes=10485760,max_line=65536):
    if type(max_rows) is not int or not 1<=max_rows<=1000000 or any(type(v) is not int or v<1 for v in (max_bytes,max_line)):raise ValueError("Invalid export budget")
    total=0
    for index,row in enumerate(records):
        if index>=max_rows:raise ValueError("Row budget exceeded")
        chunk=encode_record(row);total+=len(chunk)
        if len(chunk)>max_line or total>max_bytes:raise ValueError("Byte budget exceeded")
        yield chunk

def encode_records(records,**limits):
    return b"".join(bounded_records(records,**limits))

def record_size(record):
    return len(encode_record(record))

def export_manifest(records,**limits):
    import hashlib
    digest=hashlib.sha256();count=size=0
    for chunk in bounded_records(records,**limits):
        digest.update(chunk);count+=1;size+=len(chunk)
    return {"rows":count,"bytes":size,"sha256":digest.hexdigest()}

def export_checked(storage,name,records,*,max_rows=10000,max_bytes=10485760,max_line=65536):
    return storage.put_stream(name,bounded_records(records,max_rows=max_rows,max_bytes=max_bytes,max_line=max_line),max_bytes=max_bytes)

def project_records(records,fields):
    from itertools import islice
    if isinstance(fields,(str,bytes)):raise ValueError("Expected field collection")
    fields=tuple(islice(fields,101))
    if not fields or len(fields)>100 or any(not isinstance(f,str) for f in fields) or len(set(fields))!=len(fields):raise ValueError("Invalid field selection")
    for row in records:
        if not isinstance(row,dict) or not set(fields)<=row.keys():raise ValueError("Missing projected field")
        yield {f:row[f] for f in fields}

def export_projection(storage,name,records,fields,**limits):
    return export_checked(storage,name,project_records(records,fields),**limits)

def verify_manifest(records,expected,**limits):
    return export_manifest(records,**limits)==expected

def export_with_manifest(storage,name,records,*,max_rows=10000,max_bytes=10485760,max_line=65536):
    import hashlib
    digest=hashlib.sha256();count=size=0
    def chunks():
        nonlocal count,size
        for chunk in bounded_records(records,max_rows=max_rows,max_bytes=max_bytes,max_line=max_line):
            digest.update(chunk);count+=1;size+=len(chunk);yield chunk
    result=storage.put_stream(name,chunks(),max_bytes=max_bytes)
    return {"result":result,"manifest":{"rows":count,"bytes":size,"sha256":digest.hexdigest()}}


def validate_export_record(record):
    from .storage_atomic_json_document import _validate
    if not isinstance(record,dict):raise ValueError('Object required')
    _validate(record)
    return record


def export_record_checked(record,*,max_line=65536):
    if type(max_line) is not int or not 1<=max_line<=16777216:raise ValueError('Invalid line budget')
    raw=encode_record(validate_export_record(record))
    if len(raw)>max_line:raise ValueError('Line exceeds budget')
    return raw


def export_unique_records(records,identity):
    seen=set()
    if not isinstance(identity,str) or not identity:raise ValueError('Invalid identity')
    for row in records:
        validate_export_record(row);key=row.get(identity)
        if type(key) not in (str,int) or key=='' or key in seen:raise ValueError('Invalid or duplicate identity')
        seen.add(key)
        if len(seen)>100000:raise ValueError('Identity budget exceeded')
        yield row


def export_transform_records(records,transform):
    from .orm_tools import sync_call
    if not callable(transform):raise TypeError('Expected transform')
    for row in records:yield validate_export_record(sync_call(transform,validate_export_record(row)))


def export_record_batches(records,*,batch_size=100,max_rows=10000):
    from itertools import islice
    if type(batch_size) is not int or not 1<=batch_size<=1000 or type(max_rows) is not int or not 1<=max_rows<=100000:raise ValueError('Invalid batch policy')
    iterator=iter(records);count=0
    while rows:=tuple(islice(iterator,batch_size)):
        count+=len(rows)
        if count>max_rows:raise ValueError('Row budget exceeded')
        yield tuple(validate_export_record(v) for v in rows)


def export_snapshot(records,**limits):
    import hashlib
    raw=encode_records((validate_export_record(v) for v in records),**limits)
    return {'data':raw,'rows':raw.count(b'\n'),'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}


def export_snapshot_checked(records,expected,**limits):
    row=export_snapshot(records,**limits)
    if not isinstance(expected,dict) or {k:v for k,v in row.items() if k!='data'}!=expected:raise ValueError('Export manifest mismatch')
    return row


def export_snapshot_write(storage,name,records,*,overwrite=False,**limits):
    if type(overwrite) is not bool:raise ValueError('Invalid overwrite flag')
    row=export_snapshot(records,**limits)
    return storage.put_stream(name,[row['data']],max_bytes=limits.get('max_bytes',10485760),overwrite=overwrite)


def export_authorized_projection(storage,name,records,fields,*,actor,authorize,**limits):
    from .orm_tools import sync_call
    if actor is None or not callable(authorize):raise PermissionError('Export denied')
    def allowed():
        for row in records:
            if sync_call(authorize,actor,dict(validate_export_record(row))) is not True:raise PermissionError('Export denied')
            yield row
    return export_snapshot_write(storage,name,project_records(allowed(),fields),**limits)


def export_snapshot_response(records,**limits):
    from starlette.responses import Response
    row=export_snapshot(records,**limits)
    return Response(row['data'],media_type='application/x-ndjson',headers={'Cache-Control':'no-store','X-Content-Type-Options':'nosniff'})

def export_schema(fields,*,required=()):
    if not isinstance(fields,dict) or not 1<=len(fields)<=100 or any(not isinstance(k,str) or not k or v not in (str,int,float,bool,list,dict,type(None)) for k,v in fields.items()) or not isinstance(required,(tuple,list)) or not set(required)<=fields.keys(): raise ValueError('Invalid schema')
    return {'fields':dict(fields),'required':tuple(dict.fromkeys(required))}

def export_validate_schema(record,schema):
    if not isinstance(schema,dict) or set(schema)!={'fields','required'}: raise ValueError('Invalid schema')
    schema=export_schema(**schema);record=validate_export_record(record)
    if not set(schema['required'])<=record.keys() or any(k not in schema['fields'] or type(v) is not schema['fields'][k] for k,v in record.items()): raise ValueError('Record schema mismatch')
    return dict(record)

def export_typed_records(records,schema):
    schema=export_schema(**schema)
    for row in records: yield export_validate_schema(row,schema)

def export_typed_manifest(records,schema,**limits):
    return export_manifest(export_typed_records(records,schema),**limits)

def export_typed_bytes(records,schema,**limits):
    return encode_records(export_typed_records(records,schema),**limits)

def export_typed_unique(records,schema,identity):
    return export_unique_records(export_typed_records(records,schema),identity)

def export_typed_write(storage,name,records,schema,*,overwrite=False,max_rows=10000,max_bytes=10485760,max_line=65536):
    if type(overwrite) is not bool: raise ValueError('Invalid overwrite policy')
    chunks=bounded_records(export_typed_records(records,schema),max_rows=max_rows,max_bytes=max_bytes,max_line=max_line)
    return storage.put_stream(name,chunks,max_bytes=max_bytes,overwrite=overwrite)

def export_schema_document(schema):
    row=export_schema(**schema)
    return {'fields':{k:v.__name__ for k,v in row['fields'].items()},'required':list(row['required'])}

def export_schema_from_document(document):
    types={v.__name__:v for v in (str,int,float,bool,list,dict,type(None))}
    if not isinstance(document,dict) or set(document)!={'fields','required'} or not isinstance(document['fields'],dict) or any(not isinstance(v,str) or v not in types for v in document['fields'].values()): raise ValueError('Invalid schema document')
    return export_schema({k:types[v] for k,v in document['fields'].items()},required=document['required'])

def export_schema_digest(schema):
    import hashlib
    return hashlib.sha256(json.dumps(export_schema_document(schema),sort_keys=True,separators=(',',':')).encode()).hexdigest()

def export_partition_plan(records,*,batch_size=100,max_rows=10000,max_bytes=10485760,max_line=65536):
    if type(batch_size) is not int or not 1<=batch_size<=1000:raise ValueError('Invalid partition size')
    rows=[];batch=[];size=0
    for raw in bounded_records(records,max_rows=max_rows,max_bytes=max_bytes,max_line=max_line):
        batch.append(raw);size+=len(raw)
        if len(batch)==batch_size:rows.append(b''.join(batch));batch=[]
    if batch:rows.append(b''.join(batch))
    return tuple(rows)

def export_partition_manifest(partitions):
    import hashlib
    if not isinstance(partitions,(list,tuple)) or len(partitions)>10000 or any(not isinstance(v,bytes) or not v or not v.endswith(b'\n') for v in partitions):raise ValueError('Invalid partitions')
    return tuple({'index':i,'rows':v.count(b'\n'),'bytes':len(v),'sha256':hashlib.sha256(v).hexdigest()} for i,v in enumerate(partitions))

def export_partition_report(partitions):
    rows=export_partition_manifest(partitions)
    return {'parts':len(rows),'rows':sum(v['rows'] for v in rows),'bytes':sum(v['bytes'] for v in rows),'manifest':rows}

def export_partition_verify(partitions,manifest):
    rows=export_partition_manifest(partitions)
    if not isinstance(manifest,(list,tuple)) or tuple(manifest)!=rows:raise ValueError('Partition integrity mismatch')
    return tuple(partitions)

def export_partition_names(prefix,count):
    import re
    if not isinstance(prefix,str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,100}',prefix) or type(count) is not int or not 0<=count<=10000:raise ValueError('Invalid partition names')
    return tuple(f'{prefix}-{i:05d}.ndjson' for i in range(count))

def export_partition_write(storage,prefix,partitions,manifest,*,overwrite=False):
    if type(overwrite) is not bool:raise ValueError('Invalid overwrite policy')
    rows=export_partition_verify(partitions,manifest);names=export_partition_names(prefix,len(rows))
    return tuple(storage.put_stream(k,[v],max_bytes=len(v),overwrite=overwrite) for k,v in zip(names,rows))

def export_partition_join(partitions,manifest,*,maximum=10485760):
    rows=export_partition_verify(partitions,manifest)
    if type(maximum) is not int or maximum<0 or sum(map(len,rows))>maximum:raise ValueError('Export exceeds budget')
    return b''.join(rows)

def export_partition_read(storage,prefix,manifest,*,max_bytes=10485760):
    if not isinstance(manifest,(list,tuple)) or len(manifest)>10000 or type(max_bytes) is not int or max_bytes<0:raise ValueError('Invalid manifest')
    names=export_partition_names(prefix,len(manifest));rows=[];total=0
    for i,(name,entry) in enumerate(zip(names,manifest)):
        if not isinstance(entry,dict) or entry.get('index')!=i or type(entry.get('bytes')) is not int or not 1<=entry['bytes']<=max_bytes-total:raise ValueError('Invalid partition size')
        with storage.open_read(name) as stream:raw=stream.read(entry['bytes']+1)
        if not isinstance(raw,bytes) or len(raw)!=entry['bytes']:raise ValueError('Partition size mismatch')
        total+=len(raw);rows.append(raw)
    return export_partition_verify(rows,manifest)

def export_partition_authorized(storage,prefix,records,*,actor,authorize,batch_size=100,**limits):
    from .orm_tools import sync_call
    from copy import deepcopy
    if actor is None or not callable(authorize):raise PermissionError('Export denied')
    def allowed():
        for row in records:
            if sync_call(authorize,actor,deepcopy(validate_export_record(row))) is not True:raise PermissionError('Export denied')
            yield row
    rows=export_partition_plan(allowed(),batch_size=batch_size,**limits)
    return export_partition_write(storage,prefix,rows,export_partition_manifest(rows))

def export_partition_checkpoint(partitions,completed):
    manifest=export_partition_manifest(partitions)
    if not isinstance(completed,(list,tuple)) or any(type(v) is not int or not 0<=v<len(manifest) for v in completed) or len(set(completed))!=len(completed):raise ValueError('Invalid checkpoint')
    return {'manifest':manifest,'completed':tuple(sorted(completed)),'pending':tuple(i for i in range(len(manifest)) if i not in completed)}
