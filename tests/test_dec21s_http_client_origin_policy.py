import asyncio
import pytest
from pyweb.http_client_origin_policy import OriginPolicy as P
A="https://example.com";B="https://other.example"
def test_document(): assert P([A]).as_document()=={"origins":[A]}
def test_from_document(): assert P.from_document({"origins":[A]}).allowed_origins()==(A,)
def test_intersect(): assert P([A,B]).intersect(P([B])).allowed_origins()==(B,)
def test_inventory(): assert not P([A]).url_inventory([B])[0]["allowed"]
def test_plan():
    plan=P([A]).request_plan([{"method":"GET","url":A}]);assert plan[0][2]["follow_redirects"] is False
class Client:
    async def request(self,method,url,**kw): return (method,url,kw["follow_redirects"])
def test_async(): assert asyncio.run(P([A]).async_request_checked(Client(),"GET",A))==("GET",A,False)
def test_many(): assert len(asyncio.run(P([A]).async_request_many(Client(),[{"method":"GET","url":A}])))==1
def test_origin():
    with pytest.raises(PermissionError): P([A,B]).require_origin(B,A)
def test_relative():
    assert P([A]).resolve_relative(A,"/items")==A+"/items"
    with pytest.raises(ValueError): P([A]).resolve_relative(A,"//other.example")
def test_changes(): assert P([A]).changes(P([B]))=={"added":(B,),"removed":(A,)}
