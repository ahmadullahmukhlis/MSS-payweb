import pytest
from fastapi import HTTPException

from pyweb.form_request import FormRequest
from pyweb import validation_approval_chain_rules as rules


def check(rule, valid, invalid):
    form = FormRequest({"value": ["required", rule]}, authorize=lambda *_: True)
    assert form.validate({"value": valid}) == {"value": valid}
    for bad in (invalid, {"unexpected": []}):
        with pytest.raises(HTTPException) as failure:
            form.validate_http({"value": bad})
        assert failure.value.status_code == 422
        assert failure.value.detail["errors"]["value"] == [rule.message]




def test_continuous_stages():
    check(rules.continuous_stages(), [{"reviewer":"a","stage":1},{"reviewer":"c","stage":2}], [{"reviewer":"a","stage":1},{"reviewer":"c","stage":3}])


def test_independent_stages():
    check(rules.independent_stages(), [{"reviewer":"a","stage":1},{"reviewer":"b","stage":2}], [{"reviewer":"a","stage":1},{"reviewer":"a","stage":2}])


def test_stage_quorum():
    check(rules.stage_quorum({1:2}), [{"reviewer":"a","stage":1},{"reviewer":"b","stage":1}], [{"reviewer":"a","stage":1},{"reviewer":"a","stage":1}])


def test_department_mix():
    check(rules.department_mix({"a":"A","b":"B","c":"A"}, 2), [{"reviewer":"a","stage":1},{"reviewer":"b","stage":1}], [{"reviewer":"a","stage":1},{"reviewer":"c","stage":1}])


def test_final_signoff():
    check(rules.final_signoff(["b"]), [{"reviewer":"a","stage":1},{"reviewer":"b","stage":2}], [{"reviewer":"b","stage":1},{"reviewer":"a","stage":2}])
