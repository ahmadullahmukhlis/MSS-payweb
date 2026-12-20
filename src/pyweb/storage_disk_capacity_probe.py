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

