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
