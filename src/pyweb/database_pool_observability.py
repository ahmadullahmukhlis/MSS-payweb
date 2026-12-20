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

