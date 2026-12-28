from sqlalchemy import select,func,case
from collections.abc import Mapping
from itertools import islice

def latest_related_rows(table,foreign_key,order_column,tie_breaker,*,predicate=None):
    if foreign_key not in table.c or order_column not in table.c or tie_breaker not in table.c or "_relation_rank" in table.c:
        raise ValueError("Invalid relationship columns")
    rank=func.row_number().over(partition_by=table.c[foreign_key],order_by=(table.c[order_column].desc(),table.c[tie_breaker].desc())).label("_relation_rank")
    query=select(*table.c,rank)
    if predicate is not None: query=query.where(predicate)
    source=query.subquery()
    return select(*(source.c[column.key] for column in table.c)).where(source.c._relation_rank==1)

def related_rank_policy(table,foreign_key,order_column,tie_breaker,fields,*,descending=True):
    if type(descending) is not bool or not isinstance(fields,(list,tuple)) or not fields or len(fields)>100 or any(not isinstance(k,str) for k in fields) or len(set(fields))!=len(fields) or "_relation_rank" in table.c:raise ValueError("Invalid projection")
    if any(not isinstance(k,str) or k not in table.c for k in (*fields,foreign_key,order_column,tie_breaker)) or foreign_key not in fields or tie_breaker==foreign_key:raise ValueError("Invalid relationship fields")
    return tuple(fields),descending

def related_rank_statement(table,foreign_key,order_column,tie_breaker,*,fields,descending=True,predicates=()):
    fields,descending=related_rank_policy(table,foreign_key,order_column,tie_breaker,fields,descending=descending)
    cols=tuple(dict.fromkeys((*fields,order_column,tie_breaker)))
    # Append mapped primary-key columns so tied timestamps are deterministic.
    keys=tuple(dict.fromkeys((order_column,tie_breaker,*(c.key for c in table.primary_key.columns))))
    ordering=tuple(expr for k in keys for expr in (case((table.c[k].is_(None),1),else_=0),table.c[k].desc() if descending else table.c[k].asc()))
    rank=func.row_number().over(partition_by=table.c[foreign_key],order_by=ordering).label("_relation_rank")
    base=select(*(table.c[k] for k in cols),rank).where(*predicates).subquery()
    return select(*(base.c[k] for k in fields),base.c._relation_rank)

def related_top_statement(table,foreign_key,order_column,tie_breaker,*,fields,n=1,descending=True,predicates=()):
    if type(n) is not int or not 1<=n<=100:raise ValueError("Invalid relationship limit")
    base=related_rank_statement(table,foreign_key,order_column,tie_breaker,fields=fields,descending=descending,predicates=predicates).subquery()
    return select(*(base.c[k] for k in fields)).where(base.c._relation_rank<=n).order_by(base.c[foreign_key],base.c._relation_rank)

def related_parent_ids(values,*,maximum=500):
    if isinstance(values,(str,bytes,Mapping)) or type(maximum) is not int or not 1<=maximum<=1000:raise ValueError("Invalid selection")
    try:
        ids=tuple(islice(iter(values),maximum+1))
        if len(ids)>maximum or any(v is None for v in ids):raise ValueError("Invalid parent inventory")
        return tuple(dict.fromkeys(ids))
    except TypeError:raise ValueError("Invalid parent inventory") from None

def related_top_rows(connection,table,foreign_key,order_column,tie_breaker,parents,*,fields,n=1,descending=True,predicates=(),max_rows=10000):
    parents=related_parent_ids(parents)
    if type(max_rows) is not int or not 1<=max_rows<=100000:raise ValueError("Invalid row budget")
    statement=related_top_statement(table,foreign_key,order_column,tie_breaker,fields=fields,n=n,descending=descending,predicates=(*predicates,table.c[foreign_key].in_(parents))).limit(max_rows+1)
    result=connection.execute(statement).mappings()
    try:rows=result.all()
    finally:result.close()
    if len(rows)>max_rows:raise ValueError("Relationship budget exceeded")
    return [dict(v) for v in rows]

def related_top_groups(connection,table,foreign_key,order_column,tie_breaker,parents,**options):
    parents=related_parent_ids(parents);groups={k:[] for k in parents}
    for row in related_top_rows(connection,table,foreign_key,order_column,tie_breaker,parents,**options):groups[row[foreign_key]].append(row)
    return {k:tuple(v) for k,v in groups.items()}

def related_latest_map(connection,table,foreign_key,order_column,tie_breaker,parents,**options):
    return {k:v[0] if v else None for k,v in related_top_groups(connection,table,foreign_key,order_column,tie_breaker,parents,n=1,descending=True,**options).items()}

def related_earliest_map(connection,table,foreign_key,order_column,tie_breaker,parents,**options):
    return {k:v[0] if v else None for k,v in related_top_groups(connection,table,foreign_key,order_column,tie_breaker,parents,n=1,descending=False,**options).items()}

def related_authorized_groups(connection,table,foreign_key,order_column,tie_breaker,parents,*,actor,authorize,**options):
    from .orm_tools import sync_call
    parents=related_parent_ids(parents)
    options=dict(options)
    if "fields" in options:options["fields"]=related_rank_policy(table,foreign_key,order_column,tie_breaker,options["fields"],descending=options.get("descending",True))[0]
    if "predicates" in options:options["predicates"]=tuple(options["predicates"])
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,k) is not True for k in parents):raise PermissionError("Relationship access denied")
    return related_top_groups(connection,table,foreign_key,order_column,tie_breaker,parents,**options)

def related_missing_parents(groups):
    return tuple(k for k,v in groups.items() if not v)


async def related_async_authorized_groups(connection,table,foreign_key,order_column,tie_breaker,parents,*,actor,authorize,**options):
    """Authorize all parent IDs before reading bounded related rows."""
    from sqlalchemy.ext.asyncio import AsyncConnection
    from inspect import isawaitable
    if not isinstance(connection,AsyncConnection):raise TypeError("Expected AsyncConnection")
    parents=related_parent_ids(parents)
    options=dict(options)
    if "fields" in options:options["fields"]=related_rank_policy(table,foreign_key,order_column,tie_breaker,options["fields"],descending=options.get("descending",True))[0]
    if "predicates" in options:options["predicates"]=tuple(options["predicates"])
    if actor is None or not callable(authorize):raise PermissionError("Relationship access denied")
    for key in parents:
        decision=authorize(actor,key)
        if isawaitable(decision):decision=await decision
        if decision is not True:raise PermissionError("Relationship access denied")
    return await connection.run_sync(lambda sync:related_top_groups(sync,table,foreign_key,order_column,tie_breaker,parents,**options))


async def related_async_latest_map(connection,table,foreign_key,order_column,tie_breaker,parents,*,actor,authorize,**options):
    groups=await related_async_authorized_groups(connection,table,foreign_key,order_column,tie_breaker,parents,actor=actor,authorize=authorize,n=1,descending=True,**options)
    return {key:rows[0] if rows else None for key,rows in groups.items()}
