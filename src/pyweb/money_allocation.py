def allocate_minor(total, weights):
    if type(total) is not int or not weights or any(type(w) is not int or w<0 for w in weights) or not sum(weights):
        raise ValueError("Invalid allocation")
    pairs=[divmod(abs(total)*w,sum(weights)) for w in weights]
    values=[q for q,r in pairs]
    for i in sorted(range(len(weights)),key=lambda i:(-pairs[i][1],i))[:abs(total)-sum(values)]:
        values[i]+=1
    return tuple(-v if total<0 else v for v in values)
