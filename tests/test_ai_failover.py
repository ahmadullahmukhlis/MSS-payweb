import httpx,pytest
from pyweb.ai_failover import complete_with_fallback
class Fake:
    def __init__(self,result):self.result=result;self.calls=0
    def complete(self,messages):
        self.calls+=1
        if isinstance(self.result,Exception):raise self.result
        return self.result
def test_failover_requires_permission_and_does_not_retry_auth_errors():
    messages=[{"role":"user","content":"Hello"}]
    first=Fake(httpx.ConnectError("down"));second=Fake("private");third=Fake("ok")
    assert complete_with_fallback([("a",first),("b",second),("c",third)],messages,authorize=lambda n:n!="b")=={"provider":"c","answer":"ok"}
    assert second.calls==0
    request=httpx.Request("POST","https://provider.example")
    first.result=httpx.HTTPStatusError("unauthorized",request=request,response=httpx.Response(401,request=request))
    with pytest.raises(httpx.HTTPStatusError):complete_with_fallback([("a",first),("c",third)],messages,authorize=lambda n:True)
    assert third.calls==1
