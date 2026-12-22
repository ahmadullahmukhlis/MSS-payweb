from sqlalchemy import select
def fetch_related(connection,table,foreign_key,identities,*,batch_size=200):
    if type(batch_size) is not int or not 1<=batch_size<=1000: raise ValueError("Invalid batch size")
    keys=tuple(dict.fromkeys(identities))
    if None in keys: raise ValueError("Null identity")
    for start in range(0,len(keys),batch_size):
        result=connection.execute(select(table).where(foreign_key.in_(keys[start:start+batch_size])))
        try:
            yield from result.mappings()
        finally:
            result.close()

def related_identity_inventory(identities,*,maximum=1000):
    from itertools import islice
    if isinstance(identities,(str,bytes)) or type(maximum) is not int or not 1<=maximum<=10000:raise ValueError("Invalid identity inventory")
    rows=tuple(islice(identities,maximum+1))
    if len(rows)>maximum or None in rows or len(set(rows))!=len(rows):raise ValueError("Invalid identities")
    return rows

def related_projection_columns(table,foreign_key,fields):
    if not isinstance(fields,(tuple,list)) or not 1<=len(fields)<=100 or len(set(fields))!=len(fields) or not set(fields)<=set(table.c.keys()) or foreign_key.key not in fields:raise ValueError("Invalid projection")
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

def related_group_rows(rows,identities,foreign_key):
    result={k:[] for k in related_identity_inventory(identities)}
    for row in rows:
        key=row[foreign_key]
        if key not in result:raise ValueError("Unexpected related identity")
        result[key].append(dict(row))
    return {k:tuple(v) for k,v in result.items()}

def related_projected_groups(connection,table,foreign_key,identities,fields,**options):
    keys=related_identity_inventory(identities,maximum=options.get("maximum",1000))
    return related_group_rows(related_projected_fetch(connection,table,foreign_key,keys,fields,**options),keys,foreign_key.key)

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
