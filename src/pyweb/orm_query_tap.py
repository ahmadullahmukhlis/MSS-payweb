def compose(query,*transforms,observe=None):
    from .database import Query
    if not isinstance(query,Query):raise TypeError("Expected query")
    if len(transforms)>100 or any(not callable(t) for t in transforms) or (observe is not None and not callable(observe)):raise TypeError("Invalid query transforms")
    from .orm_tools import sync_call
    from inspect import iscoroutinefunction
    if any(iscoroutinefunction(fn) for fn in transforms) or iscoroutinefunction(observe):raise TypeError("Expected synchronous callbacks")
    if not transforms:return query
    model,session=query.model,query.session
    for index,transform in enumerate(transforms):
        result=sync_call(transform,query)
        if not isinstance(result,Query) or result.model is not model or result.session is not session:raise ValueError("Transform changed query context")
        if observe is not None:sync_call(observe,index,result)
        if result.model is not model or result.session is not session:raise ValueError("Observer changed query context")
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
    from copy import deepcopy
    return tuple((name,registry[name],deepcopy(value)) for name,value in selection.items())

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
    from .database import Query
    if not isinstance(query,Query):raise TypeError("Expected query")
    rows=predicate_selection(registry,selection)
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,n) is not True for n,fn,v in rows):
        raise PermissionError("Filter denied")
    return query.filter(*(predicate(sync_call(fn,query.model,value)) for name,fn,value in rows))

def query_where_registry_optional(query,registry,selection):
    from .database import Query
    if not isinstance(query,Query):raise TypeError("Expected query")
    predicate_registry(registry)
    if not isinstance(selection,dict): raise ValueError("Invalid selection")
    return query_where_registry(query,registry,selection) if selection else query

def _group_inventory(registry,groups):
    registry=predicate_registry(registry)
    if not isinstance(groups,(tuple,list)) or not 1<=len(groups)<=32:
        raise ValueError("Invalid predicate groups")
    prepared=[]
    for group in groups:
        if not isinstance(group,(tuple,list)) or len(group)!=2 or group[0] not in ("all","any","none"):
            raise ValueError("Invalid group")
        op,selection=group
        prepared.append((op,predicate_selection(registry,selection)))
    if sum(len(rows) for _,rows in prepared)>100:raise ValueError("Predicate budget exceeded")
    return tuple(prepared)

def _apply_groups(query,groups):
    from sqlalchemy import and_,or_
    expressions=[]
    for op,selection in groups:
        rows=tuple(predicate(sync_call(fn,query.model,value)) for _,fn,value in selection)
        expressions.append(and_(*rows) if op=="all" else or_(*rows) if op=="any" else and_(*(~v for v in rows)))
    return query.filter(*expressions)

def query_registry_compose(query,registry,groups):
    from .database import Query
    if not isinstance(query,Query):raise TypeError("Expected query")
    return _apply_groups(query,_group_inventory(registry,groups))

def query_registry_compose_authorized(query,registry,groups,*,actor,authorize):
    from .database import Query
    if not isinstance(query,Query):raise TypeError("Expected query")
    prepared=_group_inventory(registry,groups)
    names=tuple(dict.fromkeys(name for _,rows in prepared for name,_,_ in rows))
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,name) is not True for name in names):
        raise PermissionError("Filter denied")
    return _apply_groups(query,prepared)

def query_registry_report(query,registry,selection):
    rows=predicate_selection(registry,selection)
    scoped=query_where_registry(query,registry,selection)
    return {"filters":tuple(n for n,fn,v in rows),"count":scoped.count()}
