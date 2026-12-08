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
