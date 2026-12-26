import asyncio
import httpx
import pytest
from pyweb.testing_async_http_contract import AsyncHttpContract,AsyncRequestExpectation as E

URL="https://example.test/resource"
def run(fn):asyncio.run(fn())

def test_exact_json():
    async def main():
        async with AsyncHttpContract([E("POST",URL,request_json={"a":1},response_json={"ok":True})]) as f:
            r=await f.client.post(URL,json={"a":1})
            assert r.json()=={"ok":True}
    run(main)
def test_duplicate_query_order():
    async def main():
        f=AsyncHttpContract([E("GET",URL+"?a=1&a=2")])
        try:
            with pytest.raises(AssertionError,match="url"):await f.client.get(URL+"?a=2&a=1")
            assert f.report()["remaining"]==1
            assert (await f.client.get(URL+"?a=1&a=2")).status_code==200
            with pytest.raises(AssertionError):f.verify()
        finally:await f.close()
    run(main)
def test_exact_headers():
    async def main():
        async with AsyncHttpContract([E("GET",URL,headers=(("x-test","a"),("x-test","b")))]) as f:
            await f.client.get(URL,headers=[("x-test","a"),("x-test","b")])
    run(main)
def test_absent_headers():
    async def main():
        async with AsyncHttpContract([E("GET",URL,absent_headers=("authorization",))]) as f:
            await f.client.get(URL)
    run(main)
def test_body():
    async def main():
        async with AsyncHttpContract([E("PUT",URL,body=b"input",response_body=b"output",status=201)]) as f:
            r=await f.client.put(URL,content=b"input")
            assert (r.status_code,r.content)==(201,b"output")
    run(main)
def test_json_snapshot():
    async def main():
        payload={"x":[1]}
        row=E("POST",URL,request_json=payload,response_json=payload)
        payload["x"].append(2)
        async with AsyncHttpContract([row]) as f:
            assert (await f.client.post(URL,json={"x":[1]})).json()=={"x":[1]}
    run(main)
def test_transport_failure():
    async def main():
        async with AsyncHttpContract([E("GET",URL,failure=httpx.ConnectError),E("GET",URL)]) as f:
            with pytest.raises(httpx.ConnectError):await f.client.get(URL)
            await f.client.get(URL)
            assert f.report()["completed"][0]["transport_error"]=="ConnectError"
    run(main)
def test_unused_expectation():
    async def main():
        with pytest.raises(AssertionError):
            async with AsyncHttpContract([E("GET",URL)]):pass
    run(main)
def test_report_private():
    async def main():
        async with AsyncHttpContract([E("POST",URL+"?secret=x",request_json={"password":"secret"},response_json={"secret":"value"})]) as f:
            await f.client.post(URL+"?secret=x",json={"password":"secret"})
            assert "secret" not in str(f.report())
    run(main)
def test_invalid_policy():
    with pytest.raises(ValueError):E("GET",URL,headers=(("Authorization","x"),),absent_headers=("authorization",))
    with pytest.raises(ValueError):E("GET",URL,body=b"x",request_json={})
    with pytest.raises(ValueError):E("GET","https://user:pass@example.test")
    with pytest.raises(ValueError):AsyncHttpContract([E("GET",URL)]*2,maximum=1)
