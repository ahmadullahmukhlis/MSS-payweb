def _validate(demand,capacity):
    if not isinstance(demand,(tuple,list)) or len(demand)>10000 or any(type(n) is not int or not 0<=n<2**63 for n in demand) or type(capacity) is not int or not 0<=capacity<2**63:
        raise ValueError("Invalid demand")
def fair_allocations(demand,capacity):
    _validate(demand,capacity)
    remaining=min(capacity,sum(demand))
    low,high=0,max(demand,default=0)
    while low<high:
        mid=(low+high+1)//2
        if sum(min(n,mid) for n in demand)<=remaining:
            low=mid
        else:
            high=mid-1
    result=[min(n,low) for n in demand]
    extra=remaining-sum(result)
    for i,n in enumerate(demand):
        if extra and result[i]<n:
            result[i]+=1
            extra-=1
    return tuple(result)
def unmet_demand(demand,capacity):
    return tuple(n-a for n,a in zip(demand,fair_allocations(demand,capacity)))
def spare_capacity(demand,capacity):
    return capacity-sum(fair_allocations(demand,capacity))
def fully_served(demand,capacity):
    return not any(unmet_demand(demand,capacity))
def allocation_ratio(demand,capacity):
    allocated=sum(fair_allocations(demand,capacity))
    return allocated/sum(demand) if sum(demand) else 1.0
