"""Explicit bounded Meilisearch document deletion."""
from .scout import MeiliEngine,_key

def delete_documents(engine,principal,identities,authorize):
    if not isinstance(engine,MeiliEngine) or not callable(authorize):
        raise TypeError("Search engine and deletion policy required")
    if not isinstance(identities,(list,tuple)) or not 1<=len(identities)<=500:
        raise ValueError("Invalid deletion batch")
    keys=[_key(identity) for identity in identities]
    if len(set(keys))!=len(keys):raise ValueError("Duplicate document identity")
    if principal is None or any(authorize(principal,engine.index,key) is not True for key in keys):
        raise PermissionError("Index deletion denied")
    return engine._task(engine._call("POST",f"/indexes/{engine.index}/documents/delete-batch",json=keys))
