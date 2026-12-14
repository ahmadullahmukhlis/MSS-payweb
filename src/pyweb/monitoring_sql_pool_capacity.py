def pool_snapshot(db):
    pool=db.engine.pool
    result={"type":type(pool).__name__}
    for name in ("size","checkedin","checkedout","overflow"):
        method=getattr(pool,name,None)
        if callable(method):
            value=method()
            if type(value) is int:result[name]=value
    return result
