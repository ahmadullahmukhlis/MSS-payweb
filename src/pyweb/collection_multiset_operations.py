from collections import Counter

def bag_counts(items):
    return Counter(items)


def bag_intersection(a,b):
    return list((Counter(a)&Counter(b)).elements())


def bag_union(a,b):
    return list((Counter(a)|Counter(b)).elements())


def bag_difference(a,b):
    return list((Counter(a)-Counter(b)).elements())


def bag_sum(a,b):
    return list((Counter(a)+Counter(b)).elements())


def bag_equal(a,b):
    return Counter(a)==Counter(b)


def bag_contains(a,b):
    return not (Counter(b)-Counter(a))


def bag_disjoint(a,b):
    return not (Counter(a)&Counter(b))


def bag_symmetric_difference(a,b):
    left,right=Counter(a),Counter(b)
    return list((left-right).elements())+list((right-left).elements())


def bag_duplicates(items):
    return {key:n for key,n in Counter(items).items() if n>1}

def bag_shortages(actual,expected):
    return dict(Counter(expected)-Counter(actual))

def bag_surpluses(actual,expected):
    return dict(Counter(actual)-Counter(expected))

def bag_reconcile(actual,expected):
    a,b=Counter(actual),Counter(expected)
    return {"shortages":dict(b-a),"surpluses":dict(a-b),"matched":dict(a&b)}

def bag_require_counts(items,counts):
    if not isinstance(counts,dict) or any(type(n) is not int or n<0 for n in counts.values()): raise ValueError("Invalid counts")
    actual=Counter(items)
    if any(actual[k]!=v for k,v in counts.items()): raise ValueError("Multiplicity mismatch")
    return actual

def bag_scale(items,factor,*,maximum=100000):
    if type(factor) is not int or factor<0 or type(maximum) is not int or not 0<=maximum<=1000000: raise ValueError("Invalid scale")
    counts=Counter(items)
    if sum(counts.values())*factor>maximum: raise ValueError("Multiplicity budget exceeded")
    return dict((k,v*factor) for k,v in counts.items() if factor)

def bag_expand(counts,*,maximum=10000):
    if not isinstance(counts,dict) or any(type(v) is not int or v<0 for v in counts.values()) or type(maximum) is not int or not 0<=maximum<=1000000 or sum(counts.values())>maximum: raise ValueError("Invalid multiplicities")
    return list(Counter(counts).elements())

def bag_jaccard(left,right):
    a,b=Counter(left),Counter(right); union=sum((a|b).values())
    return sum((a&b).values())/union if union else 1.0

def bag_top(items,limit=10):
    if type(limit) is not int or not 0<=limit<=10000: raise ValueError("Invalid limit")
    return tuple(Counter(items).most_common(limit))

def bag_unique_items(items):
    return tuple(k for k,n in Counter(items).items() if n==1)

def bag_partition(items,*,minimum=2):
    if type(minimum) is not int or minimum<1: raise ValueError("Invalid multiplicity threshold")
    counts=Counter(items)
    return {"frequent":{k:v for k,v in counts.items() if v>=minimum},"rare":{k:v for k,v in counts.items() if v<minimum}}

def bag_validate_counts(counts,*,maximum=1000000):
    if not isinstance(counts,dict) or type(maximum) is not int or not 0<=maximum<=1000000 or any(type(v) is not int or v<0 for v in counts.values()) or sum(counts.values())>maximum:raise ValueError('Invalid counts')
    return {k:v for k,v in counts.items() if v}

def bag_count_delta(before,after):
    a,b=bag_validate_counts(before),bag_validate_counts(after)
    return {k:b.get(k,0)-a.get(k,0) for k in dict.fromkeys((*a,*b)) if a.get(k,0)!=b.get(k,0)}

def bag_apply_delta(counts,delta,*,maximum=1000000):
    a=bag_validate_counts(counts,maximum=maximum)
    if not isinstance(delta,dict) or any(type(v) is not int for v in delta.values()):raise ValueError('Invalid delta')
    for k,v in delta.items():a[k]=a.get(k,0)+v
    return bag_validate_counts(a,maximum=maximum)

def bag_transfer(source,target,counts,*,maximum=1000000):
    a,b,c=map(bag_validate_counts,(source,target,counts))
    return bag_apply_delta(a,{k:-v for k,v in c.items()},maximum=maximum),bag_apply_delta(b,c,maximum=maximum)

def bag_counts_merge(*inventories,maximum=1000000):
    result={}
    for inventory in inventories:result=bag_apply_delta(result,bag_validate_counts(inventory),maximum=maximum)
    return result

def bag_reserve(inventory,requested):
    return bag_apply_delta(inventory,{k:-v for k,v in bag_validate_counts(requested).items()})

def bag_capacity(inventory,requested):
    a,b=bag_validate_counts(inventory),bag_validate_counts(requested)
    if not b:raise ValueError('Empty reservation')
    return min(a.get(k,0)//v for k,v in b.items())

def bag_fulfillment(inventory,requested):
    a,b=bag_validate_counts(inventory),bag_validate_counts(requested)
    matched={k:min(a.get(k,0),v) for k,v in b.items()}
    return {'fulfilled':bag_validate_counts(matched),'unfilled':bag_apply_delta(b,{k:-v for k,v in matched.items()}),'remaining':bag_apply_delta(a,{k:-v for k,v in matched.items()})}

def bag_weighted_total(counts,weights):
    from decimal import Decimal
    rows=bag_validate_counts(counts)
    if not isinstance(weights,dict) or not rows.keys()<=weights.keys():raise ValueError('Missing weight')
    result=Decimal(0)
    for k,n in rows.items():
        v=Decimal(str(weights[k]))
        if not v.is_finite() or v<0:raise ValueError('Invalid weight')
        result+=v*n
    return result

def bag_compare_exchange(counts,expected,delta,*,maximum=1000000):
    a,b=bag_validate_counts(counts,maximum=maximum),bag_validate_counts(expected,maximum=maximum)
    if a!=b:raise ValueError('Inventory changed')
    return bag_apply_delta(a,delta,maximum=maximum)


def bounded_bag_counts(items,*,maximum=100000):
    """Count actual iterable elements, rather than interpreting mappings as counts."""
    from itertools import islice
    if type(maximum) is not int or not 0<=maximum<=1000000:
        raise ValueError("Invalid multiplicity budget")
    result=Counter()
    for i,item in enumerate(islice(items,maximum+1)):
        if i>=maximum:raise ValueError("Multiplicity input budget exceeded")
        result[item]+=1
    return result


def bounded_bag_pair(left,right,*,maximum=100000):
    a=bounded_bag_counts(left,maximum=maximum)
    b=bounded_bag_counts(right,maximum=maximum-sum(a.values()))
    return a,b


def bag_allocate_requests(inventory, requests, *, all_or_nothing=False,
                          maximum_requests=1000, maximum=1000000):
    """Allocate stock in request order without mutating input inventories.

    all_or_nothing applies per request: incomplete requests receive no items.
    """
    from itertools import islice
    if type(all_or_nothing) is not bool or type(maximum_requests) is not int or not 1 <= maximum_requests <= 10000:
        raise ValueError("Invalid allocation policy")
    remaining = bag_validate_counts(inventory, maximum=maximum)
    if isinstance(requests, (str, bytes, dict)):
        raise ValueError("Expected ordered request inventory")
    rows = tuple(islice(requests, maximum_requests + 1))
    if len(rows) > maximum_requests:
        raise ValueError("Request budget exceeded")
    validated = []
    seen = set()
    total_requested = 0
    for row in rows:
        if not isinstance(row, (tuple, list)) or len(row) != 2:
            raise ValueError("Expected request ID and counts")
        identity, counts = row
        if not isinstance(identity, str) or not 1 <= len(identity) <= 128 or identity in seen:
            raise ValueError("Invalid or duplicate request ID")
        seen.add(identity)
        counts = bag_validate_counts(counts, maximum=maximum)
        if not counts:
            raise ValueError("Empty allocation request")
        total_requested += sum(counts.values())
        if total_requested > maximum:
            raise ValueError("Requested stock budget exceeded")
        validated.append((identity, counts))
    allocations = {}
    for identity, counts in validated:
        if all_or_nothing and any(remaining.get(key, 0) < quantity for key, quantity in counts.items()):
            fulfilled, unfilled = {}, dict(counts)
        else:
            result = bag_fulfillment(remaining, counts)
            fulfilled, unfilled, remaining = result["fulfilled"], result["unfilled"], result["remaining"]
        allocations[identity] = {"fulfilled": fulfilled, "unfilled": unfilled,
                                 "complete": not unfilled}
    allocated = sum(sum(row["fulfilled"].values()) for row in allocations.values())
    return {"allocations": allocations, "remaining": remaining,
            "requested_total": total_requested, "allocated_total": allocated,
            "unfilled_total": total_requested - allocated}
