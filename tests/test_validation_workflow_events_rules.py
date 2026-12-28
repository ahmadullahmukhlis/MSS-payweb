import pytest
from fastapi import HTTPException

from pyweb.form_request import FormRequest
from pyweb import validation_workflow_events_rules as rules


def check(rule, valid, invalid):
    form = FormRequest({"value": ["required", rule]}, authorize=lambda *_: True)
    assert form.validate({"value": valid}) == {"value": valid}
    for bad in (invalid, {"unexpected": []}):
        with pytest.raises(HTTPException) as failure:
            form.validate_http({"value": bad})
        assert failure.value.status_code == 422
        assert failure.value.detail["errors"]["value"] == [rule.message]




def test_transitions():
    check(rules.transitions({"new":["done"]}), [{"state":"new","time":1},{"state":"done","time":2}], [{"state":"done","time":1},{"state":"new","time":2}])


def test_terminal_last():
    check(rules.terminal_last(["done"]), [{"state":"done","time":1}], [{"state":"done","time":1},{"state":"new","time":2}])


def test_dwell_limit():
    check(rules.dwell_limit({"new":2}), [{"state":"new","time":1},{"state":"done","time":3}], [{"state":"new","time":1},{"state":"done","time":4}])


def test_milestones():
    check(rules.milestones(["a","b"]), [{"state":"a","time":1},{"state":"b","time":2}], [{"state":"b","time":1},{"state":"a","time":2}])


def test_reentry_budget():
    check(rules.reentry_budget("a", 1), [{"state":"a","time":1},{"state":"a","time":2}], [{"state":"a","time":1},{"state":"b","time":2},{"state":"a","time":3}])
