from sqlalchemy import select,func
from .queue import Job
ACTIVE=("pending","waiting","running")

def _valid_name(value):
    return isinstance(value,str) and 1<=len(value)<=200 and bool(value.strip()) and not any(ord(c)<32 or ord(c)==127 for c in value)

def audit_page(queue,*,limit=100,after=None,states=ACTIVE):
    if type(limit) is not int or not 1<=limit<=1000 or (after is not None and not _valid_name(after)) or not isinstance(states,(tuple,list)) or not 1<=len(states)<=3 or any(not isinstance(state,str) or state not in ACTIVE for state in states) or len(set(states))!=len(states):
        raise ValueError("Invalid audit page")
    registered=registered_names(queue)
    return _audit_page(queue,registered,limit,after,tuple(states))

def _audit_page(queue,registered,limit,after,states):
    with queue.db.transaction() as s:
        stmt=select(Job.name,func.count()).where(Job.state.in_(states)).group_by(Job.name)
        if registered: stmt=stmt.where(Job.name.not_in(registered))
        if after is not None: stmt=stmt.where(Job.name>after)
        result=s.execute(stmt.order_by(Job.name).limit(limit+1))
        try:rows=result.all()
        finally:result.close()
    items=dict(rows[:limit])
    return {"items":items,"next_cursor":rows[limit-1][0] if len(rows)>limit else None}

def unregistered_jobs(queue,*,limit=100):
    return audit_page(queue,limit=limit)["items"]

def _handler_names(names):
    from itertools import islice
    from collections.abc import Mapping
    if isinstance(names,(str,bytes,Mapping)):raise ValueError("Expected handler collection")
    try:rows=tuple(islice(iter(names),10001))
    except TypeError:raise ValueError("Invalid handler inventory") from None
    if len(rows)>10000 or any(not _valid_name(n) for n in rows):raise ValueError("Invalid handler inventory")
    return set(rows)

def registered_names(queue):
    return tuple(sorted(_handler_names(queue.handlers.keys())))

def has_handler(queue,name):
    return isinstance(name,str) and name in queue.handlers

def missing_handlers(queue,names):
    return tuple(sorted(_handler_names(names)-set(registered_names(queue))))

def require_handlers(queue,names):
    missing=missing_handlers(queue,names)
    if missing:raise ValueError("Required queue handlers missing")
    return True

def unused_handlers(queue,names):
    return tuple(sorted(set(registered_names(queue))-_handler_names(names)))

def registry_coverage(queue,expected):
    expected=_handler_names(expected)
    registered=set(registered_names(queue))
    return {"required":len(expected),"registered":len(expected & registered),"missing":len(expected-registered),"extra":len(registered-expected)}

def orphan_job_count(queue,*,limit=100,max_pages=100):
    return sum(handler_orphan_inventory(queue,limit=limit,max_pages=max_pages).values())

def orphan_handler_names(queue,*,limit=100,max_pages=100):
    return tuple(sorted(handler_orphan_inventory(queue,limit=limit,max_pages=max_pages)))

def orphan_registry_report(queue,*,limit=100):
    page=audit_page(queue,limit=limit)
    missing=page["items"]
    return {"registered_handlers":len(registered_names(queue)),"orphan_handlers":len(missing),"orphan_jobs":sum(missing.values()),"sample":missing,"limit":limit,"complete":page["next_cursor"] is None,"next_cursor":page["next_cursor"]}

def registry_ready(queue,required=()):
    return not missing_handlers(queue,required) and not unregistered_jobs(queue,limit=1)

def handler_count(queue):
    return len(registered_names(queue))

def handlers_present(queue,names):
    return tuple(sorted(_handler_names(names)&set(registered_names(queue))))

def handlers_all(queue,names):
    return not missing_handlers(queue,names)

def handlers_any(queue,names):
    return bool(handlers_present(queue,names))

def handler_prefix(queue,prefix):
    if not isinstance(prefix,str): raise ValueError('Invalid prefix')
    return tuple(k for k in registered_names(queue) if k.startswith(prefix))

def handler_coverage_ratio(queue,names):
    from fractions import Fraction
    report=registry_coverage(queue,names)
    return Fraction(report['registered'],report['required']) if report['required'] else None

def handler_inventory_diff(previous,current):
    a,b=map(_handler_names,(previous,current))
    return {'added':tuple(sorted(b-a)),'removed':tuple(sorted(a-b)),'retained':tuple(sorted(a&b))}

def handler_contract_report(queue,expected):
    names=_handler_names(expected)
    return {**registry_coverage(queue,names),'missing_names':missing_handlers(queue,names),'extra_names':unused_handlers(queue,names)}

def handler_require_exact(queue,expected):
    report=handler_contract_report(queue,expected)
    if report['missing'] or report['extra']: raise ValueError('Handler inventory mismatch')
    return registered_names(queue)

def audit_pages(queue,*,limit=100,max_pages=100,states=ACTIVE):
    if type(max_pages) is not int or not 1<=max_pages<=1000: raise ValueError('Invalid page budget')
    if type(limit) is not int or not 1<=limit<=1000 or not isinstance(states,(list,tuple)) or not 1<=len(states)<=3 or any(not isinstance(s,str) or s not in ACTIVE for s in states) or len(set(states))!=len(states):raise ValueError("Invalid audit page")
    registered=registered_names(queue);states=tuple(states)
    after=None
    for _ in range(max_pages):
        page=_audit_page(queue,registered,limit,after,states)
        yield page
        cursor=page['next_cursor']
        if cursor is None: return
        if after is not None and cursor<=after: raise RuntimeError('Audit cursor did not advance')
        after=cursor
    raise RuntimeError('Audit page budget exceeded')

def handler_registry_digest(names):
    import hashlib,json
    return hashlib.sha256(json.dumps(sorted(_handler_names(names))).encode()).hexdigest()

def handler_registry_verify(queue,digest):
    import hmac
    import re
    if not isinstance(digest,str) or not re.fullmatch(r"[0-9a-f]{64}",digest) or not hmac.compare_digest(handler_registry_digest(registered_names(queue)),digest):raise ValueError('Registry mismatch')
    return registered_names(queue)

def handler_registry_manifest(queue):
    rows=registered_names(queue)
    return {'handlers':rows,'digest':handler_registry_digest(rows)}

def handler_manifest_validate(manifest):
    if not isinstance(manifest,dict) or set(manifest)!={'handlers','digest'}:raise ValueError('Invalid manifest')
    inventory=manifest['handlers']
    if not isinstance(inventory,(list,tuple)):raise ValueError('Invalid manifest handlers')
    rows=tuple(sorted(_handler_names(inventory)))
    if len(rows)!=len(inventory) or manifest['digest']!=handler_registry_digest(rows):raise ValueError('Manifest mismatch')
    return rows

def handler_manifest_compare(queue,manifest):
    return handler_inventory_diff(handler_manifest_validate(manifest),registered_names(queue))

def handler_registry_require_retained(queue,manifest):
    rows=handler_manifest_validate(manifest)
    if missing_handlers(queue,rows):raise RuntimeError('Required handler removed')
    return registered_names(queue)

def handler_orphan_inventory(queue,*,limit=100,max_pages=100,states=ACTIVE):
    result={}
    for page in audit_pages(queue,limit=limit,max_pages=max_pages,states=states):
        if result.keys()&page['items'].keys():raise RuntimeError('Repeated audit rows')
        result.update(page['items'])
    return result

def handler_removal_plan(queue,expected,*,limit=100,max_pages=100):
    wanted=_handler_names(expected);current=set(registered_names(queue))
    orphans=handler_orphan_inventory(queue,limit=limit,max_pages=max_pages)
    return {'removed':tuple(sorted(current-wanted)),'missing':tuple(sorted(wanted-current)),'existing_orphans':orphans}

def handler_registry_release_report(queue,manifest,*,limit=100,max_pages=100):
    changes=handler_manifest_compare(queue,manifest);orphans=handler_orphan_inventory(queue,limit=limit,max_pages=max_pages)
    return {'ready':not changes['removed'] and not orphans,'changes':changes,'orphan_jobs':sum(orphans.values())}

def handler_registry_release_gate(queue,manifest,**options):
    row=handler_registry_release_report(queue,manifest,**options)
    if not row['ready']:raise RuntimeError('Queue release denied')
    return row

def handler_dependency_graph(queue,dependencies):
    if not isinstance(dependencies,dict) or len(dependencies)>1000:raise ValueError('Invalid dependency graph')
    known=set(registered_names(queue));graph={}
    for name,values in dependencies.items():
        if name not in known:raise ValueError('Unregistered handler')
        graph[name]=tuple(sorted(_handler_names(values)))
    return graph

def handler_dependency_missing(queue,dependencies):
    graph=handler_dependency_graph(queue,dependencies);known=set(registered_names(queue))
    return {k:tuple(v for v in values if v not in known) for k,values in graph.items() if set(values)-known}

def _require_known_dependencies(graph,known):
    if any(v not in known for values in graph.values() for v in values):raise ValueError("Missing dependency")

def handler_dependency_order(queue,dependencies):
    from graphlib import TopologicalSorter
    graph=handler_dependency_graph(queue,dependencies)
    _require_known_dependencies(graph,set(registered_names(queue)))
    return tuple(TopologicalSorter(graph).static_order())

def handler_dependency_layers(queue,dependencies):
    from graphlib import TopologicalSorter
    graph=handler_dependency_graph(queue,dependencies)
    _require_known_dependencies(graph,set(registered_names(queue)))
    sorter=TopologicalSorter(graph);sorter.prepare();layers=[]
    while sorter.is_active():
        ready=tuple(sorted(sorter.get_ready()));layers.append(ready);sorter.done(*ready)
    return tuple(layers)

def handler_dependency_ready(queue,dependencies):
    from graphlib import CycleError
    try:handler_dependency_order(queue,dependencies);return True
    except (ValueError,CycleError):return False

def handler_dependency_direct(queue,dependencies,name):
    graph=handler_dependency_graph(queue,dependencies)
    return graph.get(name,())

def handler_dependency_dependents(queue,dependencies,name):
    return tuple(sorted(k for k,values in handler_dependency_graph(queue,dependencies).items() if name in values))

def handler_dependency_closure(queue,dependencies,name):
    graph=handler_dependency_graph(queue,dependencies)
    if name not in registered_names(queue):raise ValueError('Unknown handler')
    from graphlib import TopologicalSorter
    _require_known_dependencies(graph,set(registered_names(queue)))
    tuple(TopologicalSorter(graph).static_order())
    seen=set();stack=list(graph.get(name,()))
    while stack:
        value=stack.pop()
        if value not in seen:seen.add(value);stack.extend(graph.get(value,()))
    return tuple(sorted(seen))

def handler_dependency_report(queue,dependencies):
    from graphlib import TopologicalSorter,CycleError
    graph=handler_dependency_graph(queue,dependencies);known=set(registered_names(queue))
    missing={k:tuple(v for v in values if v not in known) for k,values in graph.items() if set(values)-known}
    try:tuple(TopologicalSorter(graph).static_order());ready=not missing
    except CycleError:ready=False
    return {"handlers":len(graph),"edges":sum(map(len,graph.values())),"missing":missing,"ready":ready}

def handler_dependency_require(queue,dependencies):
    from graphlib import CycleError
    try:return handler_dependency_order(queue,dependencies)
    except (ValueError,CycleError):raise RuntimeError("Handler dependency graph not ready") from None

def handler_removal_backlog(queue,expected):
    """Report active jobs that would be orphaned by the proposed handler removal."""
    wanted=_handler_names(expected);removed=set(registered_names(queue))-wanted
    if not removed:return {}
    counts={}
    names=tuple(sorted(removed))
    with queue.db.transaction() as session:
        for start in range(0,len(names),500):
            statement=select(Job.name,func.count()).where(Job.name.in_(names[start:start+500]),Job.state.in_(ACTIVE)).group_by(Job.name)
            result=session.execute(statement)
            try:counts.update(dict(result.all()))
            finally:result.close()
    return dict(sorted(counts.items()))

def handler_require_removal_safe(queue,expected):
    expected=_handler_names(expected)
    if handler_removal_backlog(queue,expected):raise RuntimeError("Active jobs require removed handlers")
    return tuple(sorted(expected))
