"""Atomic, tenant-scoped optimistic document batches for PyMongo deployments.

Requires a MongoDB replica set or sharded cluster with transaction support.
Authorization is evaluated before entering the retryable transaction callback.
No fallback to nontransactional writes is permitted.
"""
from dataclasses import dataclass
from itertools import islice
import json
from .mongo_store import Documents,_key,_fields
from .orm_tools import sync_call


@dataclass(frozen=True)
class Mutation:
    identity:str
    version:int
    operation:str
    values:dict|None=None


class MutationConflict(RuntimeError):
    def __init__(self,identity):
        self.identity=identity
        super().__init__("Document version conflict")


def mutate_documents(store,mutations,*,actor,authorize,maximum=100,max_bytes=1048576,
                     max_commit_time_ms=10000):
    """Return committed versions only; any conflict aborts the entire batch."""
    if not isinstance(store,Documents) or not callable(authorize) or actor is None:
        raise PermissionError("Explicit document mutation policy required")
    if (type(maximum) is not int or not 1<=maximum<=100
            or type(max_bytes) is not int or not 1<=max_bytes<=1048576
            or type(max_commit_time_ms) is not int or not 1<=max_commit_time_ms<=120000):
        raise ValueError("Invalid mutation budget")
    rows=tuple(islice(mutations,maximum+1))
    if not 1<=len(rows)<=maximum:
        raise ValueError("Invalid mutation batch")
    prepared=[]
    seen=set()
    total=0
    for row in rows:
        if not isinstance(row,Mutation):
            raise ValueError("Invalid mutation")
        identity=_key(row.identity)
        if identity in seen or type(row.version) is not int or not 0<=row.version<2**53-1:
            raise ValueError("Invalid or duplicate document version")
        if row.operation not in ("update","replace","delete"):
            raise ValueError("Unsupported mutation")
        if row.operation=="delete":
            if row.values is not None:raise ValueError("Delete has no values")
            values=None
        else:
            values=_fields(row.values,store.fields)
        total+=len(json.dumps([identity,row.version,row.operation,values],allow_nan=False).encode())
        if total>max_bytes:
            raise ValueError("Mutation batch exceeds byte budget")
        seen.add(identity)
        prepared.append((identity,row.version,row.operation,values))
    for identity,version,operation,values in prepared:
        if sync_call(authorize,actor,store.tenant,identity,operation,
                     tuple(sorted(values or {}))) is not True:
            raise PermissionError("Document mutation denied")
    collection=store.collection
    client=collection.database.client
    # Capture all predicates and documents before the retryable callback.
    plans=[(identity,version,operation,{**store._scope(identity),"version":version},values)
           for identity,version,operation,values in prepared]
    def execute(session):
        committed=[]
        for identity,version,operation,predicate,values in plans:
            if operation=="delete":
                result=collection.delete_one(predicate,session=session)
                count=result.deleted_count
            elif operation=="replace":
                result=collection.replace_one(predicate,{**predicate,"version":version+1,**values},
                                              session=session)
                count=result.matched_count
            else:
                result=collection.update_one(predicate,{"$set":values,"$inc":{"version":1}},session=session)
                count=result.matched_count
            if count!=1:
                raise MutationConflict(identity)
            committed.append({"id":identity,"version":None if operation=="delete" else version+1,
                              "operation":operation})
        return tuple(committed)
    with client.start_session() as session:
        return session.with_transaction(execute,max_commit_time_ms=max_commit_time_ms)
