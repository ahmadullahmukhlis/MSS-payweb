# http-methods

Opt-in APIs in `pyweb.http_methods`.

Method classification is conservative application guidance, not a complete HTTP protocol validator. No automatic method override or routing.

- `normalize_method`: `normalize_method('get')=='GET'`
- `is_safe`: `is_safe('GET') and not is_safe('POST')`
- `is_idempotent`: `is_idempotent('PUT') and not is_idempotent('POST')`
- `allows_body`: `not allows_body('HEAD')`
- `status_allows_body`: `not status_allows_body(204)`
- `response_allows_body`: `not response_allows_body('CONNECT',200)`
- `allow_header`: `allow_header(['get','GET','post'])=='GET, POST'`
- `method_allowed`: `method_allowed('get',['GET'])`
- `status_class`: `status_class(503)==5`
- `successful`: `successful(201)`
- `redirect_status`: `redirect_status(307) and not redirect_status(304)`
- `error_status`: `error_status(404) and not error_status(200)`

Run `python -m pytest -q tests/test_http_methods.py`.
