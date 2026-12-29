import pytest
from pyweb.request_input import RequestInput


def test_projection_validation_budget_and_independent_copies():
    request=RequestInput({"name":"Ada","items":[1]})
    for helper in (request.only,request.except_keys):
        with pytest.raises(ValueError,match="Invalid field selection"):
            helper(*(["name"]*1001))
        with pytest.raises(ValueError,match="Expected named input key"):
            helper("name",[])
    result=request.only("items","items","missing")
    assert result=={"items":[1]}
    result["items"].append(2)
    assert request.except_keys("name")=={"items":[1]}
    assert request.only()=={}
    assert request.except_keys()==request.all()
