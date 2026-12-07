# request-context

Opt-in APIs in `pyweb.request_context`.

Opt-in context-local data; use immutable values and explicit request boundaries. Do not store secrets or assume thread propagation.

- `snapshot`: `snapshot()=={}`
- `get`: `get('x',3)==3`
- `contains`: `not contains('x')`
- `set_value`: `set_value('x',1) is None and get('x')==1`
- `remove`: `set_value('x',1) is None and remove('x') is None and not contains('x')`
- `clear`: `set_value('x',1) is None and clear() is None and snapshot()=={}`
- `bind`: `context_test(bind)`
- `isolated`: `context_test(isolated)`
- `new_request_id`: `len(new_request_id())==32`
- `request_id`: `request_id() is None`
- `ensure_request_id`: `ensure_request_id()==request_id()`
- `logging_fields`: `set_value('x',1) is None and logging_fields('x','y')=={'x':1}`

Run `python -m pytest -q tests/test_request_context.py`.
