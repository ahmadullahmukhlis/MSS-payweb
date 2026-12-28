import pytest
from fastapi import HTTPException

from pyweb.form_request import FormRequest
from pyweb import validation_job_manifest_rules as rules


def check(rule, valid, invalid):
    form = FormRequest({"value": ["required", rule]}, authorize=lambda *_: True)
    assert form.validate({"value": valid}) == {"value": valid}
    for bad in (invalid, {"unexpected": []}):
        with pytest.raises(HTTPException) as failure:
            form.validate_http({"value": bad})
        assert failure.value.status_code == 422
        assert failure.value.detail["errors"]["value"] == [rule.message]




def test_allowed_runtime():
    check(rules.allowed_runtime({"mail":10}), [{"queue":"mail","attempts":2,"timeout":5}], [{"queue":"db","attempts":2,"timeout":5}])


def test_worst_case():
    check(rules.worst_case(10), [{"queue":"mail","attempts":2,"timeout":5}], [{"queue":"mail","attempts":3,"timeout":5}])


def test_lease_margin():
    check(rules.lease_margin({"a":10}, 1), [{"queue":"a","attempts":1,"timeout":8}], [{"queue":"a","attempts":1,"timeout":9}])


def test_retry_volume():
    check(rules.retry_volume(2), [{"queue":"a","attempts":3,"timeout":1}], [{"queue":"a","attempts":3,"timeout":1},{"queue":"b","attempts":2,"timeout":1}])


def test_queue_mix():
    check(rules.queue_mix("a", 50), [{"queue":"a","attempts":1,"timeout":2},{"queue":"b","attempts":1,"timeout":2}], [{"queue":"a","attempts":1,"timeout":3},{"queue":"b","attempts":1,"timeout":2}])
