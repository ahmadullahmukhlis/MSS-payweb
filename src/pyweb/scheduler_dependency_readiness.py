def guarded_task(task,checks,*,on_skip=None):
    checks=tuple(checks)
    if not callable(task) or not all(callable(check) for check in checks):raise TypeError("Invalid task configuration")
    def run():
        if not all(check() is True for check in checks):
            if on_skip is not None:on_skip()
            return None
        return task()
    return run
