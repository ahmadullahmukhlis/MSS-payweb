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

def weighted_capacity(weights,capacities):
    allocate_capped(0,weights,capacities)
    return sum(capacities[k] for k in weights if weights[k]>0)

def capacity_remaining(parts,capacities):
    if not isinstance(parts,Mapping) or not isinstance(capacities,Mapping) or parts.keys()!=capacities.keys() or any(type(v) is not int or type(capacities[k]) is not int or not 0<=v<=capacities[k] for k,v in parts.items()): raise ValueError('Invalid allocated capacity')
    return {k:capacities[k]-v for k,v in parts.items()}

def capacity_saturated(parts,capacities):
    return tuple(sorted(k for k,v in capacity_remaining(parts,capacities).items() if not v))

def capacity_can_allocate(total,weights,capacities):
    if type(total) is not int or not 0<=total<=10**15: raise ValueError('Invalid total')
    return total<=weighted_capacity(weights,capacities)

def capacity_shortfall(total,weights,capacities):
    if type(total) is not int or not 0<=total<=10**15: raise ValueError('Invalid total')
    return max(0,total-weighted_capacity(weights,capacities))

def capacity_plan(total,weights,capacities):
    parts=allocate_capped(total,weights,capacities)
    return {'parts':parts,'remaining':capacity_remaining(parts,capacities),'saturated':capacity_saturated(parts,capacities)}

def capacity_utilization(parts,capacities):
    from fractions import Fraction
    capacity_remaining(parts,capacities)
    return {k:Fraction(v,capacities[k]) if capacities[k] else None for k,v in parts.items()}

def capacity_require_allocation(total,parts,weights,capacities):
    capacity_remaining(parts,capacities);allocate_capped(0,weights,capacities)
    if type(total) is not int or sum(parts.values())!=total or any(v and not weights[k] for k,v in parts.items()): raise ValueError('Invalid allocation')
    return dict(parts)

def capacity_allocate_increment(additional,parts,weights,capacities):
    remaining=capacity_remaining(parts,capacities)
    more=allocate_capped(additional,weights,remaining)
    return {k:parts[k]+more[k] for k in parts}

def capacity_release(parts,capacities,releases):
    capacity_remaining(parts,capacities)
    if not isinstance(releases,Mapping) or not releases.keys()<=parts.keys() or any(type(v) is not int or not 0<=v<=parts[k] for k,v in releases.items()): raise ValueError('Invalid release')
    return {k:v-releases.get(k,0) for k,v in parts.items()}

def allocation_batch(totals,weights,capacities):
    from itertools import islice
    rows=tuple(islice(totals,101))
    if len(rows)>100 or any(type(v) is not int or not 0<=v<=10**15 for v in rows):raise ValueError('Invalid totals')
    remaining=dict(capacities);out=[]
    for total in rows:
        parts=allocate_capped(total,weights,remaining);out.append(parts);remaining=capacity_remaining(parts,remaining)
    return tuple(out)

def allocation_batch_total(rows,weights,capacities):
    allocate_capped(0,weights,capacities)
    if not isinstance(rows,(list,tuple)) or len(rows)>100:raise ValueError('Invalid allocations')
    parts=dict.fromkeys(weights,0)
    for row in rows:
        capacity_require_allocation(sum(row.values()),row,weights,capacity_remaining(parts,capacities))
        for k,v in row.items():parts[k]+=v
    return parts

def allocation_batch_report(totals,weights,capacities):
    rows=allocation_batch(totals,weights,capacities);parts=allocation_batch_total(rows,weights,capacities)
    return {'allocations':rows,'allocated':parts,'remaining':capacity_remaining(parts,capacities)}

def allocation_release_plan(parts,capacities,releases):
    after=capacity_release(parts,capacities,releases)
    return {'before':dict(parts),'after':after,'released':sum(parts.values())-sum(after.values())}

def allocation_transfer(parts,weights,capacities,source,target,amount):
    capacity_require_allocation(sum(parts.values()),parts,weights,capacities)
    if source not in parts or target not in parts or source==target or type(amount) is not int or not 0<=amount<=parts[source] or not weights[target] or parts[target]+amount>capacities[target]:raise ValueError('Invalid transfer')
    result=dict(parts);result[source]-=amount;result[target]+=amount
    return result

def allocation_capacity_reduce(parts,weights,capacities,new_capacities):
    capacity_require_allocation(sum(parts.values()),parts,weights,capacities)
    allocate_capped(0,weights,new_capacities)
    retained={k:min(v,new_capacities[k]) for k,v in parts.items()};extra=sum(parts.values())-sum(retained.values())
    return capacity_allocate_increment(extra,retained,weights,new_capacities)

def allocation_difference(before,after,capacities):
    capacity_remaining(before,capacities);capacity_remaining(after,capacities)
    return {k:after[k]-before[k] for k in before}

def allocation_require_conserved(before,after,weights,capacities):
    total=sum(before.values());capacity_require_allocation(total,before,weights,capacities)
    return capacity_require_allocation(total,after,weights,capacities)

def allocation_named_requests(requests,weights,capacities):
    if not isinstance(requests,dict) or len(requests)>100 or any(not isinstance(k,str) or not k for k in requests):raise ValueError('Invalid requests')
    return dict(zip(requests,allocation_batch(requests.values(),weights,capacities)))

def allocation_authorized_requests(requests,weights,capacities,*,actor,authorize):
    from .orm_tools import sync_call
    rows=allocation_named_requests(requests,weights,capacities)
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,k,dict(v)) is not True for k,v in rows.items()):raise PermissionError('Allocation denied')
    return rows
