def allocate_minor_units(total, weights):
    """Allocate nonnegative minor units proportionally with stable tie breaks."""
    if type(total) is not int or not 0<=total<2**63:
        raise ValueError("Invalid total")
    if not isinstance(weights,(list,tuple)) or not 1<=len(weights)<=1000 or any(type(w) is not int or not 0<=w<2**63 for w in weights):
        raise ValueError("Invalid weights")
    denominator=sum(weights)
    if not denominator:
        raise ValueError("Zero total weight")
    parts=[divmod(total*w,denominator) for w in weights]
    output=[p[0] for p in parts]
    order=sorted(range(len(weights)),key=lambda i:parts[i][1],reverse=True)
    for i in order[:total-sum(output)]:
        output[i]+=1
    return tuple(output)
