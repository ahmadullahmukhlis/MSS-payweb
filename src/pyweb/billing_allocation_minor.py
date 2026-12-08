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
