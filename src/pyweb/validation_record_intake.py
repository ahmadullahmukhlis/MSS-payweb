"""All-or-nothing validation of record inventories."""
from collections.abc import Mapping
from itertools import islice
from .validation_collections import required_keys, allowed_keys


def admit_records(records, *, required, allowed, identity, maximum=1000, validators=None):
    if type(maximum) is not int or not 1 <= maximum <= 10000:
        raise ValueError("Invalid record limit")
    required, allowed = frozenset(required), frozenset(allowed)
    validators = {} if validators is None else dict(validators)
    if not required <= allowed or identity not in required or not validators.keys() <= allowed:
        raise ValueError("Invalid record policy")
    if any(not callable(check) for check in validators.values()):
        raise TypeError("Expected field validator")
    rows = list(islice(records, maximum + 1))
    if len(rows) > maximum:
        raise ValueError("Record limit exceeded")
    result, seen = [], set()
    for index, row in enumerate(rows):
        if not isinstance(row, Mapping) or not required_keys(row, required) or not allowed_keys(row, allowed):
            raise ValueError(f"Invalid fields at row {index}")
        key = row[identity]
        if type(key) not in (str, int) or key == "" or key in seen:
            raise ValueError(f"Invalid identity at row {index}")
        for field, check in validators.items():
            if field in row and not check(row[field]):
                raise ValueError(f"Invalid field at row {index}")
        seen.add(key)
        result.append(dict(row))
    return result

def intake_index(records,**policy):
    rows=admit_records(records,**policy)
    return {r[policy['identity']]:r for r in rows}

def intake_ids(records,**policy):
    return tuple(r[policy['identity']] for r in admit_records(records,**policy))

def intake_count(records,**policy):
    return len(admit_records(records,**policy))

def intake_report(records,**policy):
    rows=admit_records(records,**policy)
    return {'count':len(rows),'identities':tuple(r[policy['identity']] for r in rows),'fields':tuple(sorted({k for row in rows for k in row}))}

def intake_project(records,fields,**policy):
    if not isinstance(fields,(list,tuple)) or len(fields)>1000 or any(not isinstance(k,str) for k in fields) or not set(fields)<=set(policy['allowed']): raise ValueError('Invalid projection')
    return [{k:r[k] for k in fields if k in r} for r in admit_records(records,**policy)]

def intake_groups(records,field,**policy):
    result={}
    for row in admit_records(records,**policy):
        if field not in row: raise ValueError('Missing group field')
        result.setdefault(row[field],[]).append(row)
    return result

def intake_chunks(records,size,**policy):
    if type(size) is not int or not 1<=size<=1000: raise ValueError('Invalid chunk size')
    rows=admit_records(records,**policy)
    return tuple(rows[i:i+size] for i in range(0,len(rows),size))

def intake_transform(records,callback,**policy):
    if not callable(callback): raise TypeError('Expected transform')
    from .orm_tools import sync_call
    rows=admit_records(records,**policy)
    return tuple(sync_call(callback,row) for row in rows)

def intake_validate(records,**policy):
    try: admit_records(records,**policy)
    except (ValueError,TypeError): return False
    return True

def intake_compare(previous,current,**policy):
    a=intake_index(previous,**policy);b=intake_index(current,**policy)
    return {'added':tuple(k for k in b if k not in a),'removed':tuple(k for k in a if k not in b),'changed':tuple(k for k in a if k in b and a[k]!=b[k])}
