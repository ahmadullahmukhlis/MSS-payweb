import pytest
from starlette.responses import Response
from pyweb.http_response_vary_policy import set_vary,vary

def test_vary_field_budget():
    response=Response()
    assert set_vary(response,"Accept","accept").headers["Vary"]=="accept"
    with pytest.raises(ValueError):set_vary(response,"Accept, Cookie")
    with pytest.raises(ValueError):vary(response,*(str(i)+"x"*120 for i in range(100)))
