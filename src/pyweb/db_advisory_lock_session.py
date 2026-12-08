import hashlib
from sqlalchemy import text

def lock_key(namespace,key):
    if not isinstance(namespace,str) or not namespace or not isinstance(key,str) or not key: raise ValueError("Invalid lock identity")
    raw=namespace.encode()+b"\x00"+key.encode()
    return int.from_bytes(hashlib.sha256(raw).digest()[:8],"big",signed=True)

def try_transaction_lock(session,namespace,key):
    if session.get_bind().dialect.name!="postgresql": raise NotImplementedError("PostgreSQL required")
    return bool(session.execute(text("SELECT pg_try_advisory_xact_lock(:key)"),{"key":lock_key(namespace,key)}).scalar_one())
