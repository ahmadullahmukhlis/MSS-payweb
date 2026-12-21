from pyweb.http_status_classification import is_success,is_redirect,is_client_error,is_server_error,allows_body,requires_location,status_report,require_success,status_histogram,retryable_statuses

def test_is_success():
    assert is_success(201)

def test_is_redirect():
    assert is_redirect(307)

def test_is_client_error():
    assert is_client_error(422)

def test_is_server_error():
    assert is_server_error(503)

def test_allows_body():
    assert not allows_body(204) and not allows_body(200,method='HEAD')

def test_requires_location():
    assert requires_location(307)

def test_status_report():
    assert status_report(503)['retryable']

def test_require_success():
    assert require_success(200)==200

def test_status_histogram():
    assert status_histogram([200,201,404])=={'success':2,'client_error':1}

def test_retryable_statuses():
    assert retryable_statuses([200,503,503,409],include_conflict=True)==(503,409)
