from collections.abc import Mapping
def duplicate_indices(records, field, *, casefold=False):
    seen=set()
    duplicates=[]
    for index,record in enumerate(records):
        if not isinstance(record,Mapping) or field not in record: raise ValueError("Missing field")
        value=record[field]
        if casefold and isinstance(value,str): value=value.casefold()
        try:
            key=(type(value),value)
            if key in seen: duplicates.append(index)
            seen.add(key)
        except TypeError as e: raise ValueError("Unhashable field") from e
    return tuple(duplicates)

def record_keys(records,fields,*,casefold=False,maximum=1000):
    from itertools import islice
    if not isinstance(fields,(tuple,list)) or not 1<=len(fields)<=32 or any(not isinstance(f,str) or not f for f in fields) or len(set(fields))!=len(fields) or type(casefold) is not bool or type(maximum) is not int or not 1<=maximum<=10000: raise ValueError('Invalid record policy')
    rows=tuple(islice(records,maximum+1))
    if len(rows)>maximum: raise ValueError('Record budget exceeded')
    result=[]
    for row in rows:
        if not isinstance(row,Mapping) or any(f not in row for f in fields): raise ValueError('Missing field')
        key=tuple((type(row[f]),row[f].casefold() if casefold and isinstance(row[f],str) else row[f]) for f in fields)
        try: hash(key)
        except TypeError as exc: raise ValueError('Unhashable field') from exc
        result.append(key)
    return tuple(result)

def composite_duplicate_indices(records,fields,**options):
    seen=set();duplicates=[]
    for i,k in enumerate(record_keys(records,fields,**options)):
        if k in seen: duplicates.append(i)
        seen.add(k)
    return tuple(duplicates)

def distinct_record_indices(records,fields,**options):
    keys=record_keys(records,fields,**options);seen=set();result=[]
    for i,k in enumerate(keys):
        if k not in seen: result.append(i);seen.add(k)
    return tuple(result)

def record_duplicate_groups(records,fields,**options):
    groups={}
    for i,k in enumerate(record_keys(records,fields,**options)): groups.setdefault(k,[]).append(i)
    return tuple(tuple(v) for v in groups.values() if len(v)>1)

def distinct_count(records,fields,**options):
    return len(set(record_keys(records,fields,**options)))

def require_distinct_records(records,fields,**options):
    if composite_duplicate_indices(records,fields,**options): raise ValueError('Duplicate records')
    return True

def record_distinct_report(records,fields,**options):
    keys=record_keys(records,fields,**options);groups={}
    for i,k in enumerate(keys): groups.setdefault(k,[]).append(i)
    return {'count':len(keys),'distinct':len(groups),'duplicates':tuple(sorted(i for v in groups.values() for i in v[1:]))}

def record_key_overlap(left,right,fields,**options):
    a,b=map(lambda rows:set(record_keys(rows,fields,**options)),(left,right))
    return len(a&b)

def record_disjoint(left,right,fields,**options):
    return record_key_overlap(left,right,fields,**options)==0

def record_key_changes(before,after,fields,**options):
    a,b=map(lambda rows:set(record_keys(rows,fields,**options)),(before,after))
    return {'added':len(b-a),'removed':len(a-b),'retained':len(a&b)}

def record_key_index(records,fields,*,maximum=1000,casefold=False):
    from itertools import islice
    if type(maximum) is not int or not 1<=maximum<=10000: raise ValueError('Invalid budget')
    rows=tuple(islice(records,maximum+1));keys=record_keys(rows,fields,maximum=maximum,casefold=casefold)
    if len(set(keys))!=len(keys): raise ValueError('Duplicate record identity')
    return dict(zip(keys,map(dict,rows)))

def record_key_merge(left,right,fields,*,conflict='error',**options):
    if conflict not in ('error','first','last'): raise ValueError('Invalid conflict policy')
    a,b=(record_key_index(v,fields,**options) for v in (left,right))
    if conflict=='error' and a.keys()&b.keys(): raise ValueError('Duplicate identity')
    return tuple(({**b,**a} if conflict=='first' else {**a,**b}).values())

def record_key_join(left,right,fields,**options):
    a,b=(record_key_index(v,fields,**options) for v in (left,right))
    return tuple((a[k],b[k]) for k in a if k in b)

def record_key_left_only(left,right,fields,**options):
    a,b=(record_key_index(v,fields,**options) for v in (left,right))
    return tuple(v for k,v in a.items() if k not in b)

def record_key_right_only(left,right,fields,**options):
    return record_key_left_only(right,left,fields,**options)

def record_key_changed_rows(before,after,fields,**options):
    return tuple({'before':a,'after':b} for a,b in record_key_join(before,after,fields,**options) if a!=b)

def record_key_require_unchanged(before,after,fields,**options):
    a,b=(record_key_index(v,fields,**options) for v in (before,after))
    if a!=b: raise ValueError('Record inventory changed')
    return True

def record_key_require_subset(requested,allowed,fields,**options):
    a,b=(record_key_index(v,fields,**options) for v in (requested,allowed))
    if not a.keys()<=b.keys(): raise ValueError('Unknown record identity')
    return tuple(a.values())

def record_key_reconciliation(before,after,fields,**options):
    a,b=(record_key_index(v,fields,**options) for v in (before,after))
    return {'added':sum(k not in a for k in b),'removed':sum(k not in b for k in a),'changed':sum(a[k]!=b[k] for k in a.keys()&b.keys()),'unchanged':sum(a[k]==b[k] for k in a.keys()&b.keys())}

def record_key_require_append_only(before,after,fields,**options):
    a,b=(record_key_index(v,fields,**options) for v in (before,after))
    if not a.keys()<=b.keys() or any(a[k]!=b[k] for k in a): raise ValueError('Record history changed')
    return tuple(v for k,v in b.items() if k not in a)
