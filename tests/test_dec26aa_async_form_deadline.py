import asyncio
import pytest
from fastapi import HTTPException
from pyweb.form_request_async import AsyncFormRequest

def run(coro):return asyncio.run(coro)
def contract(**options):
    return AsyncFormRequest({"name":"required|string"},**{"authorize":lambda *a:True,**options})
async def slow(*a):await asyncio.sleep(10)
def test_authorization_timeout():
    with pytest.raises(HTTPException) as e:run(contract(authorize=slow,callback_timeout=.01).authorize_async("u",None))
    assert e.value.status_code==503
def test_prepare_timeout():
    with pytest.raises(TimeoutError):run(contract(prepare=slow,callback_timeout=.01).validate_async({"name":"a"}))
def test_swallowed_timeout():
    async def prepare(data):
        try:await asyncio.sleep(10)
        except asyncio.CancelledError:return data
    with pytest.raises(TimeoutError):run(contract(prepare=prepare,callback_timeout=.01).validate_async({"name":"a"}))
def test_transform_timeout():
    with pytest.raises(TimeoutError):run(contract(callback_timeout=.01).validate_transform_async({"name":"a"},{"name":slow}))
def test_callback_timeout():
    with pytest.raises(TimeoutError):run(contract(callback_timeout=.01).validate_with_async({"name":"a"},slow))
def test_invalid_timeout():
    with pytest.raises(ValueError):contract(callback_timeout=True)
def test_batch_order():
    rows=run(contract().batch_report_async([{"name":"a"},{},{"name":"b"}]))
    assert [r["valid"] for r in rows]==[True,False,True]
    assert rows[2]["data"]=={"name":"b"}
def test_settled_batch():
    async def prepare(data):
        if data.get("name")=="bad":raise RuntimeError("private")
        return data
    rows=run(contract(prepare=prepare).batch_report_async([{"name":"bad"},{"name":"a"}],settled=True))
    assert rows[0]["error_type"]=="RuntimeError" and rows[1]["valid"]
def test_concurrency():
    async def main():
        active=peak=0
        async def prepare(data):
            nonlocal active,peak
            active+=1;peak=max(peak,active)
            try:await asyncio.sleep(.01);return data
            finally:active-=1
        rows=await contract(prepare=prepare).batch_report_async([{"name":"a"}]*6,concurrency=2)
        assert len(rows)==6 and peak==2
    run(main())
def test_deadline():
    with pytest.raises(TimeoutError):run(contract(prepare=slow).batch_report_async([{"name":"a"}],deadline=.01))
def test_authorization_before_batch():
    with pytest.raises(HTTPException) as e:run(contract(authorize=lambda *a:False,prepare=lambda d:pytest.fail("unexpected prepare")).authorized_batch_report_async("u",None,[{"name":"a"}]))
    assert e.value.status_code==403
