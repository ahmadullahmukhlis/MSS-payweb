import hashlib
import json
from sqlalchemy import String,Text
from sqlalchemy.orm import Mapped,mapped_column
from .database import Model

class IdempotencyRecord(Model):
    __tablename__="pyweb_idempotency_records"
    key:Mapped[str]=mapped_column(String(64),primary_key=True)
    fingerprint:Mapped[str]=mapped_column(String(64))
    response:Mapped[str|None]=mapped_column(Text,nullable=True)

def execute(session,principal,key,fingerprint,operation):
    if not all(isinstance(x,str) and x and len(x)<=512 for x in (principal,key,fingerprint)) or len(fingerprint)!=64:raise ValueError("Invalid idempotency identity")
    identity=hashlib.sha256(json.dumps([principal,key],separators=(",",":")).encode()).hexdigest()
    row=session.get(IdempotencyRecord,identity)
    if row is not None:
        if row.fingerprint!=fingerprint:raise ValueError("Idempotency key reused")
        if row.response is None:raise RuntimeError("Incomplete operation")
        return json.loads(row.response),True
    row=IdempotencyRecord(key=identity,fingerprint=fingerprint)
    session.add(row)
    session.flush()
    result=operation(session)
    row.response=json.dumps(result,allow_nan=False)
    session.flush()
    return json.loads(row.response),False

def record_identity(principal,key):
    from .http_idempotency_fingerprint import validate_key
    if not isinstance(principal,str) or not 1<=len(principal)<=512:raise ValueError("Invalid principal")
    return hashlib.sha256(json.dumps([principal,validate_key(key)],separators=(",",":")).encode()).hexdigest()

def record_encode(value,*,maximum=1048576):
    if type(maximum) is not int or not 1<=maximum<=16777216:raise ValueError("Invalid response budget")
    raw=json.dumps(value,allow_nan=False,separators=(",",":"),ensure_ascii=False)
    if len(raw.encode())>maximum:raise ValueError("Response exceeds budget")
    return raw

def record_decode(raw,*,maximum=1048576):
    if not isinstance(raw,str) or len(raw.encode())>maximum:raise ValueError("Invalid stored response")
    value=json.loads(raw);record_encode(value,maximum=maximum);return value

def record_replay(row,fingerprint,*,maximum=1048576):
    from .http_idempotency_fingerprint import matches_fingerprint
    if not matches_fingerprint(row.fingerprint,fingerprint):raise ValueError("Idempotency key reused")
    if row.response is None:raise RuntimeError("Incomplete operation")
    return record_decode(row.response,maximum=maximum),True

def record_status(session,principal,key):
    row=session.get(IdempotencyRecord,record_identity(principal,key))
    return "missing" if row is None else "pending" if row.response is None else "complete"

def record_reserve(session,principal,key,fingerprint):
    from sqlalchemy.exc import IntegrityError
    from .http_idempotency_fingerprint import validate_digest
    identity=record_identity(principal,key);validate_digest(fingerprint)
    if not session.in_transaction():raise RuntimeError("Transaction required")
    row=session.get(IdempotencyRecord,identity)
    if row is not None:return row,False
    try:
        with session.begin_nested():
            row=IdempotencyRecord(key=identity,fingerprint=fingerprint)
            session.add(row);session.flush()
        return row,True
    except IntegrityError:
        row=session.get(IdempotencyRecord,identity)
        if row is None:raise
        return row,False

def record_complete(session,row,result,*,maximum=1048576):
    if row.response is not None:raise RuntimeError("Already complete")
    row.response=record_encode(result,maximum=maximum);session.flush()
    return record_decode(row.response,maximum=maximum)

def execute_atomic(session,principal,key,fingerprint,operation,*,maximum=1048576):
    if not callable(operation) or not session.in_transaction():raise ValueError("Transaction and operation required")
    with session.begin_nested():
        row,created=record_reserve(session,principal,key,fingerprint)
        if not created:return record_replay(row,fingerprint,maximum=maximum)
        return record_complete(session,row,operation(session),maximum=maximum),False

def execute_authorized_atomic(session,principal,key,fingerprint,operation,*,actor,authorize,maximum=1048576):
    if actor is None or not callable(authorize) or authorize(actor,principal) is not True:raise PermissionError("Operation denied")
    return execute_atomic(session,principal,key,fingerprint,operation,maximum=maximum)

def record_lookup_replay(session,principal,key,fingerprint,*,maximum=1048576):
    row=session.get(IdempotencyRecord,record_identity(principal,key))
    return None if row is None else record_replay(row,fingerprint,maximum=maximum)

def record_batch_inventory(entries,*,maximum=100):
    from itertools import islice
    from .http_idempotency_fingerprint import validate_digest
    if type(maximum) is not int or not 1<=maximum<=500:raise ValueError('Invalid batch budget')
    rows=tuple(islice(entries,maximum+1))
    if len(rows)>maximum:raise ValueError('Batch budget exceeded')
    seen=set()
    for principal,key,fingerprint in rows:
        identity=record_identity(principal,key);validate_digest(fingerprint)
        if identity in seen:raise ValueError('Repeated idempotency identity')
        seen.add(identity)
    return rows

def record_inspect(session,principal,key,fingerprint):
    from .http_idempotency_fingerprint import matches_fingerprint,validate_digest
    validate_digest(fingerprint);row=session.get(IdempotencyRecord,record_identity(principal,key))
    if row is None:return 'missing'
    if not matches_fingerprint(row.fingerprint,fingerprint):return 'conflict'
    return 'pending' if row.response is None else 'complete'

def record_batch_status(session,entries,*,maximum=100):
    return {record_identity(p,k):record_inspect(session,p,k,f) for p,k,f in record_batch_inventory(entries,maximum=maximum)}

def record_batch_preflight(session,entries,*,maximum=100):
    rows=record_batch_inventory(entries,maximum=maximum);states=record_batch_status(session,rows,maximum=maximum)
    if any(v in ('conflict','pending') for v in states.values()):raise ValueError('Idempotency batch unavailable')
    return rows

def record_clean_transaction(session):
    if not session.in_transaction() or not session.is_active or session.new or session.dirty or session.deleted:raise RuntimeError('Active clean transaction required')
    connection=session.connection()
    if connection.dialect.name=='sqlite' and not connection.connection.driver_connection.in_transaction:connection.exec_driver_sql('BEGIN')
    return session

def execute_batch_atomic(session,entries,operation,*,maximum=100,max_response=1048576,max_total=16777216):
    from .orm_tools import sync_call
    if not callable(operation) or type(max_total) is not int or not 1<=max_total<=16777216:raise ValueError('Invalid execution policy')
    record_clean_transaction(session);rows=record_batch_preflight(session,entries,maximum=maximum);results=[];total=0
    with session.begin_nested():
        for p,k,f in rows:
            result,replayed=execute_atomic(session,p,k,f,lambda s:sync_call(operation,s,p,k),maximum=max_response)
            total+=len(record_encode(result,maximum=max_response).encode())
            if total>max_total:raise ValueError('Batch response budget exceeded')
            results.append({'key':k,'principal':p,'result':result,'replayed':replayed})
    return tuple(results)

def execute_batch_authorized(session,entries,operation,*,actor,authorize,maximum=100,**limits):
    from .orm_tools import sync_call
    rows=record_batch_inventory(entries,maximum=maximum)
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,p,k) is not True for p,k,f in rows):raise PermissionError('Operation denied')
    return execute_batch_atomic(session,rows,operation,maximum=maximum,**limits)

def record_batch_replay(session,entries,*,maximum=100,max_response=1048576):
    rows=record_batch_inventory(entries,maximum=maximum);result=[]
    for p,k,f in rows:
        value=record_lookup_replay(session,p,k,f,maximum=max_response)
        if value is None:raise LookupError('Idempotency record unavailable')
        result.append(value[0])
    return tuple(result)

def record_batch_summary(results):
    return {'total':len(results),'replayed':sum(r['replayed'] for r in results),'executed':sum(not r['replayed'] for r in results)}

def record_batch_require_replayed(results):
    if any(r['replayed'] is not True for r in results):raise RuntimeError('Not all operations were replayed')
    return tuple(r['result'] for r in results)
