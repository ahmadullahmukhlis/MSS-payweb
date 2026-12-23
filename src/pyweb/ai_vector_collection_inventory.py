from sqlalchemy import select,func
from .agents import VectorRecord
def collection_inventory(db,*,allowed,limit=100):
    names=tuple(dict.fromkeys(allowed))
    if type(limit) is not int or not 1<=limit<=1000 or len(names)>limit or any(not isinstance(n,str) or not 1<=len(n)<=120 for n in names):raise ValueError("Invalid collection scope")
    if not names:return {}
    result=dict.fromkeys(names,0)
    with db.transaction() as s:
        for name,count in s.execute(select(VectorRecord.collection,func.count()).where(VectorRecord.collection.in_(names)).group_by(VectorRecord.collection)):
            result[name]=count
    return result

def validate_inventory(counts):
    if not isinstance(counts,dict) or len(counts)>1000 or any(not isinstance(n,str) or not 1<=len(n)<=120 or type(c) is not int or c<0 for n,c in counts.items()):raise ValueError("Invalid inventory")
    return counts

def inventory_total(counts):
    return sum(validate_inventory(counts).values())

def empty_collections(counts):
    return tuple(sorted(n for n,c in validate_inventory(counts).items() if c==0))

def populated_collections(counts):
    return tuple(sorted(n for n,c in validate_inventory(counts).items() if c>0))

def inventory_summary(counts):
    return {"collections":len(validate_inventory(counts)),"records":inventory_total(counts),"empty":len(empty_collections(counts))}

def largest_collections(counts,limit=10):
    if type(limit) is not int or not 1<=limit<=1000:raise ValueError("Invalid limit")
    return tuple(sorted(validate_inventory(counts).items(),key=lambda row:(-row[1],row[0]))[:limit])

def filter_inventory(counts,*,minimum=0,maximum=None):
    if type(minimum) is not int or minimum<0 or (maximum is not None and (type(maximum) is not int or maximum<minimum)):raise ValueError("Invalid inventory bounds")
    return {n:c for n,c in validate_inventory(counts).items() if c>=minimum and (maximum is None or c<=maximum)}

def inventory_changes(previous,current):
    validate_inventory(previous);validate_inventory(current)
    if previous.keys()!=current.keys():raise ValueError("Inventory scopes must match")
    return {n:current[n]-previous[n] for n in sorted(previous)}

def inventory_report(db,*,allowed,limit=100):
    counts=collection_inventory(db,allowed=allowed,limit=limit)
    return {"counts":counts,"summary":inventory_summary(counts),"largest":largest_collections(counts)}

def require_inventory_limit(counts,maximum):
    if type(maximum) is not int or maximum<0:raise ValueError("Invalid limit")
    if inventory_total(counts)>maximum:raise ValueError("Record capacity exceeded")
    return counts

def collection_scope(names,*,maximum=1000):
    from itertools import islice
    if isinstance(names,(str,bytes)) or type(maximum) is not int or not 1<=maximum<=1000:raise ValueError('Invalid scope')
    rows=tuple(islice(names,maximum+1))
    if len(rows)>maximum or any(not isinstance(n,str) or not 1<=len(n)<=120 for n in rows) or len(set(rows))!=len(rows):raise ValueError('Invalid scope')
    return rows

def authorized_collection_scope(names,*,actor,authorize):
    from .orm_tools import sync_call
    rows=collection_scope(names)
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,n) is not True for n in rows):raise PermissionError('Collection inventory denied')
    return rows

def authorized_collection_inventory(db,names,*,actor,authorize):
    rows=authorized_collection_scope(names,actor=actor,authorize=authorize)
    return collection_inventory(db,allowed=rows,limit=1000)

def collection_limits(counts,limits):
    rows=validate_inventory(counts)
    if not isinstance(limits,dict) or limits.keys()!=rows.keys() or any(type(v) is not int or v<0 for v in limits.values()):raise ValueError('Invalid collection limits')
    return dict(limits)

def collection_headroom(counts,limits):
    caps=collection_limits(counts,limits)
    return {k:max(0,caps[k]-counts[k]) for k in caps}

def collection_over_capacity(counts,limits):
    caps=collection_limits(counts,limits)
    return {k:counts[k]-caps[k] for k in caps if counts[k]>caps[k]}

def collection_require_capacity(counts,limits):
    if collection_over_capacity(counts,limits):raise ValueError('Collection quota exceeded')
    return counts

def collection_projected_counts(counts,additions):
    rows=validate_inventory(counts)
    if not isinstance(additions,dict) or not additions.keys()<=rows.keys() or any(type(v) is not int or v<0 for v in additions.values()):raise ValueError('Invalid additions')
    return {k:v+additions.get(k,0) for k,v in rows.items()}

def collection_admit_additions(counts,limits,additions):
    return collection_require_capacity(collection_projected_counts(counts,additions),limits)

def collection_capacity_report(counts,limits):
    caps=collection_limits(counts,limits)
    return {'counts':dict(counts),'limits':caps,'headroom':collection_headroom(counts,caps),'over_capacity':collection_over_capacity(counts,caps),'total':inventory_total(counts)}
