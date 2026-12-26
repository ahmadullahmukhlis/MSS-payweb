from collections.abc import Mapping
def group_related(rows, parent_keys, *, foreign_key, maximum=100000, max_parents=10000):
    if not isinstance(foreign_key,str) or not foreign_key or type(maximum) is not int or maximum<1: raise ValueError("Invalid loader options")
    from itertools import islice
    from copy import deepcopy
    if isinstance(parent_keys,(str,bytes)) or type(max_parents) is not int or not 1<=max_parents<=100000:raise ValueError("Invalid parent inventory")
    keys=tuple(islice(parent_keys,max_parents+1))
    if len(keys)>max_parents or any(key is None for key in keys):raise ValueError("Invalid parent inventory")
    groups={key:[] for key in keys}
    for i,row in enumerate(rows):
        if i>=maximum: raise ValueError("Row limit exceeded")
        if not isinstance(row,Mapping) or foreign_key not in row: raise ValueError("Missing relationship key")
        key=row[foreign_key]
        if key in groups: groups[key].append(deepcopy(dict(row)))
    return {key:tuple(items) for key,items in groups.items()}

def related_counts(rows,parent_keys,*,foreign_key,maximum=100000):
    return {k:len(v) for k,v in group_related(rows,parent_keys,foreign_key=foreign_key,maximum=maximum).items()}

def related_one(rows,parent_keys,*,foreign_key,maximum=100000):
    groups=group_related(rows,parent_keys,foreign_key=foreign_key,maximum=maximum)
    if any(len(v)>1 for v in groups.values()): raise ValueError("Relationship cardinality exceeded")
    return {k:v[0] if v else None for k,v in groups.items()}

def related_required(rows,parent_keys,*,foreign_key,maximum=100000):
    groups=group_related(rows,parent_keys,foreign_key=foreign_key,maximum=maximum)
    if any(not v for v in groups.values()): raise ValueError("Missing relationship")
    return groups

def related_project(rows,parent_keys,*,foreign_key,fields,maximum=100000):
    from .record_projection import project_record
    groups=group_related(rows,parent_keys,foreign_key=foreign_key,maximum=maximum)
    fields=tuple(fields)
    return {k:tuple(project_record(r,fields) for r in v) for k,v in groups.items()}

def related_ordered(rows,parent_keys,*,foreign_key,order_key,descending=False,maximum=100000):
    if type(descending) is not bool: raise ValueError("Invalid direction")
    groups=group_related(rows,parent_keys,foreign_key=foreign_key,maximum=maximum)
    return {k:tuple(sorted(v,key=lambda r:r[order_key],reverse=descending)) for k,v in groups.items()}

def related_limited(rows,parent_keys,*,foreign_key,per_parent,maximum=100000):
    if type(per_parent) is not int or not 0<=per_parent<=10000: raise ValueError("Invalid relationship limit")
    return {k:v[:per_parent] for k,v in group_related(rows,parent_keys,foreign_key=foreign_key,maximum=maximum).items()}

def related_filter(rows,parent_keys,*,foreign_key,predicate,maximum=100000):
    from .orm_tools import sync_call
    if not callable(predicate): raise TypeError("Expected predicate")
    groups=group_related(rows,parent_keys,foreign_key=foreign_key,maximum=maximum)
    return {k:tuple(r for r in v if sync_call(predicate,dict(r)) is True) for k,v in groups.items()}

def related_aggregate(rows,parent_keys,*,foreign_key,field,maximum=100000):
    groups=group_related(rows,parent_keys,foreign_key=foreign_key,maximum=maximum)
    return {k:sum(r[field] for r in v) for k,v in groups.items()}

def related_missing_parents(rows,parent_keys,*,foreign_key,maximum=100000):
    return tuple(k for k,v in related_counts(rows,parent_keys,foreign_key=foreign_key,maximum=maximum).items() if not v)

def related_cardinality_report(rows,parent_keys,*,foreign_key,maximum=100000):
    counts=related_counts(rows,parent_keys,foreign_key=foreign_key,maximum=maximum)
    return {"parents":len(counts),"rows":sum(counts.values()),"empty":tuple(k for k,v in counts.items() if not v),"multiple":tuple(k for k,v in counts.items() if v>1)}
