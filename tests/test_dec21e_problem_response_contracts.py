from pyweb.http_problem_details import bad_request_problem,gone_problem,payload_too_large_problem,unsupported_media_problem,not_acceptable_problem,locked_problem,dependency_problem,gateway_timeout_problem,range_problem,problem_from_status

def test_bad_request_problem():
    assert bad_request_problem().status_code==400

def test_gone_problem():
    assert gone_problem().status_code==410

def test_payload_too_large_problem():
    assert payload_too_large_problem(10).status_code==413

def test_unsupported_media_problem():
    assert unsupported_media_problem(['application/json']).status_code==415

def test_not_acceptable_problem():
    assert not_acceptable_problem(['text/plain']).status_code==406

def test_locked_problem():
    assert locked_problem().status_code==423

def test_dependency_problem():
    assert dependency_problem('upstream').status_code==424

def test_gateway_timeout_problem():
    assert gateway_timeout_problem().status_code==504

def test_range_problem():
    assert range_problem(10).headers['content-range']=='bytes */10'

def test_problem_from_status():
    assert problem_from_status(418).status_code==418
