from pyweb.http_request_idempotent_method_policy import retry_decision

def test_policy():
    assert retry_decision("GET",body_replayable=True).allowed
    assert not retry_decision("POST",body_replayable=True).allowed
    assert retry_decision("POST",body_replayable=True,provider_idempotency=True).allowed
    assert not retry_decision("GET",body_replayable=False).allowed
