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
    from .orm_tools import sync_call
    result, seen = [], set()
    for index, row in enumerate(rows):
        if not isinstance(row, Mapping) or not required_keys(row, required) or not allowed_keys(row, allowed):
            raise ValueError(f"Invalid fields at row {index}")
        key = row[identity]
        if type(key) not in (str, int) or key == "" or key in seen:
            raise ValueError(f"Invalid identity at row {index}")
        for field, check in validators.items():
            if field in row and not sync_call(check,row[field]):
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

def intake_select(records,identities,**policy):
    if not isinstance(identities,(list,tuple)) or len(identities)>1000 or any(type(v) not in (int,str) for v in identities): raise ValueError('Invalid identities')
    index=intake_index(records,**policy)
    if not set(identities)<=index.keys(): raise ValueError('Unknown identity')
    return [index[k] for k in dict.fromkeys(identities)]

def intake_missing(records,identities,**policy):
    if not isinstance(identities,(list,tuple)) or len(identities)>1000 or any(type(v) not in (int,str) for v in identities): raise ValueError('Invalid identities')
    index=intake_index(records,**policy)
    return tuple(k for k in dict.fromkeys(identities) if k not in index)

def intake_require_ids(records,identities,**policy):
    rows=admit_records(records,**policy)
    if not isinstance(identities,(list,tuple)) or len(identities)>1000 or any(type(v) not in (int,str) for v in identities): raise ValueError('Invalid identities')
    if not set(identities)<={r[policy['identity']] for r in rows}: raise ValueError('Required identity missing')
    return rows

def intake_filter(records,predicate,**policy):
    from .orm_tools import sync_call
    if not callable(predicate): raise TypeError('Expected predicate')
    return [r for r in admit_records(records,**policy) if sync_call(predicate,dict(r)) is True]

def intake_field_counts(records,**policy):
    from collections import Counter
    return dict(Counter(k for r in admit_records(records,**policy) for k in r))

def intake_field_missing(records,field,**policy):
    if not isinstance(field,str) or field not in policy['allowed']: raise ValueError('Unknown field')
    return tuple(r[policy['identity']] for r in admit_records(records,**policy) if field not in r)

def intake_merge_disjoint(left,right,**policy):
    from itertools import chain
    return admit_records(chain(left,right),**policy)

def intake_require_unchanged(before,after,**policy):
    report=intake_compare(before,after,**policy)
    if any(report.values()): raise ValueError('Inventory changed')
    return True

def intake_partition(records,predicate,**policy):
    from .orm_tools import sync_call
    if not callable(predicate): raise TypeError('Expected predicate')
    result={'accepted':[],'rejected':[]}
    for r in admit_records(records,**policy): result['accepted' if sync_call(predicate,dict(r)) is True else 'rejected'].append(r)
    return result

def intake_require_count(records,*,minimum=0,maximum_count=1000,**policy):
    if type(minimum) is not int or type(maximum_count) is not int or not 0<=minimum<=maximum_count<=10000: raise ValueError('Invalid count policy')
    rows=admit_records(records,**policy)
    if not minimum<=len(rows)<=maximum_count: raise ValueError('Record count mismatch')
    return rows

def intake_policy(*,required,allowed,identity,maximum=1000,validators=None):
    from .orm_tools import sync_call
    def keys(values):
        if isinstance(values,(str,bytes)): raise ValueError('Invalid fields')
        rows=tuple(islice(values,1001))
        if len(rows)>1000 or any(not isinstance(k,str) or not k for k in rows) or len(set(rows))!=len(rows): raise ValueError('Invalid fields')
        return rows
    required,allowed=keys(required),keys(allowed)
    if type(maximum) is not int or not 1<=maximum<=10000 or not set(required)<=set(allowed) or identity not in required: raise ValueError('Invalid policy')
    validators={} if validators is None else dict(validators)
    if not validators.keys()<=set(allowed) or any(not callable(v) for v in validators.values()): raise ValueError('Invalid validators')
    return {'required':required,'allowed':allowed,'identity':identity,'maximum':maximum,'validators':{k:(lambda value,fn=v:sync_call(fn,value) is True) for k,v in validators.items()}}

def intake_strict(records,**policy):
    from copy import deepcopy
    p=intake_policy(**policy)
    rows=list(islice(records,p['maximum']+1))
    if len(rows)>p['maximum']:raise ValueError('Record limit exceeded')
    if any(not isinstance(row,Mapping) for row in rows):raise ValueError('Invalid record')
    # Detach all rows before invoking callbacks, including nested values.
    snapshot=[deepcopy(dict(row)) for row in rows]
    p['validators']={k:(lambda value,fn=fn:fn(deepcopy(value))) for k,fn in p['validators'].items()}
    return admit_records(snapshot,**p)

def intake_strict_types(records,*,types,**policy):
    p=intake_policy(**policy)
    if not isinstance(types,dict) or not types.keys()<=set(p['allowed']) or any(not isinstance(v,type) for v in types.values()): raise ValueError('Invalid field types')
    types=dict(types)
    rows=intake_strict(records,**p)
    if any(type(row[k]) is not v for row in rows for k,v in types.items() if k in row): raise ValueError('Type mismatch')
    return rows

def intake_require_exact_ids(records,identities,**policy):
    if not isinstance(identities,(list,tuple)) or len(identities)>10000 or any(type(v) not in (str,int) for v in identities) or len(set(identities))!=len(identities): raise ValueError('Invalid identities')
    rows=intake_strict(records,**policy)
    if {v[policy['identity']] for v in rows}!=set(identities): raise ValueError('Identity mismatch')
    return rows

def intake_require_fields(records,fields,**policy):
    if not isinstance(fields,(list,tuple)) or len(fields)>1000 or not set(fields)<=set(policy['allowed']): raise ValueError('Invalid fields')
    rows=intake_strict(records,**policy)
    if any(not set(fields)<=row.keys() for row in rows): raise ValueError('Missing fields')
    return rows

def intake_authorized(records,*,actor,authorize,**policy):
    from copy import deepcopy
    from .orm_tools import sync_call
    if actor is None or not callable(authorize): raise PermissionError('Admission denied')
    rows=intake_strict(records,**policy)
    if any(sync_call(authorize,actor,deepcopy(v)) is not True for v in rows): raise PermissionError('Admission denied')
    return rows

def intake_checked_transform(records,transform,**policy):
    from .orm_tools import sync_call
    if not callable(transform): raise TypeError('Expected transform')
    p=intake_policy(**policy)
    rows=intake_strict(records,**p)
    return intake_strict((sync_call(transform,v) for v in rows),**p)

def intake_identity_report(records,**policy):
    rows=intake_strict(records,**policy);key=policy['identity']
    return {'count':len(rows),'integer_ids':sum(type(v[key]) is int for v in rows),'string_ids':sum(type(v[key]) is str for v in rows)}

def intake_transaction(db,records,consume,**policy):
    from .orm_tools import sync_call
    if not callable(consume): raise TypeError('Expected consumer')
    rows=intake_strict(records,**policy)
    with db.transaction() as session:
        for row in rows: sync_call(consume,session,row)
    return len(rows)

def intake_require_predicate(records,predicate,**policy):
    from .orm_tools import sync_call
    from copy import deepcopy
    if not callable(predicate): raise TypeError('Expected predicate')
    rows=intake_strict(records,**policy)
    if any(sync_call(predicate,deepcopy(row)) is not True for row in rows): raise ValueError('Predicate denied')
    return rows
