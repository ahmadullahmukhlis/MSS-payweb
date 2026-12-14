"""Tenant-scoped numeric increments with optimistic version checks."""
import math
from .mongo_store import Documents

def increment(store,identity,version,changes,*,allowed):
    if not isinstance(store,Documents):raise TypeError("Documents required")
    if type(version) is not int or not 0<=version<2**53-1:raise ValueError("Invalid version")
    if not isinstance(allowed,(set,frozenset)) or not allowed<=store.fields:
        raise ValueError("Explicit increment field allowlist required")
    if not isinstance(changes,dict) or not 1<=len(changes)<=16 or not set(changes)<=allowed:
        raise ValueError("Invalid increment fields")
    for value in changes.values():
        if type(value) not in (int,float) or not -10**12<=value<=10**12 or not math.isfinite(value):
            raise ValueError("Invalid increment")
    # Match only existing numeric fields; do not silently create missing values.
    predicate={**store._scope(identity),"version":version,
               **{field:{"$type":"number"} for field in changes}}
    update={"$inc":{**changes,"version":1}}
    return store.collection.update_one(predicate,update).matched_count==1
