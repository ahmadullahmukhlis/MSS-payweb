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
