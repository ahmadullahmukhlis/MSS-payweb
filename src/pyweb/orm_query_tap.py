def compose(query,*transforms,observe=None):
    from .database import Query
    if not isinstance(query,Query):raise TypeError("Expected query")
    if len(transforms)>100 or any(not callable(t) for t in transforms) or (observe is not None and not callable(observe)):raise TypeError("Invalid query transforms")
    from .orm_tools import sync_call
    for index,transform in enumerate(transforms):
        result=sync_call(transform,query)
        if not isinstance(result,Query) or result.model is not query.model or result.session is not query.session:raise ValueError("Transform changed query context")
        if observe is not None:sync_call(observe,index,result)
        query=result
    return query

from .orm_tools import sync_call,predicate

def predicate_registry(registry):
    if not isinstance(registry,dict) or not 1<=len(registry)<=100 or any(not isinstance(k,str) or not k.isidentifier() or len(k)>63 or not callable(v) for k,v in registry.items()):
        raise ValueError("Invalid predicate registry")
    return dict(registry)

def predicate_selection(registry,selection):
    registry=predicate_registry(registry)
    if not isinstance(selection,dict) or not 1<=len(selection)<=32 or not selection.keys()<=registry.keys():
        raise ValueError("Invalid predicate selection")
    return tuple((name,registry[name],value) for name,value in selection.items())

def query_predicates(query,registry,selection):
    from .database import Query
    if not isinstance(query,Query): raise TypeError("Expected query")
    return tuple(predicate(sync_call(fn,query.model,value)) for name,fn,value in predicate_selection(registry,selection))

def query_where_registry(query,registry,selection):
    return query.filter(*query_predicates(query,registry,selection))

def query_where_registry_any(query,registry,selection):
    from sqlalchemy import or_
    return query.filter(or_(*query_predicates(query,registry,selection)))

def query_where_registry_none(query,registry,selection):
    return query.filter(*(~v for v in query_predicates(query,registry,selection)))

def query_where_registry_authorized(query,registry,selection,*,actor,authorize):
    from copy import deepcopy
    from .database import Query
    if not isinstance(query,Query):raise TypeError("Expected query")
    rows=tuple((name,fn,deepcopy(value)) for name,fn,value in predicate_selection(registry,selection))
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,n) is not True for n,fn,v in rows):
        raise PermissionError("Filter denied")
    return query.filter(*(predicate(sync_call(fn,query.model,value)) for name,fn,value in rows))

def query_where_registry_optional(query,registry,selection):
    predicate_registry(registry)
    if not isinstance(selection,dict): raise ValueError("Invalid selection")
    return query_where_registry(query,registry,selection) if selection else query

def query_registry_compose(query,registry,groups):
    if not isinstance(groups,(tuple,list)) or not 1<=len(groups)<=32:
        raise ValueError("Invalid predicate groups")
    expressions=[]
    from sqlalchemy import and_,or_
    for group in groups:
        if not isinstance(group,(tuple,list)) or len(group)!=2 or group[0] not in ("all","any","none"):
            raise ValueError("Invalid group")
        op,selection=group
        rows=query_predicates(query,registry,selection)
        expressions.append(and_(*rows) if op=="all" else or_(*rows) if op=="any" else and_(*(~v for v in rows)))
    return query.filter(*expressions)

def query_registry_report(query,registry,selection):
    rows=predicate_selection(registry,selection)
    scoped=query_where_registry(query,registry,selection)
    return {"filters":tuple(n for n,fn,v in rows),"count":scoped.count()}
