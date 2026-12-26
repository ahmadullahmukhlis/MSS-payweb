from itertools import islice
def guarded_task(task,checks,*,on_skip=None,fail_closed=False,maximum=32):
    if not callable(task) or (on_skip is not None and not callable(on_skip)): raise TypeError("Invalid task configuration")
    if type(fail_closed) is not bool or type(maximum) is not int or not 1<=maximum<=256: raise ValueError("Invalid readiness policy")
    checks=tuple(islice(checks,maximum+1))
    if len(checks)>maximum: raise ValueError("Dependency inventory exceeded")
    if not all(callable(check) for check in checks): raise TypeError("Invalid dependency check")
    def run():
        for check in checks:
            try: ready=check() is True
            except Exception:
                if not fail_closed: raise
                ready=False
            if not ready:
                if on_skip is not None: on_skip()
                return None
        return task()
    return run

def validate_checks(checks):
    if not isinstance(checks,dict) or len(checks)>100 or any(not isinstance(n,str) or not n or not callable(c) for n,c in checks.items()):raise ValueError("Invalid named checks")
    return dict(checks)

def check_outcomes(checks):
    return {name:check() is True for name,check in validate_checks(checks).items()}

def ready_dependencies(outcomes):
    return tuple(name for name,value in outcomes.items() if value is True)

def blocked_dependencies(outcomes):
    return tuple(name for name,value in outcomes.items() if value is not True)

def readiness_report(checks):
    outcomes=check_outcomes(checks)
    return {"ready":not blocked_dependencies(outcomes),"checks":outcomes,"blocked":blocked_dependencies(outcomes)}

def require_ready(checks):
    report=readiness_report(checks)
    if not report["ready"]:raise RuntimeError("Scheduler dependencies not ready")
    return report

def guarded_named_task(task,checks,*,on_skip=None):
    checks=validate_checks(checks)
    if not callable(task) or (on_skip is not None and not callable(on_skip)):raise TypeError("Invalid callbacks")
    def run():
        report=readiness_report(checks)
        if report["ready"]:return task()
        if on_skip is not None:on_skip(report)
    return run

def any_ready(checks):
    checks=validate_checks(checks)
    return any(check() is True for check in checks.values())

def guarded_alternative_task(task,checks):
    checks=validate_checks(checks)
    if not callable(task) or not checks:raise ValueError("Invalid alternative dependencies")
    def run():
        if any_ready(checks):return task()
    return run

def combine_checks(*groups):
    result={}
    for checks in groups:
        checks=validate_checks(checks)
        if result.keys() & checks.keys():raise ValueError("Duplicate dependency")
        result.update(checks)
    return validate_checks(result)

def dependency_check_result(check,*,fail_closed=True):
    import inspect
    if not callable(check) or type(fail_closed) is not bool: raise ValueError('Invalid dependency policy')
    try:
        result=check()
        if inspect.iscoroutine(result): result.close();raise TypeError('Async dependency requires async API')
        return result is True
    except Exception:
        if not fail_closed: raise
        return False

def dependency_safe_report(checks,*,fail_closed=True):
    rows={k:dependency_check_result(v,fail_closed=fail_closed) for k,v in validate_checks(checks).items()}
    return {'ready':all(rows.values()),'checks':rows,'blocked':blocked_dependencies(rows)}

def guarded_safe_task(task,checks,*,on_skip=None):
    checks=validate_checks(checks)
    if not callable(task) or on_skip is not None and not callable(on_skip): raise TypeError('Invalid callbacks')
    def run():
        report=dependency_safe_report(checks)
        if report['ready']: return task()
        if on_skip is not None: on_skip(report)
    return run

async def async_dependency_check(check,*,fail_closed=True):
    import inspect
    if not callable(check) or type(fail_closed) is not bool: raise ValueError('Invalid dependency policy')
    try:
        result=check()
        if inspect.isawaitable(result): result=await result
        return result is True
    except Exception:
        if not fail_closed: raise
        return False

async def async_readiness_report(checks,*,fail_closed=True):
    rows={}
    for k,v in validate_checks(checks).items(): rows[k]=await async_dependency_check(v,fail_closed=fail_closed)
    return {'ready':all(rows.values()),'checks':rows,'blocked':blocked_dependencies(rows)}

async def async_require_ready(checks,**options):
    report=await async_readiness_report(checks,**options)
    if not report['ready']: raise RuntimeError('Dependencies not ready')
    return report

def async_guarded_task(task,checks,*,on_skip=None,fail_closed=True):
    import inspect
    checks=validate_checks(checks)
    if not callable(task) or on_skip is not None and not callable(on_skip): raise TypeError('Invalid callbacks')
    async def run():
        report=await async_readiness_report(checks,fail_closed=fail_closed)
        if report['ready']: result=task()
        elif on_skip is not None: result=on_skip(report)
        else: return None
        return await result if inspect.isawaitable(result) else result
    return run

def dependency_required_subset(checks,names):
    rows=validate_checks(checks)
    if not isinstance(names,(list,tuple)) or len(names)>100 or any(not isinstance(k,str) or k not in rows for k in names): raise ValueError('Invalid dependency subset')
    return {k:rows[k] for k in names}

def dependency_report_changes(before,after):
    a,b=(r['checks'] for r in (before,after))
    return {'added':tuple(sorted(b.keys()-a.keys())),'removed':tuple(sorted(a.keys()-b.keys())),'changed':tuple(sorted(k for k in a.keys()&b.keys() if a[k]!=b[k]))}

def dependency_guard_report(task,checks):
    if not callable(task): raise TypeError('Expected task')
    report=dependency_safe_report(checks)
    return {'readiness':report,'executed':report['ready'],'result':task() if report['ready'] else None}

def dependency_quorum_policy(checks,minimum,*,required=()):
    rows=validate_checks(checks)
    if type(minimum) is not int or not 1<=minimum<=len(rows) or not isinstance(required,(list,tuple)) or not set(required)<=rows.keys():raise ValueError('Invalid quorum')
    return {'minimum':minimum,'required':tuple(dict.fromkeys(required))}

def dependency_quorum_report(checks,minimum,*,required=()):
    p=dependency_quorum_policy(checks,minimum,required=required);r=dependency_safe_report(checks);ready=ready_dependencies(r['checks'])
    return {**r,'ready':len(ready)>=minimum and set(p['required'])<=set(ready),'count':len(ready),'minimum':minimum}

def dependency_quorum_require(checks,minimum,**options):
    r=dependency_quorum_report(checks,minimum,**options)
    if not r['ready']:raise RuntimeError('Dependency quorum failed')
    return r

def dependency_quorum_task(task,checks,minimum,*,required=()):
    from .orm_tools import sync_call
    if not callable(task):raise TypeError('Expected task')
    checks=validate_checks(checks);dependency_quorum_policy(checks,minimum,required=required)
    def run():
        report=dependency_quorum_report(checks,minimum,required=required)
        return sync_call(task) if report['ready'] else None
    return run

def dependency_quorum_deficit(checks,minimum,**options):
    r=dependency_quorum_report(checks,minimum,**options)
    return max(0,minimum-r['count'])

def dependency_outcome_document(outcomes):
    if not isinstance(outcomes,dict) or len(outcomes)>100 or any(not isinstance(k,str) or not k or type(v) is not bool for k,v in outcomes.items()):raise ValueError('Invalid outcomes')
    return dict(outcomes)

def dependency_outcome_transition(before,after):
    a,b=map(dependency_outcome_document,(before,after))
    return {'regressed':tuple(k for k in a.keys()&b.keys() if a[k] and not b[k]),'recovered':tuple(k for k in a.keys()&b.keys() if not a[k] and b[k])}

def dependency_outcome_digest(outcomes):
    import hashlib,json
    return hashlib.sha256(json.dumps(dependency_outcome_document(outcomes),sort_keys=True).encode()).hexdigest()

def dependency_outcome_require(outcomes,required):
    rows=dependency_outcome_document(outcomes)
    if not isinstance(required,(list,tuple)) or any(rows.get(k) is not True for k in required):raise RuntimeError('Dependency blocked')
    return rows

def dependency_quorum_observe(checks,minimum,observer,**options):
    from .orm_tools import sync_call
    if not callable(observer):raise TypeError('Expected observer')
    report=dependency_quorum_report(checks,minimum,**options);sync_call(observer,report)
    return report


async def async_readiness_bounded(checks,*,concurrency=8,seconds=5,fail_closed=True):
    """Evaluate dependency checks with bounded workers and per-check deadlines."""
    import asyncio
    import math
    import inspect
    rows=validate_checks(checks)
    if (type(concurrency) is not int or not 1<=concurrency<=32
            or type(seconds) not in (int,float) or not math.isfinite(seconds) or not 0<seconds<=300
            or type(fail_closed) is not bool):
        raise ValueError("Invalid readiness budget")
    work=iter(rows.items())
    outcomes={}
    errors={}
    async def worker():
        for key,check in work:
            try:
                timer=asyncio.timeout(seconds)
                async with timer:
                    result=check()
                    if inspect.isawaitable(result):
                        result=await result
                if timer.expired():
                    raise TimeoutError("Dependency check expired")
                if type(result) is not bool:
                    raise TypeError("Expected boolean dependency outcome")
                outcomes[key]=result
            except Exception as exc:
                if not fail_closed:
                    raise
                outcomes[key]=False
                errors[key]=type(exc).__name__
    async with asyncio.TaskGroup() as group:
        for _ in range(min(concurrency,len(rows))):
            group.create_task(worker())
    if len(outcomes)!=len(rows):
        raise asyncio.CancelledError("Dependency worker cancelled")
    ordered={key:outcomes[key] for key in rows}
    return {"ready":all(ordered.values()),"checks":ordered,
            "blocked":blocked_dependencies(ordered),"errors":{k:errors[k] for k in rows if k in errors}}


async def async_readiness_quorum(checks,minimum,*,required=(),**options):
    rows=validate_checks(checks)
    policy=dependency_quorum_policy(rows,minimum,required=required)
    report=await async_readiness_bounded(rows,**options)
    ready=ready_dependencies(report["checks"])
    return {**report,"ready":len(ready)>=minimum and set(policy["required"])<=set(ready),
            "count":len(ready),"minimum":minimum}


def async_guarded_quorum_task(task,checks,minimum,*,required=(),on_skip=None,**options):
    import inspect
    if not callable(task) or on_skip is not None and not callable(on_skip):
        raise TypeError("Expected callbacks")
    checks=validate_checks(checks)
    policy=dependency_quorum_policy(checks,minimum,required=required)
    async def run():
        report=await async_readiness_quorum(checks,minimum,required=policy["required"],**options)
        if report["ready"]:
            result=task()
        elif on_skip is not None:
            result=on_skip(report)
        else:
            return None
        return await result if inspect.isawaitable(result) else result
    return run


def dependency_stability_report(history,*,consecutive=3,required=None):
    """Evaluate a fixed inventory of recent boolean readiness snapshots."""
    from itertools import islice
    if type(consecutive) is not int or not 1<=consecutive<=100:
        raise ValueError("Invalid stability threshold")
    rows=tuple(islice(history,101))
    if len(rows)>100:raise ValueError("History budget exceeded")
    rows=tuple(dependency_outcome_document(row) for row in rows)
    inventory=tuple(rows[0]) if rows else ()
    if any(row.keys()!=set(inventory) for row in rows):
        raise ValueError("Dependency inventory changed")
    if required is None:
        selected=inventory
    else:
        if not isinstance(required,(list,tuple)) or any(not isinstance(k,str) or not k for k in required) or len(set(required))!=len(required) or len(required)>100:
            raise ValueError("Invalid required dependencies")
        if rows and not set(required)<=set(inventory):
            raise ValueError("Unknown required dependency")
        selected=tuple(required)
    streaks={}
    for key in selected:
        streak=0
        for row in reversed(rows):
            if not row[key]:break
            streak+=1
        streaks[key]=streak
    blocked=tuple(key for key in selected if streaks[key]<consecutive)
    return {"ready":len(rows)>=consecutive and not blocked,"samples":len(rows),
            "consecutive":consecutive,"streaks":streaks,"blocked":blocked}
