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

