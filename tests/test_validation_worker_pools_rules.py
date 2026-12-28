import pytest
from fastapi import HTTPException

from pyweb.form_request import FormRequest
from pyweb import validation_worker_pools_rules as rules


def check(rule, valid, invalid):
    form = FormRequest({"value": ["required", rule]}, authorize=lambda *_: True)
    assert form.validate({"value": valid}) == {"value": valid}
    for bad in (invalid, {"unexpected": []}):
        with pytest.raises(HTTPException) as failure:
            form.validate_http({"value": bad})
        assert failure.value.status_code == 422
        assert failure.value.detail["errors"]["value"] == [rule.message]




def test_capacity():
    check(rules.capacity(3), [{"queue":"a","minimum":1,"maximum":3}], [{"queue":"a","minimum":1,"maximum":2},{"queue":"b","minimum":1,"maximum":2}])


def test_baseline():
    check(rules.baseline(2), [{"queue":"a","minimum":2,"maximum":3}], [{"queue":"a","minimum":1,"maximum":3}])


def test_service_guarantee():
    check(rules.service_guarantee(["a"]), [{"queue":"a","minimum":1,"maximum":3}], [{"queue":"a","minimum":0,"maximum":3}])


def test_elasticity():
    check(rules.elasticity(2), [{"queue":"a","minimum":1,"maximum":3}], [{"queue":"a","minimum":2,"maximum":3}])


def test_memory_limit():
    check(rules.memory_limit({"a": 128}, 256), [{"queue":"a","minimum":1,"maximum":2}], [{"queue":"a","minimum":1,"maximum":3}])
