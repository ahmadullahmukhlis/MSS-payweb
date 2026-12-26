import pytest
from pyweb.http_response_contract_middleware import ResponseContractMiddleware

def test_invalid_application():
    with pytest.raises(TypeError):ResponseContractMiddleware(None)
    async def app(scope,receive,send):pass
    for options in ({"max_headers":True},{"max_body_messages":0},{"max_body_bytes":-1}):
        with pytest.raises(ValueError):ResponseContractMiddleware(app,**options)
    assert ResponseContractMiddleware(app,max_body_bytes=0).max_body_bytes==0
