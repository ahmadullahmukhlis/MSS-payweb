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
