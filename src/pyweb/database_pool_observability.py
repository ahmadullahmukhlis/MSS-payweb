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
