import pytest
from pyweb import testing_httpx_request_contract as m
import httpx
def req(**kw):return m.RequestExpectation("GET","https://example.test/items",**kw)

def test_RequestExpectation():
    with pytest.raises(ValueError):m.RequestExpectation("GET","/relative")

def test_match_request():
    assert m.match_request(httpx.Request("GET","https://example.test/items"),req())

def test_request_metadata():
    assert m.request_metadata(httpx.Request("GET","https://example.test/items?secret=x"))["host"]=="example.test"

def test_StrictContractTransport():
    t=m.StrictContractTransport([req(response_json={"ok":1})])
    with httpx.Client(transport=t) as c:assert c.get("https://example.test/items").json()=={"ok":1}
    t.verify()

def test_contract_client():
    with m.contract_client([req()]) as (c,t):c.get("https://example.test/items")
    assert t.report()["completed"]==1

def test_async_contract_client():
    import asyncio
    async def run():
        async with m.async_contract_client([req()]) as (c,t):await c.get("https://example.test/items")
        return t.report()["completed"]
    assert asyncio.run(run())==1

def test_require_completed():
    assert m.require_completed(m.StrictContractTransport([]),0)["remaining"]==0

def test_method_counts():
    assert m.method_counts(m.StrictContractTransport([]))=={}

def test_require_hosts():
    assert m.require_hosts(m.StrictContractTransport([]),["example.test"])

def test_json_expectation():
    e=m.json_expectation("POST","https://example.test/items",{"x":1});assert e.body==b'{"x":1}'
