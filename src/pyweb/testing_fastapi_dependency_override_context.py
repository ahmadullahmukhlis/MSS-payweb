from contextlib import contextmanager
from collections.abc import Mapping
from fastapi import FastAPI

@contextmanager
def dependency_overrides(app,overrides,*,restore_all=False):
    if not isinstance(app,FastAPI):raise TypeError("FastAPI application required")
    if not isinstance(overrides,Mapping) or len(overrides)>100 or type(restore_all) is not bool:raise ValueError("Invalid override selection")
    replacements=dict(overrides)
    if any(not callable(key) or not callable(value) for key,value in replacements.items()):raise TypeError("Callable dependencies required")
    missing=object()
    before=dict(app.dependency_overrides) if restore_all else {key:app.dependency_overrides.get(key,missing) for key in replacements}
    try:
        app.dependency_overrides.update(replacements)
        yield app
    finally:
        if restore_all:app.dependency_overrides.clear()
        for key,value in before.items():
            if value is missing:app.dependency_overrides.pop(key,None)
            else:app.dependency_overrides[key]=value

def validate_overrides(overrides):
    if not isinstance(overrides,dict) or len(overrides)>100 or any(not callable(k) or not callable(v) for k,v in overrides.items()):raise ValueError("Invalid overrides")
    return dict(overrides)

def override_snapshot(app):
    return dict(app.dependency_overrides)

def override_exists(app,dependency):
    return dependency in app.dependency_overrides

def require_override(app,dependency):
    if not override_exists(app,dependency):raise LookupError("Dependency not overridden")
    return app.dependency_overrides[dependency]

def override_changes(before,after):
    return {"added":tuple(k for k in after if k not in before),"removed":tuple(k for k in before if k not in after),"changed":tuple(k for k in before if k in after and before[k] is not after[k])}

def assert_restored(app,snapshot):
    changes=override_changes(snapshot,override_snapshot(app))
    if any(changes.values()):raise AssertionError("Dependency overrides not restored")
    return True

@contextmanager
def scoped_overrides(app,overrides,*,strict=False):
    replacements=validate_overrides(overrides);before=override_snapshot(app)
    if type(strict) is not bool:raise ValueError("Invalid strict policy")
    if strict and any(k in before for k in replacements):raise ValueError("Existing override")
    try:
        with dependency_overrides(app,replacements):yield app
    finally:
        app.dependency_overrides.clear();app.dependency_overrides.update(before)

def override_value(app,dependency,value):
    return scoped_overrides(app,{dependency:lambda:value})

def override_error(app,dependency,error_factory):
    if not callable(error_factory):raise TypeError("Error factory required")
    def fail():
        error=error_factory()
        if not isinstance(error,Exception):raise TypeError("Expected exception")
        raise error
    return scoped_overrides(app,{dependency:fail})

@contextmanager
def without_overrides(app):
    before=override_snapshot(app)
    try:
        app.dependency_overrides.clear()
        yield app
    finally:
        app.dependency_overrides.clear();app.dependency_overrides.update(before)


def override_values(app,values):
    if not isinstance(values,Mapping) or len(values)>100 or any(not callable(k) for k in values): raise ValueError('Invalid values')
    def constant(v):
        def resolve(): return v
        return resolve
    return scoped_overrides(app,{k:constant(v) for k,v in values.items()})


def override_sequence(app,dependency,values):
    from collections import deque
    from itertools import islice
    if not callable(dependency) or isinstance(values,(str,bytes)): raise ValueError('Invalid sequence')
    rows=tuple(islice(values,1001))
    if not 1<=len(rows)<=1000: raise ValueError('Invalid sequence')
    queue=deque(rows)
    def resolve():
        if not queue: raise AssertionError('Dependency sequence exhausted')
        return queue.popleft()
    return scoped_overrides(app,{dependency:resolve})


def override_recording(app,dependency,callback):
    from copy import deepcopy
    from contextlib import contextmanager
    from inspect import signature,isawaitable,iscoroutine
    if not callable(dependency) or not callable(callback): raise TypeError('Expected callbacks')
    @contextmanager
    def scope():
        calls=[]
        def resolve(*args,**kwargs):
            if len(calls)>=1000: raise RuntimeError('Recording budget exceeded')
            calls.append(deepcopy((args,kwargs)))
            result=callback(*args,**kwargs)
            if isawaitable(result):
                if iscoroutine(result): result.close()
                raise TypeError('Expected synchronous callback')
            return result
        resolve.__signature__=signature(callback)
        with scoped_overrides(app,{dependency:resolve}): yield calls
    return scope()


def override_async_value(app,dependency,value):
    async def resolve(): return value
    return scoped_overrides(app,{dependency:resolve})


def assert_override_count(app,count):
    if type(count) is not int or count<0: raise ValueError('Invalid count')
    if len(override_snapshot(app))!=count: raise AssertionError('Unexpected override count')
    return True


def assert_override_value(app,dependency,expected):
    from .orm_tools import sync_call
    actual=sync_call(require_override(app,dependency))
    if actual!=expected: raise AssertionError('Unexpected override result')
    return actual


def override_unavailable(app,dependency,*,status=503):
    from fastapi import HTTPException
    if type(status) is not int or not 400<=status<=599: raise ValueError('Invalid error status')
    return override_error(app,dependency,lambda:HTTPException(status,'Dependency unavailable'))


def override_nested(app,*groups):
    from contextlib import ExitStack,contextmanager
    if not 1<=len(groups)<=32: raise ValueError('Invalid override groups')
    rows=tuple(validate_overrides(g) for g in groups)
    @contextmanager
    def scope():
        with ExitStack() as stack:
            for group in rows: stack.enter_context(scoped_overrides(app,group))
            yield app
    return scope()


def override_required(app,dependency):
    return scoped_overrides(app,{dependency:lambda:(_ for _ in ()).throw(AssertionError('Unexpected dependency access'))})


def override_transaction(app,dependency,resource_factory):
    from contextlib import contextmanager
    if not callable(resource_factory): raise TypeError('Expected resource factory')
    @contextmanager
    def scope():
        def resolve():
            with resource_factory() as resource: yield resource
        with scoped_overrides(app,{dependency:resolve}): yield app
    return scope()
