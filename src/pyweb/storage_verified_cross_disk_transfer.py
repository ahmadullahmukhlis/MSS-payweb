import hashlib
import hmac
import re

def transfer(source,destination,name,target,*,expected_sha256,max_bytes,expected_size=None,overwrite=True):
    if not isinstance(expected_sha256,str) or not re.fullmatch(r"[a-fA-F0-9]{64}",expected_sha256):raise ValueError("Invalid digest")
    if type(max_bytes) is not int or max_bytes<0 or type(overwrite) is not bool or (expected_size is not None and (type(expected_size) is not int or not 0<=expected_size<=max_bytes)):raise ValueError("Invalid transfer policy")
    digest=hashlib.sha256()
    with source.open_read(name) as stream:
        def chunks():
            total=0
            while True:
                data=stream.read(65536)
                if not isinstance(data,bytes):raise TypeError("Expected binary stream")
                if not data:break
                total+=len(data)
                if total>max_bytes or (expected_size is not None and total>expected_size):raise ValueError("Transfer size mismatch")
                digest.update(data)
                yield data
            if expected_size is not None and total!=expected_size:raise ValueError("Transfer size mismatch")
            if not hmac.compare_digest(digest.hexdigest(),expected_sha256.lower()):raise ValueError("Digest mismatch")
        return destination.put_stream(target,chunks(),max_bytes=max_bytes,overwrite=overwrite)

def validate_transfer(expected_sha256,max_bytes):
    if not isinstance(expected_sha256,str) or len(expected_sha256)!=64 or any(c not in "0123456789abcdef" for c in expected_sha256) or type(max_bytes) is not int or max_bytes<0:raise ValueError("Invalid transfer policy")
    return expected_sha256,max_bytes

def read_chunks(stream,*,max_bytes):
    if type(max_bytes) is not int or max_bytes<0:raise ValueError("Invalid byte limit")
    total=0
    while True:
        requested=min(65536,max_bytes-total+1)
        data=stream.read(requested)
        if not isinstance(data,bytes) or len(data)>requested:raise TypeError("Expected bytes")
        if not data:return
        total+=len(data)
        if total>max_bytes:raise ValueError("Transfer exceeds budget")
        yield data

def object_manifest(storage,name,*,max_bytes):
    digest=hashlib.sha256();size=0
    with storage.open_read(name) as stream:
        for chunk in read_chunks(stream,max_bytes=max_bytes):digest.update(chunk);size+=len(chunk)
    return {"bytes":size,"sha256":digest.hexdigest()}

def verify_source(source,name,*,expected_sha256,max_bytes):
    validate_transfer(expected_sha256,max_bytes)
    manifest=object_manifest(source,name,max_bytes=max_bytes)
    if manifest["sha256"]!=expected_sha256:raise ValueError("Digest mismatch")
    return manifest

def transfer_checked(source,destination,name,target,*,expected_sha256,max_bytes):
    validate_transfer(expected_sha256,max_bytes)
    if source is destination and name==target:raise ValueError("Identical source and target")
    digest=hashlib.sha256()
    with source.open_read(name) as stream:
        def chunks():
            for data in read_chunks(stream,max_bytes=max_bytes):digest.update(data);yield data
            if digest.hexdigest()!=expected_sha256:raise ValueError("Digest mismatch")
        return destination.put_stream(target,chunks(),max_bytes=max_bytes)

def transfer_buffered(source,destination,name,target,*,expected_sha256,max_bytes=1048576):
    validate_transfer(expected_sha256,max_bytes)
    if source is destination and name==target:raise ValueError("Identical source and target")
    with source.open_read(name) as stream:data=b"".join(read_chunks(stream,max_bytes=max_bytes))
    if hashlib.sha256(data).hexdigest()!=expected_sha256:raise ValueError("Digest mismatch")
    return destination.put_stream(target,[data],max_bytes=max_bytes)

def transfer_report(source,destination,name,target,*,expected_sha256,max_bytes):
    result=transfer_checked(source,destination,name,target,expected_sha256=expected_sha256,max_bytes=max_bytes)
    return {"result":result,"target":target,"sha256":expected_sha256}

def verify_destination(destination,target,*,expected_sha256,max_bytes):
    return verify_source(destination,target,expected_sha256=expected_sha256,max_bytes=max_bytes)

def transfer_verified(source,destination,name,target,*,expected_sha256,max_bytes):
    report=transfer_report(source,destination,name,target,expected_sha256=expected_sha256,max_bytes=max_bytes)
    return {**report,"manifest":verify_destination(destination,target,expected_sha256=expected_sha256,max_bytes=max_bytes)}

def compare_disks(source,destination,name,target,*,max_bytes):
    return object_manifest(source,name,max_bytes=max_bytes)==object_manifest(destination,target,max_bytes=max_bytes)


def transfer_manifest_row(name,target,expected_sha256,max_bytes,expected_size=None):
    validate_transfer(expected_sha256,max_bytes)
    if any(not isinstance(v,str) or not v or len(v)>4096 for v in (name,target)) or (expected_size is not None and (type(expected_size) is not int or not 0<=expected_size<=max_bytes)):raise ValueError('Invalid transfer row')
    return {'name':name,'target':target,'expected_sha256':expected_sha256,'max_bytes':max_bytes,'expected_size':expected_size}


def prepare_transfer_plan(items,*,max_items=100,max_total_bytes=104857600):
    from itertools import islice
    if type(max_items) is not int or not 1<=max_items<=1000 or type(max_total_bytes) is not int or not 0<=max_total_bytes<=2**40:raise ValueError('Invalid transfer budget')
    rows=tuple(transfer_manifest_row(**row) for row in islice(items,max_items+1))
    if len(rows)>max_items or len({r['target'] for r in rows})!=len(rows) or sum(r['max_bytes'] for r in rows)>max_total_bytes:raise ValueError('Invalid transfer plan')
    return rows


def transfer_plan_summary(items,**limits):
    rows=prepare_transfer_plan(items,**limits)
    return {'count':len(rows),'max_bytes':sum(r['max_bytes'] for r in rows),'targets':tuple(r['target'] for r in rows)}


def preflight_transfer(source,row):
    row=transfer_manifest_row(**row);result=verify_source(source,row['name'],expected_sha256=row['expected_sha256'],max_bytes=row['max_bytes'])
    if row['expected_size'] is not None and result['bytes']!=row['expected_size']:raise ValueError('Size mismatch')
    return result


def preflight_transfer_plan(source,items,**limits):
    return tuple(preflight_transfer(source,row) for row in prepare_transfer_plan(items,**limits))


def transfer_new(source,destination,row):
    row=transfer_manifest_row(**row)
    if source is destination:raise ValueError('Distinct storage instances required')
    return transfer(source,destination,**row,overwrite=False)


def transfer_plan_authorized(source,destination,items,*,actor,authorize,**limits):
    rows=prepare_transfer_plan(items,**limits)
    if actor is None or not callable(authorize) or any(authorize(actor,r['name'],r['target']) is not True for r in rows):raise PermissionError('Transfer denied')
    if source is destination:raise ValueError('Distinct storage instances required')
    for row in rows:preflight_transfer(source,row)
    return tuple(transfer_new(source,destination,r) for r in rows)


def verify_transfer_plan(destination,items,**limits):
    rows=prepare_transfer_plan(items,**limits)
    return tuple(preflight_transfer(destination,{**r,'name':r['target']}) for r in rows)


def transfer_plan_targets(items,**limits):
    return tuple(r['target'] for r in prepare_transfer_plan(items,**limits))


def transfer_plan_bytes_remaining(items,*,max_total_bytes=104857600,**limits):
    rows=prepare_transfer_plan(items,max_total_bytes=max_total_bytes,**limits)
    return max_total_bytes-sum(r['max_bytes'] for r in rows)

def transfer_plan_digest(items,**limits):
    import json
    return hashlib.sha256(json.dumps(prepare_transfer_plan(items,**limits),sort_keys=True).encode()).hexdigest()

def transfer_checkpoint(items,completed=(),**limits):
    rows=prepare_transfer_plan(items,**limits);names=tuple(v['target'] for v in rows)
    if not isinstance(completed,(list,tuple)) or len(set(completed))!=len(completed) or not set(completed)<=set(names):raise ValueError('Invalid checkpoint')
    return {'digest':transfer_plan_digest(rows,**limits),'completed':tuple(k for k in names if k in completed)}

def transfer_checkpoint_validate(items,checkpoint,**limits):
    if not isinstance(checkpoint,dict) or set(checkpoint)!={'digest','completed'}:raise ValueError('Invalid checkpoint')
    expected=transfer_checkpoint(items,checkpoint['completed'],**limits)
    if not isinstance(checkpoint['digest'],str) or not hmac.compare_digest(expected['digest'],checkpoint['digest']):raise ValueError('Plan mismatch')
    return expected

def transfer_checkpoint_pending(items,checkpoint,**limits):
    rows=prepare_transfer_plan(items,**limits);state=transfer_checkpoint_validate(rows,checkpoint,**limits)
    return tuple(v for v in rows if v['target'] not in state['completed'])

def transfer_checkpoint_ack(items,checkpoint,target,**limits):
    rows=prepare_transfer_plan(items,**limits);state=transfer_checkpoint_validate(rows,checkpoint,**limits)
    if target not in {v['target'] for v in rows}:raise ValueError('Unknown target')
    return transfer_checkpoint(rows,tuple(dict.fromkeys((*state['completed'],target))),**limits)

def transfer_checkpoint_report(items,checkpoint,**limits):
    rows=prepare_transfer_plan(items,**limits);pending=transfer_checkpoint_pending(rows,checkpoint,**limits)
    return {'total':len(rows),'remaining':len(pending),'pending_bytes':sum(v['max_bytes'] for v in pending)}

def transfer_checkpoint_verify_completed(destination,items,checkpoint,**limits):
    rows=prepare_transfer_plan(items,**limits);state=transfer_checkpoint_validate(rows,checkpoint,**limits)
    return tuple(preflight_transfer(destination,{**v,'name':v['target']}) for v in rows if v['target'] in state['completed'])

def transfer_resume(source,destination,items,checkpoint,save,*,actor,authorize,**limits):
    from .orm_tools import sync_call
    rows=prepare_transfer_plan(items,**limits);state=transfer_checkpoint_validate(rows,checkpoint,**limits)
    if source is destination or actor is None or not callable(authorize) or not callable(save) or any(sync_call(authorize,actor,v['name'],v['target']) is not True for v in rows):raise PermissionError('Transfer denied')
    transfer_checkpoint_verify_completed(destination,rows,state,**limits)
    for row in transfer_checkpoint_pending(rows,state,**limits):
        preflight_transfer(source,row);transfer_new(source,destination,row);preflight_transfer(destination,{**row,'name':row['target']})
        state=transfer_checkpoint_ack(rows,state,row['target'],**limits);sync_call(save,state)
    return state

def transfer_checkpoint_merge(items,left,right,**limits):
    rows=prepare_transfer_plan(items,**limits);a,b=(transfer_checkpoint_validate(rows,v,**limits) for v in (left,right))
    return transfer_checkpoint(rows,tuple(dict.fromkeys((*a['completed'],*b['completed']))),**limits)

def transfer_require_complete(destination,items,checkpoint,**limits):
    rows=prepare_transfer_plan(items,**limits)
    if transfer_checkpoint_pending(rows,checkpoint,**limits):raise RuntimeError('Transfer incomplete')
    return transfer_checkpoint_verify_completed(destination,rows,checkpoint,**limits)
