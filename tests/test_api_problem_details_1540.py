import pytest
from pyweb.api_problem_details import ProblemDetails
def test_problem():
    p=ProblemDetails(422,"Invalid")
    assert p.as_dict()["status"]==422
    assert "detail" not in p.as_dict()
    assert p.as_dict({"code":"bad"})["code"]=="bad"
    assert p.response().headers["content-type"]=="application/problem+json"
    with pytest.raises(ValueError): p.as_dict({"status":200})
    with pytest.raises(ValueError): ProblemDetails(200,"OK")
