import pytest
from pyweb.http_cache_policy import cache_response_policy

@pytest.mark.parametrize("request_header,response,age,options,expected", [
    ("max-stale=5","max-age=10",15,{},"max-stale"),
    ("max-stale=4","max-age=10",15,{},"origin"),
    ("max-stale","max-age=10",100,{},"max-stale"),
    ("max-stale","max-age=10, must-revalidate",11,{},"origin"),
    ("max-stale","max-age=10, s-maxage=5",11,{"shared":True},"origin"),
    ("max-stale","private, max-age=10",11,{"shared":True},"origin"),
    ("only-if-cached","max-age=10, stale-while-revalidate=30",11,{},"gateway-timeout"),
    ("only-if-cached, max-stale=5","max-age=10",11,{},"max-stale"),
    ("no-store","max-age=10",1,{},"origin"),
    ("min-fresh=5","max-age=10, stale-if-error=30",11,{"origin_error":True},"origin"),
    ("max-age=1","max-age=10, stale-if-error=30",11,{"origin_error":True},"origin"),
    ("no-cache","max-age=10, stale-if-error=30",11,{"origin_error":True},"origin"),
    (None,"max-age=10, stale-if-error=30",11,{"origin_error":True},"stale-if-error"),
    (None,"max-age=10, stale-while-revalidate=30",5,{},"fresh"),
    (None,"max-age=10, stale-while-revalidate=30",11,{},"stale-while-revalidate"),
])
def test_client_cache_policy(request_header,response,age,options,expected):
    assert cache_response_policy(response,age,request_header=request_header,**options)==expected
