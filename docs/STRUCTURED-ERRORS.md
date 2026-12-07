# structured-errors

Opt-in APIs in `pyweb.structured_errors`.

Explicit FastAPI response adapter. Callers must sanitize public error details and supply authentication challenges or Retry-After where applicable.

- `bad_request`: `bad_request().status==400`
- `unauthorized`: `unauthorized().status==401`
- `forbidden`: `forbidden().status==403`
- `not_found`: `not_found().status==404`
- `conflict`: `conflict().status==409`
- `gone`: `gone().status==410`
- `validation_problem`: `validation_problem({'name':['required']}).as_dict()['errors']=={'name':['required']}`
- `too_many_requests`: `too_many_requests().status==429`
- `unavailable`: `unavailable().status==503`
- `internal_error`: `internal_error().detail==''`
- `problem_response`: `problem_response(not_found()).headers['content-type']=='application/problem+json'`
- `problem_from_status`: `problem_from_status(418).status==418`

Run `python -m pytest -q tests/test_structured_errors.py`.
