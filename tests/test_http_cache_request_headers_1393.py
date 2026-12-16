import pytest
from pyweb.http_client import ServiceHttp

@pytest.mark.parametrize("method,args,header,expected",[
 ("with_cache_max_age",(60,),"cache-control","max-age=60"),
 ("no_cache",(),"cache-control","no-cache"),
 ("no_store",(),"cache-control","no-store"),
 ("with_suffix_range",(64,),"range","bytes=-64"),
 ("with_prefer_minimal",(),"prefer","return=minimal"),
])
def test_http_metadata(method,args,header,expected):
    with ServiceHttp("https://example.com") as client:
        child=getattr(client,method)(*args)
        assert dict(child._options.headers)[header]==expected
        assert header not in dict(client._options.headers)

def test_invalid_header_arguments():
    with ServiceHttp("https://example.com") as client:
        with pytest.raises(ValueError):client.with_cache_max_age(True)
        with pytest.raises(ValueError):client.with_suffix_range(0)
