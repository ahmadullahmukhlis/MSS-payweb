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
