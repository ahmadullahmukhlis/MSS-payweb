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
