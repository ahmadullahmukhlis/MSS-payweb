def allocate_minor(total, weights):
    if type(total) is not int or not weights or any(type(w) is not int or w<0 for w in weights) or not sum(weights):
        raise ValueError("Invalid allocation")
    pairs=[divmod(abs(total)*w,sum(weights)) for w in weights]
    values=[q for q,r in pairs]
    for i in sorted(range(len(weights)),key=lambda i:(-pairs[i][1],i))[:abs(total)-sum(values)]:
        values[i]+=1
    return tuple(-v if total<0 else v for v in values)

def allocate_equal(total,count):
    if type(count) is not int or not 1<=count<=10000: raise ValueError('Invalid allocation count')
    return allocate_minor(total,[1]*count)

def allocate_named(total,weights):
    if not isinstance(weights,dict) or not 1<=len(weights)<=10000 or any(not isinstance(k,str) or not k for k in weights): raise ValueError('Invalid named weights')
    return dict(zip(weights,allocate_minor(total,list(weights.values()))))

def allocate_percent(total,points):
    if not isinstance(points,(list,tuple)) or not 1<=len(points)<=10000 or any(type(v) is not int or v<0 for v in points) or sum(points)!=10000: raise ValueError('Expected basis points totaling 10000')
    return allocate_minor(total,points)

def allocate_capped(total,caps):
    if type(total) is not int or total<0 or not isinstance(caps,(list,tuple)) or not 1<=len(caps)<=10000 or any(type(v) is not int or v<0 for v in caps) or total>sum(caps): raise ValueError('Invalid caps')
    return allocate_minor(total,caps) if sum(caps) else tuple(0 for _ in caps)

def allocate_minimum(total,minimums,weights):
    if type(total) is not int or total<0 or not isinstance(minimums,(list,tuple)) or not isinstance(weights,(list,tuple)) or len(minimums)!=len(weights) or not 1<=len(weights)<=10000 or any(type(v) is not int or v<0 for v in minimums) or sum(minimums)>total: raise ValueError('Invalid minimums')
    return tuple(m+v for m,v in zip(minimums,allocate_minor(total-sum(minimums),weights)))

def allocation_valid(total,parts):
    return type(total) is int and isinstance(parts,(list,tuple)) and bool(parts) and all(type(v) is int and (v>=0 if total>=0 else v<=0) for v in parts) and sum(parts)==total

def allocation_remainder(total,parts):
    if type(total) is not int or not isinstance(parts,(tuple,list)) or any(type(v) is not int for v in parts): raise ValueError('Invalid allocation')
    return total-sum(parts)

def allocation_report(total,weights):
    if not isinstance(weights,(list,tuple)) or not 1<=len(weights)<=10000: raise ValueError('Invalid weights')
    parts=allocate_minor(total,weights)
    return {'total':total,'parts':parts,'remainder':allocation_remainder(total,parts)}

def allocate_batch(totals,weights):
    if not isinstance(totals,(tuple,list)) or not 1<=len(totals)<=1000 or not isinstance(weights,(tuple,list)) or not 1<=len(weights)<=10000 or len(totals)*len(weights)>100000: raise ValueError('Allocation budget exceeded')
    return tuple(allocate_minor(total,weights) for total in totals)

def allocate_units(total,weights,unit=1):
    if type(total) is not int or type(unit) is not int or unit<1 or total%unit: raise ValueError('Invalid allocation unit')
    return tuple(v*unit for v in allocate_minor(total//unit,weights))

def allocate_bounded(total,weights,minimums,maximums):
    if type(total) is not int or total<0 or not all(isinstance(x,(list,tuple)) for x in (weights,minimums,maximums)) or not 1<=len(weights)==len(minimums)==len(maximums)<=10000 or any(type(v) is not int or v<0 for seq in (weights,minimums,maximums) for v in seq) or any(a>b for a,b in zip(minimums,maximums)) or not sum(minimums)<=total<=sum(maximums): raise ValueError("Invalid constraints")
    parts=list(minimums); remaining=total-sum(parts)
    while remaining:
        active=[i for i in range(len(parts)) if parts[i]<maximums[i] and weights[i]>0]
        if not active: raise ValueError("Insufficient weighted capacity")
        proposed=allocate_minor(remaining,[weights[i] for i in active]); spent=0
        for i,p in zip(active,proposed):
            amount=min(p,maximums[i]-parts[i]); parts[i]+=amount; spent+=amount
        remaining-=spent
    return tuple(parts)

def allocate_signed(total,weights):
    if not isinstance(weights,(list,tuple)) or not 1<=len(weights)<=10000 or any(type(w) is not int or w<0 for w in weights): raise ValueError("Invalid weights")
    if type(total) is not int: raise ValueError("Invalid amount")
    if not sum(weights):
        if total: raise ValueError("No weighted capacity")
        return (0,)*len(weights)
    return allocate_minor(total,weights)

def allocation_delta(before,after):
    if len(before)!=len(after) or any(type(v) is not int for seq in (before,after) for v in seq): raise ValueError("Invalid allocation")
    return tuple(b-a for a,b in zip(before,after))

def allocation_transfer(parts,source,target,amount):
    if not isinstance(parts,(list,tuple)) or not parts or any(type(v) is not int or v<0 for v in parts) or any(type(v) is not int for v in (source,target,amount)) or not 0<=source<len(parts) or not 0<=target<len(parts) or source==target or not 0<=amount<=parts[source]: raise ValueError("Invalid transfer")
    result=list(parts);result[source]-=amount;result[target]+=amount
    return tuple(result)

def allocation_bounds_valid(parts,minimums,maximums):
    return len(parts)==len(minimums)==len(maximums) and bool(parts) and all(type(a) is type(b) is type(c) is int and 0<=b<=a<=c for a,b,c in zip(parts,minimums,maximums))

def allocate_priority(total,caps,priority):
    if type(total) is not int or total<0 or not isinstance(caps,(list,tuple)) or not caps or any(type(v) is not int or v<0 for v in caps) or total>sum(caps) or any(type(i) is not int for i in priority) or sorted(priority)!=list(range(len(caps))): raise ValueError("Invalid priority allocation")
    result=[0]*len(caps)
    for i in priority:
        result[i]=min(total,caps[i]);total-=result[i]
    return tuple(result)

def allocate_tiers(total,tiers):
    if type(total) is not int or total<0 or not isinstance(tiers,(list,tuple)) or not tiers or any(not isinstance(t,(list,tuple)) or not t or any(type(v) is not int or v<0 for v in t) for t in tiers) or total>sum(map(sum,tiers)): raise ValueError("Invalid tiers")
    result=[]
    for tier in tiers:
        amount=min(total,sum(tier)); result.append(allocate_capped(amount,tier));total-=amount
    return tuple(result)

def allocation_basis_points(parts):
    if not isinstance(parts,(list,tuple)) or not parts or any(type(v) is not int or v<0 for v in parts) or not sum(parts): raise ValueError("Invalid parts")
    return allocate_minor(10000,parts)

def allocate_named_bounded(total,weights,minimums,maximums):
    if not all(isinstance(x,dict) for x in (weights,minimums,maximums)) or weights.keys()!=minimums.keys() or weights.keys()!=maximums.keys(): raise ValueError("Invalid named constraints")
    return dict(zip(weights,allocate_bounded(total,list(weights.values()),[minimums[k] for k in weights],[maximums[k] for k in weights])))

def allocation_combine(*rows):
    if not rows or not rows[0] or any(len(r)!=len(rows[0]) or any(type(v) is not int for v in r) for r in rows): raise ValueError("Invalid allocations")
    return tuple(map(sum,zip(*rows)))