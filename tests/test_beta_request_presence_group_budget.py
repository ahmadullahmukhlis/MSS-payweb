import pytest
from pyweb.request_input import RequestInput


def test_presence_groups_enforce_budget_before_evaluating_fields():
    request=RequestInput({"name":"Ada","blank":""})
    for helper in (request.has_all,request.has_any):
        with pytest.raises(ValueError,match="Invalid field group"):
            helper(*(["name"]*1001))
        with pytest.raises(ValueError,match="Expected named input key"):
            helper("name",[])
    assert request.has_all()
    assert not request.has_any()
    assert request.has_all("name","blank")
    assert request.has_any("missing","name")
    assert not request.has_all("missing","name")
    assert request.has_all(*(["name"]*1000))
