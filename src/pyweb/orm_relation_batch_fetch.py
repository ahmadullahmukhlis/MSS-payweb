from sqlalchemy import select,func
from collections.abc import Mapping
from itertools import islice

def _identity_rows(identities,maximum):
    if isinstance(identities,(str,bytes,Mapping)) or type(maximum) is not int or not 1<=maximum<=10000:raise ValueError('Invalid identities')
    try:rows=tuple(islice(iter(identities),maximum+1))
    except TypeError:raise ValueError('Invalid identities') from None
    if len(rows)>maximum or any(v is None for v in rows):raise ValueError('Identity budget exceeded')
    try:set(rows)
    except TypeError:raise ValueError('Unhashable identity') from None
    return rows
def fetch_related(connection,table,foreign_key,identities,*,batch_size=200,maximum=10000):
    if type(batch_size) is not int or not 1<=batch_size<=1000: raise ValueError("Invalid batch size")
    if foreign_key.table is not table:raise ValueError("Invalid foreign key")
    keys=relation_identities(identities,maximum=maximum)
    for start in range(0,len(keys),batch_size):
        result=connection.execute(select(table).where(foreign_key.in_(keys[start:start+batch_size])))
        try:
            yield from result.mappings()
        finally:
            result.close()

def relation_identities(identities,*,maximum=1000):
    return tuple(dict.fromkeys(_identity_rows(identities,maximum)))

def relation_projection(table,foreign_key,columns):
    if foreign_key.table is not table or not isinstance(columns,(list,tuple)) or not 1<=len(columns)<=128 or any(not isinstance(k,str) or k not in table.c for k in columns) or len(set(columns))!=len(columns) or foreign_key.key not in columns:raise ValueError("Invalid relationship projection")
    return tuple(table.c[k] for k in columns)

def relation_projected_rows(connection,table,foreign_key,identities,*,columns,batch_size=200,max_rows=10000,predicates=(),order_by=()):
    keys=relation_identities(identities);projection=relation_projection(table,foreign_key,columns)
    if type(batch_size) is not int or not 1<=batch_size<=1000 or type(max_rows) is not int or not 1<=max_rows<=100000:raise ValueError("Invalid row budget")
    total=0
    for start in range(0,len(keys),batch_size):
        stmt=select(*projection).where(foreign_key.in_(keys[start:start+batch_size]),*predicates).order_by(*order_by).limit(max_rows-total+1)
        result=connection.execute(stmt)
        try:
            for row in result.mappings():
                total+=1
                if total>max_rows:raise ValueError("Relationship row budget exceeded")
                yield dict(row)
        finally:result.close()

def relation_grouped_rows(connection,table,foreign_key,identities,**options):
    keys=relation_identities(identities);groups={k:[] for k in keys}
    for row in relation_projected_rows(connection,table,foreign_key,keys,**options):groups[row[foreign_key.key]].append(row)
    return {k:tuple(v) for k,v in groups.items()}

def relation_authorized_rows(connection,table,foreign_key,identities,*,actor,authorize,**options):
    from .orm_tools import sync_call
    keys=relation_identities(identities)
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,k) is not True for k in keys):raise PermissionError("Relationship access denied")
    return relation_grouped_rows(connection,table,foreign_key,keys,**options)

def relation_require_one(groups):
    if any(len(v)!=1 for v in groups.values()):raise LookupError("Expected one related row per identity")
    return {k:v[0] for k,v in groups.items()}

def relation_optional_one(groups):
    if any(len(v)>1 for v in groups.values()):raise LookupError("Expected at most one related row")
    return {k:v[0] if v else None for k,v in groups.items()}

def relation_counts(groups):
    return {k:len(v) for k,v in groups.items()}

def relation_transform_groups(groups,transform):
    from .orm_tools import sync_call
    if not callable(transform):raise TypeError("Expected transform")
    return {k:tuple(sync_call(transform,dict(row)) for row in rows) for k,rows in groups.items()}

def relation_require_coverage(groups):
    missing=tuple(k for k,v in groups.items() if not v)
    if missing:raise LookupError("Related rows missing")
    return groups


def related_identity_inventory(identities,*,maximum=1000):
    rows=_identity_rows(identities,maximum)
    if len(set(rows))!=len(rows):raise ValueError("Invalid identities")
    return rows

def related_projection_columns(table,foreign_key,fields):
    if not isinstance(fields,(tuple,list)) or not 1<=len(fields)<=100 or any(not isinstance(k,str) or k not in table.c for k in fields) or len(set(fields))!=len(fields) or foreign_key.key not in fields:raise ValueError("Invalid projection")
    if table.c[foreign_key.key] is not foreign_key:raise ValueError("Invalid foreign key")
    return tuple(table.c[k] for k in fields)

def related_projected_fetch(connection,table,foreign_key,identities,fields,*,batch_size=200,maximum=1000,max_rows=10000):
    keys=related_identity_inventory(identities,maximum=maximum)
    cols=related_projection_columns(table,foreign_key,fields)
    if type(batch_size) is not int or not 1<=batch_size<=1000 or type(max_rows) is not int or not 1<=max_rows<=100000:raise ValueError("Invalid bounds")
    output=[]
    for start in range(0,len(keys),batch_size):
        result=connection.execute(select(*cols).where(foreign_key.in_(keys[start:start+batch_size])).limit(max_rows-len(output)+1))
        try:output.extend(dict(v) for v in result.mappings())
        finally:result.close()
        if len(output)>max_rows:raise ValueError("Related row budget exceeded")
    return tuple(output)

def related_group_rows(rows,identities,foreign_key,*,maximum=1000,max_rows=100000):
    if type(max_rows) is not int or not 1<=max_rows<=100000:raise ValueError("Invalid row budget")
    result={k:[] for k in related_identity_inventory(identities,maximum=maximum)}
    for index,row in enumerate(rows):
        if index>=max_rows:raise ValueError("Related row budget exceeded")
        key=row[foreign_key]
        if key not in result:raise ValueError("Unexpected related identity")
        result[key].append(dict(row))
    return {k:tuple(v) for k,v in result.items()}

def related_projected_groups(connection,table,foreign_key,identities,fields,**options):
    keys=related_identity_inventory(identities,maximum=options.get("maximum",1000))
    return related_group_rows(related_projected_fetch(connection,table,foreign_key,keys,fields,**options),keys,foreign_key.key,maximum=options.get("maximum",1000),max_rows=options.get("max_rows",10000))

def related_group_counts(groups):
    return {k:len(v) for k,v in groups.items()}

def related_group_require_one(groups):
    if any(len(v)!=1 for v in groups.values()):raise ValueError("Related cardinality mismatch")
    return {k:v[0] for k,v in groups.items()}

def related_projected_authorized(connection,table,foreign_key,identities,fields,*,actor,authorize,**options):
    from .orm_tools import sync_call
    keys=related_identity_inventory(identities,maximum=options.get("maximum",1000))
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,k) is not True for k in keys):raise PermissionError("Relation denied")
    return related_projected_groups(connection,table,foreign_key,keys,fields,**options)

def related_group_report(groups):
    counts=related_group_counts(groups)
    return {"parents":len(groups),"rows":sum(counts.values()),"empty":tuple(k for k,v in counts.items() if not v)}

def related_group_require_budget(groups,maximum):
    if type(maximum) is not int or maximum<0 or any(len(v)>maximum for v in groups.values()):raise ValueError("Per-parent budget exceeded")
    return groups

def relation_top_per_parent(connection,table,foreign_key,identities,*,columns,order_fields,per_parent=5,batch_size=200,max_rows=10000,descending=True):
    """Bound each parent's loaded children in SQL; use the primary key to break ties."""
    keys=relation_identities(identities,maximum=10000)
    projection=relation_projection(table,foreign_key,columns)
    if type(per_parent) is not int or not 1<=per_parent<=1000 or type(batch_size) is not int or not 1<=batch_size<=500 or type(max_rows) is not int or not 1<=max_rows<=100000 or type(descending) is not bool:raise ValueError("Invalid relationship limits")
    if not isinstance(order_fields,(list,tuple)) or not 1<=len(order_fields)<=16 or any(not isinstance(k,str) or k not in table.c for k in order_fields) or len(set(order_fields))!=len(order_fields):raise ValueError("Invalid ordering")
    primary=tuple(table.primary_key.columns)
    if not primary:raise ValueError("Deterministic primary key required")
    order=tuple(table.c[k] for k in order_fields)
    order+=tuple(c for c in primary if c.key not in order_fields)
    ranking=tuple(c.desc() if descending else c.asc() for c in order)
    groups={k:[] for k in keys};total=0
    for start in range(0,len(keys),batch_size):
        source=select(*projection,func.row_number().over(partition_by=foreign_key,order_by=ranking).label("_pyweb_relation_rank")).where(foreign_key.in_(keys[start:start+batch_size])).subquery()
        stmt=select(*(source.c[c.key] for c in projection)).where(source.c._pyweb_relation_rank<=per_parent).order_by(source.c[foreign_key.key],source.c._pyweb_relation_rank).limit(max_rows-total+1)
        result=connection.execute(stmt)
        try:
            for row in result.mappings():
                total+=1
                if total>max_rows:raise ValueError("Relationship row budget exceeded")
                groups[row[foreign_key.key]].append(dict(row))
        finally:result.close()
    return {k:tuple(v) for k,v in groups.items()}
