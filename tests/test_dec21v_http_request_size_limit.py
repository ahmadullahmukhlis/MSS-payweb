import asyncio
import pytest
from pyweb.http_request_size_limit import *
def test_messages():
    with pytest.raises(ValueError):validate_message_budget(True)
def test_policy():assert request_body_policy(10,2)=={"max_bytes":10,"max_messages":2}
def test_table():
    with pytest.raises(ValueError):request_policy_table({"bad":request_body_policy(1)})
def test_resolve():assert request_policy_resolve({},"POST","/x",default=request_body_policy(3))["max_bytes"]==3
def test_scope():assert request_scope_policy({"type":"http","method":"POST","path":"/x"},{("POST","/x"):request_body_policy(1)},default=request_body_policy(3))["max_bytes"]==1
def test_report():assert not request_policy_report({"type":"http","method":"POST","path":"/x","headers":[(b"content-length",b"4")]},{},default=request_body_policy(3))["fits"]
def test_restrict():assert request_policy_restrict(request_body_policy(10,2),request_body_policy(5,5))==request_body_policy(5,2)
def test_overrides():assert request_policy_overrides({("POST","/x"):request_body_policy(10)},ceiling=request_body_policy(5))[("POST","/x")]["max_bytes"]==5
def test_middleware():
    async def app(*args):pytest.fail("oversized request admitted")
    async def receive():return {"type":"http.request","body":b"x","more_body":False}
    events=[]
    async def send(event):events.append(event)
    asyncio.run(request_policy_middleware(app,{("POST","/x"):request_body_policy(1)},default=request_body_policy(100))({"type":"http","method":"POST","path":"/x","headers":[(b"content-length",b"2")]},receive,send))
    assert events[0]["status"]==413
def test_install():
    class App:
        def add_middleware(self,*args,**kwargs):self.options=kwargs
    app=App();request_policy_install(app,{},default=request_body_policy(5))
    assert app.options["default"]["max_bytes"]==5
