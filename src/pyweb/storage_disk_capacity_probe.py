import shutil

def capacity(storage,*,minimum_free_bytes=0,maximum_used_basis_points=None,usage=None):
    if type(minimum_free_bytes) is not int or minimum_free_bytes<0 or (maximum_used_basis_points is not None and (type(maximum_used_basis_points) is not int or not 0<=maximum_used_basis_points<=10000)):raise ValueError("Invalid capacity threshold")
    probe=shutil.disk_usage if usage is None else usage
    if not callable(probe):raise TypeError("Expected capacity probe")
    total,used,free=probe(storage.root)
    if any(type(v) is not int or v<0 for v in (total,used,free)) or used+free>total:raise ValueError("Invalid capacity reading")
    ready=free>=minimum_free_bytes
    if maximum_used_basis_points is not None:
        ready=ready and total>0 and used*10000<=total*maximum_used_basis_points
    return {"total":total,"used":used,"free":free,"ready":ready}

def validate_capacity(result):
    if not isinstance(result,dict) or type(result.get("ready")) is not bool or any(type(result.get(k)) is not int or result[k]<0 for k in ("total","used","free")) or result["used"]+result["free"]>result["total"]:raise ValueError("Invalid capacity")
    return result

def usage_ratio(result):
    r=validate_capacity(result)
    return r["used"]/r["total"] if r["total"] else None

def reserved_bytes(result):
    r=validate_capacity(result)
    return r["total"]-r["used"]-r["free"]

def usable_after_reserve(result,reserve):
    if type(reserve) is not int or reserve<0:raise ValueError("Invalid reserve")
    return max(0,validate_capacity(result)["free"]-reserve)

def can_store(result,size,*,reserve=0):
    if type(size) is not int or size<0 or type(reserve) is not int or reserve<0:raise ValueError("Invalid storage request")
    return validate_capacity(result)["free"]>=size+reserve

def require_capacity(result,size,*,reserve=0):
    if not can_store(result,size,reserve=reserve):raise OSError("Insufficient free storage")
    return result

def capacity_changes(previous,current):
    a=validate_capacity(previous);b=validate_capacity(current)
    return {k:b[k]-a[k] for k in ("total","used","free")}

def capacity_report(storage,*,reserve=0):
    result=capacity(storage,minimum_free_bytes=reserve)
    return {**result,"utilization":usage_ratio(result),"reserved_bytes":reserved_bytes(result),"usable_bytes":usable_after_reserve(result,reserve)}

def probe_disks(disks,*,reserve=0):
    if not isinstance(disks,dict) or not 1<=len(disks)<=100:raise ValueError("Invalid disk selection")
    return {name:capacity_report(storage,reserve=reserve) for name,storage in disks.items()}

def insufficient_disks(results,size,*,reserve=0):
    return tuple(sorted(n for n,r in results.items() if not can_store(r,size,reserve=reserve)))


def capacity_basis_points(result):
    r=validate_capacity(result)
    return r['used']*10000//r['total'] if r['total'] else None


def capacity_free_ratio(result):
    r=validate_capacity(result)
    return r['free']/r['total'] if r['total'] else None


def capacity_project(result,size,*,reserve=0):
    r=validate_capacity(result);require_capacity(r,size,reserve=reserve)
    return {**r,'used':r['used']+size,'free':r['free']-size}


def capacity_release(result,size):
    r=validate_capacity(result)
    if type(size) is not int or not 0<=size<=r['used']: raise ValueError('Invalid released bytes')
    return {**r,'used':r['used']-size,'free':r['free']+size}


def capacity_candidates(results,size,*,reserve=0):
    if not isinstance(results,dict) or len(results)>100: raise ValueError('Invalid disk inventory')
    return tuple(sorted((k for k,v in results.items() if v.get('ready') is True and can_store(v,size,reserve=reserve)),key=lambda k:(-results[k]['free'],k)))


def select_capacity_disk(results,size,*,reserve=0):
    rows=capacity_candidates(results,size,reserve=reserve)
    if not rows: raise OSError('No eligible disk')
    return rows[0]


def capacity_allocation(results,sizes,*,reserve=0):
    from itertools import islice
    if not isinstance(results,dict) or len(results)>100: raise ValueError('Invalid disks')
    rows={k:dict(validate_capacity(v)) for k,v in results.items()};sizes=tuple(islice(sizes,1001))
    if len(sizes)>1000: raise ValueError('Allocation budget exceeded')
    plan=[]
    for size in sizes:
        k=select_capacity_disk(rows,size,reserve=reserve);rows[k]=capacity_project(rows[k],size,reserve=reserve);plan.append(k)
    return {'disks':tuple(plan),'remaining':rows}


def capacity_fleet_totals(results):
    if not isinstance(results,dict) or len(results)>100: raise ValueError('Invalid inventory')
    rows=[validate_capacity(v) for v in results.values()]
    return {k:sum(v[k] for v in rows) for k in ('total','used','free')}


def capacity_threshold_report(result,*,minimum_free=0,maximum_used_bps=10000):
    r=validate_capacity(result)
    if type(minimum_free) is not int or minimum_free<0 or type(maximum_used_bps) is not int or not 0<=maximum_used_bps<=10000: raise ValueError('Invalid thresholds')
    return {'free_ok':r['free']>=minimum_free,'usage_ok':r['total']>0 and r['used']*10000<=r['total']*maximum_used_bps}


def capacity_write_plan(results,objects,*,reserve=0):
    if not isinstance(objects,dict) or len(objects)>1000 or any(not isinstance(k,str) or not k for k in objects): raise ValueError('Invalid object inventory')
    plan=capacity_allocation(results,objects.values(),reserve=reserve)
    return dict(zip(objects,plan['disks'],strict=True))

def capacity_validate_plan(results,objects,plan,*,reserve=0):
    if not isinstance(results,dict) or len(results)>100 or not isinstance(objects,dict) or len(objects)>1000 or not isinstance(plan,dict) or plan.keys()!=objects.keys(): raise ValueError('Invalid write plan')
    state={k:dict(validate_capacity(v)) for k,v in results.items()}
    for key,size in objects.items():
        disk=plan[key]
        if disk not in state or state[disk]['ready'] is not True: raise ValueError('Unavailable disk')
        state[disk]=capacity_project(state[disk],size,reserve=reserve)
    return state

def capacity_plan_bytes(objects,plan):
    if not isinstance(objects,dict) or not isinstance(plan,dict) or plan.keys()!=objects.keys() or len(objects)>1000 or any(type(v) is not int or v<0 for v in objects.values()) or any(not isinstance(v,str) or not v for v in plan.values()): raise ValueError('Invalid plan')
    result={}
    for k,n in objects.items(): result[plan[k]]=result.get(plan[k],0)+n
    return result

def capacity_plan_objects(objects,plan):
    capacity_plan_bytes(objects,plan);result={}
    for k,disk in plan.items(): result.setdefault(disk,[]).append(k)
    return {k:tuple(v) for k,v in result.items()}

def capacity_plan_report(results,objects,plan,*,reserve=0):
    remaining=capacity_validate_plan(results,objects,plan,reserve=reserve)
    return {'bytes_by_disk':capacity_plan_bytes(objects,plan),'remaining':remaining,'objects':len(objects)}

def capacity_verified_write_plan(results,objects,*,reserve=0):
    plan=capacity_write_plan(results,objects,reserve=reserve)
    capacity_validate_plan(results,objects,plan,reserve=reserve)
    return plan

def capacity_ready_disks(results):
    if not isinstance(results,dict) or len(results)>100: raise ValueError('Invalid disk inventory')
    return tuple(sorted(k for k,v in results.items() if validate_capacity(v)['ready']))

def capacity_fleet_usable(results,*,reserve=0):
    ready=capacity_ready_disks(results)
    return sum(usable_after_reserve(results[k],reserve) for k in ready)

def capacity_plan_minimum_free(results,objects,plan,*,reserve=0):
    remaining=capacity_validate_plan(results,objects,plan,reserve=reserve)
    return min((v['free'] for v in remaining.values()),default=None)

def capacity_require_disk_set(results,names):
    if not isinstance(names,(list,tuple)) or len(names)>100 or any(not isinstance(v,str) for v in names): raise ValueError('Invalid disk selection')
    if not set(names)<=set(capacity_ready_disks(results)): raise OSError('Required disk unavailable')
    return tuple(dict.fromkeys(names))

def capacity_plan_delta(results,objects,plan,*,reserve=0):
    after=capacity_validate_plan(results,objects,plan,reserve=reserve)
    return {k:capacity_changes(v,after[k]) for k,v in results.items()}
