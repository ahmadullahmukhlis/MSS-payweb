from fastapi.exceptions import RequestValidationError
import pytest
from pyweb import http_validation_problem_handler as m
def test_private_error():
    err=RequestValidationError([{"loc":("body","name"),"type":"missing","msg":"secret","input":"secret"}])
    response=m.request_validation_response(err)
    assert response.status_code==422
    assert b"secret" not in response.body
    assert b"Field required" in response.body
def test_domain():
    assert m.domain_error_response(m.PublicDomainError("unavailable"),{"unavailable":(409,"Unavailable")}).status_code==409
    assert m.domain_error_response(m.PublicDomainError("unknown"),{}).status_code==500
    with pytest.raises(ValueError):m.PublicDomainError("bad code")
