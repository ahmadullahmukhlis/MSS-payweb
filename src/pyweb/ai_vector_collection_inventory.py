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
