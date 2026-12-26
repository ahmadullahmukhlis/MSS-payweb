"""Return projected records only when the requested cardinality is satisfied."""
from .database_query_projection_budget import project

class CardinalityError(ValueError):
    pass

def checked_projection(query,columns,*,minimum=0,maximum=1000):
    if type(minimum) is not int or type(maximum) is not int or not 0<=minimum<=maximum<=10000 or maximum==0:
        raise ValueError("Invalid projection cardinality")
    rows=project(query,columns,max_rows=maximum)
    if len(rows)<minimum:
        raise CardinalityError("Projection below minimum cardinality")
    return rows

def exactly_one(query,columns):
    return checked_projection(query,columns,minimum=1,maximum=1)[0]

def zero_or_one(query,columns):
    rows=checked_projection(query,columns,maximum=1)
    return rows[0] if rows else None


def at_least(query,columns,count,*,maximum=1000):
    return checked_projection(query,columns,minimum=count,maximum=maximum)


def exactly(query,columns,count):
    if type(count) is not int or not 1<=count<=10000: raise ValueError('Invalid count')
    return checked_projection(query,columns,minimum=count,maximum=count)


def at_most(query,columns,count):
    if type(count) is not int or not 0<=count<=10000: raise ValueError('Invalid count')
    if count==0:
        if checked_projection(query,columns,maximum=1): raise CardinalityError('Expected no rows')
        return []
    return checked_projection(query,columns,maximum=count)


def nonempty_projection(query,columns,*,maximum=1000):
    return checked_projection(query,columns,minimum=1,maximum=maximum)


def projection_values(query,column,*,minimum=0,maximum=1000):
    return tuple(r[column] for r in checked_projection(query,[column],minimum=minimum,maximum=maximum))


def projection_index(query,key,columns,*,maximum=1000):
    if not isinstance(columns,(tuple,list)) or key in columns: raise ValueError('Invalid projection index')
    result={}
    for row in checked_projection(query,[key,*columns],maximum=maximum):
        if row[key] in result: raise CardinalityError('Duplicate index key')
        result[row[key]]={k:v for k,v in row.items() if k!=key}
    return result


def projection_transform(query,columns,callback,*,minimum=0,maximum=1000):
    from .orm_tools import sync_call
    if not callable(callback): raise TypeError('Expected transform')
    return tuple(sync_call(callback,row) for row in checked_projection(query,columns,minimum=minimum,maximum=maximum))


def projection_require_unique(query,columns,*,key,maximum=1000):
    if not isinstance(columns,(list,tuple)) or key not in columns: raise ValueError('Key must be projected')
    rows=checked_projection(query,columns,maximum=maximum)
    if len({r[key] for r in rows})!=len(rows): raise CardinalityError('Duplicate projection key')
    return rows


def projection_require_nonnull(query,columns,*,maximum=1000):
    rows=checked_projection(query,columns,maximum=maximum)
    if any(v is None for row in rows for v in row.values()): raise CardinalityError('Null projection value')
    return rows


def cardinality_report(query,columns,*,minimum=0,maximum=1000):
    rows=checked_projection(query,columns,minimum=minimum,maximum=maximum)
    return {'count':len(rows),'minimum':minimum,'maximum':maximum,'rows':rows}

def projection_groups(query,columns,*,key,maximum=1000):
    if not isinstance(columns,(list,tuple)) or key not in columns:
        raise ValueError("key must be projected")
    groups={}
    for row in checked_projection(query,columns,maximum=maximum):
        groups.setdefault(row[key],[]).append(row)
    return {value:tuple(rows) for value,rows in groups.items()}


def projection_group_counts(query,columns,*,key,maximum=1000):
    return {value:len(rows) for value,rows in projection_groups(query,columns,key=key,maximum=maximum).items()}


def projection_require_groups(query,columns,*,key,required,maximum=1000):
    groups=projection_groups(query,columns,key=key,maximum=maximum)
    if not set(required)<=groups.keys():
        raise CardinalityError("required group absent")
    return groups


def projection_require_group_sizes(query,columns,*,key,minimum=1,maximum=1000,group_maximum=1000):
    if type(minimum) is not int or type(group_maximum) is not int or not 0<=minimum<=group_maximum:
        raise ValueError("invalid group bounds")
    groups=projection_groups(query,columns,key=key,maximum=maximum)
    if any(not minimum<=len(rows)<=group_maximum for rows in groups.values()):
        raise CardinalityError("group size outside bounds")
    return groups


def projection_partition(query,columns,predicate,*,maximum=1000):
    from .orm_tools import sync_call
    matched,other=[],[]
    for row in checked_projection(query,columns,maximum=maximum):
        (matched if sync_call(predicate,row) else other).append(row)
    return tuple(matched),tuple(other)


def projection_require_predicate(query,columns,predicate,*,maximum=1000):
    from .orm_tools import sync_call
    rows=checked_projection(query,columns,maximum=maximum)
    if any(sync_call(predicate,row) is not True for row in rows):
        raise CardinalityError("projection predicate failed")
    return rows


def projection_distinct_values(query,column,*,maximum=1000):
    return tuple(dict.fromkeys(projection_values(query,column,maximum=maximum)))


def projection_require_values(query,column,expected,*,maximum=1000):
    values=projection_distinct_values(query,column,maximum=maximum)
    if set(values)!=set(expected):
        raise CardinalityError("projection values mismatch")
    return values


def projection_count_nulls(query,columns,*,maximum=1000):
    rows=checked_projection(query,columns,maximum=maximum)
    return {column:sum(row[column] is None for row in rows) for column in columns}


def projection_group_report(query,columns,*,key,maximum=1000):
    counts=projection_group_counts(query,columns,key=key,maximum=maximum)
    return {"groups":counts,"count":sum(counts.values()),"distinct":len(counts)}

def projection_composite_keys(query,columns,*,keys,maximum=1000):
    if not isinstance(keys,(tuple,list)) or not 1<=len(keys)<=32 or len(set(keys))!=len(keys) or not set(keys)<=set(columns): raise ValueError('Invalid composite key')
    rows=checked_projection(query,columns,maximum=maximum)
    result=[]
    for row in rows:
        key=tuple(row[k] for k in keys)
        if any(v is None for v in key): raise CardinalityError('Null identity')
        result.append(key)
    return tuple(result)

def projection_composite_index(query,columns,*,keys,maximum=1000):
    if not isinstance(keys,(tuple,list)) or not 1<=len(keys)<=32 or len(set(keys))!=len(keys) or not set(keys)<=set(columns): raise ValueError('Invalid composite key')
    result={}
    for row in checked_projection(query,columns,maximum=maximum):
        key=tuple(row[k] for k in keys)
        if any(v is None for v in key) or key in result: raise CardinalityError('Invalid or duplicate identity')
        result[key]=row
    return result

def projection_require_composite_keys(query,columns,*,keys,expected,maximum=1000):
    if not isinstance(expected,(tuple,list)) or len(expected)>maximum: raise ValueError('Invalid expected identities')
    rows=projection_composite_index(query,columns,keys=keys,maximum=maximum)
    if set(rows)!=set(expected): raise CardinalityError('Identity mismatch')
    return rows

def projection_composite_groups(query,columns,*,keys,maximum=1000):
    if not isinstance(keys,(tuple,list)) or not 1<=len(keys)<=32 or len(set(keys))!=len(keys) or not set(keys)<=set(columns): raise ValueError('Invalid grouping keys')
    result={}
    for row in checked_projection(query,columns,maximum=maximum): result.setdefault(tuple(row[k] for k in keys),[]).append(row)
    return {k:tuple(v) for k,v in result.items()}

def projection_composite_group_sizes(query,columns,*,keys,maximum=1000):
    return {k:len(v) for k,v in projection_composite_groups(query,columns,keys=keys,maximum=maximum).items()}

def projection_require_group_contract(query,columns,*,keys,expected,maximum=1000):
    if not isinstance(expected,dict) or len(expected)>maximum or any(type(v) is not int or v<1 for v in expected.values()): raise ValueError('Invalid expected sizes')
    rows=projection_composite_groups(query,columns,keys=keys,maximum=maximum)
    if {k:len(v) for k,v in rows.items()}!=expected: raise CardinalityError('Group contract mismatch')
    return rows

def projection_require_types(query,columns,*,types,maximum=1000):
    if not isinstance(types,dict) or not set(types)<=set(columns) or any(not isinstance(v,type) for v in types.values()): raise ValueError('Invalid field types')
    rows=checked_projection(query,columns,maximum=maximum)
    if any(type(row[k]) is not v for row in rows for k,v in types.items()): raise CardinalityError('Field type mismatch')
    return rows

def projection_require_sequence(query,columns,*,expected,maximum=1000):
    if not isinstance(expected,(list,tuple)) or len(expected)>maximum: raise ValueError('Invalid expected sequence')
    rows=checked_projection(query,columns,maximum=maximum)
    if tuple(rows)!=tuple(expected): raise CardinalityError('Projection order or values differ')
    return rows

def projection_composite_report(query,columns,*,keys,maximum=1000):
    rows=projection_composite_groups(query,columns,keys=keys,maximum=maximum)
    return {'count':sum(map(len,rows.values())),'identities':len(rows),'duplicates':tuple(k for k,v in rows.items() if len(v)>1)}

def projection_require_no_null_fields(query,columns,*,fields,maximum=1000):
    if not isinstance(fields,(tuple,list)) or not set(fields)<=set(columns): raise ValueError('Invalid fields')
    rows=checked_projection(query,columns,maximum=maximum)
    if any(row[k] is None for row in rows for k in fields): raise CardinalityError('Null field')
    return rows

def composite_projection_fields(columns,keys):
    if not isinstance(columns,(tuple,list)) or not isinstance(keys,(tuple,list)) or not 1<=len(keys)<=20 or len(set(keys))!=len(keys) or not set(keys)<=set(columns):raise ValueError("Invalid key fields")
    return tuple(keys)

def composite_projection_key(row,keys):
    key=tuple(row[k] for k in keys)
    if any(v is None for v in key):raise CardinalityError("Null key")
    return key

def composite_projection_index(rows,keys):
    result={}
    for row in rows:
        key=composite_projection_key(row,keys)
        if key in result:raise CardinalityError("Duplicate composite key")
        result[key]=dict(row)
    return result

def composite_query_index(query,columns,keys,*,maximum=1000):
    keys=composite_projection_fields(columns,keys)
    return composite_projection_index(checked_projection(query,columns,maximum=maximum),keys)

def composite_expected_inventory(expected,keys):
    from itertools import islice
    rows=tuple(islice(expected,10001))
    if len(rows)>10000 or any(not isinstance(k,tuple) or len(k)!=len(keys) or any(v is None for v in k) for k in rows) or len(set(rows))!=len(rows):raise ValueError("Invalid expected inventory")
    return rows

def composite_projection_reconcile(rows,keys,expected):
    expected=composite_expected_inventory(expected,keys);actual=composite_projection_index(rows,keys)
    return {"missing":tuple(k for k in expected if k not in actual),"unexpected":tuple(k for k in actual if k not in expected)}

def composite_projection_require(rows,keys,expected):
    rows=tuple(rows);report=composite_projection_reconcile(rows,keys,expected)
    if any(report.values()):raise CardinalityError("Composite inventory mismatch")
    return rows

def composite_projection_lookup(rows,keys,identity):
    return composite_projection_index(rows,keys).get(identity)

def composite_projection_changes(previous,current,keys):
    a,b=map(lambda v:composite_projection_index(v,keys),(previous,current))
    return {"added":tuple(k for k in b if k not in a),"removed":tuple(k for k in a if k not in b),"changed":tuple(k for k in a if k in b and a[k]!=b[k])}

def composite_query_reconcile(query,columns,keys,expected,*,maximum=1000):
    keys=composite_projection_fields(columns,keys)
    return composite_projection_reconcile(checked_projection(query,columns,maximum=maximum),keys,expected)


def projection_composite_index(query,columns,*,keys,maximum=1000):
    """Index a projection by complete, unique composite identities."""
    if not isinstance(columns,(tuple,list)) or not isinstance(keys,(tuple,list)) or not 1<=len(keys)<=16 or any(not isinstance(k,str) for k in keys) or len(set(keys))!=len(keys) or set(keys)&set(columns):
        raise ValueError("Invalid composite projection")
    keys=tuple(keys)
    result={}
    for row in checked_projection(query,[*keys,*columns],maximum=maximum):
        identity=tuple(row[key] for key in keys)
        try:valid=all(value is not None for value in identity) and identity not in result
        except TypeError:valid=False
        if not valid:raise CardinalityError("Missing or duplicate composite key")
        result[identity]={k:v for k,v in row.items() if k not in keys}
    return result
