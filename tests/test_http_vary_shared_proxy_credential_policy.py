import pytest
from starlette.responses import Response
from pyweb.http_response_vary_policy import vary_response_reusable,vary_sensitive_dimensions,vary_cache_contract

def test_proxy_credentials():
    response=Response(headers={"Vary":"Proxy-Authorization"})
    assert not vary_response_reusable(response,shared=True)
    assert vary_sensitive_dimensions(response)==("proxy-authorization",)
    with pytest.raises(ValueError):vary_cache_contract(["Proxy-Authorization"],shared=True)
    assert vary_cache_contract(["Proxy-Authorization"])["fields"]==("proxy-authorization",)
