"""Treat search hits as candidate IDs, never authoritative record permissions."""
from sqlalchemy import select,inspect
from .database import Model
from .scout import MeiliEngine
def search_models(db,engine,model,principal,term,*,scope,project,limit=20,offset=0):
    if not isinstance(engine,MeiliEngine) or not isinstance(model,type) or not issubclass(model,Model) or not callable(scope) or not callable(project):raise TypeError("Explicit model scope and projection required")
    if type(limit) is not int or not 1<=limit<=100 or type(offset) is not int or not 0<=offset<=10000:raise ValueError('Invalid search page')
    keys=inspect(model).primary_key
    if len(keys)!=1 or keys[0].type.python_type is not int:raise ValueError("Integer primary key required")
    pk=getattr(model,inspect(model).get_property_by_column(keys[0]).key)
    predicate=scope(principal)
    if predicate is None or type(predicate) is bool:raise PermissionError("Scope required")
    hits=engine.search(term,limit=limit,offset=offset)
    if not isinstance(hits,list) or len(hits)>limit:raise ValueError('Invalid search hit inventory')
    ids=[];seen=set()
    for hit in hits:
        if not isinstance(hit,dict):raise ValueError('Invalid search hit')
        raw=hit.get("id")
        if not isinstance(raw,str) or not raw.isascii() or not raw.isdecimal() or len(raw)>19 or not 1<=int(raw)<2**63:raise ValueError("Invalid search result identity")
        identity=int(raw)
        if str(identity)!=raw or identity in seen:raise ValueError("Duplicate or ambiguous search identity")
        seen.add(identity);ids.append(identity)
    if not ids:return []
    stmt=select(model).where(predicate,pk.in_(ids))
    if hasattr(model,"deleted_at"):stmt=stmt.where(model.deleted_at.is_(None))
    with db.transaction() as s:
        rows={getattr(r,pk.key):r for r in s.scalars(stmt)}
        return [project(rows[i]) for i in ids if i in rows]
