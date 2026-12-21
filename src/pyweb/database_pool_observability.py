def pool_snapshot(db,*,include_utilization=False):
    if type(include_utilization) is not bool:raise ValueError("Invalid pool policy")
    pool=db.engine.pool
    result={"type":type(pool).__name__}
    for name in ("size","checkedin","checkedout","overflow"):
        method=getattr(pool,name,None)
        if callable(method):result[name]=method()
    if include_utilization:
        size=result.get("size")
        out=result.get("checkedout")
        result["utilization_basis_points"]=out*10000//size if type(size) is int and size>0 and type(out) is int and out>=0 else None
    return result

def pool_ready(db,*,max_checkedout):
    if type(max_checkedout) is not int or max_checkedout<0:raise ValueError("Invalid checkout threshold")
    data=pool_snapshot(db)
    value=data.get("checkedout")
    return type(value) is int and 0<=value<=max_checkedout

def pool_capacity(snapshot):
    value=snapshot.get("size")
    return value if type(value) is int and value>0 else None

def checked_out(snapshot):
    value=snapshot.get("checkedout")
    return value if type(value) is int and value>=0 else None

def pool_utilization(snapshot):
    size=pool_capacity(snapshot);used=checked_out(snapshot)
    return used/size if size is not None and used is not None else None

def overflow_connections(snapshot):
    value=snapshot.get("overflow")
    return max(0,value) if type(value) is int else None

def pool_saturated(snapshot):
    ratio=pool_utilization(snapshot)
    return None if ratio is None else ratio>=1

def pool_changes(previous,current):
    if previous.get("type")!=current.get("type"):raise ValueError("Different pool types")
    return {k:current[k]-previous[k] for k in ("size","checkedin","checkedout","overflow") if type(previous.get(k)) is int and type(current.get(k)) is int}

def pool_report(snapshot):
    return {"type":snapshot.get("type"),"capacity":pool_capacity(snapshot),"checked_out":checked_out(snapshot),"utilization":pool_utilization(snapshot),"overflow":overflow_connections(snapshot),"saturated":pool_saturated(snapshot)}

def database_pool_report(db):
    return pool_report(pool_snapshot(db))

def require_pool_budget(snapshot,maximum):
    import math
    if type(maximum) not in (float,int) or not math.isfinite(maximum) or maximum<0:raise ValueError("Invalid utilization budget")
    value=pool_utilization(snapshot)
    if value is None or value>maximum:raise RuntimeError("Pool utilization unavailable or over budget")
    return snapshot

def pool_summary(snapshots):
    if not isinstance(snapshots,dict) or len(snapshots)>100:raise ValueError("Invalid pool selection")
    reports={name:pool_report(value) for name,value in snapshots.items()}
    return {"pools":reports,"saturated":tuple(sorted(n for n,r in reports.items() if r["saturated"] is True)),"unknown":tuple(sorted(n for n,r in reports.items() if r["saturated"] is None))}

def pool_headroom(snapshot):
    size,used=pool_capacity(snapshot),checked_out(snapshot)
    return None if size is None or used is None else max(0,size-used)

def pool_checkout_budget(snapshot,maximum):
    if type(maximum) is not int or maximum<0: raise ValueError("Invalid checkout budget")
    used=checked_out(snapshot)
    return {"ready":used is not None and used<=maximum,"used":used,"remaining":None if used is None else max(0,maximum-used)}

def pool_overflow_budget(snapshot,maximum):
    if type(maximum) is not int or maximum<0: raise ValueError("Invalid overflow budget")
    used=overflow_connections(snapshot)
    return {"ready":used is not None and used<=maximum,"overflow":used}

def pool_inventory(databases):
    if not isinstance(databases,dict) or not 1<=len(databases)<=100 or any(not isinstance(k,str) or not k for k in databases): raise ValueError("Invalid database inventory")
    return {k:pool_snapshot(v) for k,v in databases.items()}

def pool_total_capacity(snapshots):
    pool_summary(snapshots)
    values=[pool_capacity(v) for v in snapshots.values()]
    return sum(values) if all(v is not None for v in values) else None

def pool_total_checked_out(snapshots):
    pool_summary(snapshots)
    values=[checked_out(v) for v in snapshots.values()]
    return sum(values) if all(v is not None for v in values) else None

def pool_fleet_utilization(snapshots):
    capacity,used=pool_total_capacity(snapshots),pool_total_checked_out(snapshots)
    return used/capacity if capacity and used is not None else None

def pool_fleet_changes(previous,current):
    pool_summary(previous);pool_summary(current)
    return {"added":tuple(k for k in current if k not in previous),"removed":tuple(k for k in previous if k not in current),"changes":{k:pool_changes(previous[k],current[k]) for k in previous if k in current}}

def pool_threshold_report(snapshots,limits):
    import math
    pool_summary(snapshots)
    if not isinstance(limits,dict) or not set(limits)<=set(snapshots) or any(type(v) not in (int,float) or not math.isfinite(v) or v<0 for v in limits.values()): raise ValueError("Invalid pool thresholds")
    rows={k:pool_utilization(snapshots[k]) for k in limits}
    return {"ready":all(rows[k] is not None and rows[k]<=v for k,v in limits.items()),"utilization":rows}

def pool_operational_report(databases,limits):
    snapshots=pool_inventory(databases)
    return {**pool_summary(snapshots),"fleet_utilization":pool_fleet_utilization(snapshots),"thresholds":pool_threshold_report(snapshots,limits)}
