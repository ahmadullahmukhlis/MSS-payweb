import pytest
from pyweb.http_client import ServiceHttp

@pytest.mark.parametrize("method,header,value",[
 ("accept_problem_json","accept","application/problem+json"),
 ("accept_xml","accept","application/xml"),
 ("accept_csv","accept","text/csv"),
 ("as_json","content-type","application/json"),
 ("as_form","content-type","application/x-www-form-urlencoded"),
])
def test_media_helpers(method,header,value):
    with ServiceHttp("https://example.com") as client:
        child=getattr(client,method)()
        assert dict(child._options.headers)[header]==value
        assert header not in dict(client._options.headers)
