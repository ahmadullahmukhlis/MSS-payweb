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
