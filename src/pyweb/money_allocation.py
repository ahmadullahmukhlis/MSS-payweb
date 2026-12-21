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
