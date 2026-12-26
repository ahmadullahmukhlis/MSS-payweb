from itertools import islice
def exists_expression(query,*,negate=False,correlate=None):
    if type(negate) is not bool:raise ValueError("Invalid existence policy")
    stmt=query._select()
    if stmt._limit_clause is None and stmt._offset_clause is None:stmt=stmt.order_by(None)
    if correlate is not None:
        if isinstance(correlate,(str,bytes)):raise ValueError("Invalid correlation inventory")
        items=tuple(islice(correlate,33))
        if len(items)>32:raise ValueError("Too many correlation targets")
        stmt=stmt.correlate(*items) if items else stmt.correlate(None)
    result=stmt.exists()
    return ~result if negate else result

def existence_clause(query,*,negate=False,correlate=None):
    return exists_expression(query,negate=negate,correlate=correlate)

def existence_filter(statement,query,**options):
    return statement.where(existence_clause(query,**options))

def existence_any(statement,queries):
    from sqlalchemy import or_
    if not isinstance(queries,(list,tuple)) or not 1<=len(queries)<=20:raise ValueError("Invalid queries")
    return statement.where(or_(*(exists_expression(q) for q in queries)))

def existence_all(statement,queries):
    if not isinstance(queries,(list,tuple)) or not 1<=len(queries)<=20:raise ValueError("Invalid queries")
    return statement.where(*(exists_expression(q) for q in queries))

def existence_none(statement,queries):
    if not isinstance(queries,(list,tuple)) or not 1<=len(queries)<=20:raise ValueError("Invalid queries")
    return statement.where(*(exists_expression(q,negate=True) for q in queries))

def existence_registry(queries):
    if not isinstance(queries,dict) or not 1<=len(queries)<=100 or any(not isinstance(k,str) or not k or not callable(getattr(v,"_select",None)) for k,v in queries.items()):raise ValueError("Invalid registry")
    return dict(queries)

def existence_named(statement,queries,selection):
    rows=existence_registry(queries)
    if not isinstance(selection,dict) or not 1<=len(selection)<=20 or not selection.keys()<=rows.keys() or any(type(v) is not bool for v in selection.values()):raise ValueError("Invalid selection")
    return statement.where(*(exists_expression(rows[k],negate=not v) for k,v in selection.items()))

def existence_authorized(statement,queries,selection,*,actor,authorize):
    from .orm_tools import sync_call
    rows=existence_registry(queries)
    if not isinstance(selection,dict) or not 1<=len(selection)<=20 or not selection.keys()<=rows.keys() or any(type(v) is not bool for v in selection.values()):raise ValueError("Invalid selection")
    selection=dict(selection)
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,k) is not True for k in selection):raise PermissionError("Relation denied")
    return existence_named(statement,rows,selection)

def existence_projection(statement,queries):
    rows=existence_registry(queries)
    return statement.add_columns(*(exists_expression(q).label(k) for k,q in rows.items()))

def existence_scalar(session,query):
    from sqlalchemy import select
    return bool(session.scalar(select(exists_expression(query))))
