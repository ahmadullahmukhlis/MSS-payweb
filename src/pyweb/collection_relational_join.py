"""Explicit relational operations for collections of mappings."""
from collections import defaultdict


def index_many(rows, key):
    result = defaultdict(list)
    for row in rows:
        result[row[key]].append(row)
    return dict(result)


def inner_join(left, right, key):
    index = index_many(right, key)
    return [(row, match) for row in left for match in index.get(row[key], ())]


def left_join(left, right, key):
    index = index_many(right, key)
    return [(row, match) for row in left
            for match in index.get(row[key], (None,))]


def right_join(left, right, key):
    return [(a, b) for b, a in left_join(right, left, key)]


def full_join(left, right, key):
    left, right = list(left), list(right)
    keys = {row[key] for row in left}
    return left_join(left, right, key) + [
        (None, row) for row in right if row[key] not in keys]


def semi_join(left, right, key):
    keys = {row[key] for row in right}
    return [row for row in left if row[key] in keys]


def anti_join(left, right, key):
    keys = {row[key] for row in right}
    return [row for row in left if row[key] not in keys]


def cross_join(left, right):
    right = tuple(right)
    return [(a, b) for a in left for b in right]


def unique_index(rows, key):
    result = {}
    for row in rows:
        value = row[key]
        if value in result:
            raise ValueError("Duplicate join key")
        result[value] = row
    return result


def join_cardinality(left, right, key):
    a, b = index_many(left, key), index_many(right, key)
    return sum(len(rows) * len(b.get(value, ())) for value, rows in a.items())

def composite_index(rows,keys,*,unique=False):
    if not isinstance(keys,(tuple,list)) or not keys or len(set(keys))!=len(keys) or type(unique) is not bool: raise ValueError("Invalid keys")
    result={}
    for row in rows:
        key=tuple(row[k] for k in keys)
        if unique and key in result: raise ValueError("Duplicate join key")
        result.setdefault(key,[]).append(row)
    return result

def composite_inner_join(left,right,keys):
    index=composite_index(right,keys)
    return [(r,m) for r in left for m in index.get(tuple(r[k] for k in keys),())]

def one_to_one_join(left,right,key):
    a,b=unique_index(left,key),unique_index(right,key)
    return [(row,b[k]) for k,row in a.items() if k in b]

def many_to_one_join(left,right,key):
    index=unique_index(right,key)
    return [(r,index.get(r[key])) for r in left]

def one_to_many_join(left,right,key):
    index=index_many(right,key)
    return [(r,tuple(matches)) for k,r in unique_index(left,key).items() for matches in [index.get(k,())]]

def join_key_report(left,right,key):
    a,b=index_many(left,key),index_many(right,key)
    return {"left_only":tuple(k for k in a if k not in b),"right_only":tuple(k for k in b if k not in a),"matched":tuple(k for k in a if k in b)}

def bounded_inner_join(left,right,key,*,maximum=1000):
    if type(maximum) is not int or not 0<=maximum<=100000: raise ValueError("Invalid join budget")
    index=index_many(right,key); result=[]
    for row in left:
        matches=index.get(row[key],())
        if len(result)+len(matches)>maximum: raise ValueError("Join output exceeds budget")
        result.extend((row,m) for m in matches)
    return result

def join_require_match(left,right,key):
    index=index_many(right,key); result=[]
    for row in left:
        matches=index.get(row[key])
        if not matches: raise ValueError("Unmatched join key")
        result.extend((row,m) for m in matches)
    return result

def join_project(pairs,left_fields,right_fields):
    if not isinstance(left_fields,(list,tuple)) or not isinstance(right_fields,(list,tuple)) or set(left_fields)&set(right_fields): raise ValueError("Conflicting projections")
    return [{**{k:a[k] if a is not None else None for k in left_fields},**{k:b[k] if b is not None else None for k in right_fields}} for a,b in pairs]

def group_join_count(left,right,key):
    index=index_many(right,key)
    return [(row,len(index.get(row[key],()))) for row in left]



def relational_join(left,right,*,left_keys,right_keys=None,how="inner",
                    nulls_match=False,cardinality="many_to_many",
                    max_inputs=10000,max_output=100000):
    """Bounded composite-key equijoin with explicit null and cardinality policies.

    Rows retain their original mapping identity. Results follow left input order,
    then unmatched right input order. No implicit string/numeric coercion.
    """
    from itertools import islice
    from collections.abc import Mapping
    if how not in ("inner","left","right","full","semi","anti"):
        raise ValueError("Unsupported join type")
    if cardinality not in ("one_to_one","one_to_many","many_to_one","many_to_many"):
        raise ValueError("Invalid cardinality policy")
    if (type(nulls_match) is not bool or type(max_inputs) is not int
            or not 0<=max_inputs<=100000 or type(max_output) is not int
            or not 0<=max_output<=100000):
        raise ValueError("Invalid join budget")
    def columns(keys):
        if (not isinstance(keys,(list,tuple)) or not 1<=len(keys)<=16
                or any(not isinstance(k,str) or not k for k in keys)
                or len(set(keys))!=len(keys)):
            raise ValueError("Invalid join columns")
        return tuple(keys)
    lk=columns(left_keys)
    rk=lk if right_keys is None else columns(right_keys)
    if len(lk)!=len(rk):raise ValueError("Mismatched join columns")
    def prepare(rows,keys,remaining,unique):
        result=[];index={}
        for row in islice(rows,remaining+1):
            if len(result)>=remaining:raise ValueError("Join input budget exceeded")
            if not isinstance(row,Mapping) or any(k not in row for k in keys):
                raise ValueError("Missing join column")
            key=tuple(row[k] for k in keys)
            if not nulls_match and any(v is None for v in key):
                key=None
            else:
                try:hash(key)
                except TypeError:raise ValueError("Unhashable join key") from None
            result.append((row,key))
            if key is not None:
                matches=index.setdefault(key,[])
                if unique and matches:raise ValueError("Join cardinality violation")
                matches.append(len(result)-1)
        return result,index
    a,ai=prepare(left,lk,max_inputs,cardinality in ("one_to_one","one_to_many"))
    b,bi=prepare(right,rk,max_inputs-len(a),cardinality in ("one_to_one","many_to_one"))
    # Preflight cardinality of the actual output before allocating result pairs.
    total=0
    for row,key in a:
        count=len(bi.get(key,()))
        if how=="semi":total+=bool(count)
        elif how=="anti":total+=not count
        elif how in ("left","full"):total+=max(1,count)
        else:total+=count
        if total>max_output:raise ValueError("Join output exceeds budget")
    if how in ("right","full"):
        total+=sum(key not in ai for _,key in b)
    if total>max_output:raise ValueError("Join output exceeds budget")
    output=[]
    for row,key in a:
        matches=bi.get(key,())
        if how=="semi":
            if matches:output.append(row)
        elif how=="anti":
            if not matches:output.append(row)
        elif matches:
            output.extend((row,b[i][0]) for i in matches)
        elif how in ("left","full"):
            output.append((row,None))
    if how in ("right","full"):
        output.extend((None,row) for row,key in b if key not in ai)
    return output


def relational_reconciliation(left,right,*,left_keys,right_keys=None,nulls_match=False,
                              cardinality="many_to_many",max_inputs=10000,max_output=100000):
    """Report matched pairs and unmatched records with the existing join policy."""
    pairs=relational_join(left,right,left_keys=left_keys,right_keys=right_keys,
                          how="full",nulls_match=nulls_match,cardinality=cardinality,
                          max_inputs=max_inputs,max_output=max_output)
    matched=[]
    left_only=[]
    right_only=[]
    for a,b in pairs:
        if a is None:right_only.append(b)
        elif b is None:left_only.append(a)
        else:matched.append((a,b))
    return {"matched":matched,"left_only":left_only,"right_only":right_only,
            "matched_count":len(matched),"left_only_count":len(left_only),
            "right_only_count":len(right_only),"complete":not left_only and not right_only}
