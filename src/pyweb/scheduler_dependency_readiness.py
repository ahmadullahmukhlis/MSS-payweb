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
