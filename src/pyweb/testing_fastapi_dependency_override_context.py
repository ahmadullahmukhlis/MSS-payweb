from contextlib import contextmanager
@contextmanager
def dependency_overrides(app,overrides):
    replacements=dict(overrides)
    if any(not callable(key) or not callable(value) for key,value in replacements.items()):raise TypeError("Callable dependencies required")
    missing=object()
    before={key:app.dependency_overrides.get(key,missing) for key in replacements}
    try:
        app.dependency_overrides.update(replacements)
        yield app
    finally:
        for key,value in before.items():
            if value is missing:app.dependency_overrides.pop(key,None)
            else:app.dependency_overrides[key]=value
