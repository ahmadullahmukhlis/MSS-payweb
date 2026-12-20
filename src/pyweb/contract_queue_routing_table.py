def _table(routes):
    if not isinstance(routes,dict) or len(routes)>10000 or any(not isinstance(k,str) or not k or not isinstance(v,str) or not v for k,v in routes.items()):
        raise ValueError("Invalid routes")
    return routes
def route_job(kind,routes,default=None):
    if not isinstance(kind,str) or not kind or (default is not None and (not isinstance(default,str) or not default)):
        raise ValueError("Invalid route")
    return _table(routes).get(kind,default)
def queue_names(routes):
    return tuple(sorted(set(_table(routes).values())))
def jobs_for_queue(queue,routes):
    return tuple(sorted(k for k,v in _table(routes).items() if v==queue))
def unrouted_jobs(kinds,routes):
    routes=_table(routes)
    return tuple(k for k in dict.fromkeys(kinds) if k not in routes)
def routing_counts(routes):
    routes=_table(routes)
    return {q:len(jobs_for_queue(q,routes)) for q in queue_names(routes)}
