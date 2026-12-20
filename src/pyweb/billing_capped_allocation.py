"""Allocate integer minor units by weight without exceeding recipient capacity."""
from collections.abc import Mapping
from .billing_allocation_minor import allocate

def allocate_capped(total, weights, capacities):
    if type(total) is not int or not 0 <= total <= 10**15:
        raise ValueError("Invalid total")
    if not isinstance(weights,Mapping) or not isinstance(capacities,Mapping) or not 1 <= len(weights)<=1000 or weights.keys()!=capacities.keys():
        raise ValueError("Invalid recipient inventory")
    for key in weights:
        if not isinstance(key,str) or not key or len(key)>128 or type(weights[key]) is not int or not 0<=weights[key]<=10**15 or type(capacities[key]) is not int or not 0<=capacities[key]<=10**15:
            raise ValueError("Invalid allocation recipient")
    if sum(capacities[k] for k in weights if weights[k]>0)<total:
        raise ValueError("Insufficient weighted capacity")
    result=dict.fromkeys(sorted(weights),0)
    remaining=total
    active={k:weights[k] for k in weights if weights[k]>0 and capacities[k]>0}
    while remaining:
        proposed=allocate(remaining,active)
        saturated=[k for k in active if proposed[k]>capacities[k]-result[k]]
        if not saturated:
            for k,v in proposed.items():
                result[k]+=v
            break
        for k in saturated:
            amount=capacities[k]-result[k]
            result[k]+=amount
            remaining-=amount
            del active[k]
    return result
