from fractions import Fraction

def allocate(total,weights):
    if type(total) is not int: raise TypeError("Integer minor units required")
    weights=dict(weights)
    if not 1<=len(weights)<=10000 or any(not isinstance(k,str) or not k or type(v) is not int or v<0 for k,v in weights.items()):
        raise ValueError("Invalid allocation weights")
    denominator=sum(weights.values())
    if not denominator: raise ValueError("Positive total weight required")
    sign=-1 if total<0 else 1
    exact={k:Fraction(abs(total)*v,denominator) for k,v in weights.items()}
    result={k:int(v) for k,v in exact.items()}
    remainder=abs(total)-sum(result.values())
    order=sorted(result,key=lambda k:(-(exact[k]-result[k]),k))
    for key in order[:remainder]: result[key]+=1
    return {k:sign*result[k] for k in sorted(result)}

def equal_allocation(total,names):
    if not isinstance(names,(list,tuple)) or not 1<=len(names)<=10000 or any(not isinstance(n,str) or not n for n in names) or len(set(names))!=len(names):raise ValueError("Invalid recipients")
    return allocate(total,dict.fromkeys(names,1))

def basis_point_allocation(total,weights):
    if not isinstance(weights,dict) or any(type(v) is not int or v<0 for v in weights.values()) or sum(weights.values())!=10000:raise ValueError("Expected 10000 basis points")
    return allocate(total,weights)

def allocation_total(parts):
    if not isinstance(parts,dict) or len(parts)>10000 or any(not isinstance(k,str) or not k or type(v) is not int for k,v in parts.items()):raise ValueError("Invalid allocation")
    return sum(parts.values())

def require_balanced(total,parts):
    if type(total) is not int or allocation_total(parts)!=total:raise ValueError("Unbalanced allocation")
    return dict(parts)

def allocation_difference(expected,actual):
    allocation_total(expected);allocation_total(actual)
    return {k:actual.get(k,0)-expected.get(k,0) for k in sorted(expected.keys()|actual.keys())}

def merge_allocations(*parts):
    if len(parts)>100:raise ValueError("Too many allocations")
    result={}
    for part in parts:
        allocation_total(part)
        for k,v in part.items():result[k]=result.get(k,0)+v
        allocation_total(result)
    return result

def allocation_residuals(total,weights):
    if not isinstance(weights,dict):raise ValueError("Expected weights")
    parts=allocate(total,weights);denominator=sum(weights.values())
    return {k:Fraction(total*weights[k],denominator)-v for k,v in parts.items()}

def allocation_report(total,weights):
    parts=allocate(total,weights)
    return {"total":total,"parts":parts,"allocated":allocation_total(parts),"balanced":allocation_total(parts)==total}

def allocate_with_minimum(total,weights,minimum):
    if type(total) is not int or total<0 or type(minimum) is not int or minimum<0 or not isinstance(weights,dict):raise ValueError("Invalid minimum allocation")
    allocate(0,weights)
    base=minimum*len(weights)
    if base>total:raise ValueError("Insufficient total")
    return {k:v+minimum for k,v in allocate(total-base,weights).items()}

def reverse_allocation(parts):
    allocation_total(parts)
    return {k:-v for k,v in parts.items()}

def allocation_sign_consistent(parts):
    total=allocation_total(parts)
    return all(v>=0 for v in parts.values()) if total>=0 else all(v<=0 for v in parts.values())

def allocation_require_sign(parts):
    if not allocation_sign_consistent(parts): raise ValueError('Mixed allocation signs')
    return dict(parts)

def allocation_share(parts,name):
    total=allocation_total(parts)
    if name not in parts: raise KeyError(name)
    return Fraction(parts[name],total) if total else None

def allocation_nonzero(parts):
    allocation_total(parts)
    return {k:v for k,v in parts.items() if v}

def allocation_minimum(parts):
    allocation_total(parts)
    return min(parts.values(),default=None)

def allocation_maximum(parts):
    allocation_total(parts)
    return max(parts.values(),default=None)

def allocation_require_bounds(parts,bounds):
    allocation_total(parts)
    if not isinstance(bounds,dict) or not bounds.keys()<=parts.keys(): raise ValueError('Invalid bounds')
    for k,row in bounds.items():
        if not isinstance(row,(list,tuple)) or len(row)!=2 or any(type(v) is not int for v in row) or row[0]>row[1] or not row[0]<=parts[k]<=row[1]: raise ValueError('Allocation outside bounds')
    return dict(parts)

def allocation_transfer(parts,source,target,amount):
    allocation_require_sign(parts)
    if source==target or source not in parts or target not in parts or type(amount) is not int or amount<0 or any(v<0 for v in parts.values()) or amount>parts[source]: raise ValueError('Invalid transfer')
    result=dict(parts);result[source]-=amount;result[target]+=amount
    return require_balanced(allocation_total(parts),result)

def allocation_group_totals(parts,groups):
    allocation_total(parts)
    if not isinstance(groups,dict) or groups.keys()!=parts.keys() or any(not isinstance(v,str) or not v for v in groups.values()): raise ValueError('Invalid groups')
    result={}
    for k,v in parts.items(): result[groups[k]]=result.get(groups[k],0)+v
    return result

def allocation_reconciliation(expected,actual):
    difference=allocation_difference(expected,actual)
    return {'expected_total':allocation_total(expected),'actual_total':allocation_total(actual),'differences':difference,'balanced':not any(difference.values())}
